"""Phase 5 gate: the Excel pair audit and independent cross-checks [D51].

Pair audit: for each brand, the best access pair, the best distinct-corridor pair and the naive top
two at the base setting (10 minutes, 80 m/min, alpha 0.5, primary set, 2020 residents). Three
independent computations of each pair's union weight must agree: Excel formulas over a sheet of
origins (recalculated by Excel itself), a DuckDB SQL query over `cand_catchment`, and the pandas
union matrix in `optimize.pair_union`.

Cross-checks recompute, by a separate path (SQL straight from the OD table, outlets and weights,
not the pandas metrics code), one city total (Dunkin' 10-minute reach, primary set, 2020
residents), one neighborhood's total, and the effect of removing one outlet, against the recorded
metric or the pandas path. Every check is run by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import subprocess

import numpy as np
import pandas as pd

from coffee import ROOT

TOL = 1e-6
XLSX = ROOT / "reports" / "05_pair_audit.xlsx"


def _w_sql() -> str:
    return """(0.5 * m.pop / (SELECT SUM(pop) FROM mart_origin_access)
               + 0.5 * m.jobs / (SELECT SUM(jobs) FROM mart_origin_access)) * 100"""


def new_reach_sql(con, brand: str, cand: list[str]) -> pd.DataFrame:
    ids = ", ".join(f"'{c}'" for c in cand)
    return con.execute(f"""
        SELECT k.candidate_id, k.origin_id, m.pop, m.jobs
        FROM cand_catchment k JOIN mart_origin_access m ON m.point_id = k.origin_id
        WHERE k.candidate_id IN ({ids}) AND k.total_s <= 600
          AND NOT (coalesce(m.t_{brand.lower()}_primary_set, 1e18) <= 600)""").df()


def union_sql(con, brand: str, a: str, b: str) -> float:
    return float(
        con.execute(f"""
        SELECT SUM({_w_sql()}) FROM mart_origin_access m
        WHERE m.point_id IN (SELECT origin_id FROM cand_catchment
                             WHERE candidate_id IN ('{a}', '{b}') AND total_s <= 600)
          AND NOT (coalesce(m.t_{brand.lower()}_primary_set, 1e18) <= 600)""").fetchall()[0][0]
        or 0.0
    )


def union_pandas(con, brand: str, a: str, b: str) -> float:
    from scipy.sparse import csr_matrix

    from coffee.scenarios.optimize import _new_reach, pair_union

    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    nr = _new_reach(catch[catch["candidate_id"].isin([a, b])], mart, brand, "primary_set", 600.0)
    oi = {o: i for i, o in enumerate(mart.index)}
    ci = {a: 0, b: 1}
    M = csr_matrix((np.ones(len(nr)), (nr["origin_id"].map(oi), nr["candidate_id"].map(ci))),
                   shape=(len(oi), 2))  # fmt: skip
    w = (
        0.5 * mart["pop"] / mart["pop"].sum() + 0.5 * mart["jobs"] / mart["jobs"].sum()
    ).to_numpy() * 100
    _, u = pair_union(M, w)
    return float(u[0, 1])


def pairs_to_audit(con) -> list[dict]:
    import json

    out = []
    for brand, _key, v in con.execute(
        "SELECT brand, key, value FROM opt_summary WHERE key = 'best_pair_access'"
    ).fetchall():
        v = json.loads(v)
        for variant in ("unconstrained", "distinct_corridors"):
            out.append({"brand": brand, "pair_kind": f"best ({variant})", "a": v[variant]["pair"][0],
                        "b": v[variant]["pair"][1]})  # fmt: skip
        top2 = con.execute(f"""SELECT candidate_id FROM cand_rank WHERE brand = '{brand}'
                               ORDER BY score_a50 DESC LIMIT 2""").df()["candidate_id"].tolist()  # fmt: skip
        out.append({"brand": brand, "pair_kind": "naive top two", "a": top2[0], "b": top2[1]})
    return out


def write_xlsx(con, pairs: list[dict], path=None) -> dict:
    """One sheet per pair: origins newly reached by either site, 0/1 flags, Excel formulas."""
    from openpyxl import Workbook

    tot = con.execute("SELECT SUM(pop), SUM(jobs) FROM mart_origin_access").fetchall()[0]
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "README"
    ws0.append(["Phase 5 pair audit. Union weight = sum over origins newly within 10 minutes of A or B of "
                "w = (0.5 x residents / city residents + 0.5 x jobs / city jobs) x 100. Modeled walk times; "
                "built by the automated process, not human-reviewed (D51)."])  # fmt: skip
    ws0.append(["city residents (2020)", float(tot[0])])
    ws0.append(["city jobs (LODES 2024)", float(tot[1])])
    cells = {}
    for k, p in enumerate(pairs, start=1):
        nr = new_reach_sql(con, p["brand"], [p["a"], p["b"]])
        o = nr.groupby("origin_id").agg(pop=("pop", "first"), jobs=("jobs", "first")).reset_index()
        o["in_a"] = (
            o["origin_id"].isin(nr.loc[nr["candidate_id"] == p["a"], "origin_id"]).astype(int)
        )
        o["in_b"] = (
            o["origin_id"].isin(nr.loc[nr["candidate_id"] == p["b"], "origin_id"]).astype(int)
        )
        ws = wb.create_sheet(f"pair{k}")
        ws.append([p["brand"], p["pair_kind"], "A = " + p["a"], "B = " + p["b"]])
        ws.append(["origin_id", "residents", "jobs", "in_A", "in_B", "w", "w x in_A", "w x in_B",
                   "w x (A or B)"])  # fmt: skip
        n = len(o)
        for i, x in enumerate(o.itertuples(), start=3):
            ws.append([x.origin_id, float(x.pop), float(x.jobs), int(x.in_a), int(x.in_b),
                       f"=(0.5*B{i}/README!$B$2+0.5*C{i}/README!$B$3)*100", f"=F{i}*D{i}", f"=F{i}*E{i}",
                       f"=F{i}*MAX(D{i},E{i})"])  # fmt: skip
        last = n + 2
        r = last + 2
        ws.cell(r, 1, "single A")
        ws.cell(r, 2, f"=SUM(G3:G{last})")
        ws.cell(r + 1, 1, "single B")
        ws.cell(r + 1, 2, f"=SUM(H3:H{last})")
        ws.cell(r + 2, 1, "union A or B")
        ws.cell(r + 2, 2, f"=SUM(I3:I{last})")
        ws.cell(r + 3, 1, "overlap (A + B - union)")
        ws.cell(r + 3, 2, f"=B{r}+B{r + 1}-B{r + 2}")
        cells[k] = (f"pair{k}", r + 2, n)
    wb.save(path or XLSX)
    return cells


def excel_recalc(cells: dict, path=None) -> dict:
    """Open the workbook in Excel (hidden), recalculate, save, and read the union cells."""
    ps = ROOT / "scripts" / "excel_recalc.ps1"
    spec = ";".join(f"{s}!B{r}" for s, r, _ in cells.values())
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-File", str(ps), str(path or XLSX), spec],
                         capture_output=True, text=True, timeout=300)  # fmt: skip
    if out.returncode != 0:
        raise RuntimeError(f"Excel recalculation failed: {out.stderr.strip()[:500]}")
    vals = [float(x) for x in out.stdout.strip().splitlines()[-1].split(";")]
    return dict(zip(cells, vals, strict=True))


def city_and_neighborhood(con) -> list[dict]:
    """Dunkin' 10-minute reach of 2020 residents, primary set: SQL from od_access and outlets."""
    sql = """
        WITH d AS (SELECT a.point_id FROM access_door a JOIN dim_outlet o ON o.outlet_id = a.ref_id
                   WHERE a.kind = 'door' AND o.brand = '{b}' AND o.eligible_primary {drop}),
             r AS (SELECT DISTINCT origin_id FROM od_access WHERE total_s <= 600
                   AND door_id IN (SELECT point_id FROM d)),
             o AS (SELECT p.point_id, coalesce(p.pop_w, 0) AS pop, p.snap_status, n.neighborhood
                   FROM net_point p LEFT JOIN geo_neighborhood n ON ST_Within(p.geom, n.geom)
                   WHERE p.kind IN ('origin', 'origin_extra'))
        SELECT SUM(pop) FILTER (WHERE point_id IN (SELECT origin_id FROM r) AND snap_status <> 'quarantined') AS reach,
               SUM(pop) AS total
        FROM o {where}"""
    out = []
    rec = con.execute("""SELECT value, numerator FROM report_metric
                         WHERE metric_id = 'q1_reach_dunkin_primary_set_pop_600'
                         ORDER BY run_id DESC LIMIT 1""").fetchall()
    reach, total = con.execute(sql.format(b="Dunkin", drop="", where="")).fetchall()[0]
    out.append({"check": "city total: Dunkin' 10-minute reach, primary set, 2020 residents",
                "independent": float(reach) / float(total), "recorded": float(rec[0][0]) if rec else None,
                "independent_people": float(reach), "recorded_people": float(rec[0][1]) if rec else None})  # fmt: skip
    hood = "Dorchester"
    reach, total = con.execute(
        sql.format(b="Dunkin", drop="", where=f"WHERE neighborhood = '{hood}'")
    ).fetchall()[0]
    import coffee.baseline.metrics as mt

    o = mt.origins(con)
    od = con.execute("SELECT * FROM od_access").df()
    doors = mt.door_sets(con)
    t = mt.best_times(
        od, doors, doors["primary_set"] & (doors["kind"] == "door"), o["point_id"]
    ).reset_index()
    sub = o["neighborhood"] == hood
    rr = mt.reach(
        o[sub].reset_index(drop=True), t[sub.to_numpy()].reset_index(drop=True), "pop", 600
    )
    out.append({"check": f"neighborhood: {hood}, Dunkin' 10-minute reach of 2020 residents",
                "independent": float(reach) / float(total), "recorded": float(rr["Dunkin"]["share"]),
                "independent_people": float(reach), "recorded_people": float(rr["Dunkin"]["reach"])})  # fmt: skip
    # one outlet removal: the Dunkin' primary outlet whose door serves the most residents alone
    alone = con.execute("""
        WITH d AS (SELECT a.point_id, o.outlet_id FROM access_door a JOIN dim_outlet o ON o.outlet_id = a.ref_id
                   WHERE a.kind = 'door' AND o.brand = 'Dunkin' AND o.eligible_primary),
             r AS (SELECT origin_id, door_id FROM od_access WHERE total_s <= 600
                   AND door_id IN (SELECT point_id FROM d)),
             solo AS (SELECT origin_id, any_value(door_id) AS door_id FROM r GROUP BY 1 HAVING COUNT(*) = 1)
        SELECT d.outlet_id, SUM(coalesce(p.pop_w, 0)) AS pop FROM solo JOIN d ON d.point_id = solo.door_id
        JOIN net_point p ON p.point_id = solo.origin_id WHERE p.snap_status <> 'quarantined'
        GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 1""").fetchall()[0]
    outlet = alone[0]
    r_drop, _ = con.execute(
        sql.format(b="Dunkin", drop=f"AND o.outlet_id <> '{outlet}'", where="")
    ).fetchall()[0]
    keep = doors["primary_set"] & (doors["kind"] == "door") & (doors["ref_id"] != outlet)
    t2 = mt.best_times(od, doors, keep, o["point_id"]).reset_index()
    rr2 = mt.reach(o, t2, "pop", 600)
    rr1 = mt.reach(o, t, "pop", 600)
    out.append({"check": f"outlet removal: Dunkin' outlet {outlet} (serves the most residents alone)",
                "independent": float(reach_total_minus(con, sql, r_drop)), "recorded": float(rr1["Dunkin"]["reach"] - rr2["Dunkin"]["reach"]),
                "independent_people": float(alone[1]), "recorded_people": float(rr1["Dunkin"]["reach"] - rr2["Dunkin"]["reach"])})  # fmt: skip
    return out


def reach_total_minus(con, sql: str, r_drop) -> float:
    full = con.execute(sql.format(b="Dunkin", drop="", where="")).fetchall()[0][0]
    return float(full) - float(r_drop)


def run(con, run_id: str) -> dict:
    pairs = pairs_to_audit(con)
    cells = write_xlsx(con, pairs)
    excel = excel_recalc(cells)
    rows = []
    for k, p in enumerate(pairs, start=1):
        s = union_sql(con, p["brand"], p["a"], p["b"])
        pd_ = union_pandas(con, p["brand"], p["a"], p["b"])
        e = excel[k]
        rows.append({**p, "excel": e, "sql": s, "pandas": pd_, "origins": cells[k][2],
                     "match": abs(e - s) <= TOL * max(1, abs(s)) and abs(pd_ - s) <= TOL * max(1, abs(s))})  # fmt: skip
    cc = city_and_neighborhood(con)
    for x in cc:
        x["match"] = x["recorded"] is not None and abs(
            x["independent"] - x["recorded"]
        ) <= TOL * max(1, abs(x["recorded"]))
    best = [r for r in rows if r["pair_kind"] == "best (unconstrained)"]
    res = {"pair_audit": rows, "cross_checks": cc,
           "pair_audit_pass": all(r["match"] for r in rows), "cross_checks_pass": all(x["match"] for x in cc),
           "best_pair_checked": [f"{r['brand']}: {r['a']} + {r['b']}" for r in best]}  # fmt: skip
    from coffee.scenarios.cards import crosscheck_report

    crosscheck_report(res, run_id)
    if not (res["pair_audit_pass"] and res["cross_checks_pass"]):
        raise RuntimeError(f"cross-checks fail: {res}")
    return res
