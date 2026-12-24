"""Phase 6C: SQL, Python and Excel agree on the cross-check numbers [D51, D68].

`reports/06_crosscheck.xlsx` holds the Phase 5 pair-audit sheets plus three new ones: the city
total (Dunkin' 10-minute reach of 2020 residents, primary set), one neighborhood (Dorchester) and
one outlet removal. Each sheet lists origins with 0/1 flags from SQL and does the arithmetic in Excel
formulas; Excel recalculates the workbook (hidden, through COM) and its results are compared with
the SQL path and the pandas path. Run by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import subprocess

from coffee import ROOT

XLSX = ROOT / "reports" / "06_crosscheck.xlsx"
TOL = 1e-9


def _recalc(path, refs: list[str]) -> list[float]:
    ps = ROOT / "scripts" / "excel_recalc.ps1"
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-File", str(ps), str(path), ";".join(refs)],
                         capture_output=True, text=True, timeout=300)  # fmt: skip
    if out.returncode != 0:
        raise RuntimeError(f"Excel recalculation failed: {out.stderr.strip()[:500]}")
    return [float(x) for x in out.stdout.strip().splitlines()[-1].split(";")]


def flags(con, outlet: str):
    """Per origin: 2020 residents, neighborhood, reached by a Dunkin' primary door within 10 minutes
    with and without one outlet (SQL only; quarantined origins are unknown, never reached)."""
    return con.execute(f"""
        WITH d AS (SELECT a.point_id, o.outlet_id FROM access_door a JOIN dim_outlet o ON o.outlet_id = a.ref_id
                   WHERE a.kind = 'door' AND o.brand = 'Dunkin' AND o.eligible_primary),
             r AS (SELECT origin_id, door_id FROM od_access WHERE total_s <= 600
                   AND door_id IN (SELECT point_id FROM d))
        SELECT p.point_id, coalesce(p.pop_w, 0) AS pop, coalesce(n.neighborhood, '(outside)') AS neighborhood,
               (p.snap_status <> 'quarantined' AND p.point_id IN (SELECT origin_id FROM r))::INT AS reached,
               (p.snap_status <> 'quarantined' AND p.point_id IN (
                    SELECT origin_id FROM r JOIN d ON d.point_id = r.door_id WHERE d.outlet_id <> '{outlet}'))::INT
                 AS reached_without
        FROM net_point p LEFT JOIN geo_neighborhood n ON ST_Within(p.geom, n.geom)
        WHERE p.kind IN ('origin', 'origin_extra') ORDER BY p.point_id""").df()  # fmt: skip


def run(con) -> dict:
    from openpyxl import load_workbook

    from coffee.scenarios import crosscheck as C

    pairs = C.pairs_to_audit(con)
    cells = C.write_xlsx(con, pairs, XLSX)
    cc = C.city_and_neighborhood(con)  # SQL (independent) and pandas/recorded values
    import re

    outlet = re.search(r"\bO-[0-9a-f]{8,}", cc[2]["check"]).group(
        0
    )  # the outlet the SQL check removed
    f = flags(con, outlet)
    wb = load_workbook(XLSX)
    ws = wb.create_sheet("city")
    ws.append(["point_id", "residents_2020", "neighborhood", "reached_10min", "reached_without_outlet",
               "residents x reached", "residents lost"])  # fmt: skip
    for i, x in enumerate(f.itertuples(), start=2):
        ws.append([x.point_id, float(x.pop), x.neighborhood, int(x.reached), int(x.reached_without),
                   f"=B{i}*D{i}", f"=B{i}*(D{i}-E{i})"])  # fmt: skip
    last = len(f) + 1
    r = last + 2
    rows = {
        "city share": f"=SUM(F2:F{last})/SUM(B2:B{last})",
        "city residents reached": f"=SUM(F2:F{last})",
        "Dorchester share": f'=SUMIFS(F2:F{last},C2:C{last},"Dorchester")/SUMIFS(B2:B{last},C2:C{last},"Dorchester")',
        "residents lost without the outlet": f"=SUM(G2:G{last})",
    }  # fmt: skip
    refs = [f"{s}!B{row}" for s, row, _ in cells.values()]
    names = [f"pair{k}" for k in cells]
    for k, (lab, formula) in enumerate(rows.items()):
        ws.cell(r + k, 1, lab)
        ws.cell(r + k, 2, formula)
        refs.append(f"city!B{r + k}")
        names.append(lab)
    ws0 = wb["README"]
    ws0.append([f"Sheet 'city': Dunkin' 10-minute reach of 2020 residents (primary set), Dorchester, and removing "
                f"outlet {outlet}; flags from SQL, arithmetic in Excel formulas."])  # fmt: skip
    wb.save(XLSX)
    got = dict(zip(names, _recalc(XLSX, refs), strict=True))
    rows_out = []
    for k, p in enumerate(pairs, start=1):
        s = C.union_sql(con, p["brand"], p["a"], p["b"])
        pdv = C.union_pandas(con, p["brand"], p["a"], p["b"])
        rows_out.append({"check": f"pair {p['brand']} {p['pair_kind']}", "excel": got[f"pair{k}"], "sql": s,
                         "python": pdv})  # fmt: skip
    rows_out += [
        {"check": "city share", "excel": got["city share"], "sql": cc[0]["independent"], "python": cc[0]["recorded"]},
        {"check": "city residents reached", "excel": got["city residents reached"],
         "sql": cc[0]["independent_people"], "python": cc[0]["recorded_people"]},
        {"check": "Dorchester share", "excel": got["Dorchester share"], "sql": cc[1]["independent"],
         "python": cc[1]["recorded"]},
        {"check": f"residents lost without outlet {outlet}", "excel": got["residents lost without the outlet"],
         "sql": cc[2]["independent"], "python": cc[2]["recorded"]},
    ]  # fmt: skip
    for x in rows_out:
        scale = max(1.0, abs(x["sql"]))
        x["agree"] = (
            abs(x["excel"] - x["sql"]) <= TOL * scale and abs(x["python"] - x["sql"]) <= TOL * scale
        )
    return {
        "checks": rows_out,
        "all_agree": all(x["agree"] for x in rows_out),
        "workbook": XLSX.name,
    }
