"""Phase 5G: pair search, the 180-run grid and robustness [D27, D31, D51].

Pair math unions the new origin sets first, then sums weights (never adds two gains): with M the
origins-by-candidates matrix of new reach, the union weight of A and B is w(A) + w(B) - (M^T W M)[A,B].
Grid per brand and resident baseline (2020 observed; modeled current): 3 walk limits (5, 10, 15
min) x 3 speeds (60, 80, 96 m/min) x 5 weights (alpha 1, 0.75, 0.5, 0.25, 0) x 2 venue sets = 90
runs; 180 per brand. Speeds rescale exactly (every cost is metres over speed); the stored
catchment reaches 900 s at 80 m/min, so the 15-minute limit at 96 m/min (1080 s) is truncated at
900 s, and the report says so. Robust (D27): a corridor in the top three in at least 63 of 90 runs
under each resident baseline; under only one, "baseline-sensitive". Objectives for the best pair:
access score, projected net new sales at P50 (the second site discounted by its catchment overlap,
an approximation), and the commuter detour gain. Baselines: naive top two, greedy, random pairs.
Every score is **modeled** (sales **projected**). Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

from coffee import SEED

LIMITS, SPEEDS = (5, 10, 15), (60, 80, 96)
ALPHAS = (1.0, 0.75, 0.5, 0.25, 0.0)
SETS = ("primary_set", "secondary_set")
STORED_S = 900.0
ROBUST_RUNS = 63


def pair_union(M: csr_matrix, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Single weights and the pair union matrix for new-reach matrix M (origins x sites)."""
    single = M.T @ w
    overlap = (M.T.multiply(w) @ M).toarray()
    union = single[:, None] + single[None, :] - overlap
    return np.asarray(single).ravel(), union


def _new_reach(catch, mart, brand, setcol, limit_s80):
    tb = mart[f"t_{brand.lower()}_{setcol}"]
    sub = catch[catch["total_s"] <= limit_s80]
    served = sub["origin_id"].map(tb).to_numpy() <= limit_s80
    return sub[~served]


DETOUR_S = 120.0  # 2 extra minutes (the signature question)


def pareto(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Non-dominated points when both a and b are maximized."""
    order = np.lexsort((-b, -a))  # by a descending, then b descending
    eff = np.zeros(len(a), dtype=bool)
    best_b = -np.inf
    for k in order:
        if b[k] > best_b:
            eff[k] = True
            best_b = b[k]
    return eff


def commuter_inputs(con, catch: pd.DataFrame):
    """Candidate detours for commuters and the commuters each brand already serves within 2 minutes."""
    ot = con.execute("SELECT from_id AS origin_id, entrance_id, total_s FROM od_transit").df()
    first = ot.sort_values(["total_s", "entrance_id"]).groupby("origin_id").head(1)
    first = first[first["total_s"] <= 900].rename(columns={"total_s": "direct"})
    ce = con.execute("SELECT candidate_id, entrance_id, total_s AS leg2 FROM cand_entrance").df()
    c = catch.merge(first, on="origin_id").merge(ce, on=["candidate_id", "entrance_id"])
    c["detour"] = c["total_s"] + c["leg2"] - c["direct"]
    cdet = c.loc[c["detour"] <= DETOUR_S, ["candidate_id", "origin_id"]]
    doors = con.execute("""SELECT a.point_id AS door_id, o.brand FROM access_door a
                           JOIN dim_outlet o ON o.outlet_id = a.ref_id
                           WHERE a.kind = 'door' AND o.eligible_primary""").df()
    od = con.execute(f"""SELECT origin_id, door_id, total_s FROM od_access
                         WHERE total_s <= {900 + DETOUR_S}""").df()
    od = od.merge(doors, on="door_id").merge(first, on="origin_id")
    dt = con.execute(
        "SELECT from_id AS door_id, entrance_id, total_s AS leg2 FROM door_transit"
    ).df()
    od = od.merge(dt, on=["door_id", "entrance_id"])
    od["detour"] = od["total_s"] + od["leg2"] - od["direct"]
    served = {b: set(od.loc[(od["brand"] == b) & (od["detour"] <= DETOUR_S), "origin_id"])
              for b in ("Dunkin", "Starbucks")}  # fmt: skip
    return cdet, served


def commuter_new(cdet: pd.DataFrame, served: set, cands: list) -> pd.DataFrame:
    x = cdet[cdet["candidate_id"].isin(set(cands))]
    return x[~x["origin_id"].isin(served)]


def scorer(bc, mart, brand, cid, jobs=None):
    """Score function over the grid for one brand. ``jobs`` replaces the mart's jobs (blocks set
    aside at 0 leave numerator and denominator, D66, D69); None keeps the observed jobs."""
    jobs = mart["jobs"].to_numpy() if jobs is None else np.asarray(jobs, dtype=float)
    tot = {"pop": float(mart["pop"].sum()), "pop_now": float(mart["pop_now"].sum()),
           "jobs": float(jobs.sum())}  # fmt: skip
    o_index = {o: i for i, o in enumerate(mart.index)}
    c_index = {c: j for j, c in enumerate(cid)}

    def scores(L, s, a, setcol, rb):
        lim = min(L * 60 * s / 80.0, STORED_S)
        nr = _new_reach(bc, mart, brand, setcol, lim)
        rows = nr["origin_id"].map(o_index).to_numpy()
        cols = nr["candidate_id"].map(c_index).to_numpy()
        M = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(o_index), len(cid)))
        w = (a * mart[rb].to_numpy() / tot[rb] + (1 - a) * jobs / tot["jobs"]) * 100
        return np.asarray(M.T @ w).ravel()

    return scores


def grid(catch, mart, rk, jobs=None) -> pd.DataFrame:
    """The 180-run grid for both brands (90 per resident baseline); one row per run."""
    runs = []
    for brand in ("Dunkin", "Starbucks"):
        cands = rk[rk["brand"] == brand].sort_values("score_a50", ascending=False)
        corr = dict(zip(cands["candidate_id"], cands["corridor_id"], strict=True))
        cid = list(cands["candidate_id"])
        bc = catch[catch["candidate_id"].isin(set(cid))]
        scores = scorer(bc, mart, brand, cid, jobs)
        pick_j = int(np.argmax(scores(10, 80, 0.5, "primary_set", "pop")))  # the base-setting pick
        for rb in ("pop", "pop_now"):
            for L, s, a, setcol in itertools.product(LIMITS, SPEEDS, ALPHAS, SETS):
                score = scores(L, s, a, setcol, rb)
                order = np.argsort(-score)
                best_by_corr = []
                for j in order:
                    if corr[cid[j]] not in best_by_corr:
                        best_by_corr.append(corr[cid[j]])
                    if len(best_by_corr) == 3:
                        break
                runs.append({"brand": brand, "resident_baseline": rb, "limit_min": L, "speed": s,
                             "alpha": a, "venue_set": setcol, "truncated": L * 60 * s / 80.0 > STORED_S,
                             "top_site": cid[order[0]], "top_score": float(score[order[0]]),
                             "pick": cid[pick_j], "pick_score": float(score[pick_j]),
                             "regret": float(score[order[0]] - score[pick_j]),
                             "top3_corridors": "; ".join(best_by_corr)})  # fmt: skip
    return pd.DataFrame(runs)


def robust_labels(runs: pd.DataFrame, bar: int, by: tuple = ("brand",)) -> pd.DataFrame:
    """Top-three counts per corridor and resident baseline, and the D27 label at ``bar`` runs:
    robust under both baselines, baseline-sensitive under one, otherwise not robust."""
    rows = []
    for key, g in runs.groupby(list(by), sort=True):
        key = key if isinstance(key, tuple) else (key,)
        counts = {rb: {} for rb in ("pop", "pop_now")}
        for rb, top3 in zip(g["resident_baseline"], g["top3_corridors"], strict=True):
            for cr in top3.split("; "):
                counts[rb][cr] = counts[rb].get(cr, 0) + 1
        per = {rb: int((g["resident_baseline"] == rb).sum()) for rb in counts}
        for cr in sorted(set(counts["pop"]) | set(counts["pop_now"])):
            n1, n2 = counts["pop"].get(cr, 0), counts["pop_now"].get(cr, 0)
            label = ("robust" if n1 >= bar and n2 >= bar else
                     "baseline-sensitive" if (n1 >= bar) != (n2 >= bar) else "not robust")  # fmt: skip
            rows.append({**dict(zip(by, key, strict=True)), "corridor_id": cr, "runs_2020": n1,
                         "runs_modeled": n2, "runs_per_baseline": per["pop"], "bar": bar,
                         "label": label})  # fmt: skip
    return pd.DataFrame(rows)


def run(con, run_id: str) -> dict:
    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    if "pop_now" not in mart:
        mart["pop_now"] = mart["pop"]
    rk = con.execute(
        "SELECT candidate_id, brand, corridor_id, score_a50, commuter_share FROM cand_rank"
    ).df()
    sales = con.execute("SELECT candidate_id, brand, net_p50 FROM proj_sales").df()
    tot = {w: float(mart[w].sum()) for w in ("pop", "pop_now", "jobs")}
    o_index = {o: i for i, o in enumerate(mart.index)}
    res, pairs, pareto_rows = {}, [], []
    cdet, served_commuter = commuter_inputs(con, catch)
    rdf = grid(catch, mart, rk)
    rob = robust_labels(rdf, ROBUST_RUNS)
    all_robust = rob[["brand", "corridor_id", "runs_2020", "runs_modeled", "label"]].to_dict("records")
    for brand in ("Dunkin", "Starbucks"):
        cands = rk[rk["brand"] == brand].sort_values("score_a50", ascending=False)
        corr = dict(zip(cands["candidate_id"], cands["corridor_id"], strict=True))
        cid = list(cands["candidate_id"])
        scores = scorer(catch[catch["candidate_id"].isin(set(cid))], mart, brand, cid)
        robust = [x for x in all_robust if x["brand"] == brand]
        res[brand] = {"robust": sorted([x for x in robust if x["label"] != "not robust"],
                                       key=lambda x: -(x["runs_2020"] + x["runs_modeled"]))}  # fmt: skip
        # best pair at the base setting (10 min, 80 m/min, alpha 0.5, primary, 2020): every pair
        top = cid
        nr = _new_reach(catch[catch["candidate_id"].isin(top)], mart, brand, "primary_set", 600.0)
        t_index = {c: j for j, c in enumerate(top)}
        M = csr_matrix((np.ones(len(nr)), (nr["origin_id"].map(o_index), nr["candidate_id"].map(t_index))),
                       shape=(len(o_index), len(top)))  # fmt: skip
        w = (
            0.5 * mart["pop"].to_numpy() / tot["pop"] + 0.5 * mart["jobs"].to_numpy() / tot["jobs"]
        ) * 100
        single, union = pair_union(M, w)
        np.fill_diagonal(union, -np.inf)
        codes = pd.factorize(pd.Series([corr[c] for c in top]))[0]
        same = codes[:, None] == codes[None, :]
        best = {}
        for variant, mask in (("unconstrained", np.ones_like(same)), ("distinct_corridors", ~same)):
            u = np.where(mask, union, -np.inf)
            i, j = np.unravel_index(np.argmax(u), u.shape)
            best[variant] = {"pair": [top[i], top[j]], "score": float(u[i, j]),
                             "corridors": [corr[top[i]], corr[top[j]]]}  # fmt: skip
        naive = [0, 1]
        g1 = int(np.argmax(single))
        g2 = int(np.argmax(np.where(np.arange(len(top)) == g1, -np.inf, union[g1])))
        rng = np.random.default_rng(SEED)
        rp = [union[a, b] for a, b in (rng.choice(len(top), 2, replace=False) for _ in range(1000))]
        net = sales[sales["brand"] == brand].set_index("candidate_id")["net_p50"]
        sales_pair = None
        if len(net):
            ns = np.array([net.get(c, np.nan) for c in top])
            ok = np.isfinite(ns)
            share_ov = np.where(
                single[None, :] > 0,
                (single[:, None] + single[None, :] - union)
                / np.where(single[None, :] > 0, single[None, :], 1),
                0,
            )
            sp = ns[:, None] + ns[None, :] * (1 - np.clip(share_ov, 0, 1))
            sp = np.where(ok[:, None] & ok[None, :] & ~np.eye(len(top), dtype=bool), sp, -np.inf)
            i, j = np.unravel_index(np.argmax(sp), sp.shape)
            sales_pair = {"pair": [top[i], top[j]], "net_p50": float(sp[i, j]),
                          "corridors": [corr[top[i]], corr[top[j]]],
                          "note": "second site discounted by its catchment overlap (approximation); "
                                  f"only the {int(ok.sum())} candidates carried into the sales Monte Carlo"}  # fmt: skip
        # objective (c): commuter detour gain, residents within 15 min of rapid transit newly able to
        # pass the brand within 2 extra minutes (the signature question)
        cm = commuter_new(cdet, served_commuter[brand], top)
        Mc = csr_matrix((np.ones(len(cm)), (cm["origin_id"].map(o_index), cm["candidate_id"].map(t_index))),
                        shape=(len(o_index), len(top)))  # fmt: skip
        sc, uc = pair_union(Mc, mart["pop"].to_numpy())
        np.fill_diagonal(uc, -np.inf)
        i, j = np.unravel_index(np.argmax(uc), uc.shape)
        commuter_pair = {"pair": [top[i], top[j]], "residents": float(uc[i, j]),
                         "corridors": [corr[top[i]], corr[top[j]]],
                         "best_single": top[int(np.argmax(sc))], "best_single_residents": float(np.max(sc))}  # fmt: skip
        # Pareto frontier on (new residents, new jobs) within 10 minutes
        pr_ = np.asarray(M.T @ mart["pop"].to_numpy()).ravel()
        pj_ = np.asarray(M.T @ mart["jobs"].to_numpy()).ravel()
        eff = pareto(pr_, pj_)
        pareto_rows += [{"brand": brand, "candidate_id": c, "corridor_id": corr[c], "new_residents": float(a),
                         "new_jobs": float(b), "pareto": bool(e)} for c, a, b, e in zip(top, pr_, pj_, eff, strict=True)]  # fmt: skip
        # H2: corridor rankings at alpha 1 against alpha 0 (base setting otherwise)
        h2 = {}
        for a_ in (1.0, 0.0):
            sc_ = scores(10, 80, a_, "primary_set", "pop")
            h2[a_] = pd.Series(sc_, index=[corr[c] for c in cid]).groupby(level=0).max()
        from scipy.stats import spearmanr

        top3 = {a_: list(h2[a_].sort_values(ascending=False).index[:3]) for a_ in h2}
        res[brand].update({
            "best_single": {"site": top[g1], "score": float(single[g1]), "corridor": corr[top[g1]],
                            "on_pareto_frontier": bool(eff[g1])},
            "best_pair_access": best, "best_pair_sales": sales_pair, "best_pair_commuter": commuter_pair,
            "baselines": {"naive_top_two": float(union[naive[0], naive[1]]),
                          "greedy": float(union[g1, g2]), "random_mean": float(np.mean(rp)),
                          "random_p90": float(np.percentile(rp, 90))},
            "pairs_enumerated": int(len(top) * (len(top) - 1) / 2),
            "pareto_count": int(eff.sum()),
            "h2": {"spearman_alpha1_alpha0": float(spearmanr(h2[1.0], h2[0.0].reindex(h2[1.0].index)).statistic),
                   "top3_alpha1": top3[1.0], "top3_alpha0": top3[0.0],
                   "leader_flips": top3[1.0][0] != top3[0.0][0]},
        })  # fmt: skip
        pairs.append(
            {"brand": brand, **{k: str(v) for k, v in res[brand].items() if k != "robust"}}
        )
    # regret and reversal for each brand's base-setting pick
    for brand in ("Dunkin", "Starbucks"):
        sub = rdf[rdf["brand"] == brand]
        pick = sub["pick"].iloc[0]
        flips = sub[sub["top_site"] != pick]
        res[brand]["pick"] = pick
        res[brand]["pick_is_top_in_runs"] = int((sub["top_site"] == pick).sum())
        res[brand]["runs"] = int(len(sub))
        res[brand]["regret_worst"] = float(sub["regret"].max())
        res[brand]["regret_median"] = float(sub["regret"].median())
        base = {"resident_baseline": "pop", "limit_min": 10, "speed": 80, "alpha": 0.5,
                "venue_set": "primary_set"}  # fmt: skip
        one_change = []
        for row in flips.itertuples():
            diff = [k for k, v in base.items() if getattr(row, k) != v]
            if len(diff) == 1:
                one_change.append(
                    f"{diff[0]} = {getattr(row, diff[0])} (new top site {row.top_site})"
                )
        res[brand]["reversal_single_changes"] = one_change
    import json

    summary = pd.DataFrame([{"brand": b, "key": k, "value": json.dumps(v, default=str)}
                            for b in res for k, v in res[b].items()])  # fmt: skip
    for name, df in (("opt_runs", rdf), ("opt_robust", pd.DataFrame(all_robust)),
                     ("opt_summary", summary), ("opt_pareto", pd.DataFrame(pareto_rows))):  # fmt: skip
        con.register("_r", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _r")
        con.unregister("_r")
    from coffee.scenarios.cards import optimize_report

    optimize_report(res, rdf, run_id)
    return res
