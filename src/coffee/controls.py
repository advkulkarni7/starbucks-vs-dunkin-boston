"""Tasks 6-7: resident and job controls (sql/04_origins.sql → reports/01_controls.md)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from coffee import ROOT
from coffee.governance import add_exception, add_metric, latest_accepted
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "04_origins.sql"
BOSTON_TOWN = "BOSTON"
BOSTON_MCD = "2502507000"  # Boston city (Suffolk, MA), county subdivision in the LODES crosswalk
PL_MEMBERS = {
    "pl_geo_path": "mageo2020.pl",
    "pl_seg1_path": "ma000012020.pl",
    "pl_seg2_path": "ma000022020.pl",
}


def _one(con, sql: str) -> dict:
    cur = con.execute(sql)
    row = cur.fetchone()
    return dict(zip([d[0] for d in cur.description], row, strict=True))


def extract_pl(n02: dict) -> dict[str, str]:
    """[D40] Extract the three N02 members once, into data/interim/N02/<sha16>/."""
    out_dir = ROOT / "data" / "interim" / "N02" / n02["sha256"][:16]
    paths = {}
    with zipfile.ZipFile(ROOT / n02["path"]) as z:
        for param, member in PL_MEMBERS.items():
            target = out_dir / member
            if not target.exists():
                z.extract(member, out_dir)  # fixed member names only: no path traversal
            paths[param] = target.as_posix()
    return paths


def run_controls(cfg, con, run_id: str, *, report_path: Path | None = None) -> dict:
    s10 = latest_accepted(con, "S10", "CENSUS2020_BLK_BG_TRCT")
    s17 = latest_accepted(con, "S17", "wac_2024")
    s18 = latest_accepted(con, "S18", "ma_xwalk")
    n02 = latest_accepted(con, "N02", "ma2020")
    needed = {"S10": s10, "S17": s17, "S18": s18, "N02": n02}
    missing = [k for k, v in needed.items() if v is None]
    if missing:
        raise RuntimeError(f"controls need accepted inputs for {missing}; run acquire first")
    blocks_src = f"/vsizip/{(ROOT / s10['path']).as_posix()}/CENSUS2020BLOCKS_POLY.shp"
    control = cfg.controls["resident_control"]["boston_pop20"]
    checks = run_sql_file(
        con,
        SQL,
        {
            "blocks_src": blocks_src,
            "xwalk_path": (ROOT / s18["path"]).as_posix(),
            "wac_path": (ROOT / s17["path"]).as_posix(),
            "wac_year": 2024,
            "boston_town": BOSTON_TOWN,
            "boston_mcd": BOSTON_MCD,
            "boston_pop_control": control,
            **extract_pl(n02),
        },
    )
    res = _one(con, "SELECT * FROM control_residents")
    jobs = _one(con, "SELECT * FROM control_jobs")
    # Blocks absent from the MassGIS layer take their 2020 residents from N02 [D40].
    assign = con.execute(
        "SELECT CASE WHEN ctycsubname IS NULL THEN 'MassGIS town only' "
        "ELSE 'LODES subdivision only' END, "
        "COUNT(*), SUM(pop20), SUM(jobs), "
        "SUM(CASE WHEN NOT in_s10 THEN 1 ELSE 0 END) "
        "FROM control_boston_assignment GROUP BY 1 ORDER BY 1"
    ).fetchall()
    origins = con.execute(
        "SELECT point_source, COUNT(*), SUM(pop20), SUM(jobs), COUNT(*) FILTER (WHERE jobs > 0), "
        "string_agg(DISTINCT pop20_source, '/'), SUM(housing20) "
        "FROM origin_block_point GROUP BY 1 ORDER BY 1"
    ).fetchall()
    origin_total = _one(
        con,
        "SELECT COUNT(*) AS blocks, SUM(pop20) AS pop20, SUM(jobs) AS jobs, "
        "COUNT(*) FILTER (WHERE NOT in_s10) AS xwalk_only_blocks, "
        "SUM(jobs) FILTER (WHERE NOT in_s10) AS xwalk_only_jobs, "
        "SUM(pop20) FILTER (WHERE NOT in_s10) AS xwalk_only_pop20 "
        "FROM origin_block_point",
    )
    xwalk_job_blocks = con.execute(
        "SELECT geoid20, jobs, lat, lon FROM origin_block_point WHERE NOT in_s10 AND jobs > 0 "
        "ORDER BY jobs DESC, geoid20"
    ).fetchall()
    # How closely the crosswalk's point matches the MassGIS internal point where both exist.
    agreement = _one(
        con,
        """
        WITH d AS (
            SELECT ST_Distance(o.geom, ST_Transform(ST_Point(x.lon, x.lat), 'EPSG:4269',
                                                    'EPSG:26986')) AS m
            FROM origin_block_point o JOIN stg_lodes_xwalk x USING (geoid20) WHERE o.in_s10)
        SELECT COUNT(*) AS n, COUNT(*) FILTER (WHERE m <= 1) AS within_1m,
               COUNT(*) FILTER (WHERE m <= 50) AS within_50m,
               quantile_cont(m, 0.5) AS median_m, quantile_cont(m, 0.95) AS p95_m,
               MAX(m) AS max_m FROM d""",
    )
    in_boundary = None
    s08 = latest_accepted(con, "S08", "water_included")
    if s08:
        boundary = (ROOT / s08["path"]).as_posix()
        in_boundary = con.execute(
            "WITH b AS (SELECT ST_Transform(ST_Union_Agg(geom), 'EPSG:4326', 'EPSG:26986') AS g "
            f"FROM ST_Read('{boundary}', allowed_drivers = ['GeoJSONSeq'])) "
            "SELECT o.point_source, COUNT(*) FILTER (WHERE ST_Intersects(b.g, o.geom)), COUNT(*) "
            "FROM origin_block_point o, b GROUP BY 1 ORDER BY 1"
        ).fetchall()
    statewide = _one(con, "SELECT COUNT(*) AS blocks, SUM(pop20) AS pop20 FROM stg_block2020")
    # [D40] The N02 block file as an independent check on S10 and on the crosswalk-only blocks.
    in_boston = f"county = '{BOSTON_MCD[2:5]}' AND cousub = '{BOSTON_MCD[5:]}'"
    absent = "geoid20 NOT IN (SELECT geoid20 FROM stg_block2020)"
    pl = _one(
        con,
        f"""
        SELECT COUNT(*) AS ma_blocks, SUM(pop20) AS ma_pop20,
               COUNT(*) FILTER (WHERE {in_boston}) AS boston_blocks,
               SUM(pop20) FILTER (WHERE {in_boston}) AS boston_pop20,
               SUM(housing20) FILTER (WHERE {in_boston}) AS boston_housing20,
               COUNT(*) FILTER (WHERE {absent}) AS ma_absent_from_s10,
               SUM(pop20) FILTER (WHERE {absent}) AS ma_absent_pop20
        FROM stg_pl_block""",
    )
    pl["s10_block_mismatches"] = con.execute(
        "SELECT COUNT(*) FROM origin_block_point o JOIN stg_pl_block p USING (geoid20) "
        "WHERE o.in_s10 AND (o.pop20 <> p.pop20 OR o.housing20 <> p.housing20)"
    ).fetchone()[0]
    xwalk_blocks = con.execute("SELECT COUNT(*) FROM stg_lodes_xwalk").fetchone()[0]
    wac_schema = json.loads(s17["schema"]) if s17["schema"] else []
    n09 = con.execute(
        "SELECT label, status, bytes, last_modified FROM source_check "
        "WHERE source_id = 'N09' ORDER BY checked_utc DESC LIMIT 2"
    ).fetchall()

    if res["pop20"] != control:
        add_exception(
            con,
            "S10",
            "error",
            f"Boston POP20 {res['pop20']} differs from control {control}",
            source="S10",
        )
    for name, ok in ((c.name, c.passed) for c in checks):
        if not ok:
            add_exception(con, "controls", "error", f"check {name} failed", source="S10/S17/S18")

    def metric(mid, value, unit, universe, limitation=None):
        add_metric(
            con,
            mid,
            value,
            run_id=run_id,
            unit=unit,
            universe=universe,
            query="sql/04_origins.sql",
            limitation=limitation,
        )

    metric("res_boston_pop20", res["pop20"], "people", "2020 Census blocks, MassGIS TOWN")
    metric("res_boston_blocks", res["blocks"], "blocks", "2020 Census blocks, MassGIS TOWN")
    metric("res_boston_zero_pop_blocks", res["zero_pop_blocks"], "blocks", "2020 blocks")
    metric("res_boston_housing20", res["housing20"], "housing units", "2020 Census blocks")
    lim = "LODES primary jobs (JT01) by workplace block; not daily physical attendance."
    metric("jobs_ma_total_2024", jobs["ma_total"], "jobs", "LODES8.5 WAC 2024 JT01", lim)
    metric("jobs_boston_2024", jobs["boston_s10"], "jobs", "Boston = MassGIS TOWN", lim)
    metric(
        "jobs_boston_xwalk_2024",
        jobs["boston_xwalk"],
        "jobs",
        "Boston = LODES county subdivision",
        lim,
    )
    metric(
        "jobs_boston_zero_res_blocks_2024",
        jobs["boston_zero_res_jobs"],
        "jobs",
        "Boston blocks with zero 2020 residents",
        lim,
    )
    universe = "Boston origin points: MassGIS town blocks plus crosswalk-only blocks"
    metric("origins_boston_blocks", origin_total["blocks"], "blocks", universe)
    metric(
        "origins_xwalk_only_blocks",
        origin_total["xwalk_only_blocks"],
        "blocks",
        "Crosswalk Boston blocks absent from the MassGIS layer",
    )
    metric("jobs_boston_origins_2024", origin_total["jobs"], "jobs", universe, lim)
    metric(
        "res_boston_pop20_n02",
        pl["boston_pop20"],
        "people",
        "2020 P.L. 94-171 blocks, Suffolk county subdivision 07000 (N02)",
    )
    metric(
        "res_xwalk_only_blocks_pop20",
        origin_total["xwalk_only_pop20"],
        "people",
        "Crosswalk Boston blocks absent from the MassGIS layer (N02) [D40]",
    )
    metric(
        "jobs_xwalk_only_blocks_2024",
        origin_total["xwalk_only_jobs"] or 0,
        "jobs",
        "Crosswalk Boston blocks absent from the MassGIS layer",
        lim,
    )
    out = {
        "residents": res,
        "jobs": jobs,
        "assignment": assign,
        "statewide": statewide,
        "origins": origins,
        "origin_total": origin_total,
        "xwalk_job_blocks": xwalk_job_blocks,
        "agreement": agreement,
        "in_boundary": in_boundary,
        "pl": pl,
        "xwalk_blocks": xwalk_blocks,
        "checks": [(c.name, c.passed) for c in checks],
        "wac_schema": wac_schema,
        "n09": n09,
        "inputs": {"S10": s10, "S17": s17, "S18": s18, "N02": n02},
    }
    write_report(out, report_path or ROOT / "reports" / "01_controls.md", run_id)
    return out


def write_report(c: dict, path: Path, run_id: str) -> None:
    res, jobs, inp = c["residents"], c["jobs"], c["inputs"]
    partition_ok = jobs["ma_total"] == jobs["boston_xwalk"] + jobs["other_ma"] + jobs["unresolved"]
    s17_detail = json.loads(inp["S17"]["detail"] or "{}")
    s18_detail = json.loads(inp["S18"]["detail"] or "{}")
    ok = res["pop20"] == res["control_pop20"]
    lines = [
        "# Phase 1 controls: residents and jobs",
        "",
        f"Run `{run_id}`. Every number here is **observed** in the published files.",
        "",
        "## Resident control (S10, 2020 Census blocks from MassGIS)",
        "",
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Boston blocks (TOWN = BOSTON) | {res['blocks']:,} |",
        f"| Boston 2020 residents (sum of POP20) | **{res['pop20']:,}** |",
        f"| Published control | {res['control_pop20']:,} |",
        f"| Result | {'reproduced exactly' if ok else 'DIFFERS: see exceptions'} |",
        f"| Boston 2020 housing units (HOUSING20) | {res['housing20']:,} |",
        f"| Zero-population Boston blocks kept | {res['zero_pop_blocks']:,} |",
        f"| Statewide blocks / residents | {c['statewide']['blocks']:,} / "
        f"{c['statewide']['pop20']:,} |",
        "",
        f"Input: `{inp['S10']['path']}`, layer `CENSUS2020BLOCKS_POLY` (EPSG:26986), "
        f"SHA-256 `{inp['S10']['sha256'][:16]}…`. GEOID20 is stored as a 15-character string.",
        "",
        "## Job control (S17 LODES 8.5 WAC 2024, primary jobs JT01; S18 crosswalk)",
        "",
        "| Measure | Jobs | Blocks |",
        "| --- | ---: | ---: |",
        f"| Massachusetts total | **{jobs['ma_total']:,}** | {jobs['wac_blocks']:,} |",
        f"| Boston by LODES county subdivision (2502507000) | {jobs['boston_xwalk']:,} | |",
        f"| Other Massachusetts (excluded from Boston) | {jobs['other_ma']:,} | |",
        f"| Unresolved (work block not in the crosswalk) | {jobs['unresolved']:,} | |",
        f"| Boston by MassGIS town | {jobs['boston_s10']:,} | {jobs['boston_job_blocks']:,} |",
        f"| … of which in zero-resident Boston blocks | {jobs['boston_zero_res_jobs']:,} | "
        f"{jobs['boston_zero_res_job_blocks']:,} |",
        f"| Boston origin points (MassGIS town plus crosswalk-only blocks) | "
        f"**{c['origin_total']['jobs']:,}** | {c['origin_total']['blocks']:,} |",
        f"| Work blocks not in the MassGIS block layer | {jobs['not_in_s10']:,} jobs | |",
        "",
        f"Reconciliation: {jobs['ma_total']:,} = {jobs['boston_xwalk']:,} + {jobs['other_ma']:,} "
        f"+ {jobs['unresolved']:,} "
        f"({'holds' if partition_ok else 'FAILS'}).",
        "",
        f"Publisher checksums: S17 {s17_detail.get('publisher_sha256', 'n/a')}; "
        f"S18 {s18_detail.get('publisher_sha256', 'n/a')}. LODES publishes the SHA-256 of the "
        "uncompressed CSV.",
        "",
        "### Where the two Boston definitions disagree",
        "",
        f"The LODES crosswalk lists {c['xwalk_blocks']:,} Massachusetts blocks; the MassGIS "
        f"layer has {c['statewide']['blocks']:,}. Blocks assigned to Boston by only one source:",
        "",
        "| Assigned by | Blocks | 2020 residents | 2024 jobs | Absent from the MassGIS layer |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label, n, pop, nj, absent in c["assignment"]:
        shown = (
            f"{pop:,} (N02)"
            if absent and pop is not None
            else (f"{pop:,}" if pop is not None else "unknown")
        )
        lines.append(f"| {label} | {n:,} | {shown} | {nj:,} | {absent:,} |")
    ot = c["origin_total"]
    same = (
        "the same"
        if ot["jobs"] == jobs["boston_xwalk"]
        else "different: blocks that only MassGIS calls Boston are listed above"
    )
    lines += [
        "",
        "Residents in blocks absent from the MassGIS layer come from the 2020 P.L. 94-171 block "
        "file (N02) [D40]. They are 0, as the control implies: the MassGIS Boston blocks alone "
        f"already sum to {res['control_pop20']:,}.",
        "",
        "## Origin points (Phase 1 seed of dim\\_origin)",
        "",
        "Every block that either source assigns to Boston gets one origin point. MassGIS blocks "
        "use their internal point; blocks the crosswalk assigns to Boston that are absent from "
        "the MassGIS layer use the crosswalk's internal-point coordinates, so no job weight is "
        "dropped. Phase 4 adds the weights and snapping.",
        "",
        "| Point source | Blocks | 2020 residents | 2024 jobs | Blocks with jobs |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for src, n, pop, nj, nwith, pop_src, _housing in c["origins"]:
        shown = (f"{pop:,}" if pop is not None else "unknown") + (
            " (N02)" if pop_src == "N02" else ""
        )
        lines.append(f"| {src} | {n:,} | {shown} | {nj:,} | {nwith:,} |")
    lines += [
        f"| **Total** | **{ot['blocks']:,}** | {ot['pop20']:,} | **{ot['jobs']:,}** | |",
        "",
        f"Boston job weight: {ot['jobs']:,} jobs = {jobs['boston_s10']:,} in MassGIS town blocks "
        f"+ {ot['xwalk_only_jobs'] or 0:,} in crosswalk-only blocks. The crosswalk's own Boston "
        f"total is {jobs['boston_xwalk']:,} ({same}). The {ot['xwalk_only_blocks']:,} "
        "crosswalk-only blocks hold "
        f"{ot['xwalk_only_jobs'] or 0:,} jobs (LODES lists only blocks with jobs, so a block with "
        "no WAC row has zero primary jobs):",
        "",
    ]
    if c["xwalk_job_blocks"]:
        lines += ["| GEOID20 | 2024 jobs | Crosswalk point (lat, lon) |", "| --- | ---: | --- |"]
        lines += [
            f"| {g} | {nj:,} | {lat:.5f}, {lon:.5f} |" for g, nj, lat, lon in c["xwalk_job_blocks"]
        ]
    else:
        lines.append("None of them has jobs.")
    a = c["agreement"]
    lines += [
        "",
        f"Point check: where both sources give a point ({a['n']:,} Boston blocks), the crosswalk "
        f"point is within 1 m of the MassGIS internal point for {a['within_1m']:,} blocks and "
        f"within 50 m for {a['within_50m']:,}; median {a['median_m']:.1f} m, 95th percentile "
        f"{a['p95_m']:.1f} m, maximum {a['max_m']:,.0f} m. The crosswalk points are therefore "
        "close to, but not always the same as, the MassGIS internal points.",
    ]
    if c["in_boundary"]:
        parts = "; ".join(f"{src}: {k:,} of {n:,}" for src, k, n in c["in_boundary"])
        lines += [
            "",
            f"Inside the S08 water-included polygon [D37]: {parts}. That polygon takes in "
            "inland water and islands but not the harbor, so harbor and pier blocks fall outside "
            "it. Origins are assigned to Boston by block, not by polygon; Phase 3 snaps every "
            "point and flags long snaps.",
        ]
    lines += [
        "",
        "## N02 cross-check (2020 P.L. 94-171 block file) [D40]",
        "",
        f"N02 lists {c['pl']['ma_blocks']:,} Massachusetts blocks with "
        f"{c['pl']['ma_pop20']:,} residents. Boston (Suffolk, county subdivision 07000) has "
        f"{c['pl']['boston_blocks']:,} blocks, {c['pl']['boston_pop20']:,} residents and "
        f"{c['pl']['boston_housing20']:,} housing units. The "
        f"{ot['blocks'] - ot['xwalk_only_blocks']:,} "
        "MassGIS Boston blocks differ from N02 in residents or housing units in "
        f"{c['pl']['s10_block_mismatches']:,} blocks. The {ot['xwalk_only_blocks']:,} "
        f"crosswalk-only blocks have {ot['xwalk_only_pop20']:,} residents. Statewide, the "
        f"{c['pl']['ma_absent_from_s10']:,} blocks absent from the MassGIS layer hold "
        f"{c['pl']['ma_absent_pop20'] or 0:,} residents.",
        "",
        f"Input: `{inp['N02']['path']}`, SHA-256 `{inp['N02']['sha256'][:16]}…`.",
        "",
        "## Massachusetts WAC file schema (first-milestone acceptance)",
        "",
        "`" + "`, `".join(col for col, _ in c["wac_schema"]) + "`",
        "",
        "## N09 availability (2010 blocks and the 2010–2020 block relationship file)",
        "",
    ]
    for label, status, size, lm in c["n09"]:
        lines.append(f"- `{label}`: {status}, {size:,} bytes, last modified {lm}.")
    lines += [
        "",
        "## Reconciliation checks (sql/04_origins.sql)",
        "",
        *[f"- {n}: {'passed' if p else 'FAILED'}" for n, p in c["checks"]],
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
