"""Phase 2 task 2: name and address normalization on the real license strings.

Franchisee names are restricted [D42]: the franchisee cases use synthetic stand-ins with the
same shapes as the real labels (corporate suffix, "<name> Donuts", a label repeated across
addresses). Every other case is a real S01 string.
"""

import json

import pytest

from coffee import ROOT
from coffee.db import connect
from coffee.identity.aliases import load_aliases
from coffee.identity.license_parse import build_license_norm, record_key, register_udfs
from coffee.identity.normalize import (
    mark_repeated_franchisees,
    mask_entities,
    mask_franchisee,
    norm_address,
    norm_text,
    parse_license_name,
)
from coffee.sqlrun import run_sql_file


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("DUNKIN'DONUTS/HARBORLINE", "dunkin donuts harborline"),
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
    "raw,zip_code,key,base,street_type",
    [
        ("100 LOGAN AIRPORT TRMNL A", "02128", "100 logan airport terminal a|02128",
         "100 logan airport terminal a", None),
        ("77 MILK ST", "02110", "77 milk st|02110", "77 milk", "st"),
        ("443  BOYLSTON ST", "02116", "443 boylston st|02116", "443 boylston", "st"),
        ("110  HUNTINGTON AV", "02116", "110 huntington ave|02116", "110 huntington", "ave"),
        ("1435 V F W", "02132", "1435 vfw|02132", "1435 vfw", None),
        ("31 WM C KELLY", "02128", "31 william c kelly|02128", "31 william c kelly", None),
        ("1800 Hyde Park", "02136", "1800 hyde park|02136", "1800 hyde park", None),  # a name
        ("8 Park", None, "8 park", "8 park", None),  # no ZIP: no suffix
        ("405 D", "2210", "405 d|02210", "405 d", None),  # a ZIP read as a number
    ],
)  # fmt: skip
def test_norm_address(raw, zip_code, key, base, street_type):
    got = norm_address(raw, zip_code)
    assert (got["address_key_norm"], got["street_key"], got["street_type"]) == (
        key, base, street_type)  # fmt: skip


def test_dorchester_st_and_ave_never_share_a_key():
    st = norm_address("100 Dorchester St", "02127")
    ave = norm_address("100 Dorchester Ave", "02127")
    assert st["address_key_norm"] != ave["address_key_norm"]
    assert st["street_key"] == ave["street_key"] == "100 dorchester"  # blocking key only
    assert norm_address("100 Dorchester", "02125")["address_key_norm"] != ave["address_key_norm"]


@pytest.mark.parametrize(
    "a,b",
    [
        ("749 E Broadway", "749 East Broadway"),
        ("11 W Broadway", "11 West Broadway"),
        ("209 N Harvard St", "209 North Harvard Street"),
        ("37 S Huntington Ave Unit #2", "37 South Huntington Avenue"),
        ("63-65 Court St Steaming Kettle", "63-65 Court Street"),
        ("75-101 Federal St Federal St", "75-101 Federal Street"),
        ("750 Washington St NE Medical Ctr", "750 Washington Street"),
        ("296 State St Boston Long Wharf Marrio Tt", "296 State St"),
        ("8 Park Plz City Place", "8 Park Plaza"),
        ("360 Huntington Ave, Northeastern University", "360 Huntington Avenue"),
    ],
)
def test_d50_same_street_once_spelling_is_evened_out(a, b):
    assert norm_address(a, "02127")["address_key_norm"] == norm_address(b, "02127")[
        "address_key_norm"]  # fmt: skip


def test_d50_keeps_streets_that_differ():
    key = lambda a: norm_address(a, "02127")["address_key_norm"]  # noqa: E731
    assert key("749 Broadway") != key("749 E Broadway")  # a missing direction is not guessed
    assert key("37 Huntington Ave") != key("37 S Huntington Ave")
    assert key("20 North St") == "20 north st|02127"  # North is the street's name here
    assert key("898 South St") == "898 south st|02127"
    assert key("1 E St") == "1 e st|02127"  # a lettered street, not a direction
    assert key("12 Charles St S (City Place - Boston)") == "12 charles south st|02127"
    assert key("12 Charles St S") != key("12 Charles St")
    assert key("1 Long Wharf") == "1 long wharf|02127"
    assert key("1 St James Ave") == "1 st james ave|02127"  # a leading St is a name


def test_address_ranges_keep_both_numbers():
    got = norm_address("1100-1102 Massachusetts Ave")
    assert (got["house_number"], got["house_number_end"], got["address_key_norm"]) == (
        "1100", "1102", "1100 massachusetts ave")  # fmt: skip


OPERATORS = load_aliases().operator_patterns()


def fields(raw, brand, *, logan=False, address="", city=""):
    p = parse_license_name(raw, brand, is_logan=logan, address=address, city=city,
                           operators=OPERATORS)  # fmt: skip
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
    ("Dunkin", "Sodexo @ Dunkin", {}, {"operator": "sodexo"}),  # never a host [D43]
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
    # Franchisee labels (restricted): synthetic stand-ins with the real shapes [D42].
    ("Dunkin", "DUNKIN DONUTS/ACME DONUTS INC", {"address": "100 Legends"},
     {"franchisee": "acme donuts inc"}),
    ("Dunkin", "DUNKIN DONUTS(MAPLE SQ. LLC)", {"address": "942 Hyde Park"},
     {"franchisee": "maple sq llc"}),
    ("Dunkin", "Dunkin' Donuts(X.Y. Donuts)", {"address": "155 Spring"},
     {"franchisee": "x y donuts"}),
    # Logan: gates, terminals, security side, terminal areas.
    ("Dunkin", "Dunkin Gate C 29", {"logan": True, "address": "300 Terminal"}, {"gate": "C29"}),
    ("Dunkin", "Dunkin Gate C Baggage Claim", {"logan": True, "address": "300 Terminal"},
     {"gate": "C", "terminal_area": "baggage claim", "security_side": "pre-security"}),
    ("Dunkin", "Dunkin/Hudson Gate C25", {"logan": True, "address": "300 Terminal"},
     {"gate": "C25", "operator": "hudson"}),  # an operator, never a host [D43]
    ("Starbucks", "Starbucks B1-B3 Pre-Security", {"logan": True, "address": "200 Terminal"},
     {"gate": "B1-B3", "security_side": "pre-security"}),
    ("Starbucks", "Starbucks Coffee-C10", {"logan": True, "address": "300 Terminal"},
     {"gate": "C10"}),
    ("Dunkin", "Dunkin-Term E Airside", {"logan": True, "address": "100 Terminal"},
     {"terminal": "E", "security_side": "post-security"}),
    ("Dunkin", "Dunkin Donuts-Amer Airlines/Landside",
     {"logan": True, "address": "200 LOGAN AIRPORT TRMNL B"},
     {"terminal_area": "american airlines", "security_side": "pre-security", "terminal": "B"}),
    ("Dunkin", "DUNKIN DONUTS(DEPARTURE)", {"logan": True, "address": "100 LOGAN AIRPORT TRMNL A"},
     {"terminal": "A", "terminal_area": "departure"}),
    # Not placed by any rule: left for review, never guessed.
    ("Dunkin", "Dunkin Donuts North Station", {"address": "100 Legends"},
     {"unclassified": ["north station"]}),
    ("Dunkin", "DUNKIN DONUTS/GALLERIA", {"address": "340 Longwood"},
     {"unclassified": ["galleria"]}),  # review 2 makes it a host, by override
    # A gate code alone never sets the security side (review 2).
    ("Starbucks", "Starbucks - B18", {"logan": True, "address": "200 Terminal"}, {"gate": "B18"}),
    ("Dunkin", "DUNKIN DONUTS(ARRIVAL)", {"logan": True, "address": "100 Terminal"},
     {"terminal_area": "arrival"}),
    ("Starbucks", "Starbucks Bike", {"address": "300 Longwood"}, {"format_hint": "bike"}),
]  # fmt: skip


@pytest.mark.parametrize("brand,raw,kw,expected", CASES, ids=[c[1] for c in CASES])
def test_parse_real_license_names(brand, raw, kw, expected):
    assert fields(raw, brand, **kw) == expected


def test_gate_codes_are_parsed_only_at_logan():
    assert fields("Starbucks Coffee-C10", "Starbucks", address="10 Main") == {
        "unclassified": ["c10"]}  # fmt: skip


def test_repeated_label_across_addresses_becomes_franchisee():
    raws = ["DUNKIN' DONUTS/HARBORLINE", "DUNKIN'DONUTS/HARBORLINE", "DUNKIN DONUTS/QWZRTN"]
    addrs = ["1 Summer", "101 Summer", "440 Massachusetts"]
    parses = [parse_license_name(r, "Dunkin", address=a) for r, a in zip(raws, addrs, strict=True)]
    mark_repeated_franchisees(parses, addrs, ["Dunkin"] * 3)
    assert [p["franchisee"] for p in parses] == ["harborline", "harborline", None]
    assert parses[2]["unclassified"] == ["qwzrtn"]  # seen once: stays for review


def test_same_label_at_one_address_is_not_a_franchisee():
    raws = ["DUNKIN DONUTS/GALLERIA", "DUNKIN DONUTS/GALLERIA"]
    parses = [parse_license_name(r, "Dunkin", address="340 Longwood") for r in raws]
    mark_repeated_franchisees(parses, ["340 Longwood"] * 2, ["Dunkin"] * 2)
    assert [p["franchisee"] for p in parses] == [None, None]


@pytest.mark.parametrize(
    "raw,label,masked",
    [
        ("DUNKIN DONUTS/ACME DONUTS INC", "acme donuts inc", "DUNKIN DONUTS/[franchisee]"),
        ("DUNKIN DONUTS(MAPLE SQ. LLC)", "maple sq llc", "DUNKIN DONUTS([franchisee])"),
        ("Dunkin' Donuts(X.Y. Donuts)", "x y donuts", "Dunkin' Donuts([franchisee])"),
        ("DUNKIN'DONUTS/HARBORLINE", "harborline", "DUNKIN'DONUTS/[franchisee]"),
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
        hit(3, "Dunkin", "DUNKIN DONUTS/ACME DONUTS INC", "100 Legends"),
        hit(5, "Dunkin", "DUNKIN DONUTS/QWZRTN", "440 Massachusetts"),
        hit(4, "Starbucks", "Starbucks - B18", "200 Terminal", logan=True),
    ]


def build(hits, portal, overrides=None):
    con = connect(":memory:")
    con.execute(
        "CREATE TABLE audit_license_hits AS SELECT * FROM (VALUES "
        + ", ".join(f"('{h['snapshot_id']}', {h['row_number']}, '{h['brand']}', "
                    f"'{h['businessname_raw'].replace(chr(39), chr(39) * 2)}', "
                    f"'{h['address_raw']}')" for h in hits)
        + ") t(snapshot_id, row_number, brand, businessname_raw, address_raw)"
    )  # fmt: skip
    full = build_license_norm(con, hits, portal, operators=OPERATORS, overrides=overrides)
    register_udfs(con)
    checks = {c.name: c.passed for c in run_sql_file(con, ROOT / "sql" / "02_identity.sql", {})}
    return con, full, checks


def test_staging_tables_keep_franchisee_text_out_of_staging():
    portal = {"Dunkin": {("Dunkin Donuts", "1 Main"), ("DUNKIN DONUTS/ACME DONUTS INC",
              "100 Legends"), ("DUNKIN DONUTS/QWZRTN", "440 Massachusetts")},
              "Starbucks": {("Starbucks - B18", "200 Terminal")}}  # fmt: skip
    con, full, checks = build(synthetic_hits(), portal)
    assert all(checks.values()), checks
    cols = [r[0] for r in con.execute("DESCRIBE stg_license_norm").fetchall()]
    assert "franchisee" not in cols and "has_franchisee_label" in cols
    rst = con.execute("SELECT row_number, franchisee_label FROM rst_license_franchisee").fetchall()
    assert rst == [(3, "acme donuts inc")]  # row 5 stays unclassified without an override
    flags = dict(con.execute("SELECT row_number, in_portal_set FROM stg_license_norm").fetchall())
    assert flags == {1: True, 2: False, 3: True, 4: True, 5: True}  # row 2 is slash-joined


def test_a_non_slash_row_outside_the_portal_set_fails_the_check():
    portal = {"Dunkin": set(), "Starbucks": {("Starbucks - B18", "200 Terminal")}}
    _, _, checks = build(synthetic_hits(), portal)
    assert checks["rows_outside_portal_set_are_slash_joined"] is False


def test_sql_address_key_matches_python():
    con = connect(":memory:")
    register_udfs(con)
    got = con.execute("SELECT address_key('443  BOYLSTON ST', '02116'), norm_text(NULL)").fetchone()
    assert got == ("443 boylston st|02116", None)  # NULL stays NULL, never an empty string
    assert json.dumps(norm_address("443  BOYLSTON ST", "02116")["address_key_norm"]) == (
        '"443 boylston st|02116"')  # fmt: skip


def override(row, brand, name, address, action, field, value="", from_field=""):
    return {"override_id": f"T{row}{field[:3]}", "record_key": record_key(brand, name, address),
            "row_number": str(row), "action": action, "field": field, "value": value,
            "from_field": from_field}  # fmt: skip


def portal_all(hits):
    portal = {"Dunkin": set(), "Starbucks": set()}
    for h in hits:
        portal[h["brand"]].add((h["businessname_raw"], h["address_raw"]))
    return portal


def test_overrides_resolve_confirm_and_keep_franchisees_restricted():
    hits = synthetic_hits()
    ovs = [
        override(5, "Dunkin", "DUNKIN DONUTS/QWZRTN", "440 Massachusetts", "resolve_unclassified",
                 "franchisee"),
        override(2, "Dunkin", "Stop & Shop/Dunkin Donuts #18", "535 Freeport", "confirm", "host",
                 "stop and shop"),
        override(3, "Dunkin", "DUNKIN DONUTS/ACME DONUTS INC", "100 Legends", "confirm",
                 "has_franchisee_label", "true"),
    ]  # fmt: skip
    con, full, checks = build(hits, portal_all(hits), ovs)
    assert all(checks.values()), checks
    rst = con.execute("SELECT row_number FROM rst_license_franchisee ORDER BY 1").fetchall()
    assert rst == [(3,), (5,)]
    status = dict(
        con.execute("SELECT override_id, status FROM ovr_license_parse_applied").fetchall()
    )
    assert sorted(status.values()) == ["applied", "confirmed", "confirmed"]


def test_a_confirm_that_no_longer_holds_fails_the_check():
    hits = synthetic_hits()
    ovs = [override(2, "Dunkin", "Stop & Shop/Dunkin Donuts #18", "535 Freeport", "confirm",
                    "host", "macys")]  # fmt: skip
    _, _, checks = build(hits, portal_all(hits), ovs)
    assert checks["every_override_applies"] is False


def test_an_override_for_a_missing_row_fails_the_check():
    hits = synthetic_hits()
    ovs = [override(9, "Dunkin", "Gone Donuts", "9 Nowhere", "confirm", "host", "x")]
    _, _, checks = build(hits, portal_all(hits), ovs)
    assert checks["every_override_applies"] is False


def test_the_review_override_file_holds_no_franchisee_text():
    text = (ROOT / "config" / "overrides" / "license_parse.csv").read_text(encoding="utf-8")
    rows = [r for r in text.splitlines()[1:] if ",franchisee," in r]
    assert rows and all(",resolve_unclassified,franchisee,," in r for r in rows)  # no label text


@pytest.mark.parametrize(
    "raw,masked",
    [
        ("Acme Retail Llc Dba Dunkin Donuts", "[franchisee] dba Dunkin Donuts"),
        ("Dunkin' (Acme Holdings, Inc.)", "Dunkin' ([franchisee])"),
        ("Starbucks Coffee Company", "Starbucks Coffee Company"),  # the brand itself stays
        ("Dunkin'", "Dunkin'"),
    ],
)
def test_mask_entities_in_place_names(raw, masked):
    assert mask_entities(raw) == masked
