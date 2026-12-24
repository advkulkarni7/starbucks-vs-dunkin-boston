"""Review 3: locator checks become dated observations; blank means not checked."""

import csv
import datetime as dt

from coffee.config import load_config
from coffee.db import connect
from coffee.governance import ensure_tables
from coffee.identity.locators import USER_COLS, has_fills, import_locators, validate

FIXED = [
    "priority",
    "check_id",
    "source_id",
    "brand",
    "kind",
    "license_row",
    "name",
    "address",
    "zip",
    "store_number",
    "host_or_operator",
    "evidence",
    "nearest_license_m",
    "hint",
]


def line(check_id, source, priority, **user):
    row = {k: "" for k in FIXED + USER_COLS}
    row |= {
        "priority": str(priority),
        "check_id": check_id,
        "source_id": source,
        "brand": "Dunkin" if source == "S03" else "Starbucks",
        "kind": "license row",
        "license_row": "7" if priority == 1 else "",
    }
    row |= user
    return row


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIXED + USER_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def test_blank_answer_means_not_checked():
    rows = [
        line("L001", "S03", 1),
        line("L002", "S03", 1, locator_listed="no", checked_date="2026-12-24"),
    ]
    obs, problems = validate(rows, today=dt.date(2026, 12, 24))
    assert [o["check_id"] for o in obs] == ["L002"] and obs[0]["listed"] == "no"
    assert problems == []


def test_problem_lines_are_reported_not_imported():
    rows = [
        line("L001", "S03", 1, locator_listed="maybe", checked_date="2026-12-24"),
        line("L002", "S03", 1, locator_listed="yes"),  # no date
        line("L003", "S04", 1, locator_listed="yes", checked_date="2027-01-05"),  # future
        line("L004", "S04", 1, notes="looked but forgot the answer"),
        line("L005", "S04", 1, locator_listed="Yes", checked_date="2026-12-24"),
    ]
    obs, problems = validate(rows, today=dt.date(2026, 12, 24))
    assert [o["check_id"] for o in obs] == ["L005"]
    assert len(problems) == 4


def test_unfilled_file_imports_nothing(tmp_path):
    path = write(tmp_path / "check.csv", [line("L001", "S03", 1), line("E001", "S04", 2)])
    assert not has_fills([line("L001", "S03", 1)])
    con = connect(":memory:")
    ensure_tables(con)
    out = import_locators(
        load_config(), con, "r1", path=path, raw_root=tmp_path / "raw", report_dir=tmp_path
    )
    assert out["observations"] == 0
    assert "No filled lines" in (tmp_path / "02_locator_checks.md").read_text(encoding="utf-8")
    assert not (tmp_path / "raw").exists()


def test_filled_file_becomes_dated_observations_with_manifest_rows(tmp_path):
    path = write(
        tmp_path / "check.csv",
        [
            line(
                "L001",
                "S03",
                1,
                locator_listed="yes",
                locator_store_number="341234",
                checked_date="2026-12-24",
            ),
            line("E001", "S04", 2, locator_listed="no", checked_date="2026-12-24"),
            line("E002", "S04", 3),
        ],
    )
    con = connect(":memory:")
    ensure_tables(con)
    out = import_locators(
        load_config(), con, "r1", path=path, raw_root=tmp_path / "raw", report_dir=tmp_path
    )
    assert out["observations"] == 2
    got = con.execute(
        "SELECT observation_id, listed, checked_date FROM obs_locator ORDER BY 1"
    ).fetchall()
    assert got == [
        ("S03:review3:L001", "yes", dt.date(2026, 12, 24)),
        ("S04:review3:E001", "no", dt.date(2026, 12, 24)),
    ]
    man = con.execute(
        "SELECT source_id, method, row_count FROM source_manifest ORDER BY 1"
    ).fetchall()
    assert man == [("S03", "manual", 1), ("S04", "manual", 2)]
    assert (tmp_path / "raw" / "S03" / "r1" / "check.csv").exists()
