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


def base_ranks(catch, mart, rk, jobs_u) -> pd.DataFrame:
    """Base-setting access scores (10 min, 80 m/min, alpha 0.5, street entrances, 2020 residents)
    with all blocks and with the flagged blocks set aside; rank 1 = best."""
    out = []
    for brand in ("Dunkin", "Starbucks"):
        cands = rk[rk["brand"] == brand]
        cid = list(cands["candidate_id"])
        bc = catch[catch["candidate_id"].isin(set(cid))]
        s_all = O.scorer(bc, mart, brand, cid)(10, 80, 0.5, "primary_set", "pop")
        s_u = O.scorer(bc, mart, brand, cid, jobs_u)(10, 80, 0.5, "primary_set", "pop")
        d = pd.DataFrame({"brand": brand, "candidate_id": cid, "corridor_id": cands["corridor_id"].to_numpy(),
                          "score_all": s_all, "score_set_aside": s_u})  # fmt: skip
        d["rank_all"] = d["score_all"].rank(ascending=False, method="min").astype(int)
        d["rank_set_aside"] = d["score_set_aside"].rank(ascending=False, method="min").astype(int)
        out.append(d)
    return pd.concat(out, ignore_index=True)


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


def run(con, run_id: str) -> dict:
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
    jobs_u = set_aside_jobs(mart, flagged)
    runs_u = O.grid(catch, mart, rk, jobs_u)
    lab = pd.concat([strategy_labels(runs_all).assign(jobs=LABEL_ALL),
                     strategy_labels(runs_u).assign(jobs=LABEL_SET_ASIDE)], ignore_index=True)  # fmt: skip
    d27_u = O.robust_labels(runs_u, O.ROBUST_RUNS)
    ranks = base_ranks(catch, mart, rk, jobs_u)
    sales_all = con.execute("SELECT * FROM proj_sales").df()
    sales_u = S.set_aside(con, flagged)
    res = {
        "bar": STRATEGY_BAR,
        "runs_per_alpha": PER_ALPHA_RUNS,
        "flag_rule": {"share": FLAG_SHARE, "min_jobs": FLAG_MIN_JOBS},
        "flagged_blocks": int(len(blocks)),
        "flagged_jobs": float(blocks["jobs"].sum()),
        "flagged_share_city_jobs": float(blocks["jobs"].sum() / mart["jobs"].sum()),
        "candidates_dominated": int(cand["dominated"].sum()),
        "candidates": int(len(cand)),
        "d27_set_aside_robust": {b: int(((d27_u["brand"] == b) & (d27_u["label"] == "robust")).sum())
                                 for b in ("Dunkin", "Starbucks")},  # fmt: skip
        "d27_set_aside_best": {b: {"runs_2020": int(d27_u.loc[d27_u["brand"] == b, "runs_2020"].max()),
                                   "runs_modeled": int(d27_u.loc[d27_u["brand"] == b, "runs_modeled"].max())}
                               for b in ("Dunkin", "Starbucks")},  # fmt: skip
        "sales": _sales_compare(sales_all, sales_u),
    }
    for b in ("Dunkin", "Starbucks"):
        rb = ranks[ranks["brand"] == b]
        p_all = rb.loc[rb["rank_all"].idxmin()]
        p_u = rb.loc[rb["rank_set_aside"].idxmin()]
        res[b] = {
            "base_pick_all": p_all["candidate_id"],
            "base_pick_set_aside": p_u["candidate_id"],
            "base_pick_changes": bool(p_all["candidate_id"] != p_u["candidate_id"]),
            "base_pick_all_rank_set_aside": int(p_all["rank_set_aside"]),
            "per_alpha": {},
        }
        for a in O.ALPHAS:
            for jl in (LABEL_ALL, LABEL_SET_ASIDE):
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
                       "runs_2020_without": int(hit["runs_2020"].iloc[0]) if len(hit) else 0,
                       "runs_modeled_without": int(hit["runs_modeled"].iloc[0]) if len(hit) else 0,
                       "still_robust": bool(len(hit) and hit["label"].iloc[0] == "robust"),
                       "robust_pairs_without": int((one["label"] == "robust").sum())})  # fmt: skip
    res["single_block_check"] = checks
    blocks["flagged"] = True
    for name, df in (("opt_strategy_robust", lab), ("opt_robust_set_aside", d27_u),
                     ("opt_runs_set_aside", runs_u), ("diag_job_block", blocks),
                     ("diag_candidate_jobs", cand), ("diag_rank_set_aside", ranks),
                     ("proj_sales_set_aside", sales_u)):  # fmt: skip
        con.register("_t", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    from coffee.scenarios.cards import strategy_report

    strategy_report(res, lab, blocks, ranks, sales_all, sales_u, run_id)
    return res
