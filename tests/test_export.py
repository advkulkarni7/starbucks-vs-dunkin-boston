"""Phase 6 checks: number tracing, the scrub patterns and URL redaction (synthetic inputs)."""

from coffee.export.docs import FMT, Render
from coffee.export.scrub import EMAIL, FORBIDDEN
from coffee.export.trace import NUM, _body_and_sources
from coffee.governance import public_url


def _vals():
    return {"m_share": {"value": 0.5234, "label": "modeled", "run_id": "r1"},
            "m_count": {"value": 10385.0, "label": "modeled", "run_id": "r1"}}  # fmt: skip


def test_render_and_trace_roundtrip():
    r = Render(_vals())
    share, count = r("m_share", "pct1"), r("m_count", "int")
    body = f"Dunkin' reaches {share} and adds {count} residents within 10 minutes."
    doc = "\n".join([body, "", *r.sources()])
    text, rows = _body_and_sources(doc, readme=False)
    shown = {x["shown"] for x in rows}
    assert shown == {"52.3%", "10,385"}
    toks = [t for t in NUM.findall(text)]
    assert set(toks) - shown == {"10"}  # a setting, whitelisted by the trace check


def test_identifiers_are_not_numbers():
    text = "Site K-0500828000, decision D51, source S12, EPSG:26986 and P10."
    assert NUM.findall(text) == []


def test_settings_blocks_are_skipped():
    doc = "Value 28.0% <!-- settings -->moved from 28.0% to 29.2%<!-- /settings --> done"
    body, _ = _body_and_sources(doc, readme=False)
    assert NUM.findall(body) == ["28.0%"]


def test_formats():
    assert (
        FMT["usd_m"](7_432_118) == "$7.4M"
        and FMT["pct0"](0.935) == "94%"
        and FMT["f3"](0.64513) == "0.645"
    )


def test_email_pattern_ignores_decorators():
    assert EMAIL.findall("+@pytest.fixture and @pytest.mark.parametrize") == []
    assert EMAIL.findall("write to a.b@example.org") == ["a.b@example.org"]


def test_forbidden_paths():
    assert FORBIDDEN.match("data/raw/S12/parcels.geojsonl")
    assert not FORBIDDEN.match("data/raw/.gitkeep")
    assert FORBIDDEN.match("mlflow.db") and FORBIDDEN.match(".env")


def test_presigned_query_removed():
    u = "https://bucket.s3.amazonaws.com/f.csv?[presigned query removed]"
    assert public_url(u) == "https://bucket.s3.amazonaws.com/f.csv?[presigned query removed]"
    assert public_url("https://data.boston.gov/x?id=1") == "https://data.boston.gov/x?id=1"
