"""Phase 2 task 8 [D51]: a plausible public entrance per licensed outlet, as a desk check.

QGIS review 8 becomes a desk check decided by the automated process, not human-reviewed (D51). Methods, in order:

1. osm_entrance: an OSM node tagged entrance (yes, main, secondary or entrance; access not
   private or no) within 40 m of the outlet point and on, or within 3 m of, the outlet's parcel;
   the nearest one;
2. parcel_frontage: on the nearest OSM street or path a pedestrian may use (within 120 m), take
   the point nearest the outlet, then the point of the outlet's S12 parcel outline nearest to it,
   so the door faces the street next to the store;
3. outlet_point_setback: the outlet point, when that frontage point is more than 60 m away (a
   store set back in a plaza or inside a large site);
4. outlet_point: the outlet point itself, when neither exists.

A plausible entrance lies within 60 m of the outlet point and, for an outlet in Boston, inside
S08 or within the 100 m shore band. Snapping to the walking graph is Phase 3. Logan outlets are in
the travel view and evidence-only candidates are in no access set, so neither gets one here.
Every entrance is EPSG:26986. (c) OpenStreetMap contributors, ODbL.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from coffee import ROOT

BBOX = (-71.20, 42.22, -70.98, 42.40)  # lon/lat box around Boston for the OSM reads
ENTRANCE_TAGS = ("yes", "main", "secondary", "entrance")
BLOCKED_ACCESS = ("private", "no")
WALKABLE = (
    "footway", "pedestrian", "path", "steps", "living_street", "residential", "unclassified",
    "tertiary", "tertiary_link", "secondary", "secondary_link", "primary", "primary_link",
    "service", "crossing", "sidewalk",
)  # fmt: skip  # indoor corridors are not a street a door can face
ENTRANCE_M, PARCEL_TOL_M, STREET_M, PLAUSIBLE_M = 40, 3, 120, 60
DESK = "desk check, decided by the automated process, not human-reviewed (D51)"


def load_osm(con, pbf: str) -> dict:
    """Temp tables of OSM entrance nodes and walkable street lines in the Boston box."""
    x0, y0, x1, y1 = BBOX
    tags = ", ".join(f"'{t}'" for t in ENTRANCE_TAGS)
    blocked = ", ".join(f"'{t}'" for t in BLOCKED_ACCESS)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _osm_entrance AS
        SELECT id, tags['entrance'] AS entrance, tags['access'] AS access,
               ST_Transform(ST_Point(lon, lat), 'EPSG:4326', 'EPSG:26986') AS geom
        FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'node' AND tags['entrance'] IN ({tags})
          AND coalesce(tags['access'], '') NOT IN ({blocked})
          AND lon BETWEEN {x0} AND {x1} AND lat BETWEEN {y0} AND {y1}""")
    walk = ", ".join(f"'{t}'" for t in WALKABLE)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _osm_way AS
        SELECT id, tags['highway'] AS highway, unnest(refs) AS ref,
               generate_subscripts(refs, 1) AS seq
        FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'way' AND tags['highway'] IN ({walk})
          AND coalesce(tags['access'], '') NOT IN ({blocked})""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _osm_node AS
        SELECT id, lon, lat FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'node' AND lon BETWEEN {x0} AND {x1} AND lat BETWEEN {y0} AND {y1}
          AND id IN (SELECT ref FROM _osm_way)""")
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _osm_street AS
        SELECT w.id, any_value(w.highway) AS highway,
               ST_Transform(ST_MakeLine(list(ST_Point(n.lon, n.lat) ORDER BY w.seq)),
                            'EPSG:4326', 'EPSG:26986') AS geom
        FROM _osm_way w JOIN _osm_node n ON n.id = w.ref
        GROUP BY w.id HAVING count(*) >= 2""")
    return {
        "entrance_nodes": con.execute("SELECT COUNT(*) FROM _osm_entrance").fetchall()[0][0],
        "street_lines": con.execute("SELECT COUNT(*) FROM _osm_street").fetchall()[0][0],
    }


def build_entrances(con) -> list[dict]:
    """dim_entrance: one desk-check entrance per licensed outlet outside Logan."""
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _outlet AS
        SELECT o.outlet_id, o.venue_id, o.access_tier, o.membership, o.geom,
               p.geom AS parcel
        FROM dim_outlet o
        LEFT JOIN geo_record_parcel r ON r.record_id = o.point_from
        LEFT JOIN (SELECT gis_id, any_value(geom) AS geom FROM geo_parcel GROUP BY 1) p
               ON p.gis_id = r.gis_id
        WHERE o.license_id IS NOT NULL AND NOT o.travel_view AND o.geom IS NOT NULL""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _cand_entrance AS
        SELECT o.outlet_id, e.id AS osm_id, e.entrance, e.access, e.geom,
               ST_Distance(o.geom, e.geom) AS d,
               row_number() OVER (PARTITION BY o.outlet_id ORDER BY ST_Distance(o.geom, e.geom),
                                  e.id) AS rk
        FROM _outlet o JOIN _osm_entrance e ON ST_DWithin(o.geom, e.geom, {ENTRANCE_M})
        WHERE o.parcel IS NULL OR ST_DWithin(o.parcel, e.geom, {PARCEL_TOL_M})""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _cand_street AS
        SELECT o.outlet_id, s.id AS street_id, s.highway,
               ST_ClosestPoint(ST_Boundary(o.parcel), ST_ClosestPoint(s.geom, o.geom)) AS geom,
               row_number() OVER (PARTITION BY o.outlet_id ORDER BY ST_Distance(o.geom, s.geom),
                                  s.id) AS rk
        FROM _outlet o JOIN _osm_street s ON ST_DWithin(o.geom, s.geom, {STREET_M})
        WHERE o.parcel IS NOT NULL""")
    con.execute(f"""
        CREATE OR REPLACE TABLE dim_entrance AS  -- EPSG:26986
        WITH pick AS (
            SELECT o.outlet_id, o.venue_id, o.access_tier, o.membership,
                   CASE WHEN e.outlet_id IS NOT NULL THEN 'osm_entrance'
                        WHEN s.outlet_id IS NOT NULL
                             AND ST_Distance(s.geom, o.geom) <= {PLAUSIBLE_M}
                        THEN 'parcel_frontage'
                        WHEN s.outlet_id IS NOT NULL THEN 'outlet_point_setback'
                        ELSE 'outlet_point' END AS method,
                   CASE WHEN e.outlet_id IS NOT NULL THEN e.geom
                        WHEN s.outlet_id IS NOT NULL
                             AND ST_Distance(s.geom, o.geom) <= {PLAUSIBLE_M} THEN s.geom
                        ELSE o.geom END AS geom,
                   CASE WHEN e.outlet_id IS NOT NULL
                        THEN 'osm node ' || e.osm_id || ' (entrance=' || e.entrance || ')'
                        WHEN s.outlet_id IS NOT NULL
                             AND ST_Distance(s.geom, o.geom) <= {PLAUSIBLE_M}
                        THEN 'parcel edge facing osm way ' || s.street_id
                             || ' (' || s.highway || ')'
                        WHEN s.outlet_id IS NOT NULL
                        THEN 'street frontage ' || round(ST_Distance(s.geom, o.geom))
                             || ' m away (set back or large site); the outlet point'
                        ELSE 'no entrance tag or parcel; the outlet point' END AS evidence,
                   coalesce(e.access, '') AS osm_access, o.geom AS outlet_geom
            FROM _outlet o
            LEFT JOIN _cand_entrance e ON e.outlet_id = o.outlet_id AND e.rk = 1
            LEFT JOIN _cand_street s ON s.outlet_id = o.outlet_id AND s.rk = 1)
        SELECT 'N-' || substr(outlet_id, 3) AS entrance_id, outlet_id, venue_id, method,
               evidence, osm_access,
               CASE WHEN access_tier IN ('controlled_campus', 'unresolved') THEN access_tier
                    ELSE '' END AS restriction,
               geom, ST_X(ST_Transform(geom, 'EPSG:26986', 'EPSG:4326')) AS lon,
               ST_Y(ST_Transform(geom, 'EPSG:26986', 'EPSG:4326')) AS lat,
               round(ST_Distance(geom, outlet_geom), 1) AS metres_from_outlet,
               '{DESK}' AS review, current_date::VARCHAR AS checked_date
        FROM pick""")
    con.execute(f"""
        CREATE OR REPLACE TABLE dim_entrance AS
        SELECT e.*,
               e.metres_from_outlet <= {PLAUSIBLE_M}
               AND (e.membership_ok) AS plausible
        FROM (SELECT d.*, (o.membership <> 'boston' OR EXISTS (
                  SELECT 1 FROM geo_boundary b
                  WHERE ST_DWithin(b.geom, d.geom, 100))) AS membership_ok
              FROM dim_entrance d JOIN dim_outlet o USING (outlet_id)) e""")
    cols = [c[0] for c in con.execute("DESCRIBE dim_entrance").fetchall()]
    return [
        dict(zip(cols, r, strict=True))
        for r in con.execute("SELECT * FROM dim_entrance").fetchall()
    ]


def export_gpkg(con, folder: Path) -> list[Path]:
    """reports/qgis: outlets and entrances as GeoPackages (EPSG:26986) for a later QGIS look."""
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for name, sql in (
        ("phase2_outlets", "SELECT outlet_id, venue_id, brand, format, access_tier, "
                           "operating_status, plausibility, geom FROM dim_outlet "
                           "WHERE geom IS NOT NULL"),
        ("phase2_entrances", "SELECT entrance_id, outlet_id, method, evidence, restriction, "
                             "plausible, review, checked_date, geom FROM dim_entrance"),
    ):  # fmt: skip
        path = folder / f"{name}.gpkg"
        if path.exists():
            path.unlink()
        con.execute(f"""COPY ({sql}) TO '{path.as_posix()}'
                        (FORMAT GDAL, DRIVER 'GPKG', SRS 'EPSG:26986', LAYER_NAME '{name}')""")
        out.append(path)
    return out


def import_edits(con, path: Path, reviewed_on: str) -> int:
    """Re-import an edited entrance GeoPackage: moved points replace the desk-check ones, with
    method 'edited' and the review date. IDs must match existing entrances."""
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _edit AS
        SELECT entrance_id, geom FROM ST_Read('{path.as_posix()}')""")
    unknown = con.execute(
        "SELECT COUNT(*) FROM _edit WHERE entrance_id NOT IN (SELECT entrance_id FROM dim_entrance)"
    ).fetchall()[0][0]
    if unknown:
        raise ValueError(f"{unknown} edited entrances have no match in dim_entrance")
    n = con.execute("""
        SELECT COUNT(*) FROM _edit x JOIN dim_entrance d USING (entrance_id)
        WHERE NOT ST_Equals(x.geom, d.geom)""").fetchall()[0][0]
    con.execute(f"""
        UPDATE dim_entrance d SET geom = x.geom, method = 'edited',
               checked_date = '{reviewed_on}'
        FROM _edit x WHERE x.entrance_id = d.entrance_id AND NOT ST_Equals(x.geom, d.geom)""")
    return n


def run_entrances(cfg, con, run_id: str, args=None) -> dict:
    from coffee.governance import latest_accepted

    s11 = latest_accepted(con, "S11", "massachusetts")
    osm = load_osm(con, (ROOT / s11["path"]).as_posix())
    rows = build_entrances(con)
    files = export_gpkg(con, ROOT / "reports" / "qgis")
    out = {
        **osm,
        "entrances": len(rows),
        "by_method": dict(Counter(r["method"] for r in rows)),
        "plausible": sum(bool(r["plausible"]) for r in rows),
        "files": [p.relative_to(ROOT).as_posix() for p in files],
    }
    write_report(con, out, run_id, ROOT / "reports" / "02_entrances.md")
    print(f"entrances: {out}")
    return out


def write_report(con, out: dict, run_id: str, target: Path) -> None:
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    rows = q("""SELECT e.method, o.access_tier, COUNT(*), round(median(e.metres_from_outlet), 1)
                FROM dim_entrance e JOIN dim_outlet o USING (outlet_id)
                GROUP BY ALL ORDER BY 1, 2""")
    none = q("""SELECT access_tier, COUNT(*) FROM dim_outlet
                WHERE outlet_id NOT IN (SELECT outlet_id FROM dim_entrance)
                GROUP BY 1 ORDER BY 1""")
    lines = [
        "# Phase 2 task 8: entrances (desk check)",
        "",
        f"Run `{run_id}`. **Desk check, decided by the automated process, not human-reviewed (D51)**: QGIS "
        "review 8 is replaced by the rules below; no one has looked at these doors on site or "
        "on imagery. `dim_entrance` has one entrance per licensed outlet outside Logan "
        f"({out['entrances']}); {out['plausible']} pass the plausibility test (within "
        f"{PLAUSIBLE_M} m of the outlet and inside S08 or its 100 m shore band). EPSG:26986.",
        "",
        f"OSM inputs: {out['entrance_nodes']} public entrance nodes and {out['street_lines']} "
        "walkable street or path lines in the Boston box (indoor corridors excluded).",
        "",
        "| Method | Access tier | Entrances | Median metres from the outlet point |",
        "| --- | --- | ---: | ---: |",
        *[f"| {m} | {t} | {n} | {d} |" for m, t, n, d in rows],
        "",
        "Methods: `osm_entrance` is an OSM entrance node on the outlet's parcel; "
        "`parcel_frontage` is the parcel edge facing the street point nearest the store; "
        "`outlet_point_setback` is the outlet point where the frontage is over 60 m away "
        "(a plaza store or a counter deep in a large site).",
        "",
        "Outlets with no entrance here: "
        + "; ".join(f"{t} {n}" for t, n in none)
        + " (Logan counters are in the travel view; evidence-only candidates are in no access "
        "set; an unlocated license has no point).",
        "",
        "Files for a later QGIS look: " + ", ".join(f"`{f}`" for f in out["files"]) + ". "
        "Snapping to the walking graph is Phase 3.",
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")
