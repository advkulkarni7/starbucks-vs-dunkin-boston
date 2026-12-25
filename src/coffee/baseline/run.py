"""``python -m coffee baseline``: Phase 4A, the citywide access baseline [D59].

Steps: matrix (walk matrices), metrics (Q1, Q2, Q3, signature, diagnostics, mart_origin_access,
report_metric rows and reports/04_access.md). Every call is decided by the automated process, not human-reviewed
(D51). Walk times are modeled; residents and jobs are observed.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from coffee import ROOT
from coffee.baseline import matrix as mx
from coffee.baseline import metrics as mt

WEIGHTS = {"pop": "2020 residents (observed)", "jobs": "jobs, LODES 2024 (observed)",
           "pop_now": "current residents (modeled, 4B)"}  # fmt: skip
SETS = {"primary_set": "primary (street outlets)",
        "secondary_set": "primary + secondary (adds counters in public hosts)"}  # fmt: skip


def _modeled_pop(con, o: pd.DataFrame) -> pd.Series | None:
    """Modeled current residents per origin point, if 4B has run (block value split like 2020)."""
    have = con.execute("SELECT COUNT(*) FROM information_schema.tables "
                       "WHERE table_name = 'pred_population'").fetchall()[0][0]  # fmt: skip
    if not have:
        return None
    pred = con.execute("SELECT geoid20, pop_now FROM pred_population").df().set_index("geoid20")
    share = o["pop"] / o.groupby("geoid20")["pop"].transform("sum").replace(0, np.nan)
    n = o.groupby("geoid20")["point_id"].transform("count")
    base = o["geoid20"].map(pred["pop_now"])
    return (base * share.fillna(1.0 / n)).fillna(0)


def step_matrix(cfg, con, run_id: str) -> dict:
    return mx.build(con)


def step_comparison(cfg, con, run_id: str) -> dict:
    return mx.comparison_matrix(con)


def step_metrics(cfg, con, run_id: str) -> dict:
    from coffee.governance import add_metric

    o = mt.origins(con)
    pn = _modeled_pop(con, o)
    weights = ["pop", "jobs"] + (["pop_now"] if pn is not None else [])
    if pn is not None:
        o["pop_now"] = pn.to_numpy()
    od = con.execute("SELECT * FROM od_access").df()
    doors = mt.door_sets(con)
    res = {"weights": weights, "origins": len(o)}
    times = {}
    for setcol in SETS:
        times[setcol] = mt.best_times(od, doors, doors[setcol] & (doors["kind"] == "door"),
                                      o["point_id"]).reset_index()  # fmt: skip
    t0 = times["primary_set"]
    o["state"] = mt.state(o, t0).to_numpy()
    comp = mx.nearest_competitor(con)
    o["t_competitor"] = o["point_id"].map(comp).fillna(np.inf).to_numpy()
    # reviewed route states (gate 2)
    res["reviewed_share"] = {w: float(o.loc[o["reviewed"], w].sum() / o[w].sum()) for w in weights}
    res["states"] = {w: o.groupby("state")[w].sum().round(1).to_dict() for w in weights}
    # Q1: reach, groups, advantage, quantiles, options, cafe gap
    q1 = {}
    for setcol, tt in times.items():
        for w in weights:
            for th in mt.THRESHOLDS:
                rr = mt.reach(o, tt, w, th)
                q1[(setcol, w, th)] = rr
                for b in mt.BRANDS:
                    add_metric(con, f"q1_reach_{b.lower()}_{setcol}_{w}_{th}", rr[b]["share"],
                               run_id=run_id, label="modeled", unit="share",
                               numerator=rr[b]["reach"], denominator=rr["total"],
                               scenario="phase4_base", universe=w,
                               query=f"coffee.baseline.metrics.reach over od_access ({setcol}, {th} s)",
                               limitation=f"bounds {rr[b]['lower']:.0f}-{rr[b]['upper']:.0f}")  # fmt: skip
    res["q1_leader"] = mt.leader(q1[("primary_set", "pop", 600)]["Dunkin"]["share"],
                                 q1[("primary_set", "pop", 600)]["Starbucks"]["share"])  # fmt: skip
    adv = {(s, w): mt.advantage(o, times[s], w) for s in times for w in weights}
    quant = {}
    for s, tt in times.items():
        for b in mt.BRANDS:
            x = tt[f"t_{b}"].to_numpy()
            k = ~o["unknown"].to_numpy()
            quant[(s, b)] = {q: mt.wquantile(x[k], o["pop"].to_numpy()[k], q) for q in (0.5, 0.9)}
    options = {}
    for b in mt.BRANDS:
        n = t0[f"n_{b}_600"].to_numpy()
        k = ~o["unknown"].to_numpy()
        options[b] = {lab: float(o["pop"].to_numpy()[k & m].sum()) for lab, m in
                      (("0", n == 0), ("1", n == 1), ("2+", n >= 2))}  # fmt: skip
    gap = {}
    for th in mt.THRESHOLDS:
        anyc = ((t0["t_Dunkin"] <= th) | (t0["t_Starbucks"] <= th)).to_numpy() | (
            o["t_competitor"].to_numpy() <= th)  # fmt: skip
        k = ~o["unknown"].to_numpy()
        gap[th] = {w: float(o[w].to_numpy()[k & ~anyc].sum()) for w in weights}
    # Q2: equal footprint
    q2 = {}
    for setcol in times:
        for w in weights:  # 2020 residents, jobs and, when modeled, current residents
            for ext in ("none", "fixed"):
                q2[(setcol, w, ext)] = mt.equal_footprint(o, od, doors, setcol, w, 600.0, ext)
    # Q3: leader by neighborhood (residents, jobs, 2-minute detour)
    ent_station = dict(con.execute("SELECT point_id, station FROM transit_entrance").fetchall())
    ot = con.execute("SELECT * FROM od_transit").df().rename(columns={"origin_id": "from_id"})
    dt = con.execute("SELECT * FROM door_transit").df().rename(columns={"door_id": "from_id"})
    sig = {s: mt.signature(o, od, ot, dt, doors, s, ent_station) for s in times}
    q3 = []
    for hood, g in o.groupby("neighborhood"):
        tt = t0.set_index("point_id").loc[g["point_id"]]
        row = {"neighborhood": hood, "pop": float(g["pop"].sum()), "jobs": float(g["jobs"].sum())}
        for w in ("pop", "jobs"):
            tot = g[w].sum()
            sh = {b: float(g[w].to_numpy()[(tt[f"t_{b}"].to_numpy() <= 600)
                                           & ~g["unknown"].to_numpy()].sum() / tot) if tot else np.nan
                  for b in mt.BRANDS}  # fmt: skip
            row[f"leader_{w}"] = mt.leader(sh["Dunkin"], sh["Starbucks"]) if tot else "no weight"
            row[f"dunkin_{w}"], row[f"starbucks_{w}"] = sh["Dunkin"], sh["Starbucks"]
        q3.append(row)
    q3 = pd.DataFrame(q3).sort_values("pop", ascending=False)
    # detour leader per neighborhood (2-minute budget, primary set)
    det = _detour_by_hood(o, od, ot, dt, doors, ent_station)
    q3 = q3.merge(det, on="neighborhood", how="left")
    # register the signature and Q2 numbers so public outputs trace to a metric ID (Phase 6)
    for s_, sg in sig.items():
        for w in [x for x in weights if x in sg]:
            base = sg[w]["eligible_weight"]
            for b in mt.BRANDS:
                for bu, share in sg[w][b].items():
                    add_metric(con, f"sig_detour_{b.lower()}_{s_}_{w}_{bu}", share, run_id=run_id,
                               label="modeled", unit="share", numerator=share * base if share == share else None,
                               denominator=base, scenario="phase4_base", universe=w,
                               query="coffee.baseline.metrics.signature (extra walk via the brand door to the "
                                     "origin's nearest rapid-transit entrance)")  # fmt: skip
    for (s_, w, ext), e in q2.items():
        for part in ("lead", "extra_stores", "placement"):
            add_metric(con, f"q2_{part}_{s_}_{w}_{ext}", e[part], run_id=run_id, label="modeled",
                       unit=w, denominator=float(o[w].sum()), scenario="phase4_base", universe=w,
                       query="coffee.baseline.metrics.equal_footprint (1,000 seeded draws)",
                       limitation=f"larger {e['larger']}, k = {e['k']}")  # fmt: skip
    # diagnostics
    diag = diagnostics(con, o, od, doors, t0)
    # mart
    mart = o[["point_id", "geoid20", "neighborhood", "pop", "jobs"] +
             (["pop_now"] if pn is not None else []) + ["state", "reviewed", "t_competitor"]].copy()  # fmt: skip
    for s, tt in times.items():
        for b in mt.BRANDS:
            mart[f"t_{b.lower()}_{s}"] = tt[f"t_{b}"].to_numpy()
    con.register("_m", mart)
    con.execute("CREATE OR REPLACE TABLE mart_origin_access AS SELECT * FROM _m")
    con.unregister("_m")
    res.update({"q1_reach_primary_pop_600": {
        b: q1[("primary_set", "pop", 600)][b]["share"] for b in mt.BRANDS},
        "q2_primary_pop": q2[("primary_set", "pop", "none")]})  # fmt: skip
    from coffee.baseline import report

    report.write(con, o, q1, adv, quant, options, gap, q2, q3, sig, diag, res, weights, run_id)
    return res


def _detour_by_hood(o, od, ot, dt, doors, ent_station) -> pd.DataFrame:
    rows = []
    for hood, g in o.groupby("neighborhood"):
        sig = mt.signature(g, od, ot[ot["from_id"].isin(g["point_id"])], dt, doors, "primary_set",
                           ent_station, budgets=(120,))  # fmt: skip
        sh = {
            b: sig["pop"][b]["120"] if sig["pop"]["eligible_weight"] else np.nan for b in mt.BRANDS
        }
        rows.append({"neighborhood": hood,
                     "detour_eligible_pop": sig["pop"]["eligible_weight"],
                     "leader_detour": mt.leader(sh["Dunkin"], sh["Starbucks"])
                     if sig["pop"]["eligible_weight"] else "no eligible origins"})  # fmt: skip
    return pd.DataFrame(rows)


def diagnostics(con, o, od, doors, t0) -> dict:
    out = {}
    dd = mx.door_doors(con, limit=600.0)
    city = doors[(doors["kind"] == "door") & doors["primary_set"]].set_index("door_id")
    dd = dd[dd["from_id"].isin(city.index) & dd["to_id"].isin(city.index)]
    dd = dd[dd["from_id"] != dd["to_id"]]
    dd["b_from"] = dd["from_id"].map(city["brand"])
    dd["b_to"] = dd["to_id"].map(city["brand"])
    for b, rival in (("Dunkin", "Starbucks"), ("Starbucks", "Dunkin")):
        mine = city[city["brand"] == b].index
        near_rival = dd[(dd["b_from"] == b) & (dd["b_to"] == rival) & (dd["total_s"] <= 300)]
        same = dd[(dd["b_from"] == b) & (dd["b_to"] == b) & (dd["total_s"] <= 300)]
        out[f"head_to_head_{b}"] = float(near_rival["from_id"].nunique() / len(mine))
        out[f"same_brand_within_5_{b}"] = float(same.groupby("from_id").size()
                                                .reindex(mine).fillna(0).mean())  # fmt: skip
    # straight-line error: 800 m radius against 600 s by network (residents, primary set)
    k = ~o["unknown"].to_numpy()
    W = o["pop"].to_numpy()
    for b in mt.BRANDS:
        pts = city[city["brand"] == b][["x", "y"]].to_numpy()
        d = np.min(np.hypot(o["x"].to_numpy()[:, None] - pts[None, :, 0],
                            o["y"].to_numpy()[:, None] - pts[None, :, 1]), axis=1)  # fmt: skip
        crow = (d <= 800) & k
        net = (t0[f"t_{b}"].to_numpy() <= 600) & k
        out[f"straight_line_{b}"] = {"radius_800m": float(W[crow].sum()),
                                     "network_600s": float(W[net].sum()),
                                     "radius_only": float(W[crow & ~net].sum()),
                                     "network_only": float(W[net & ~crow].sum())}  # fmt: skip
    # border effect: Boston-only against context stores within 2.5 km and 4 km of Boston
    dist = dict(
        con.execute("""
        SELECT a.point_id, ST_Distance(ST_Point(a.x, a.y), b.geom)
        FROM access_door a, geo_boundary b WHERE a.kind = 'context_store'""").fetchall()
    )
    for label, cap in (("boston_only", -1), ("plus_2_5km", 2500), ("plus_4km", 4000)):
        keep = set(city.index) | {d for d, v in dist.items() if v <= cap}
        sub = od[od["door_id"].isin(keep)]
        best = sub.groupby(["origin_id", "brand"])["total_s"].min().unstack()
        out[f"border_{label}"] = {
            b: float(o.set_index("point_id").loc[best.index[best[b] <= 600], "pop"].sum())
            if b in best else 0.0 for b in mt.BRANDS}  # fmt: skip
        allston = o[o["neighborhood"] == "Allston"].set_index("point_id")
        out[f"border_allston_{label}"] = {
            b: float(allston.loc[allston.index.intersection(best.index[best[b] <= 600]), "pop"].sum())
            if b in best else 0.0 for b in mt.BRANDS}  # fmt: skip
    # remove-one-outlet impact and backup access (10 min, residents, primary set)
    sub = od[od["door_id"].isin(city.index) & (od["total_s"] <= 600)]
    oset = o.set_index("point_id")
    impact = []
    for b in mt.BRANDS:
        sb = sub[sub["brand"] == b]
        cnt = sb.groupby("origin_id").size()
        only = cnt[cnt == 1].index
        sole = sb[sb["origin_id"].isin(only)].groupby("door_id")["origin_id"].apply(list)
        for door, ids in sole.items():
            impact.append(
                {"brand": b, "door_id": door, "lost_pop": float(oset.loc[ids, "pop"].sum())}
            )
        out[f"backup_{b}"] = {"reached": float(oset.loc[cnt.index, "pop"].sum()),
                              "with_second_option": float(oset.loc[cnt[cnt >= 2].index, "pop"].sum())}  # fmt: skip
    out["remove_one"] = sorted(impact, key=lambda x: -x["lost_pop"])[:10]
    # Logan: East Boston coverage on the naive map (Logan counters walkable) vs street-only
    eb = o[o["neighborhood"] == "East Boston"].set_index("point_id")
    for label, kinds in (
        ("street_only", {"door"}),
        ("naive_with_logan", {"door", "logan_counter"}),
    ):
        keep = set(doors.loc[doors["kind"].isin(kinds) & (doors["primary_set"] | doors["logan"]),
                             "door_id"])  # fmt: skip
        sb = od[od["door_id"].isin(keep) & (od["total_s"] <= 600)]
        out[f"logan_{label}"] = {b: float(eb.loc[eb.index.intersection(
            sb.loc[sb["brand"] == b, "origin_id"].unique()), "pop"].sum()) for b in mt.BRANDS}  # fmt: skip
    out["logan_east_boston_pop"] = float(eb["pop"].sum())
    return out


def main(args) -> int:
    from coffee.audit import write_run_log
    from coffee.config import load_config
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = ["matrix", "comparison", "metrics"] if args.steps == "all" else args.steps.split(",")
    cfg = load_config(args.config)
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    fns = {"matrix": step_matrix, "comparison": step_comparison, "metrics": step_metrics}
    print(f"baseline {run_id}: steps {', '.join(steps)}")
    for step in steps:
        if step not in fns:
            print(f"unknown step {step}", file=sys.stderr)
            return 2
        try:
            payload = fns[step](cfg, con, run_id)
        except Exception as exc:
            write_run_log(run_id, f"baseline_{step}", {"run_id": run_id, "status": "failed",
                                                      "error": repr(exc)})  # fmt: skip
            raise
        write_run_log(run_id, f"baseline_{step}", json.loads(json.dumps(
            {"run_id": run_id, **payload}, default=str)))  # fmt: skip
        print(f"baseline {step}: {json.dumps(payload, default=str)[:700]}")
    return 0


__all__ = ["main", "ROOT"]
