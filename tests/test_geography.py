"""Phase 2 task 4: coordinate recovery and city membership [D37, D41, D44] on synthetic data.

Boundary and neighborhoods are lon/lat GeoJSONSeq files, as the city publishes them; towns,
address points and observations are EPSG:26986, as MassGIS publishes them.
"""

import json

from coffee import ROOT
from coffee.db import connect
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "03_geography.sql"
W, E, S, N = -71.10, -71.05, 42.33, 42.37  # the stand-in Boston, in degrees


def square(w, s, e, n, steps=1, mid=42.36):
    """A lon/lat ring; steps > 1 adds vertices to make a feature large. Every ring has a vertex at
    latitude ``mid`` on its east and west edges, so neighbors share that vertex exactly."""
    edge = [(w + (e - w) * i / steps, s) for i in range(steps)]
    return [[*edge, (e, s), (e, mid), (e, n), (w, n), (w, mid), (w, s)]]


def geojsonl(path, features):
    lines = [
        json.dumps(
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "Polygon", "coordinates": ring},
            }
        )
        for props, ring in features
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def setup(tmp_path):
    con = connect(":memory:")
    boundary = geojsonl(tmp_path / "boundary.geojsonl", [({"name": "Boston"}, square(W, S, E, N))])
    # The first neighborhood is deliberately large (many vertices) to catch a short GDAL read.
    hoods = geojsonl(
        tmp_path / "hoods.geojsonl",
        [
            ({"name": "West", "neighborhood_id": 1}, square(W, S, -71.075, N, steps=4000)),
            ({"name": "East", "neighborhood_id": 2}, square(-71.075, S, E, N)),
        ],
    )

    def m(lon, lat):  # lon/lat -> EPSG:26986 SQL point
        return f"ST_Transform(ST_Point({lon}, {lat}), 'EPSG:4326', 'EPSG:26986')"

    con.execute(f"""CREATE TABLE town_src AS
        SELECT 'BOSTON' AS TOWN, 35 AS TOWN_ID,
               ST_Transform(ST_MakeEnvelope({W}, {S}, {E + 0.0050}, {N}), 'EPSG:4326',
                            'EPSG:26986') AS geom
        UNION ALL SELECT 'CAMBRIDGE', 49,
               ST_Transform(ST_MakeEnvelope({W}, {N + 0.0005}, {E}, {N + 0.03}), 'EPSG:4326',
                            'EPSG:26986')""")
    towns = tmp_path / "towns.geojson"
    con.execute(f"COPY town_src TO '{towns.as_posix()}' (FORMAT GDAL, DRIVER 'GeoJSON')")
    con.execute(f"""CREATE TABLE obs_license AS SELECT * FROM (VALUES
        ('S01:s:1', 'S01', 'Dunkin', '1 main', '02110', false, {m(-71.09, 42.35)}),
        ('S01:s:2', 'S01', 'Dunkin', '9 elm', '02110', false, NULL::GEOMETRY),
        ('S01:s:3', 'S01', 'Dunkin', '5 oak', '02110', false, NULL::GEOMETRY),
        ('S01:s:4', 'S01', 'Starbucks', '7 pine', '02110', false, NULL::GEOMETRY),
        ('S01:s:5', 'S01', 'Dunkin', '300 terminal', '02128', true, NULL::GEOMETRY),
        ('S01:s:6', 'S01', 'Starbucks', '1 nowhere', '02110', false, NULL::GEOMETRY)
        ) t(observation_id, source_id, brand, street_key, zip5, is_logan, geom)""")
    con.execute(f"""CREATE TABLE stg_address_point AS SELECT * FROM (VALUES
        ('9 elm', 'ELM STREET', '02110', {m(-71.06, 42.36)}),
        ('9 elm', 'ELM STREET', '02110', {m(-71.06001, 42.36)}),
        ('5 oak', 'OAK STREET', '02111', {m(-71.07, 42.34)}),
        ('7 pine', 'PINE STREET', '02111', {m(-71.08, 42.34)}),
        ('7 pine', 'PINE AVENUE', '02124', {m(-71.09, 42.34)}),
        ('300 terminal', 'TERMINAL ROAD', '02128', {m(-71.06, 42.34)})
        ) t(street_key, street_name, postcode, geom)""")
    con.execute(f"""CREATE TABLE ev_brand_place AS SELECT * FROM (VALUES
        ('S02:in', 'S02', 'Dunkin', NULL, {m(-71.06, 42.36)}),
        ('S02:camb', 'S02', 'Dunkin', NULL, {m(-71.07, 42.38)}),
        ('S02:pier', 'S02', 'Dunkin', NULL, {m(-71.09, 42.3295)}),
        ('S02:water', 'S02', 'Starbucks', NULL, {m(-71.09, 42.32)}),
        ('S02:s16only', 'S02', 'Starbucks', NULL, {m(-71.047, 42.35)}),
        ('S02:edge', 'S02', 'Dunkin', NULL, {m(-71.075, 42.36)})
        ) t(observation_id, source_id, brand, street_key, geom)""")
    con.execute(
        "CREATE TABLE geo_logan AS SELECT ST_Transform(ST_MakeEnvelope(-71.02, 42.36, -71.01, "
        "42.365), 'EPSG:4326', 'EPSG:26986') AS geom"
    )
    checks = run_sql_file(
        con,
        SQL,
        {
            "boundary_path": boundary.as_posix(),
            "towns_src": towns.as_posix(),
            "neighborhoods_path": hoods.as_posix(),
            "neighborhoods_expected": 2,
            "shore_m": 100,
            "max_spread_m": 50,
        },
    )
    return con, {c.name: c.passed for c in checks}


def state(con):
    return {
        r[0]: r[1:]
        for r in con.execute(
            "SELECT observation_id, coord_method, membership, towns, neighborhood, "
            "neighborhood_flag "
            "FROM geo_observation"
        ).fetchall()
    }


def test_checks_pass_and_large_first_feature_is_read(tmp_path):
    con, checks = setup(tmp_path)
    assert all(checks.values()), checks  # includes neighborhoods_fully_read (2 of 2)


def test_coordinate_recovery(tmp_path):
    g = state(setup(tmp_path)[0])
    assert g["S01:s:1"][:2] == ("license", "boston")
    assert g["S01:s:2"][:2] == ("address_point", "boston")  # two points 1 m apart, same ZIP
    assert g["S01:s:3"][:2] == ("address_point_other_zip", "boston")  # flagged ZIP mismatch
    assert g["S01:s:4"][:2] == ("ambiguous", "unlocated")  # PINE STREET vs PINE AVENUE
    assert g["S01:s:5"][:2] == ("logan_case_study", "unlocated")  # never from address points
    assert g["S01:s:6"][:2] == ("unresolved", "unlocated")


def test_membership_states(tmp_path):
    g = state(setup(tmp_path)[0])
    assert g["S02:in"][1] == "boston"
    assert g["S02:camb"][1:3] == ("cross_border", "CAMBRIDGE")  # D44: context set
    assert g["S02:pier"][1:3] == ("shore_review", None)  # ~55 m out, inside no town [D41]
    assert g["S02:water"][1] == "outside"  # ~1 km out, inside no town
    assert g["S02:s16only"][1:3] == ("boundary_review", "BOSTON")  # the outlines disagree


def test_one_neighborhood_or_a_flagged_tie(tmp_path):
    g = state(setup(tmp_path)[0])
    assert g["S02:in"][3:] == ("East", "one")
    assert g["S02:edge"][3:] == (None, "tie")  # on the shared edge: flagged, never counted twice
    assert g["S02:camb"][4] is None  # neighborhoods only inside S08
