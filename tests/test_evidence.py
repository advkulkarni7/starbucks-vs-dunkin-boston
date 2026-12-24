"""Phase 2 task 3: brand places, license coverage, shore review [D41] and the review 3 checklist.

The tables are synthetic, in EPSG:26986 meters around (236000, 900000). The SQL file that builds
them from the real files is checked by its own reconciliation checks on the real data.
"""

from coffee.db import connect
from coffee.identity.evidence import _cluster, build_checklist, build_places

# Boston stand-in: a 2 km square. Points are placed relative to it.
X0, Y0 = 236000, 900000


def pt(dx, dy):
    return f"ST_Point({X0 + dx}, {Y0 + dy})"


def setup():
    con = connect(":memory:")
    con.execute(f"""CREATE TABLE ev_boundary AS SELECT ST_MakeEnvelope({X0}, {Y0}, {X0 + 2000},
                    {Y0 + 2000}) AS geom""")  # fmt: skip
    con.execute(f"""
        CREATE TABLE obs_license AS SELECT * FROM (VALUES
          ('S01:s:1', 's', 1, 'Dunkin', '1 main|02110', '1 main', '02110', '1 Main', {pt(500, 500)},
           -71.0, 42.3, false, NULL::VARCHAR, NULL::VARCHAR, NULL::VARCHAR, NULL::VARCHAR),
          ('S01:s:2', 's', 2, 'Dunkin', '9 elm|02110', '9 elm', '02110', '9 Elm', NULL::GEOMETRY,
           NULL, NULL, false, NULL, NULL, NULL, NULL),
          ('S01:s:3', 's', 3, 'Starbucks', '73 tremont|02108', '73 tremont', '02108', '73 Tremont',
           {pt(1500, 1500)}, -71.0, 42.3, false, 'cafe 73', NULL, NULL, NULL)
        ) t(observation_id, snapshot_id, row_number, brand, address_key_norm, street_key, zip5,
            address_raw, geom, lon, lat, is_logan, venue_name, host, operator, store_number)
    """)  # fmt: skip
    con.execute("""CREATE TABLE stg_license_norm AS SELECT * FROM (VALUES
        ('s', 1, 'Dunkin', 'DUNKIN DONUTS/ACME DONUTS INC'), ('s', 2, 'Dunkin', 'Dunkin Donuts'),
        ('s', 3, 'Starbucks', 'Starbucks at Cafe 73'))
        t(snapshot_id, row_number, brand, name_raw)""")
    rows = [
        # id, brand, dx, dy, street_key, status
        ("S02:a", "Dunkin", 540, 500, None, "open"),  # 40 m from license 1: covered
        ("S02:b", "Dunkin", 1000, 1500, None, "open"),  # far from licenses, inside: evidence only
        ("S02:c", "Dunkin", -60, 1000, None, "open"),  # 60 m outside: shore review [D41]
        ("S02:d", "Dunkin", -300, 1000, None, "open"),  # 300 m outside: not on the checklist
        ("S02:e", "Dunkin", 1900, 100, "9 elm", "permanently_closed"),  # license 2's street key
        ("S02:f", "Starbucks", 200, 1800, None, None),  # evidence only, status unknown
    ]
    values = ", ".join(
        f"('{i}', 'S02', '{b}', 'brand_name', 'x', NULL, NULL, "
        f"{repr(sk) if sk else 'NULL'}, -71.0, 42.3, {pt(dx, dy)}, "
        f"{repr(st) if st else 'NULL'}, 'coffee_shop')"
        for i, b, dx, dy, sk, st in rows
    )
    con.execute(f"""CREATE TABLE obs_overture AS SELECT * FROM (VALUES {values}) t(observation_id,
        source_id, brand, match_basis, name, address_freeform, address_key_norm, street_key, lon,
        lat, geom, operating_status, basic_category)""")  # fmt: skip
    con.execute(f"""CREATE TABLE obs_osm AS SELECT * FROM (VALUES
        ('S11:node/1', 'S11', 'Dunkin', 'brand_tag', 'Dunkin', NULL, NULL, NULL, NULL, -71.0, 42.3,
         {pt(1030, 1500)}),
        ('S11:node/2', 'S11', NULL, 'cafe_tag', 'Corner Cafe', NULL, NULL, NULL, NULL, -71.0, 42.3,
         {pt(1200, 1200)})
        ) t(observation_id, source_id, brand, match_basis, name, addr_housenumber, addr_street,
            address_key_norm, street_key, lon, lat, geom)""")  # fmt: skip
    build_places(con)
    return con


def flags(con):
    return {r[0]: r[1:] for r in con.execute(
        "SELECT observation_id, in_boston, shore_review, street_key_match FROM ev_brand_place"
    ).fetchall()}  # fmt: skip


def test_membership_and_shore_review():
    f = flags(setup())
    assert f["S02:a"] == (True, False, False)
    assert f["S02:c"] == (False, True, False)  # within 100 m outside: review, not excluded
    assert f["S02:d"] == (False, False, False)
    assert f["S02:e"][2] is True  # same street key as the license row without coordinates
    assert "S11:node/2" not in f  # a cafe tag is not brand evidence


def test_checklist_lines():
    con = setup()
    lines = build_checklist(con, labels=["acme donuts inc"])
    lic = [line for line in lines if line["kind"] == "license row"]
    only = [line for line in lines if line["kind"] != "license row"]
    assert len(lic) == 3
    assert lic[0]["name"] == "DUNKIN DONUTS/[franchisee]"  # masked [D42]
    assert lic[0]["evidence"] == "S02:a"
    assert lic[1]["evidence"] == "S02:e" and "no coordinates" in lic[1]["hint"]
    assert "an outlet only if the locator lists it" in lic[2]["hint"]  # Cafe 73 [D43]
    got = {line["evidence"]: line for line in only}
    assert set(got) == {"S02:b S11:node/1", "S02:c", "S02:f"}  # b and the OSM node share a line
    assert "shore review" in got["S02:c"]["hint"]
    assert got["S02:b S11:node/1"]["priority"] == 2  # open
    assert got["S02:f"]["priority"] == 3  # status unknown
    assert all(line["locator_listed"] == "" for line in lines)


def test_cluster_by_distance_or_street_key_never_across_brands():
    def p(i, brand, x, y, sk=None):
        return {"observation_id": i, "brand": brand, "x": x, "y": y, "street_key": sk}

    clusters = _cluster([
        p("a", "Dunkin", 0, 0), p("b", "Dunkin", 50, 0), p("c", "Dunkin", 500, 0, "5 oak"),
        p("d", "Dunkin", 900, 0, "5 oak"), p("e", "Starbucks", 10, 0),
    ])  # fmt: skip
    got = sorted(sorted(m["observation_id"] for m in c) for c in clusters)
    assert got == [["a", "b"], ["c", "d"], ["e"]]
