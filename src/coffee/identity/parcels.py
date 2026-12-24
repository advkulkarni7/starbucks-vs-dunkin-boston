"""Phase 2 task 5: ``inventory --steps parcels`` and the D47 labeling rule.

D47 (far-apart rule, corrected): a point on no parcel takes the nearest parcel within 30 m. A
second counter is signaled only by two or more same-brand licenses on the parcel, because every
counter needs its own food license. Same brand on the same parcel with no such signal: match, even
if more than 75 m apart or the house numbers differ. With the signal, or on different parcels:
unsure.

Tables: geo_parcel (S12 FY26 parcels, EPSG:26986), geo_record_parcel (one row per record).
"""

from __future__ import annotations

from coffee import ROOT
from coffee.governance import add_exception, latest_accepted
from coffee.identity.pairs import _rows

NEAREST_M = 30


def run_parcels(cfg, con, run_id: str, args=None) -> dict:
    s12 = latest_accepted(con, "S12", "parcels_fy26")
    if s12 is None:
        raise RuntimeError("parcels needs an accepted S12; run audit --steps acquire --sources S12")
    path = (ROOT / s12["path"]).as_posix()
    con.execute(f"""
        CREATE OR REPLACE TABLE geo_parcel AS
        SELECT CAST(GIS_ID AS VARCHAR) AS gis_id, CAST(PID AS VARCHAR) AS pid, LU AS land_use,
               FULL_ADDRESS AS full_address,
               ST_Transform(geom, 'EPSG:4326', 'EPSG:26986') AS geom  -- EPSG:26986
        FROM ST_Read('{path}', allowed_drivers = ['GeoJSONSeq'])""")
    n = con.execute("SELECT COUNT(*) FROM geo_parcel").fetchall()[0][0]
    if n != s12["row_count"]:
        add_exception(
            con, "parcels", "error", f"S12 read {n} of {s12['row_count']} features", source="S12"
        )
        raise RuntimeError(f"S12 read {n} of {s12['row_count']} features")
    build_record_parcels(con)
    out = {
        r["how"] or "none": r["n"]
        for r in _rows(con, "SELECT how, COUNT(*) AS n FROM geo_record_parcel GROUP BY 1")
    }
    print(f"parcels: {n:,} parcels; records {out}")
    return {"parcels": n, "records": out}


def build_record_parcels(con) -> None:
    """Parcel per record: the parcel under the point, else the nearest within 30 m."""
    con.execute(f"""
        CREATE OR REPLACE TABLE geo_record_parcel AS
        WITH r AS (
            SELECT record_id, brand, source_id,
                   CASE WHEN lon IS NOT NULL THEN ST_Transform(ST_Point(lon, lat), 'EPSG:4326',
                        'EPSG:26986') END AS geom
            FROM idn_record
        ), onp AS (
            SELECT r.record_id, min(p.gis_id) AS gis_id
            FROM r JOIN geo_parcel p ON r.geom IS NOT NULL AND ST_Intersects(p.geom, r.geom)
            GROUP BY 1
        ), near AS (
            SELECT r.record_id, arg_min(p.gis_id, ST_Distance(p.geom, r.geom)) AS gis_id,
                   min(ST_Distance(p.geom, r.geom)) AS dist_m
            FROM r JOIN geo_parcel p ON r.geom IS NOT NULL
                 AND ST_DWithin(p.geom, r.geom, {NEAREST_M})
            WHERE r.record_id NOT IN (SELECT record_id FROM onp)
            GROUP BY 1
        )
        SELECT r.record_id, r.brand, r.source_id, coalesce(onp.gis_id, near.gis_id) AS gis_id,
               CASE WHEN onp.gis_id IS NOT NULL THEN 'on'
                    WHEN near.gis_id IS NOT NULL THEN 'nearest' END AS how,
               round(near.dist_m, 1) AS nearest_m
        FROM r LEFT JOIN onp USING (record_id) LEFT JOIN near USING (record_id)""")


def d47(con, a_id: str, b_id: str) -> tuple[str, str]:
    """The D47 label for a same-brand pair, with its reason."""
    rows = {
        r["record_id"]: r
        for r in _rows(
            con,
            f"""
        SELECT g.record_id, g.brand, g.gis_id, g.how, g.nearest_m, p.full_address
        FROM geo_record_parcel g LEFT JOIN (SELECT gis_id, any_value(full_address) AS full_address
                                           FROM geo_parcel GROUP BY 1) p USING (gis_id)
        WHERE g.record_id IN ('{a_id}', '{b_id}')""",
        )
    }
    a, b = rows[a_id], rows[b_id]
    if a["gis_id"] is None or b["gis_id"] is None:
        return "unsure", "D47: a point has no parcel within 30 m"
    if a["gis_id"] != b["gis_id"]:
        return "unsure", (f"D47: different parcels ({a['full_address']} vs {b['full_address']})")
    licenses = con.execute(
        "SELECT COUNT(*) FROM geo_record_parcel WHERE gis_id = ? AND brand = ? AND source_id = "
        "'S01'",
        [a["gis_id"], a["brand"]],
    ).fetchall()[0][0]
    near = [x for x in (a, b) if x["how"] == "nearest"]
    via = f" (a point takes the nearest parcel, {near[0]['nearest_m']} m)" if near else ""
    if licenses >= 2:
        return "unsure", (
            f"D47: same parcel ({a['full_address']}) but {licenses} same-brand "
            f"licenses on it signal a second counter{via}"
        )
    return (
        "match",
        f"D47: same parcel ({a['full_address']}), {licenses} same-brand license on it{via}",
    )
