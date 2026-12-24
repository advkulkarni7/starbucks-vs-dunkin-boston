"""Task 8: the vintage matrix covers every source and reports its Phase 1 status."""

from coffee.config import load_config
from coffee.db import connect
from coffee.governance import add_check, add_manifest_row, ensure_tables
from coffee.vintage import build_matrix, write_matrix


def test_matrix_rows_and_statuses(tmp_path):
    cfg = load_config()
    con = connect(":memory:")
    ensure_tables(con)
    add_manifest_row(
        con,
        {
            "run_id": "r1",
            "source_id": "S10",
            "label": "blocks",
            "fetched_utc": "2026-12-24T01:40:00Z",
            "method": "http",
            "path": "p",
            "sha256": "x",
            "bytes": 1,
            "status": "accepted",
            "source_date": "Tue, 24 Jan 2023 07:42:04 GMT",
        },
    )
    add_check(con, "N09", "rel", "available", last_modified="Mon, 08 Feb 2021")
    add_check(con, "S03", "manual", "manual-pending")
    rows = {r["id"]: r for r in build_matrix(cfg, con)}
    assert set(rows) == {s.id for s in cfg.sources}
    assert rows["S10"]["status"] == "loaded (1 file(s))"
    assert rows["N09"]["status"] == "available"
    assert rows["S03"]["pinned_or_live"] == "manual"
    assert rows["S19"]["refresh_plan"].startswith("2020–2024 pinned")
    assert rows["S14"]["status"] == "not used in Phase 1"
    write_matrix(list(rows.values()), tmp_path / "m.md", tmp_path / "m.csv", "r1")
    assert (tmp_path / "m.md").read_text(encoding="utf-8").count("\n| ") >= len(rows)
