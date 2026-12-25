"""Post hoc robustness per strategy, and the job-block concentration test [D69].

D27's result stands as reported (no corridor in the top three in 63 of 90 runs under each resident
baseline). This second analysis is labeled **post hoc, per strategy**: the residents/jobs weighting
(alpha) is a strategy the director chooses, so the robust label is rerun on each alpha's own 18
runs (3 walk limits x 3 speeds x 2 venue sets) with the same 70% bar: top three in at least 13 of
18 runs under each resident baseline. It never fills a D31 shortlist slot.

Concentration test on every candidate: LODES places an employer's jobs at its reported block, so a
block is flagged when it holds at least half of the jobs in some candidate's 10-minute catchment
and at least 1,000 jobs. Rankings are shown with all blocks and with the flagged blocks set aside
(placement unknown: out of numerator and denominator). Observed data are not changed. Every score
is **modeled** (sales **projected**). Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from coffee.scenarios import optimize as O

PER_ALPHA_RUNS = 18
STRATEGY_BAR = math.ceil(0.7 * PER_ALPHA_RUNS)  # 13: D27's 63/90 = 70% applied to 18 runs
FLAG_SHARE = 0.5
FLAG_MIN_JOBS = 1000.0
LABEL_ALL, LABEL_SET_ASIDE = "all blocks", "flagged blocks set aside"
LABEL_D73 = "likely administrative set aside"  # [D73] the main reading
LABEL_D73_6 = "likely administrative set aside (6 per 1,000 sq ft)"  # [D73] sensitivity
READINGS = {LABEL_ALL: "all", LABEL_D73: "d73", LABEL_D73_6: "d73_6", LABEL_SET_ASIDE: "set_aside"}
MAIN = LABEL_D73


def strategy_labels(runs: pd.DataFrame, bar: int = STRATEGY_BAR) -> pd.DataFrame:
    out = O.robust_labels(runs, bar, by=("brand", "alpha"))
    bad = out[out["runs_per_baseline"] != PER_ALPHA_RUNS]
    if len(bad):
        raise RuntimeError(f"an alpha has {set(bad['runs_per_baseline'])} runs per baseline, not 18")
    return out


def concentration(catch10: pd.DataFrame, mart: pd.DataFrame,
                  share: float = FLAG_SHARE, min_jobs: float = FLAG_MIN_JOBS):  # fmt: skip
    """Per candidate: 10-minute jobs, its largest block and that block's share. A candidate whose
    catchment has no jobs gets no share (missing, never 0). Returns (candidates, blocks)."""
    c = catch10[["candidate_id", "origin_id"]].join(mart[["geoid20", "jobs"]], on="origin_id")
    bj = c.groupby(["candidate_id", "geoid20"], as_index=False)["jobs"].sum()
    tot = bj.groupby("candidate_id")["jobs"].sum()
    top = (
        bj.sort_values(["jobs", "geoid20"], ascending=[False, True])
        .groupby("candidate_id")
        .head(1)
        .set_index("candidate_id")
    )
    cand = pd.DataFrame({"jobs_10min": tot, "top_block": top["geoid20"],
                         "top_block_jobs": top["jobs"]})  # fmt: skip
    cand["top_share"] = cand["top_block_jobs"] / cand["jobs_10min"].where(cand["jobs_10min"] > 0)
    cand["dominated"] = (cand["top_share"] >= share) & (cand["top_block_jobs"] >= min_jobs)
    cand = cand.reset_index().rename(columns={"index": "candidate_id"})
    dom = cand[cand["dominated"]]
    blk = mart.groupby("geoid20").agg(jobs=("jobs", "sum"), neighborhood=("neighborhood", "first"))
    agg = dom.groupby("top_block").agg(candidates_dominated=("candidate_id", "count"),
                                       max_share=("top_share", "max"))  # fmt: skip
    blocks = blk.join(agg, how="inner").reset_index().rename(columns={"index": "geoid20"})
    blocks = blocks.sort_values("jobs", ascending=False).reset_index(drop=True)
    blocks["share_city_jobs"] = blocks["jobs"] / float(mart["jobs"].sum())
    return cand, blocks


def set_aside_jobs(mart: pd.DataFrame, flagged: set) -> np.ndarray:
    return np.where(mart["geoid20"].isin(flagged), 0.0, mart["jobs"].to_numpy(dtype=float))


def new_reach_readings(catch, mart, rk, jobs_by: dict) -> pd.DataFrame:
    """[D77] Each candidate's people newly within a 10-minute walk of the brand (street entrances,
    80 m/min) under every job reading: residents (2020) do not change, new jobs do. The Pareto flag
    marks the sites no other site of the brand beats on both, per reading."""
    out = []
    for brand in ("Dunkin", "Starbucks"):
        ids = set(rk.loc[rk["brand"] == brand, "candidate_id"])
        nr = O._new_reach(catch[catch["candidate_id"].isin(ids)], mart, brand, "primary_set", 600.0)
        d = pd.DataFrame({"candidate_id": sorted(ids)}).set_index("candidate_id")
        d["new_residents"] = nr.groupby("candidate_id")["origin_id"].apply(lambda o: float(mart.loc[o, "pop"].sum()))
        for tag, jobs in jobs_by.items():
            v = pd.Series(mart["jobs"].to_numpy(dtype=float) if jobs is None else jobs, index=mart.index)
            d[f"new_jobs_{tag}"] = nr.groupby("candidate_id")["origin_id"].apply(lambda o, v=v: float(v.loc[o].sum()))
        d = d.fillna(0.0).reset_index()
        for tag in jobs_by:
            d[f"pareto_{tag}"] = O.pareto(d["new_residents"].to_numpy(), d[f"new_jobs_{tag}"].to_numpy())
        out.append(d.assign(brand=brand))
    return pd.concat(out, ignore_index=True)


def base_ranks(catch, mart, rk, jobs_by: dict) -> pd.DataFrame:
    """Base-setting access scores (10 min, 80 m/min, alpha 0.5, street entrances, 2020 residents)
    under each job reading (``jobs_by``: tag -> jobs vector, None = observed); rank 1 = best."""
    out = []
    for brand in ("Dunkin", "Starbucks"):
        cands = rk[rk["brand"] == brand]
        cid = list(cands["candidate_id"])
        bc = catch[catch["candidate_id"].isin(set(cid))]
        d = pd.DataFrame({"brand": brand, "candidate_id": cid, "corridor_id": cands["corridor_id"].to_numpy()})
        for tag, jobs in jobs_by.items():
            d[f"score_{tag}"] = O.scorer(bc, mart, brand, cid, jobs)(10, 80, 0.5, "primary_set", "pop")
            d[f"rank_{tag}"] = d[f"score_{tag}"].rank(ascending=False, method="min").astype(int)
        out.append(d)
    return pd.concat(out, ignore_index=True)


BASE = {"resident_baseline": "pop", "limit_min": 10, "speed": 80, "alpha": 0.5, "venue_set": "primary_set"}


def pick_stats(runs: pd.DataFrame, brand: str) -> dict:
    """The base-setting pick of a grid: runs where it is the top site, regret and the single setting
    changes that move the top site (as in optimize)."""
    sub = runs[runs["brand"] == brand]
    pick = sub["pick"].iloc[0]
    flips = sub[sub["top_site"] != pick]
    one = []
    for row in flips.itertuples():
        diff = [k for k, v in BASE.items() if getattr(row, k) != v]
        if len(diff) == 1:
            one.append(f"{diff[0]} = {getattr(row, diff[0])} (new top site {row.top_site})")
    return {"pick": pick, "top_in_runs": int((sub["top_site"] == pick).sum()), "runs": int(len(sub)),
            "regret_worst": float(sub["regret"].max()), "regret_median": float(sub["regret"].median()),
            "reversal_single_changes": one}  # fmt: skip


def pair_reading(catch, mart, rk, brand: str, jobs=None) -> dict:
    """Best pair (union of new reach first) against the naive top two at the base setting, and the
    2020 residents each pair newly reaches within 10 minutes."""
    from scipy.sparse import csr_matrix

    jobs = mart["jobs"].to_numpy() if jobs is None else np.asarray(jobs, dtype=float)
    cid = list(rk.loc[rk["brand"] == brand, "candidate_id"])
    oi = {o: i for i, o in enumerate(mart.index)}
    ci = {c: j for j, c in enumerate(cid)}
    nr = O._new_reach(catch[catch["candidate_id"].isin(ci)], mart, brand, "primary_set", 600.0)
    M = csr_matrix((np.ones(len(nr)), (nr["origin_id"].map(oi), nr["candidate_id"].map(ci))),
                   shape=(len(oi), len(cid)))  # fmt: skip
    w = (0.5 * mart["pop"].to_numpy() / mart["pop"].sum() + 0.5 * jobs / jobs.sum()) * 100
    single, union = O.pair_union(M, w)
    np.fill_diagonal(union, -np.inf)
    i, j = np.unravel_index(np.argmax(union), union.shape)
    n1, n2 = np.argsort(-single)[:2]
    _, upop = O.pair_union(M, mart["pop"].to_numpy())
    return {"best": [cid[i], cid[j]], "best_score": float(union[i, j]), "naive": [cid[n1], cid[n2]],
            "naive_score": float(union[n1, n2]), "best_residents": float(upop[i, j]),
            "naive_residents": float(upop[n1, n2]), "gain_residents": float(upop[i, j] - upop[n1, n2])}  # fmt: skip


def _sales_compare(a: pd.DataFrame, u: pd.DataFrame, top: int = 10) -> dict:
    from scipy.stats import spearmanr

    out = {}
    for b in ("Dunkin", "Starbucks"):
        x = a[a["brand"] == b].set_index("candidate_id")["net_p50"]
        y = u[u["brand"] == b].set_index("candidate_id")["net_p50"].reindex(x.index)
        ra, ru = x.rank(ascending=False, method="min"), y.rank(ascending=False, method="min")
        out[b] = {
            "candidates": int(len(x)),
            "top_all": x.idxmax(),
            "top_set_aside": y.idxmax(),
            "top_changes": bool(x.idxmax() != y.idxmax()),
            "spearman_p50": float(spearmanr(x, y).statistic),
            "top10_kept": int(len(set(ra[ra <= top].index) & set(ru[ru <= top].index))),
            "top_all_rank_set_aside": int(ru[x.idxmax()]),
        }
    return out


def _cached_sales(con, blocks: set, sales_all: pd.DataFrame, S) -> pd.DataFrame:
    """The set-aside Monte Carlo for one set of blocks. Reused when the same blocks were set aside
    against the same all-blocks projection (its P50s fingerprint the inputs); else rerun."""
    import hashlib

    fp = hashlib.sha256(pd.util.hash_pandas_object(
        sales_all.sort_values(["brand", "candidate_id"])[["candidate_id", "brand", "net_p50"]], index=False
    ).to_numpy().tobytes()).hexdigest()[:16]  # fmt: skip
    key = hashlib.sha256((fp + "|" + ",".join(sorted(blocks)) + f"|{S.DRAWS}").encode()).hexdigest()[:16]
    have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    if "proj_sales_variants" in have:
        hit = con.execute("SELECT * FROM proj_sales_variants WHERE cache_key = ?", [key]).df()
        if len(hit):
            return hit.drop(columns=["cache_key"])
    out = S.set_aside(con, blocks)
    con.register("_v", out.assign(cache_key=key))
    if "proj_sales_variants" in have and [r[0] for r in con.execute("DESCRIBE proj_sales_variants").fetchall()] != [
            *out.columns, "cache_key"]:  # the projection gained columns (D76): start the cache again
        con.execute("DROP TABLE proj_sales_variants")
        have.discard("proj_sales_variants")
    if "proj_sales_variants" in have:
        con.execute("INSERT INTO proj_sales_variants SELECT * FROM _v")
    else:
        con.execute("CREATE TABLE proj_sales_variants AS SELECT * FROM _v")
    con.unregister("_v")
    return out


def run(con, run_id: str) -> dict:
    from coffee.scenarios import jobplace as J
    from coffee.scenarios import sales as S

    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    if "pop_now" not in mart:
        mart["pop_now"] = mart["pop"]
    rk = con.execute(
        "SELECT candidate_id, brand, corridor_id, score_a50, commuter_share FROM cand_rank"
    ).df()
    runs_all = con.execute("SELECT * FROM opt_runs").df()
    cand, blocks = concentration(catch[catch["total_s"] <= 600], mart)
    flagged = set(blocks["geoid20"])
    # [D73] floor-area plausibility of every flagged block
    place = J.classify(blocks[["geoid20", "neighborhood", "jobs"]], J.floor_area(con, list(blocks["geoid20"])))
    blocks = blocks.merge(place.drop(columns=["neighborhood", "jobs"]), on="geoid20", how="left")
    sets = {LABEL_D73: set(place.loc[place["label"] == J.ADMIN, "geoid20"]),
            LABEL_D73_6: set(place.loc[place["label_at_6"] == J.ADMIN, "geoid20"]),
            LABEL_SET_ASIDE: flagged}  # fmt: skip
    jobs = {LABEL_ALL: None, **{n: set_aside_jobs(mart, s) for n, s in sets.items()}}
    runs = {LABEL_ALL: runs_all, **{n: O.grid(catch, mart, rk, jobs[n]) for n in sets}}
    lab = pd.concat([strategy_labels(runs[n]).assign(jobs=n) for n in READINGS], ignore_index=True)
    d27 = pd.concat([O.robust_labels(runs[n], O.ROBUST_RUNS).assign(jobs=n) for n in READINGS], ignore_index=True)
    d27_u = d27[d27["jobs"] == LABEL_SET_ASIDE]
    ranks = base_ranks(catch, mart, rk, {READINGS[n]: jobs[n] for n in READINGS})
    reach = new_reach_readings(catch, mart, rk, {READINGS[n]: jobs[n] for n in READINGS})
    sales = {LABEL_ALL: con.execute("SELECT * FROM proj_sales").df()}
    done: dict = {}
    for n, s in sets.items():  # one Monte Carlo per distinct set of blocks, cached across runs
        key = frozenset(s)
        if key not in done:
            done[key] = _cached_sales(con, s, sales[LABEL_ALL], S)
        sales[n] = done[key]
    sales_all, sales_u = sales[LABEL_ALL], sales[LABEL_SET_ASIDE]
    res = {
        "bar": STRATEGY_BAR,
        "runs_per_alpha": PER_ALPHA_RUNS,
        "flag_rule": {"share": FLAG_SHARE, "min_jobs": FLAG_MIN_JOBS},
        "plausibility_rule": {"threshold": J.THRESHOLD, "sensitivity": J.SENSITIVITY, "min_floor_sqft": J.MIN_FLOOR},
        "flagged_blocks": int(len(blocks)),
        "flagged_jobs": float(blocks["jobs"].sum()),
        "flagged_share_city_jobs": float(blocks["jobs"].sum() / mart["jobs"].sum()),
        "candidates_dominated": int(cand["dominated"].sum()),
        "candidates": int(len(cand)),
        "place_labels": place["label"].value_counts().to_dict(),
        "place_labels_at_6": place["label_at_6"].value_counts().to_dict(),
        "d27_set_aside_robust": {b: int(((d27_u["brand"] == b) & (d27_u["label"] == "robust")).sum())
                                 for b in ("Dunkin", "Starbucks")},  # fmt: skip
        "d27_set_aside_best": {b: {"runs_2020": int(d27_u.loc[d27_u["brand"] == b, "runs_2020"].max()),
                                   "runs_modeled": int(d27_u.loc[d27_u["brand"] == b, "runs_modeled"].max())}
                               for b in ("Dunkin", "Starbucks")},  # fmt: skip
        "sales": _sales_compare(sales_all, sales_u),
        "readings": {},
    }
    for n, tag in READINGS.items():
        d = d27[d27["jobs"] == n]
        r = {"tag": tag, "blocks_set_aside": int(len(sets.get(n, ()))),
             "jobs_set_aside": float(blocks.loc[blocks["geoid20"].isin(sets.get(n, set())), "jobs"].sum()),
             "sales": _sales_compare(sales_all, sales[n]) if n != LABEL_ALL else None}  # fmt: skip
        for b in ("Dunkin", "Starbucks"):
            st = pick_stats(runs[n], b)
            sb = sales[n][sales[n]["brand"] == b].set_index("candidate_id")
            r[b] = {**st,
                    "d27_robust": int(((d["brand"] == b) & (d["label"] == "robust")).sum()),
                    "d27_best_2020": int(d.loc[d["brand"] == b, "runs_2020"].max()),
                    "d27_best_modeled": int(d.loc[d["brand"] == b, "runs_modeled"].max()),
                    "strategy_robust": int(((lab["brand"] == b) & (lab["jobs"] == n) & (lab["label"] == "robust")).sum()),
                    "pick_sales": ({q: float(sb.loc[st["pick"], f"net_{q}"]) for q in ("p10", "p50", "p90")}
                                   if st["pick"] in sb.index else None),
                    "top_sales_site": sb["net_p50"].idxmax() if len(sb) else None,
                    "pair": pair_reading(catch, mart, rk, b, jobs[n])}  # fmt: skip
        res["readings"][n] = r
    res["main_reading"] = MAIN
    for b in ("Dunkin", "Starbucks"):
        rb = ranks[ranks["brand"] == b]
        p_all = rb.loc[rb["rank_all"].idxmin()]
        p_u = rb.loc[rb["rank_set_aside"].idxmin()]
        p_m = rb.loc[rb["rank_d73"].idxmin()]
        res[b] = {
            "base_pick_all": p_all["candidate_id"],
            "base_pick_set_aside": p_u["candidate_id"],
            "base_pick_changes": bool(p_all["candidate_id"] != p_u["candidate_id"]),
            "base_pick_all_rank_set_aside": int(p_all["rank_set_aside"]),
            "main_pick": p_m["candidate_id"], "main_pick_corridor": p_m["corridor_id"],
            "main_pick_changes": bool(p_m["candidate_id"] != p_all["candidate_id"]),
            "base_pick_all_rank_d73": int(p_all["rank_d73"]),
            "base_pick_all_rank_d73_6": int(p_all["rank_d73_6"]),
            "main_pick_rank_all": int(p_m["rank_all"]),
            "per_alpha": {},
        }  # fmt: skip
        for a in O.ALPHAS:
            for jl in READINGS:
                s = lab[(lab["brand"] == b) & (lab["alpha"] == a) & (lab["jobs"] == jl)].copy()
                s["total"] = s["runs_2020"] + s["runs_modeled"]
                s = s.sort_values(["total", "corridor_id"], ascending=[False, True])
                lead = s.iloc[0]
                res[b]["per_alpha"][f"{a:g}|{jl}"] = {
                    "robust": list(s.loc[s["label"] == "robust", "corridor_id"]),
                    "baseline_sensitive": list(s.loc[s["label"] == "baseline-sensitive", "corridor_id"]),
                    "leader": lead["corridor_id"],
                    "leader_runs_2020": int(lead["runs_2020"]),
                    "leader_runs_modeled": int(lead["runs_modeled"]),
                }  # fmt: skip
        res[b]["robust_any_alpha_all"] = int(((lab["brand"] == b) & (lab["jobs"] == LABEL_ALL)
                                              & (lab["label"] == "robust")).sum())  # fmt: skip
        res[b]["robust_any_alpha_set_aside"] = int(((lab["brand"] == b) & (lab["jobs"] == LABEL_SET_ASIDE)
                                                    & (lab["label"] == "robust")).sum())  # fmt: skip
        res[b]["robust_any_alpha_d73"] = int(((lab["brand"] == b) & (lab["jobs"] == LABEL_D73)
                                              & (lab["label"] == "robust")).sum())  # fmt: skip
    # each robust corridor-strategy pair: does it survive with only its own largest job block set aside?
    checks = []
    for r in lab[(lab["jobs"] == LABEL_ALL) & (lab["label"] == "robust")].itertuples():
        ids = rk.loc[(rk["brand"] == r.brand) & (rk["corridor_id"] == r.corridor_id), "candidate_id"]
        cc = cand[cand["candidate_id"].isin(ids)].sort_values("jobs_10min", ascending=False)
        blk = cc["top_block"].iloc[0]
        one = strategy_labels(O.grid(catch, mart, rk, set_aside_jobs(mart, {blk})))
        hit = one[(one["brand"] == r.brand) & (one["alpha"] == r.alpha) & (one["corridor_id"] == r.corridor_id)]
        checks.append({"brand": r.brand, "alpha": float(r.alpha), "corridor_id": r.corridor_id, "block": blk,
                       "block_jobs": float(mart.loc[mart["geoid20"] == blk, "jobs"].sum()),
                       "block_label": place.set_index("geoid20")["label"].get(blk),
                       "runs_2020_without": int(hit["runs_2020"].iloc[0]) if len(hit) else 0,
                       "runs_modeled_without": int(hit["runs_modeled"].iloc[0]) if len(hit) else 0,
                       "still_robust": bool(len(hit) and hit["label"].iloc[0] == "robust"),
                       "robust_pairs_without": int((one["label"] == "robust").sum())})  # fmt: skip
    res["single_block_check"] = checks
    blocks["flagged"] = True
    runs_long = pd.concat([runs[n].assign(jobs=n) for n in sets], ignore_index=True)
    tables = [("opt_strategy_robust", lab), ("opt_robust_set_aside", d27_u), ("opt_robust_readings", d27),
              ("opt_runs_set_aside", runs[LABEL_SET_ASIDE]), ("opt_runs_readings", runs_long),
              ("diag_job_block", blocks), ("diag_job_place", place), ("diag_candidate_jobs", cand),
              ("diag_rank_set_aside", ranks), ("cand_new_reach_readings", reach), ("proj_sales_set_aside", sales_u),
              ("proj_sales_d73", sales[LABEL_D73]), ("proj_sales_d73_6", sales[LABEL_D73_6])]  # fmt: skip
    for name, df in tables:
        con.register("_t", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    from coffee.scenarios.cards import strategy_report

    strategy_report(res, lab, blocks, ranks, sales, run_id)
    return res
