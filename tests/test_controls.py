"""Tasks 6-7: resident and job controls on synthetic blocks, crosswalk and WAC files."""

import json

from coffee import ROOT
from coffee.db import connect
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "04_origins.sql"
B1, B2, B3, B4 = ("250250001001000", "250250001001001", "250250002001000", "250170003001000")
B5 = "250259901001000"  # the crosswalk calls it Boston; absent from the MassGIS layer
W1 = "060750101001000"  # a leading-zero GEOID must survive as a string


def blocks_geojson(tmp_path):
    def feat(geoid, town, pop, housing, aland=1000.0):
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [0, 0]},
            "properties": {
                "GEOID20": geoid,
                "STATEFP20": geoid[:2],
                "COUNTYFP20": geoid[2:5],
                "TRACT20": geoid[5:11],
                "BLKGRP20": geoid[11],
                "TOWN": town,
                "TOWN_ID": 35,
                "COUSUBFP": "07000",
                "POP20": pop,
                "HOUSING20": housing,
                "ALAND20": aland,
                "AWATER20": 0.0,
                "INTPTLAT20": "+42.3",
                "INTPTLON20": "-071.0",
            },
        }

    fc = {
        "type": "FeatureCollection",
        "features": [
            feat(B1, "BOSTON", 100, 40),
            feat(B2, "BOSTON", 0, 0),
            feat(B3, "BOSTON", 50, 20),
            feat(B4, "CAMBRIDGE", 70, 30),
            feat(W1, "ELSEWHERE", 5, 2),
        ],
    }
    path = tmp_path / "blocks.geojson"
    path.write_text(json.dumps(fc), encoding="utf-8")
    return path


def csvs(tmp_path, b4_mcd="2501711000"):
    xwalk = tmp_path / "xwalk.csv"
    xwalk.write_text(
        "tabblk2020,cty,ctyname,ctycsub,ctycsubname,stplc,stplcname,blklatdd,blklondd\n"
        f"{B1},25025,Suffolk,2502507000,Boston city,2507000,Boston,42.3,-71.0\n"
        f"{B2},25025,Suffolk,2502507000,Boston city,2507000,Boston,42.3,-71.0\n"
        f"{B3},25025,Suffolk,2502599999,Elsewhere,,,42.3,-71.0\n"
        f"{B4},25017,Middlesex,{b4_mcd},Cambridge city,2511000,Cambridge,42.3,-71.1\n"
        f"{B5},25025,Suffolk,2502507000,Boston city,2507000,Boston,42.35,-71.05\n",
        encoding="utf-8",
    )
    wac = tmp_path / "wac.csv"
    cns = ",".join(f"CNS{i:02d}" for i in range(1, 21))
    zeros = ",".join("0" for _ in range(20))
    wac.write_text(
        f"w_geocode,C000,{cns}\n{B1},10,{zeros}\n{B2},200,{zeros}\n"
        f"{B3},30,{zeros}\n{B4},40,{zeros}\n{W1},5,{zeros}\n{B5},7,{zeros}\n",
        encoding="utf-8",
    )
    return xwalk, wac


def run(tmp_path, control=150, **kw):
    con = connect(":memory:")
    xwalk, wac = csvs(tmp_path, **kw)
    checks = run_sql_file(
        con,
        SQL,
        {
            "blocks_src": blocks_geojson(tmp_path),
            "xwalk_path": xwalk,
            "wac_path": wac,
            "wac_year": 2024,
            "boston_town": "BOSTON",
            "boston_mcd": "2502507000",
            "boston_pop_control": control,
        },
    )
    return con, {c.name: c.passed for c in checks}


def one(con, sql):
    cur = con.execute(sql)
    return dict(zip([d[0] for d in cur.description], cur.fetchone(), strict=True))


def test_resident_control_passes_and_keeps_zero_blocks(tmp_path):
    con, checks = run(tmp_path)
    assert all(checks.values()), checks
    res = one(con, "SELECT * FROM control_residents")
    assert (res["blocks"], res["pop20"], res["zero_pop_blocks"]) == (3, 150, 1)


def test_resident_control_fails_on_a_different_total(tmp_path):
    _, checks = run(tmp_path, control=151)
    assert checks["boston_pop20_matches_control"] is False


def test_job_partition_and_zero_resident_jobs(tmp_path):
    con, checks = run(tmp_path)
    jobs = one(con, "SELECT * FROM control_jobs")
    assert jobs["ma_total"] == 292
    assert jobs["boston_xwalk"] + jobs["other_ma"] + jobs["unresolved"] == 292
    assert (jobs["boston_xwalk"], jobs["unresolved"]) == (217, 5)
    assert jobs["not_in_s10"] == 7  # B5
    assert jobs["boston_s10"] == 240  # MassGIS town includes B3
    assert (jobs["boston_zero_res_job_blocks"], jobs["boston_zero_res_jobs"]) == (1, 200)
    assert checks["jobs_partition_reconciles"]


def test_assignment_disagreement_is_listed(tmp_path):
    con, _ = run(tmp_path)
    rows = con.execute(
        "SELECT geoid20, in_s10, pop20, jobs FROM control_boston_assignment ORDER BY geoid20"
    ).fetchall()
    assert rows == [(B3, True, 50, 30), (B5, False, None, 7)]  # B5 residents: not observed


def test_geoids_stay_strings_with_leading_zeros(tmp_path):
    con, checks = run(tmp_path)
    got = con.execute(
        f"SELECT geoid20, typeof(geoid20) FROM stg_lodes_wac WHERE geoid20 = '{W1}'"
    ).fetchone()
    assert got == (W1, "VARCHAR")
    assert checks["wac_geoid_is_15_chars"]


def test_crosswalk_only_blocks_get_origin_points(tmp_path):
    con, checks = run(tmp_path)
    assert all(checks.values()), checks
    rows = con.execute(
        "SELECT geoid20, point_source, in_s10, pop20, jobs, lat, lon "
        "FROM origin_block_point ORDER BY geoid20"
    ).fetchall()
    assert [r[0] for r in rows] == [B1, B2, B3, B5]  # B3 by MassGIS town; B5 by the crosswalk
    b5 = rows[-1]
    assert b5[1:] == ("S18 crosswalk internal point", False, None, 7, 42.35, -71.05)
    total = one(con, "SELECT SUM(jobs) AS jobs, SUM(pop20) AS pop20 FROM origin_block_point")
    assert total == {"jobs": 247, "pop20": 150}  # 240 MassGIS town + 7 crosswalk-only
    x, y = con.execute(
        f"SELECT ST_X(geom), ST_Y(geom) FROM origin_block_point WHERE geoid20 = '{B5}'"
    ).fetchone()
    assert 230_000 < x < 245_000 and 890_000 < y < 905_000  # EPSG:26986 meters, near Boston


def test_crosswalk_boston_block_in_another_town_is_flagged(tmp_path):
    _, checks = run(tmp_path, b4_mcd="2502507000")  # crosswalk says Boston, MassGIS says Cambridge
    assert checks["xwalk_boston_blocks_not_in_another_town"] is False
    assert checks["no_boston_job_weight_dropped"] is False  # B4's 40 jobs have no origin point
