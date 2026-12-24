"""Task 5: the license audit on a synthetic license table (offline)."""

import hashlib

import pytest

from coffee import ROOT
from coffee.config import load_config
from coffee.db import connect
from coffee.governance import add_manifest_row, ensure_tables
from coffee.license_audit import classify, disposition, run_license_audit
from coffee.sqlrun import render, run_sql_file, statements

HEADER = (
    "businessname,dbaname,address,city,state,zip,licstatus,licensecat,descript,"
    "license_add_dt_tm,dayphn_cleaned,property_id,latitude,longitude\n"
)
ROWS = [
    "Dunkin',,1 Main,Boston,MA,02108,Active,FT,x,2020-01-01,6175550000,1,42.35,-71.06",
    "DUNKIN DONUTS(ARRIVAL),,100 Terminal,East Boston,MA,02128,Active,FT,x,2020,,2,42.36,-71.01",
    "Dunkin Gate C 29,,300 Terminal,East Boston,MA,02128,Active,FT,x,2020,,3,,",
    "Dunkin Gate C Baggage,,300 Terminal,East Boston,MA,02128,Active,FT,x,2020,,3,  , ",
    "Stop & Shop/Dunkin Donuts,,5 Elm,Boston,MA,02110,Active,FT,x,2020,,4,abc,-71.05",
    "Starbucks,,5 Elm,Boston,MA,02110,Active,FT,x,2020,,4,42.34,-71.05",
    "Hotel/Starbucks,,9 Oak,Boston,MA,02111,Active,FT,x,2020,,5,,",
    "Tatte Bakery,,2 Pine,Boston,MA,02112,Active,FT,x,2020,,6,42.33,-71.07",
]


@pytest.fixture
def lic_csv(tmp_path):
    path = tmp_path / "licenses.csv"
    path.write_text(HEADER + "\n".join(ROWS) + "\n", encoding="utf-8")
    return path


def summary(con):
    cur = con.execute("SELECT * FROM audit_license_summary")
    cols = [d[0] for d in cur.description]
    return {r[0]: dict(zip(cols, r, strict=True)) for r in cur.fetchall()}


def test_sql_counts_on_synthetic_table(lic_csv):
    con = connect(":memory:")
    checks = run_sql_file(
        con,
        ROOT / "sql" / "01_sources.sql",
        {"licenses_path": lic_csv, "snapshot_id": "t", "source_rows": 8},
    )
    assert all(c.passed for c in checks), [(c.name, c.rows) for c in checks]
    s = summary(con)
    assert (s["Dunkin"]["matched_rows"], s["Starbucks"]["matched_rows"]) == (5, 2)
    assert s["Both"]["matched_rows"] == 7
    # Blank and whitespace-only coordinates both count as missing; "abc" is malformed.
    assert s["Dunkin"]["missing_both"] == 2
    assert s["Dunkin"]["missing_either"] == 2
    assert s["Dunkin"]["malformed"] == 1
    assert s["Dunkin"]["logan_rows"] == 3 and s["Dunkin"]["logan_missing_both"] == 2
    assert s["Starbucks"]["distinct_addresses"] == 2
    assert s["Both"]["distinct_addresses"] is None


def test_phone_never_reaches_staging(lic_csv):
    con = connect(":memory:")
    run_sql_file(
        con,
        ROOT / "sql" / "01_sources.sql",
        {"licenses_path": lic_csv, "snapshot_id": "t", "source_rows": 8},
    )
    cols = {r[0] for r in con.execute("DESCRIBE stg_license").fetchall()}
    assert not any("phn" in c or "phone" in c for c in cols)


def test_row_count_check_fails_when_source_rows_differ(lic_csv):
    con = connect(":memory:")
    checks = run_sql_file(
        con,
        ROOT / "sql" / "01_sources.sql",
        {"licenses_path": lic_csv, "snapshot_id": "t", "source_rows": 9},
    )
    assert not next(c for c in checks if c.name == "stg_row_count_matches_source").passed


def test_shared_address_plan(lic_csv):
    con = connect(":memory:")
    run_sql_file(
        con,
        ROOT / "sql" / "01_sources.sql",
        {"licenses_path": lic_csv, "snapshot_id": "t", "source_rows": 8},
    )
    cur = con.execute("SELECT * FROM audit_license_shared_address")
    cols = [d[0] for d in cur.description]
    shared = {r[0]: dict(zip(cols, r, strict=True)) for r in cur.fetchall()}
    assert set(shared) == {"300 TERMINAL", "5 ELM"}
    assert "Terminal counters" in disposition(shared["300 TERMINAL"])
    assert "Two brands" in disposition(shared["5 ELM"])


def test_classification():
    portal = {"Dunkin|full_text": {"matched_rows": 105}, "Dunkin|prefix": {"matched_rows": 107}}
    assert classify("matched_rows", "Dunkin", 109, 109, portal) == "reproduced"
    assert classify("matched_rows", "Dunkin", 109, 107, portal).startswith("scope: portal prefix")
    assert classify("matched_rows", "Dunkin", 109, 100, portal) == "unresolved"
    assert classify("matched_rows", "Dunkin", 109, None, portal) == "no reference"


def test_full_audit_offline_writes_report_and_metrics(lic_csv, tmp_path):
    con = connect(":memory:")
    ensure_tables(con)
    data = lic_csv.read_bytes()
    add_manifest_row(
        con,
        {
            "run_id": "r0",
            "source_id": "S01",
            "label": "licenses",
            "fetched_utc": "2026-12-24",
            "url": "u",
            "resource": "f1e13724",
            "method": "ckan",
            "path": str(lic_csv),
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "row_count": 8,
            "status": "accepted",
            "source_date": "2026-12-23",
        },
    )
    out = run_license_audit(
        load_config(), con, "r1", offline=True, report_path=tmp_path / "audit.md"
    )
    text = (tmp_path / "audit.md").read_text(encoding="utf-8")
    assert "Row-disposition plan" in text and "300 TERMINAL" in text
    assert out["summary"]["Dunkin"]["matched_rows"] == 5
    ids = {r[0] for r in con.execute("SELECT metric_id FROM report_metric").fetchall()}
    assert {"lic_match_dunkin", "lic_share_dunkin_all_pct"} <= ids
    n_exc = con.execute("SELECT COUNT(*) FROM audit_exceptions").fetchone()[0]
    assert n_exc > 0  # synthetic counts differ from the 23 Dec references


def test_sql_splitter_ignores_comment_only_chunks():
    sql = "-- header\nSELECT 1;\n-- @check c\nSELECT 2 WHERE false;\n-- trailing comment\n"
    parts = statements(render(sql, {}))
    assert len(parts) == 2


def test_audit_report_masks_franchisee_names(tmp_path):
    """[D42] A franchisee label in a raw name never reaches the committed audit report."""
    rows = ROWS + ["DUNKIN DONUTS/ACME DONUTS INC,,1 Main,Boston,MA,02108,Active,FT,x,2020,,1,"
                   "42.35,-71.06"]  # fmt: skip
    path = tmp_path / "licenses.csv"
    path.write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8")
    con = connect(":memory:")
    ensure_tables(con)
    data = path.read_bytes()
    add_manifest_row(con, {"run_id": "r0", "source_id": "S01", "label": "licenses",
                           "fetched_utc": "2026-12-24", "url": "u", "resource": "f1e13724",
                           "method": "ckan", "path": str(path),
                           "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                           "row_count": len(rows), "status": "accepted",
                           "source_date": "2026-12-23"})  # fmt: skip
    out = run_license_audit(load_config(), con, "r1", offline=True,
                            report_path=tmp_path / "audit.md")  # fmt: skip
    text = (tmp_path / "audit.md").read_text(encoding="utf-8")
    assert "1 MAIN" in text  # the shared-address row is still reported
    assert "ACME" not in text.upper() and "DUNKIN DONUTS/[franchisee]" in text
    assert out["mask"] == ["acme donuts inc"]
