"""Phase 2 task 4: ``inventory --steps geography`` (sql/03_geography.sql).

Recovers coordinates for license rows that lack them, assigns city membership [D37, D41, D44]
and one planning neighborhood to every observation, and writes reports/02_geography.md.
"""

from __future__ import annotations

from pathlib import Path

from coffee import ROOT
from coffee.governance import add_exception, add_metric, latest_accepted
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "03_geography.sql"
SECOND_SOURCE_M = 150  # a same-brand Overture or OSM point this close confirms a recovered point
MAX_SPREAD_M = 50  # address points of one street address must sit within this of each other
STATES = ("boston", "boundary_review", "shore_review", "cross_border", "outside", "unlocated")


def _rows(con, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def run_geography(cfg, con, run_id: str, args=None, *, report_dir: Path | None = None) -> dict:
    tables = {
        r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    }
    need = {"obs_license", "ev_brand_place", "stg_address_point"}
    if not need <= tables:
        raise RuntimeError(f"geography needs {sorted(need - tables)}; run --steps evidence first")
    s08 = latest_accepted(con, "S08", "water_included")
    s16 = latest_accepted(con, "S16", "townssurvey_shp")
    s09 = latest_accepted(con, "S09", "neighborhoods")
    s11 = latest_accepted(con, "S11", "massachusetts")
    if s08 is None or s09 is None:
        raise RuntimeError("geography needs accepted S08 and S09; run audit --steps acquire")
    if s16 is None:
        raise RuntimeError("geography needs S16 for D44; run audit --steps acquire --sources S16")
    shore_m = cfg.setting("city_boundary")["shore_review_m"]
    build_logan_zone(con, (ROOT / s11["path"]).as_posix())
    checks = run_sql_file(
        con,
        SQL,
        {
            "boundary_path": (ROOT / s08["path"]).as_posix(),
            "towns_src": f"/vsizip/{(ROOT / s16['path']).as_posix()}/TOWNSSURVEY_POLYM.shp",
            "neighborhoods_path": (ROOT / s09["path"]).as_posix(),
            "neighborhoods_expected": s09["row_count"],
            "shore_m": shore_m,
            "max_spread_m": MAX_SPREAD_M,
        },
    )
    for c in checks:
        if not c.passed:
            add_exception(con, "geography", "error", f"check {c.name} failed", source="S08/S09/S16")
    con.execute(f"""
        CREATE OR REPLACE TABLE geo_second_source AS
        SELECT g.observation_id,
               string_agg(p.observation_id, ' ' ORDER BY p.observation_id) AS second_source
        FROM geo_observation g
        JOIN obs_license l USING (observation_id)
        JOIN ev_brand_place p ON p.brand = g.brand AND (
             ST_DWithin(p.geom, g.geom, {SECOND_SOURCE_M}) OR p.street_key = l.street_key)
        WHERE g.coord_method LIKE 'address_point%'
        GROUP BY 1
    """)
    summary = summarize(con)
    for state in STATES:
        add_metric(
            con,
            f"inv_geo_license_{state}",
            summary["license_states"].get(state, 0),
            run_id=run_id,
            unit="license rows",
            universe="S01 substring set",
            query="sql/03_geography.sql",
        )
    add_metric(
        con,
        "inv_geo_coords_recovered",
        summary["recovered"],
        run_id=run_id,
        unit="license rows",
        universe="rows without license coordinates",
        query="sql/03_geography.sql",
    )
    write_report(con, summary, checks, run_id, report_dir or ROOT / "reports")
    failed = [c.name for c in checks if not c.passed]
    print(
        f"geography: license rows {summary['license_states']}; {summary['recovered']} "
        f"coordinates recovered; checks failed: {failed or 'none'} -> reports/02_geography.md"
    )
    return {"summary": summary, "checks": [(c.name, c.passed) for c in checks]}


def summarize(con) -> dict:
    def counts(kind: str) -> dict:
        return {
            r["membership"]: r["n"]
            for r in _rows(
                con,
                f"SELECT membership, COUNT(*) AS n FROM geo_observation "
                f"WHERE kind = '{kind}' GROUP BY 1",
            )
        }

    one = lambda sql: con.execute(sql).fetchall()[0][0]  # noqa: E731
    return {
        "license_states": counts("license"),
        "evidence_states": counts("evidence"),
        "recovered": one(
            "SELECT COUNT(*) FROM geo_observation WHERE kind = 'license' "
            "AND coord_method LIKE 'address_point%'"
        ),
        "coord_methods": _rows(
            con,
            "SELECT coord_method, COUNT(*) AS n FROM geo_observation "
            "WHERE kind = 'license' GROUP BY 1 ORDER BY 1",
        ),
        "town_conflicts": one("SELECT COUNT(*) FROM geo_observation WHERE town_conflict"),
        "neighborhood_flags": _rows(
            con,
            "SELECT kind, neighborhood_flag, COUNT(*) AS n "
            "FROM geo_observation WHERE in_s08 GROUP BY ALL "
            "ORDER BY ALL",
        ),
        "outlines": _rows(
            con,
            """
            SELECT round(ST_Area(b.geom) / 1e6, 2) AS s08_km2, round(ST_Area(t.geom) / 1e6, 2)
                     AS s16_km2,
                   round(ST_Area(ST_Difference(b.geom, t.geom)) / 1e6, 2) AS s08_only_km2,
                   round(ST_Area(ST_Difference(t.geom, b.geom)) / 1e6, 2) AS s16_only_km2
            FROM geo_boundary b, geo_town t WHERE t.town = 'BOSTON'""",
        )[0],
    }


def write_report(con, s: dict, checks, run_id: str, report_dir: Path) -> None:
    rec = _rows(
        con,
        """
        SELECT l.row_number, l.brand, l.address_raw, l.zip5, g.coord_method, g.coord_candidates,
               g.membership, g.neighborhood, round(g.lat, 5) AS lat, round(g.lon, 5) AS lon,
               s.second_source
        FROM geo_observation g JOIN obs_license l USING (observation_id)
        LEFT JOIN geo_second_source s USING (observation_id)
        WHERE g.coord_method <> 'license' ORDER BY g.coord_method, l.brand, l.row_number
    """,
    )
    review = _rows(
        con,
        """
        SELECT g.observation_id, g.kind, g.brand, g.membership, g.towns, g.dist_s08_m,
               round(g.lat, 5) AS lat, round(g.lon, 5) AS lon
        FROM geo_observation g WHERE g.membership IN ('boundary_review', 'shore_review')
        ORDER BY g.membership, g.observation_id
    """,
    )
    cross = _rows(
        con,
        """
        SELECT kind, brand, towns, COUNT(*) AS n FROM geo_observation
        WHERE membership = 'cross_border' GROUP BY ALL ORDER BY n DESC, towns
    """,
    )
    o = s["outlines"]
    ls, es = s["license_states"], s["evidence_states"]
    lines = [
        "# Phase 2 task 4: coordinates and city membership",
        "",
        f"Run `{run_id}`. Membership follows D37, D41 and D44: inside the S08 water-included "
        "polygon is Boston; outside it, a point inside another MassGIS town (S16) is a "
        "cross-border store (context set), a point inside S16’s Boston but not S08 goes to "
        "boundary review, and a point inside no town within 100 m goes to shore review. "
        "Nothing is excluded automatically.",
        "",
        "## Membership",
        "",
        "| State | License rows | Overture and OSM brand places |",
        "| --- | ---: | ---: |",
        *[f"| {st} | {ls.get(st, 0)} | {es.get(st, 0)} |" for st in STATES],
        "",
        f"The two Boston outlines disagree: S08 {o['s08_km2']} km², S16 {o['s16_km2']} km²; "
        f"{o['s08_only_km2']} km² is only in S08 and {o['s16_only_km2']} km² only in S16. "
        f"Points inside S08 that S16 puts in another town: {s['town_conflicts']} (S08 decides, "
        "D37).",
        "",
        "Cross-border places by town (context set):",
        "",
        *([f"- {r['kind']} {r['brand']}: {r['towns']} ({r['n']})" for r in cross] or ["- none"]),
        "",
        "## Coordinates for license rows without them",
        "",
        "Address points are matched on house number and street (the license gives a street type "
        "on 3 of 153 rows), then the ZIP. A match under another ZIP is kept but flagged. A "
        f"same-brand Overture or OSM point within {SECOND_SOURCE_M} m, or at the same street "
        "address, is the second source. Logan rows wait for the Logan case study (review 7).",
        "",
        "| Row | Brand | Address | ZIP | Method | Candidates | State | Neighborhood | Point | "
        "Second source |",
        "| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rec:
        point = f"{r['lat']}, {r['lon']}" if r["lat"] is not None else ""
        lines.append(
            f"| {r['row_number']} | {r['brand']} | {r['address_raw']} | {r['zip5']} | "
            f"{r['coord_method']} | {r['coord_candidates'] or ''} | {r['membership']} | "
            f"{r['neighborhood'] or ''} | {point} | {r['second_source'] or 'none yet'} |"
        )
    lines += [
        "",
        "## For your review (decided in review 8, with QGIS)",
        "",
        "| Observation | Kind | Brand | State | S16 town | Distance outside S08 (m) | Point |",
        "| --- | --- | --- | --- | --- | ---: | --- |",
        *[
            f"| {r['observation_id']} | {r['kind']} | {r['brand']} | {r['membership']} | "
            f"{r['towns'] or 'none'} | {r['dist_s08_m']} | {r['lat']}, {r['lon']} |"
            for r in review
        ],
        "",
        "## Neighborhoods (S09, inside S08 only)",
        "",
        *[f"- {r['kind']}: {r['neighborhood_flag']} ({r['n']})" for r in s["neighborhood_flags"]],
        "",
        "## Reconciliation checks (sql/03\\_geography.sql)",
        "",
        *[f"- {c.name}: {'passed' if c.passed else 'FAILED'}" for c in checks],
        "",
        "Attribution: MassGIS (town boundaries, address points); City of Boston and BPDA "
        "(boundary, neighborhoods); OpenStreetMap contributors (ODbL); Overture Maps.",
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "02_geography.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )


def build_logan_zone(con, pbf: str) -> None:
    """Logan airport zone from the OSM aerodrome outline for BOS (a closed way), EPSG:26986.

    Review rule: at Logan, records match only when both name the same gate or counter, and
    license points are shared terminal points, so distance proves nothing there.
    (c) OpenStreetMap contributors, ODbL.
    """
    con.execute(f"""
        CREATE OR REPLACE TABLE geo_logan AS
        WITH w AS (
            SELECT id, unnest(refs) AS ref, generate_subscripts(refs, 1) AS seq
            FROM ST_ReadOSM('{pbf}')
            WHERE kind = 'way' AND tags['aeroway'] = 'aerodrome' AND tags['iata'] = 'BOS'
        ), n AS (
            SELECT id, lat, lon FROM ST_ReadOSM('{pbf}')
            WHERE kind = 'node' AND id IN (SELECT ref FROM w)
        )
        SELECT ST_Transform(ST_MakePolygon(ST_MakeLine(list(ST_Point(n.lon, n.lat)
                            ORDER BY w.seq))), 'EPSG:4326', 'EPSG:26986') AS geom
        FROM w JOIN n ON n.id = w.ref""")
