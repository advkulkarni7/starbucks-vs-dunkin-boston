"""Phase 2 task 2: name and address normalization on the real license strings."""

import json

import pytest

from coffee import ROOT
from coffee.db import connect
from coffee.identity.license_parse import build_license_norm, register_udfs
from coffee.identity.normalize import (
    mark_repeated_franchisees,
    mask_franchisee,
    norm_address,
    norm_text,
    parse_license_name,
)
from coffee.sqlrun import run_sql_file


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("DUNKIN'DONUTS/[franchisee]", "dunkin donuts [franchisee]"),
        ("Caffè Nero", "caffe nero"),
        ("Stop & Shop/Dunkin Donuts #18", "stop and shop dunkin donuts 18"),
        ("Starbucks@Boston Children's Hospital", "starbucks at boston childrens hospital"),
        ("DUNKIN DONUTS'", "dunkin donuts"),
        (None, ""),
    ],
)
def test_norm_text(raw, expected):
    assert norm_text(raw) == expected


@pytest.mark.parametrize(
    "raw,key,street_type",
    [
        ("100 LOGAN AIRPORT TRMNL A", "100 logan airport terminal a", None),
        ("77 MILK ST", "77 milk", "st"),
        ("443  BOYLSTON ST", "443 boylston", "st"),
        ("110  HUNTINGTON AV", "110 huntington", "ave"),
        ("1435 V F W", "1435 vfw", None),
        ("31 WM C KELLY", "31 william c kelly", None),
        ("1800 Hyde Park", "1800 hyde park", None),  # Park is the street name, not a type
        ("8 Park", "8 park", None),
        ("405 D", "405 d", None),
    ],
)
def test_norm_address(raw, key, street_type):
    got = norm_address(raw)
    assert (got["address_key_norm"], got["street_type"]) == (key, street_type)


def test_address_ranges_keep_both_numbers():
    got = norm_address("1100-1102 Massachusetts Ave")
    assert (got["house_number"], got["house_number_end"], got["address_key_norm"]) == (
        "1100", "1102", "1100 massachusetts")  # fmt: skip


def fields(raw, brand, *, logan=False, address="", city=""):
    p = parse_license_name(raw, brand, is_logan=logan, address=address, city=city)
    return {k: v for k, v in p.items() if v and k != "rules"}


# Real names from the S01 snapshot, with the parse each one should get.
CASES = [
    ("Dunkin", "Dunkin Donuts", {}, {}),
    ("Starbucks", "STARBUCKS COFFEE CO.", {}, {}),
    ("Dunkin", "DUNKIN' DONUTS #0311", {}, {"store_number": "0311"}),
    ("Dunkin", "Dunkin (store 1916)", {}, {"store_number": "1916"}),
    ("Starbucks", "Starbucks Coffee # 7804", {}, {"store_number": "7804"}),
    # The four slash-joined venue names the portal's prefix search misses.
    ("Dunkin", "Franciscan Children's Hospital/Dunkin Donuts", {},
     {"host": "franciscan childrens hospital"}),
    ("Dunkin", "Stop & Shop/Dunkin Donuts #18", {},
     {"host": "stop and shop", "store_number": "18"}),
    ("Starbucks", "Double Tree Club Hotel/Starbucks", {}, {"host": "double tree club hotel"}),
    ("Starbucks", "The Westin Boston Waterfront/Starbucks", {},
     {"host": "the westin boston waterfront"}),
    # Hosts by @, at, prefix and parentheses.
    ("Dunkin", "Dunkin Donuts @ MBTA Station", {"address": "145 Dartmouth"},
     {"host": "mbta station"}),
    ("Starbucks", "Starbucks@Boston Children's Hospital", {"address": "300 Longwood"},
     {"host": "boston childrens hospital"}),
    ("Starbucks", "Starbucks at Cafe 73", {"address": "73 Tremont"}, {"host": "cafe 73"}),
    ("Starbucks", "Macy's Starbucks Kiosk", {}, {"host": "macys", "format_hint": "kiosk"}),
    ("Starbucks", "Renaissance Hotel (Starbucks)", {}, {"host": "renaissance hotel"}),
    ("Dunkin", "Sodexo @ Dunkin", {}, {"host": "sodexo"}),
    # Location labels that repeat the address or city.
    ("Dunkin", "Dunkin Donuts (209 North Harvard St.)", {"address": "209 NORTH HARVARD"},
     {"location_label": "209 north harvard st"}),
    ("Dunkin", "Dunkin Donuts (V.F.W. Pkwy.)", {"address": "1435 V F W"},
     {"location_label": "v f w pkwy"}),
    ("Dunkin", "DUNKIN DONUTS (ALLSTON)", {"address": "509 Cambridge", "city": "Allston"},
     {"location_label": "allston"}),
    ("Dunkin", "Dunkin Donuts at Old Colony", {"address": "75 OLD COLONY"},
     {"location_label": "old colony"}),
    ("Dunkin", "DUNKIN DONUTS/HYDE PK AVE", {"address": "1800 Hyde Park"},
     {"location_label": "hyde park ave"}),
    # Franchisee labels (restricted).
    ("Dunkin", "DUNKIN DONUTS/[franchisee]", {"address": "100 Legends"},
     {"franchisee": "[franchisee]"}),
    ("Dunkin", "DUNKIN DONUTS(WOLCOTT SQ. LLC)", {"address": "942 Hyde Park"},
     {"franchisee": "[franchisee]"}),
    ("Dunkin", "Dunkin' Donuts(C.A. Donuts)", {"address": "155 Spring"},
     {"franchisee": "[franchisee]"}),
    # Logan: gates, terminals, security side, terminal areas.
    ("Dunkin", "Dunkin Gate C 29", {"logan": True, "address": "300 Terminal"}, {"gate": "C29"}),
    ("Dunkin", "Dunkin Gate C Baggage Claim", {"logan": True, "address": "300 Terminal"},
     {"gate": "C", "terminal_area": "baggage claim"}),
    ("Dunkin", "Dunkin/Hudson Gate C25", {"logan": True, "address": "300 Terminal"},
     {"gate": "C25", "host": "hudson"}),
    ("Starbucks", "Starbucks B1-B3 Pre-Security", {"logan": True, "address": "200 Terminal"},
     {"gate": "B1-B3", "security_side": "pre-security"}),
    ("Starbucks", "Starbucks Coffee-C10", {"logan": True, "address": "300 Terminal"},
     {"gate": "C10"}),
    ("Dunkin", "Dunkin-Term E Airside", {"logan": True, "address": "100 Terminal"},
     {"terminal": "E", "security_side": "post-security"}),
    ("Dunkin", "Dunkin Donuts-Amer Airlines/Landside",
     {"logan": True, "address": "200 LOGAN AIRPORT TRMNL B"},
     {"host": "american airlines", "security_side": "pre-security", "terminal": "B"}),
    ("Dunkin", "DUNKIN DONUTS(DEPARTURE)", {"logan": True, "address": "100 LOGAN AIRPORT TRMNL A"},
     {"terminal": "A", "terminal_area": "departure"}),
    # Not placed by any rule: left for review, never guessed.
    ("Dunkin", "Dunkin Donuts North Station", {"address": "100 Legends"},
     {"unclassified": ["north station"]}),
    ("Dunkin", "DUNKIN DONUTS/GALLERIA", {"address": "340 Longwood"},
     {"unclassified": ["galleria"]}),
    ("Starbucks", "Starbucks Bike", {"address": "300 Longwood"}, {"format_hint": "bike"}),
]  # fmt: skip


@pytest.mark.parametrize("brand,raw,kw,expected", CASES, ids=[c[1] for c in CASES])
def test_parse_real_license_names(brand, raw, kw, expected):
    assert fields(raw, brand, **kw) == expected


def test_gate_codes_are_parsed_only_at_logan():
    assert fields("Starbucks Coffee-C10", "Starbucks", address="10 Main") == {
        "unclassified": ["c10"]}  # fmt: skip


def test_repeated_label_across_addresses_becomes_franchisee():
    raws = ["DUNKIN' DONUTS/[franchisee]", "DUNKIN'DONUTS/[franchisee]", "DUNKIN DONUTS/[franchisee]"]
    addrs = ["1 Summer", "101 Summer", "440 Massachusetts"]
    parses = [parse_license_name(r, "Dunkin", address=a) for r, a in zip(raws, addrs, strict=True)]
    mark_repeated_franchisees(parses, addrs, ["Dunkin"] * 3)
    assert [p["franchisee"] for p in parses] == ["[franchisee]", "[franchisee]", None]
    assert parses[2]["unclassified"] == ["[franchisee]"]  # seen once: stays for review


def test_same_label_at_one_address_is_not_a_franchisee():
    raws = ["DUNKIN DONUTS/GALLERIA", "DUNKIN DONUTS/GALLERIA"]
    parses = [parse_license_name(r, "Dunkin", address="340 Longwood") for r in raws]
    mark_repeated_franchisees(parses, ["340 Longwood"] * 2, ["Dunkin"] * 2)
    assert [p["franchisee"] for p in parses] == [None, None]


@pytest.mark.parametrize(
    "raw,label,masked",
    [
        ("DUNKIN DONUTS/[franchisee]", "[franchisee]", "DUNKIN DONUTS/[franchisee]"),
        ("DUNKIN DONUTS(WOLCOTT SQ. LLC)", "[franchisee]", "DUNKIN DONUTS([franchisee])"),
        ("Dunkin' Donuts(C.A. Donuts)", "[franchisee]", "Dunkin' Donuts([franchisee])"),
        ("DUNKIN'DONUTS/[franchisee]", "[franchisee]", "DUNKIN'DONUTS/[franchisee]"),
        ("Dunkin Donuts", None, "Dunkin Donuts"),
    ],
)
def test_mask_franchisee(raw, label, masked):
    assert mask_franchisee(raw, label) == masked


def synthetic_hits():
    def hit(row, brand, name, address, logan=False):
        return {"snapshot_id": "s1", "row_number": row, "brand": brand, "businessname_raw": name,
                "dbaname_raw": None, "address_raw": address, "city_raw": "Boston",
                "zip_raw": "02110", "is_logan": logan}  # fmt: skip

    return [
        hit(1, "Dunkin", "Dunkin Donuts", "1 Main"),
        hit(2, "Dunkin", "Stop & Shop/Dunkin Donuts #18", "535 Freeport"),
        hit(3, "Dunkin", "DUNKIN DONUTS/[franchisee]", "100 Legends"),
        hit(4, "Starbucks", "Starbucks - B18", "200 Terminal", logan=True),
    ]


def build(hits, portal):
    con = connect(":memory:")
    con.execute(
        "CREATE TABLE audit_license_hits AS SELECT * FROM (VALUES "
        + ", ".join(f"('{h['snapshot_id']}', {h['row_number']}, '{h['brand']}', "
                    f"'{h['businessname_raw'].replace(chr(39), chr(39) * 2)}', "
                    f"'{h['address_raw']}')" for h in hits)
        + ") t(snapshot_id, row_number, brand, businessname_raw, address_raw)"
    )  # fmt: skip
    full = build_license_norm(con, hits, portal)
    register_udfs(con)
    checks = {c.name: c.passed for c in run_sql_file(con, ROOT / "sql" / "02_identity.sql", {})}
    return con, full, checks


def test_staging_tables_keep_franchisee_text_out_of_staging():
    portal = {"Dunkin": {("Dunkin Donuts", "1 Main"), ("DUNKIN DONUTS/[franchisee]",
              "100 Legends")}, "Starbucks": {("Starbucks - B18", "200 Terminal")}}  # fmt: skip
    con, full, checks = build(synthetic_hits(), portal)
    assert all(checks.values()), checks
    cols = [r[0] for r in con.execute("DESCRIBE stg_license_norm").fetchall()]
    assert "franchisee" not in cols and "has_franchisee_label" in cols
    rst = con.execute("SELECT row_number, franchisee_label FROM rst_license_franchisee").fetchall()
    assert rst == [(3, "[franchisee]")]
    flags = dict(con.execute("SELECT row_number, in_portal_set FROM stg_license_norm").fetchall())
    assert flags == {1: True, 2: False, 3: True, 4: True}  # row 2 is slash-joined


def test_a_non_slash_row_outside_the_portal_set_fails_the_check():
    portal = {"Dunkin": set(), "Starbucks": {("Starbucks - B18", "200 Terminal")}}
    _, _, checks = build(synthetic_hits(), portal)
    assert checks["rows_outside_portal_set_are_slash_joined"] is False


def test_sql_address_key_matches_python():
    con = connect(":memory:")
    register_udfs(con)
    got = con.execute("SELECT address_key('443  BOYLSTON ST'), norm_text(NULL)").fetchone()
    assert got == ("443 boylston", None)  # NULL stays NULL, never an empty string
    assert json.dumps(norm_address("443  BOYLSTON ST")["address_key_norm"]) == '"443 boylston"'
