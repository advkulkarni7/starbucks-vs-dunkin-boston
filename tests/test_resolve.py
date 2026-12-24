"""Task 6: outlets from license anchors, formats, tiers, status and evidence-only plausibility."""

from coffee.identity import resolve


def rec(rid, src="S02", lon=-71.06, lat=42.35, house="1", street="main"):
    return {"record_id": rid, "source_id": src, "lon": lon, "lat": lat,
            "house_number": house, "street_core": street}  # fmt: skip


def test_two_gates_at_one_address_stay_separate():
    recs = {"L1": rec("L1", "S01"), "L2": rec("L2", "S01"),
            "o1": rec("o1", lat=42.3501), "o2": rec("o2", lat=42.3510)}  # fmt: skip
    links = {"o1": {"L1", "L2"}, "L1": {"o1"}, "L2": {"o1", "o2"}, "o2": {"L2"}}
    dist = {frozenset(("o1", "L1")): 10.0, frozenset(("o1", "L2")): 40.0}
    got = resolve.assign_to_licenses(["L1", "L2", "o1", "o2"], recs, links, dist)
    assert got == {"L1": "L1", "L2": "L2", "o1": "L1", "o2": "L2"}  # one outlet per license


def test_formats_and_tiers():
    assert resolve.fmt({"format_hint": "bike"}, False) == "mobile_bike"
    assert resolve.fmt({"host": "stop and shop"}, False) == "counter_in_host"
    assert resolve.fmt({}, True) == "airport_concession"
    assert resolve.access_tier("street_cafe", "street_building", False, {})[0] == "primary"
    assert resolve.access_tier("street_cafe", "campus", False, {})[0] == "controlled_campus"
    assert resolve.access_tier("street_cafe", "hospital", False, {})[0] == "unresolved"
    assert resolve.access_tier("counter_in_host", "host_building", False, {})[0] == "secondary"
    assert resolve.access_tier("mobile_bike", "hospital", False, {})[0] == "unresolved"
    assert resolve.access_tier("unclassified", "street_building", False, None)[0] == "unresolved"
    assert resolve.access_tier("airport_concession", "airport", True, {})[0] == "travel_view"


def test_disputed_status_keeps_both_observations():
    lic = {"observed_date": "2026-12-24"}
    status, why = resolve.outlet_status(lic, {"open", "permanently_closed"})
    assert status == "disputed" and "active license" in why and "permanently_closed" in why
    assert resolve.outlet_status(lic, {"open"})[0] == "operating"
    assert resolve.outlet_status(None, {"permanently_closed"})[0] == "listed_closed"
    assert resolve.outlet_status(None, set())[0] == "unknown"


def test_evidence_only_plausibility():
    idx = {("5", "elm"): [(10, False)], ("7", "oak"): [(11, True)]}
    m = [rec("a", house="5", street="elm")]
    assert resolve.plausibility(m, {"open"}, idx)[0] == "other_license_at_address"
    assert resolve.plausibility(m, {"permanently_closed"}, idx)[0] == "listed_closed"
    m2 = [rec("a", house="9", street="pine"), rec("b", "S11", house="9", street="pine")]
    assert resolve.plausibility(m2, {"open"}, idx)[0] == "corroborated"
    assert resolve.plausibility(m2[:1], {"open"}, idx)[0] == "single_source"
    assert resolve.plausibility([rec("a", house="7", street="oak")], set(), idx)[0] == (
        "brand_license_at_address")  # fmt: skip


def test_stale_outlet_calls_fail_loudly():
    import pytest

    from coffee.db import connect

    con = connect(":memory:")
    con.execute("CREATE TABLE dim_outlet AS SELECT 'O-1' AS outlet_id")
    with pytest.raises(RuntimeError, match="no longer exist"):
        resolve.check_calls(con, {"E-gone": {}})
