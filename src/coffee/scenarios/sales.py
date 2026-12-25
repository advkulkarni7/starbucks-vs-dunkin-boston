"""Phase 5D: the sales projection, a scenario, not a prediction [D09, D22, D33, D38, D64, D76].

Every number here is **projected** from the stated assumption ranges below; none is predicted from
sales data. Demand occasions are non-overlapping, one per person per occasion (D22):
- pass-by (morning): residents within 15 minutes of a rapid-transit entrance times their block
  group's transit-commuting share (ACS B08301); their walk cost is the extra detour to the store
  on the way to their nearest entrance;
- home-based (morning): all other residents (2020, observed); cost is the walk to the store;
- work-based: jobs (LODES 2024, observed); cost is the walk to the store.
Choice (Huff) across every coffee option within 20 minutes: P_ij = A_j exp(-beta t_ij) / sum_k.
Attractiveness A by brand and format, shaped by modeled foot traffic at the store's edge; beta and
A are assumption ranges. Each occasion has its own purchase-probability range (D33); one common
factor scales all three so the average modeled Starbucks existing store matches the derived
benchmark of $2.41M a year (N06, D38). Dunkin' has no benchmark until its franchise disclosure
document is obtained: it is a relative index (its average existing store = 100), no dollars.
Candidates: projected visits and cannibalization of the brand's own stores; net new = candidate
minus cannibalized. Monte Carlo: 10,000 draws; P10, P50, P90; a tornado of the drivers; rank
stability across draws. Choice sets for candidates reach 15 minutes (the stored catchment).

[D76] Four corrections after the top Starbucks sites projected up to twice the benchmark:
- calibration: the "average existing store" is the brand's street stores only; the benchmark is a
  company-operated coffeehouse average and counters inside hosts are licensed stores;
- cross-border stores: Dunkin' and Starbucks stores just outside the city (the D44 context set)
  join every choice set; own-brand ones count toward cannibalization, not toward the average;
- the comparison set (D53: bakeries, donut, bagel and tea shops that also sell coffee) joins as
  weaker competitors, attractiveness ``a_comparison``;
- an outside option in every choice set (coffee bought anywhere not modeled), as attractive as
  ``a_outside`` at ``outside_min`` minutes' walk: without it every occasion had to land on a modeled
  outlet within 20 minutes however far away it was.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from coffee import ROOT, SEED

DRAWS = 10_000
TOP = 200  # candidates per brand carried into the Monte Carlo (by alpha-0.5 score)
BENCH_STARBUCKS = 2_405_465.0  # USD per company-operated coffeehouse, derived (D38)
DAYS = 360
RANGES = {  # [low, high], uniform draws; every one a stated assumption, labeled on the card
    "beta_per_min": (0.15, 0.35),
    "a_dunkin": (0.8, 1.2), "a_starbucks": (0.8, 1.2), "a_competitor": (0.4, 1.0),
    "secondary_factor": (0.4, 0.8), "foot_traffic_gamma": (0.0, 0.3),
    "p_passby": (0.05, 0.15), "p_home": (0.03, 0.10), "p_work": (0.05, 0.15),
    "ticket_starbucks": (5.50, 8.50),
    # [D76] appended, so the draws of the keys above are unchanged
    "a_comparison": (0.1, 0.4), "a_outside": (0.4, 1.0), "outside_min": (3.0, 8.0),
}  # fmt: skip


def inputs(con) -> dict:
    q = lambda s: con.execute(s).df()  # noqa: E731
    o = q("""SELECT point_id, ref_id AS geoid20, coalesce(pop_w, 0) AS pop, coalesce(jobs_w, 0) AS jobs
             FROM net_point WHERE kind IN ('origin', 'origin_extra') AND snap_status <> 'quarantined'""")
    from coffee.governance import latest_accepted

    row = latest_accepted(con, "S19", "acsdt5y2024-b08301")
    acs = con.execute(f"""SELECT GEO_ID, B08301_E001 AS w, B08301_E010 AS pt
                          FROM read_csv('{(ROOT / row["path"]).as_posix()}', delim = '|', header = true,
                                        all_varchar = true)
                          WHERE GEO_ID LIKE '1500000US25025%'""").df()  # fmt: skip
    acs["bg"] = acs["GEO_ID"].str[-12:]
    for c in ("w", "pt"):
        acs[c] = pd.to_numeric(acs[c], errors="coerce")
        acs[c] = acs[c].where(acs[c] >= 0)
    share = (acs["pt"] / acs["w"].replace(0, np.nan)).groupby(acs["bg"]).mean()
    o["transit_share"] = o["geoid20"].str[:12].map(share).fillna(share.median())
    first = q("""SELECT from_id AS origin_id, entrance_id, total_s FROM od_transit""").sort_values(
        "total_s"
    )
    first = first.groupby("origin_id").head(1).set_index("origin_id")
    o["eligible"] = o["point_id"].isin(first.index)
    o["pool_passby"] = np.where(o["eligible"], o["pop"] * o["transit_share"], 0.0)
    o["pool_home"] = o["pop"] - o["pool_passby"]
    o["pool_work"] = o["jobs"]
    stores = q("""SELECT a.point_id AS store_id, o.brand, o.access_tier, o.outlet_id
                  FROM access_door a JOIN dim_outlet o ON o.outlet_id = a.ref_id
                  WHERE a.kind = 'door' AND o.eligible_secondary
                  UNION ALL  -- [D76] cross-border stores of both brands (D44 context set)
                  SELECT a.point_id, a.brand, 'cross_border', NULL
                  FROM access_door a WHERE a.kind = 'context_store'""")
    ft = q("""SELECT p.point_id, f.p50 FROM net_point p JOIN net_edge e ON e.edge_id = p.segment
              LEFT JOIN pred_foot_traffic f ON f.edge_id = e.edge_id""").set_index("point_id")[
        "p50"
    ]
    pairs = q(
        """SELECT origin_id, door_id AS store_id, total_s FROM od_access WHERE total_s <= 1200"""
    )
    pairs = pairs[pairs["store_id"].isin(stores["store_id"])]
    comp = q("""SELECT origin_id, 'C-' || competitor_id AS store_id, total_s FROM od_competitor
                WHERE total_s <= 1200""")
    comp["store_id"] = comp["store_id"].str[2:]
    detour_s = q("""SELECT d.from_id AS store_id, d.entrance_id, d.total_s FROM door_transit d""")
    detour_c = q(
        """SELECT competitor_id AS store_id, entrance_id, total_s FROM competitor_transit"""
    )
    # [D76] the comparison set: bakeries, donut, bagel and tea shops that also sell coffee
    compar = q("""SELECT origin_id, place_id AS store_id, total_s FROM od_comparison WHERE total_s <= 1200""")
    detour_p = q("""SELECT place_id AS store_id, entrance_id, total_s FROM comparison_transit""")
    return {"origins": o, "first": first, "stores": stores, "ft": ft, "pairs": pairs, "comp": comp,
            "compar": compar, "detour": pd.concat([detour_s, detour_c, detour_p], ignore_index=True)}  # fmt: skip


def _table(inp: dict, cand: pd.DataFrame | None = None) -> pd.DataFrame:
    """Long table: origin, option, kind, brand, home/work time, pass-by detour time."""
    o = inp["origins"].set_index("point_id")
    st = inp["stores"].set_index("store_id")
    tier = inp["pairs"]["store_id"].map(st["access_tier"])
    a = inp["pairs"].assign(kind=np.select([tier == "secondary", tier == "cross_border"],
                                           ["secondary", "cross_border"], "primary"),
                            brand=lambda d: d["store_id"].map(st["brand"]))  # fmt: skip
    c = inp["comp"].assign(kind="competitor", brand="competitor")
    parts = [a, c]
    if "compar" in inp:  # [D76]
        parts.append(inp["compar"].assign(kind="comparison", brand="comparison"))
    if cand is not None:
        parts.append(cand)
    t = pd.concat(parts, ignore_index=True)
    f = inp["first"]
    t["entrance_id"] = t["origin_id"].map(f["entrance_id"])
    t["direct"] = t["origin_id"].map(f["total_s"])
    det = inp["detour"].rename(columns={"total_s": "leg2"})
    t = t.merge(det, on=["store_id", "entrance_id"], how="left")
    t["detour_s"] = (t["total_s"] + t["leg2"] - t["direct"]).clip(lower=0)
    t["ft"] = t["store_id"].map(inp["ft"])
    for k in ("pool_passby", "pool_home", "pool_work"):
        t[k] = t["origin_id"].map(o[k]).fillna(0)
    return t


def _draw(rng, n):
    return {k: rng.uniform(lo, hi, n) for k, (lo, hi) in RANGES.items()}


OCCASIONS = (("pool_home", "total_s", "p_home"), ("pool_work", "total_s", "p_work"),
             ("pool_passby", "detour_s", "p_passby"))  # fmt: skip


def _attract(t: pd.DataFrame, d: dict, i: int, med: float) -> np.ndarray:
    a = np.select([t["brand"] == "Dunkin", t["brand"] == "Starbucks", t["brand"] == "comparison"],
                  [d["a_dunkin"][i], d["a_starbucks"][i], d["a_comparison"][i]], d["a_competitor"][i])  # fmt: skip
    a = a * np.where(t["kind"] == "secondary", d["secondary_factor"][i], 1.0)
    ft = t["ft"].to_numpy(dtype=float)
    ft = np.where(np.isfinite(ft), ft, med)
    return np.clip(a * (1 + d["foot_traffic_gamma"][i] * np.log((ft + 1) / (med + 1))), 0.05, None)


def _outside(d: dict, i: int, beta: float) -> float:
    """[D76] The outside option's utility: coffee bought anywhere not modeled, as attractive as
    ``a_outside`` at ``outside_min`` minutes' walk (0 when the draw has no outside option)."""
    if "a_outside" not in d:
        return 0.0
    return float(d["a_outside"][i] * np.exp(-beta * 60.0 * d["outside_min"][i]))


def project_reference(
    base: pd.DataFrame, cand: pd.DataFrame, brand: str, d: dict, idx, med: float
) -> dict:
    """Readable reference for `project` (the tests check they agree). Incremental Huff for every candidate at once, per draw: a candidate changes only the
    origins in its catchment. Returns per draw: own-store mean visits, and per candidate visits
    and cannibalized visits (purchase probabilities applied; before calibration)."""
    o_codes = {
        o: k for k, o in enumerate(pd.unique(pd.concat([base["origin_id"], cand["origin_id"]])))
    }
    bo = base["origin_id"].map(o_codes).to_numpy()
    co = cand["origin_id"].map(o_codes).to_numpy()
    n_o = len(o_codes)
    own = (base["brand"] == brand).to_numpy()
    cal = own & (base["kind"] == "primary").to_numpy()  # [D76] the average is over street stores
    n_own = base.loc[cal, "store_id"].nunique()
    c_codes = {c: k for k, c in enumerate(pd.unique(cand["store_id"]))}
    cc = cand["store_id"].map(c_codes).to_numpy()
    out_own, out_vis, out_can = [], [], []
    for i in idx:
        ab, ac = _attract(base, d, i, med), _attract(cand, d, i, med)
        beta = d["beta_per_min"][i] / 60.0
        own_v, vis, can = 0.0, np.zeros(len(c_codes)), np.zeros(len(c_codes))
        for pool, cost, pk in OCCASIONS:
            ub = ab * np.exp(-beta * base[cost].to_numpy())
            ub = np.where(np.isfinite(ub), ub, 0.0)
            D = np.bincount(bo, weights=ub, minlength=n_o) + _outside(d, i, beta)
            B = np.bincount(bo, weights=np.where(own, ub, 0.0), minlength=n_o)
            pool_o = np.bincount(bo, weights=base[pool].to_numpy(), minlength=n_o) / np.maximum(
                np.bincount(bo, minlength=n_o), 1)  # one pool value per origin  # fmt: skip
            share = np.divide(ub, D[bo], out=np.zeros_like(ub), where=D[bo] > 0)
            own_v += (base[pool].to_numpy() * d[pk][i] * share)[cal].sum()
            uc = ac * np.exp(-beta * cand[cost].to_numpy())
            uc = np.where(np.isfinite(uc), uc, 0.0)
            Dn = D[co] + uc
            pc = cand[pool].to_numpy() * d[pk][i]
            vis += np.bincount(cc, weights=pc * np.divide(uc, Dn, out=np.zeros_like(uc), where=Dn > 0),
                               minlength=len(c_codes))  # fmt: skip
            drop = np.where(
                D[co] > 0,
                B[co] / np.where(D[co] > 0, D[co], 1) - B[co] / np.where(Dn > 0, Dn, 1),
                0.0,
            )
            can += np.bincount(cc, weights=pc * drop, minlength=len(c_codes))
            del pool_o
        out_own.append(own_v / max(n_own, 1))
        out_vis.append(vis)
        out_can.append(can)
    return {"own_mean": np.array(out_own), "visits": np.array(out_vis), "cannibalized": np.array(out_can),
            "candidates": list(c_codes), "n_own": int(n_own)}  # fmt: skip


def _prep(t: pd.DataFrame, med: float) -> dict:
    """Arrays a draw needs, computed once: brand code, secondary flag, foot-traffic log ratio,
    the two cost columns and the three pools."""
    ft = t["ft"].to_numpy(dtype=float)
    ft = np.where(np.isfinite(ft), ft, med)
    code = np.select([t["brand"] == "Dunkin", t["brand"] == "Starbucks", t["brand"] == "comparison"], [0, 1, 3], 2)
    return {"code": code, "sec": (t["kind"] == "secondary").to_numpy(),
            "lft": np.log((ft + 1) / (med + 1)),
            "total": t["total_s"].to_numpy(dtype=float), "detour": t["detour_s"].to_numpy(dtype=float),
            **{k: t[k].to_numpy(dtype=float) for k in ("pool_passby", "pool_home", "pool_work")}}  # fmt: skip


def _attract_fast(a: dict, d: dict, i: int) -> np.ndarray:
    coef = np.array([d["a_dunkin"][i], d["a_starbucks"][i], d["a_competitor"][i], d["a_comparison"][i]])
    x = coef[a["code"]] * np.where(a["sec"], d["secondary_factor"][i], 1.0)
    return np.clip(x * (1 + d["foot_traffic_gamma"][i] * a["lft"]), 0.05, None)


def project(base: pd.DataFrame, cand: pd.DataFrame, brand: str, d: dict, idx, med: float) -> dict:
    """Incremental Huff for every candidate at once, per draw (vectorized `project_reference`):
    the home and work occasions share the walk-cost column, so their utilities, denominators and
    shares are computed once per draw; pass-by uses the detour column. Same draws, same model."""
    o_codes = {
        o: k for k, o in enumerate(pd.unique(pd.concat([base["origin_id"], cand["origin_id"]])))
    }
    bo = base["origin_id"].map(o_codes).to_numpy()
    co = cand["origin_id"].map(o_codes).to_numpy()
    n_o = len(o_codes)
    own = (base["brand"] == brand).to_numpy()
    cal = own & (base["kind"] == "primary").to_numpy()  # [D76] the average is over street stores
    n_own = base.loc[cal, "store_id"].nunique()
    c_codes = {c: k for k, c in enumerate(pd.unique(cand["store_id"]))}
    cc = cand["store_id"].map(c_codes).to_numpy()
    nc = len(c_codes)
    A, C = _prep(base, med), _prep(cand, med)
    out_own, out_vis, out_can = [], [], []
    for i in idx:
        ab, ac = _attract_fast(A, d, i), _attract_fast(C, d, i)
        beta = d["beta_per_min"][i] / 60.0
        # pool weights per cost column: total_s carries home and work, detour_s carries pass-by
        wb = {"total": A["pool_home"] * d["p_home"][i] + A["pool_work"] * d["p_work"][i],
              "detour": A["pool_passby"] * d["p_passby"][i]}  # fmt: skip
        wc = {"total": C["pool_home"] * d["p_home"][i] + C["pool_work"] * d["p_work"][i],
              "detour": C["pool_passby"] * d["p_passby"][i]}  # fmt: skip
        own_v, vis, can = 0.0, np.zeros(nc), np.zeros(nc)
        for cost in ("total", "detour"):
            ub = ab * np.exp(-beta * A[cost])
            ub = np.where(np.isfinite(ub), ub, 0.0)
            D = np.bincount(bo, weights=ub, minlength=n_o) + _outside(d, i, beta)
            B = np.bincount(bo, weights=np.where(own, ub, 0.0), minlength=n_o)
            share = np.divide(ub, D[bo], out=np.zeros_like(ub), where=D[bo] > 0)
            own_v += (wb[cost] * share)[cal].sum()
            uc = ac * np.exp(-beta * C[cost])
            uc = np.where(np.isfinite(uc), uc, 0.0)
            Dc = D[co]
            Dn = Dc + uc
            vis += np.bincount(cc, weights=wc[cost] * np.divide(uc, Dn, out=np.zeros_like(uc), where=Dn > 0),
                               minlength=nc)  # fmt: skip
            drop = np.where(
                Dc > 0, B[co] / np.where(Dc > 0, Dc, 1) - B[co] / np.where(Dn > 0, Dn, 1), 0.0
            )
            can += np.bincount(cc, weights=wc[cost] * drop, minlength=nc)
        out_own.append(own_v / max(n_own, 1))
        out_vis.append(vis)
        out_can.append(can)
    return {"own_mean": np.array(out_own), "visits": np.array(out_vis), "cannibalized": np.array(out_can),
            "candidates": list(c_codes), "n_own": int(n_own)}  # fmt: skip


def run(con, run_id: str) -> dict:
    inp = inputs(con)
    base = _table(inp)
    med = float(np.nanmedian(base["ft"].to_numpy(dtype=float)))
    rng = np.random.default_rng(SEED)
    d = _draw(rng, DRAWS)
    rk = con.execute("SELECT candidate_id, brand, score_a50 FROM cand_rank").df()
    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    cent = con.execute(
        "SELECT candidate_id AS store_id, entrance_id, total_s FROM cand_entrance"
    ).df()
    cft = (
        con.execute("""SELECT c.candidate_id, f.p50 FROM cand_point c
                         LEFT JOIN pred_foot_traffic f ON f.edge_id = c.segment""")
        .df()
        .set_index("candidate_id")["p50"]
    )
    inp["detour"] = pd.concat([inp["detour"], cent], ignore_index=True)
    res, rows, keep = {"draws": DRAWS, "ranges": {k: list(v) for k, v in RANGES.items()}}, [], {}
    for b in ("Dunkin", "Starbucks"):
        top = (
            rk[rk["brand"] == b].sort_values("score_a50", ascending=False).head(TOP)["candidate_id"]
        )
        cc = catch[catch["candidate_id"].isin(top)].rename(columns={"candidate_id": "store_id"})
        cand = _table(inp, cc.assign(kind="candidate", brand=b))
        cand = cand[cand["kind"] == "candidate"].reset_index(drop=True)
        cand["ft"] = cand["store_id"].map(cft)
        pr = project(base, cand, b, d, range(DRAWS), med)
        rel = (pr["visits"] - pr["cannibalized"]) / pr["own_mean"][:, None]
        gross = pr["visits"] / pr["own_mean"][:, None]
        factor = BENCH_STARBUCKS if b == "Starbucks" else 100.0
        unit = ("USD per year, projected (average existing street store = the derived $2.41M average)" if b == "Starbucks"
                else "index, projected (average existing Dunkin' street store = 100; no dollars, D38)")  # fmt: skip
        for k, cid in enumerate(pr["candidates"]):
            v = factor * rel[:, k]
            rows.append({"candidate_id": cid, "brand": b, "unit": unit,
                         "net_p10": float(np.percentile(v, 10)), "net_p50": float(np.percentile(v, 50)),
                         "net_p90": float(np.percentile(v, 90)),
                         "gross_p50": float(np.percentile(factor * gross[:, k], 50)),
                         "cannibalized_share_p50": float(np.median(pr["cannibalized"][:, k]
                                                                   / np.maximum(pr["visits"][:, k], 1e-12)))})  # fmt: skip
        keep[b] = (base, cand, pr, rel, factor)
        res[b] = {"existing_stores": pr["n_own"], "candidates_projected": len(pr["candidates"])}
        # rank stability: Spearman of each draw's ranking against the P50 ranking (200 draws)
        from scipy.stats import spearmanr

        p50 = np.percentile(rel, 50, axis=0)
        sample = np.linspace(0, DRAWS - 1, 200).astype(int)
        res[b]["rank_stability_median_spearman"] = float(np.median(
            [spearmanr(rel[j], p50).statistic for j in sample]))  # fmt: skip
        res[b]["tornado"] = tornado(base, cand, b, med, factor)
    out = pd.DataFrame(rows)
    out["label"] = "projected"
    con.register("_s", out)
    con.execute("CREATE OR REPLACE TABLE proj_sales AS SELECT * FROM _s")
    con.unregister("_s")
    from coffee.scenarios.cards import sales_card

    sales_card(res, out, run_id)
    return res


def set_aside(con, geoids: set, draws: int = DRAWS) -> pd.DataFrame:
    """[D69] The same Monte Carlo (same seed and draws, the same 200 candidates per brand) with the
    jobs of the flagged blocks set aside: placement unknown, so no work occasions there for any
    store or candidate. Values stay **projected**; observed jobs are not changed."""
    inp = inputs(con)
    o = inp["origins"]
    drop = o["geoid20"].isin(set(geoids))
    o.loc[drop, "jobs"] = 0.0
    o.loc[drop, "pool_work"] = 0.0
    base = _table(inp)
    med = float(np.nanmedian(base["ft"].to_numpy(dtype=float)))
    d = _draw(np.random.default_rng(SEED), draws)
    rk = con.execute("SELECT candidate_id, brand, score_a50 FROM cand_rank").df()
    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    cent = con.execute(
        "SELECT candidate_id AS store_id, entrance_id, total_s FROM cand_entrance"
    ).df()
    cft = (
        con.execute("""SELECT c.candidate_id, f.p50 FROM cand_point c
                         LEFT JOIN pred_foot_traffic f ON f.edge_id = c.segment""")
        .df()
        .set_index("candidate_id")["p50"]
    )
    inp["detour"] = pd.concat([inp["detour"], cent], ignore_index=True)
    rows = []
    for b in ("Dunkin", "Starbucks"):
        top = (
            rk[rk["brand"] == b].sort_values("score_a50", ascending=False).head(TOP)["candidate_id"]
        )
        cc = catch[catch["candidate_id"].isin(top)].rename(columns={"candidate_id": "store_id"})
        cand = _table(inp, cc.assign(kind="candidate", brand=b))
        cand = cand[cand["kind"] == "candidate"].reset_index(drop=True)
        cand["ft"] = cand["store_id"].map(cft)
        pr = project(base, cand, b, d, range(draws), med)
        rel = (pr["visits"] - pr["cannibalized"]) / pr["own_mean"][:, None]
        factor = BENCH_STARBUCKS if b == "Starbucks" else 100.0
        gross = pr["visits"] / pr["own_mean"][:, None]
        for k, cid in enumerate(pr["candidates"]):
            v = factor * rel[:, k]
            rows.append({"candidate_id": cid, "brand": b, "net_p10": float(np.percentile(v, 10)),
                         "net_p50": float(np.percentile(v, 50)), "net_p90": float(np.percentile(v, 90)),
                         "gross_p50": float(np.percentile(factor * gross[:, k], 50)),
                         "cannibalized_share_p50": float(np.median(pr["cannibalized"][:, k]
                                                                   / np.maximum(pr["visits"][:, k], 1e-12)))})  # fmt: skip
    out = pd.DataFrame(rows)
    out["label"] = "projected (flagged job blocks set aside, D69)"
    return out


def tornado(base, cand, brand, med, factor) -> dict:
    """Swing of the leading candidate's projected net value as each driver moves low -> high,
    the others at their midpoints."""
    mid = {k: np.array([(lo + hi) / 2]) for k, (lo, hi) in RANGES.items()}
    p0 = project(base, cand, brand, mid, [0], med)
    rel0 = (p0["visits"][0] - p0["cannibalized"][0]) / p0["own_mean"][0]
    lead = int(np.argmax(rel0))
    swing = {}
    for k, (lo, hi) in RANGES.items():
        vals = []
        for x in (lo, hi):
            dd = {kk: vv.copy() for kk, vv in mid.items()}
            dd[k] = np.array([x])
            pp = project(base, cand, brand, dd, [0], med)
            vals.append(
                float(
                    factor
                    * (pp["visits"][0][lead] - pp["cannibalized"][0][lead])
                    / pp["own_mean"][0]
                )
            )
        swing[k] = vals
    return {
        "candidate": p0["candidates"][lead],
        "midpoint": float(factor * rel0[lead]),
        "swing": dict(sorted(swing.items(), key=lambda kv: -abs(kv[1][1] - kv[1][0]))),
    }
