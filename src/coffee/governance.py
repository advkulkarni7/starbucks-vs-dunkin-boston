"""Governance tables: source_manifest, source_check, audit_exceptions and report_metric.

Grains (plan: Data model):
- source_manifest: one source extract (file) per run.
- source_check: one dated endpoint or manual-source check.
- audit_exceptions: one anomaly.
- report_metric: one displayed number.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import duckdb

DDL = """
CREATE TABLE IF NOT EXISTS source_manifest (
    run_id VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL,
    label VARCHAR NOT NULL,
    release VARCHAR,
    source_date VARCHAR,
    fetched_utc VARCHAR NOT NULL,
    url VARCHAR,
    resource VARCHAR,
    method VARCHAR NOT NULL,
    path VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    bytes BIGINT NOT NULL,
    row_count BIGINT,
    schema VARCHAR,
    schema_signature VARCHAR,
    detail VARCHAR,
    license_note VARCHAR,
    status VARCHAR NOT NULL,
    note VARCHAR,
    PRIMARY KEY (run_id, source_id, label)
);
CREATE TABLE IF NOT EXISTS source_check (
    checked_utc VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL,
    label VARCHAR NOT NULL,
    url VARCHAR,
    status VARCHAR NOT NULL,
    http_status INTEGER,
    bytes BIGINT,
    last_modified VARCHAR,
    detail VARCHAR
);
CREATE TABLE IF NOT EXISTS audit_exceptions (
    issue_id VARCHAR PRIMARY KEY,
    entity VARCHAR NOT NULL,
    severity VARCHAR NOT NULL,
    source VARCHAR,
    detail VARCHAR NOT NULL,
    resolution VARCHAR,
    created_utc VARCHAR NOT NULL
);
CREATE TABLE IF NOT EXISTS report_metric (
    metric_id VARCHAR NOT NULL,
    scenario VARCHAR NOT NULL,
    geography VARCHAR NOT NULL,
    universe VARCHAR NOT NULL,
    value DOUBLE,
    numerator DOUBLE,
    denominator DOUBLE,
    unit VARCHAR,
    label VARCHAR NOT NULL,
    query VARCHAR,
    run_id VARCHAR NOT NULL,
    limitation VARCHAR,
    PRIMARY KEY (metric_id, scenario, geography, universe, run_id)
);
"""

MANIFEST_COLUMNS = (
    "run_id",
    "source_id",
    "label",
    "release",
    "source_date",
    "fetched_utc",
    "url",
    "resource",
    "method",
    "path",
    "sha256",
    "bytes",
    "row_count",
    "schema",
    "schema_signature",
    "detail",
    "license_note",
    "status",
    "note",
)


def now_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id() -> str:
    return datetime.now(UTC).strftime("r%Y%m%dT%H%M%SZ")


def ensure_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(DDL)
    # status: NULL for a current row; 'superseded' when its run log was not kept.
    con.execute("ALTER TABLE report_metric ADD COLUMN IF NOT EXISTS status VARCHAR")
    con.execute("ALTER TABLE report_metric ADD COLUMN IF NOT EXISTS status_note VARCHAR")


def add_manifest_row(con: duckdb.DuckDBPyConnection, row: dict) -> None:
    values = [row.get(c) for c in MANIFEST_COLUMNS]
    con.execute(
        f"INSERT INTO source_manifest ({', '.join(MANIFEST_COLUMNS)}) "
        f"VALUES ({', '.join('?' * len(MANIFEST_COLUMNS))})",
        values,
    )


def latest_accepted(con: duckdb.DuckDBPyConnection, source_id: str, label: str) -> dict | None:
    cur = con.execute(
        "SELECT * FROM source_manifest WHERE source_id = ? AND label = ? AND status = 'accepted' "
        "ORDER BY fetched_utc DESC LIMIT 1",
        [source_id, label],
    )
    rows = cur.fetchall()  # fetch to the end: DuckDB 2.0 blocks register() on an open result
    if not rows:
        return None
    return dict(zip([d[0] for d in cur.description], rows[0], strict=True))


def add_check(
    con: duckdb.DuckDBPyConnection,
    source_id: str,
    label: str,
    status: str,
    *,
    url: str | None = None,
    http_status: int | None = None,
    size: int | None = None,
    last_modified: str | None = None,
    detail: dict | None = None,
) -> None:
    con.execute(
        "INSERT INTO source_check VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            now_utc(),
            source_id,
            label,
            url,
            status,
            http_status,
            size,
            last_modified,
            json.dumps(detail, default=str) if detail else None,
        ],
    )


def add_exception(
    con: duckdb.DuckDBPyConnection,
    entity: str,
    severity: str,
    detail: str,
    *,
    source: str | None = None,
    resolution: str | None = None,
) -> str:
    """Log an anomaly once: an identical open entry (same entity, detail, resolution) is reused."""
    found = con.execute(
        "SELECT issue_id FROM audit_exceptions WHERE entity = ? AND detail = ? "
        "AND resolution IS NOT DISTINCT FROM ? AND severity = ?",
        [entity, detail, resolution, severity],
    ).fetchone()
    if found:
        return found[0]
    n = con.execute("SELECT COUNT(*) FROM audit_exceptions").fetchone()[0]
    issue_id = f"EX{n + 1:04d}"
    con.execute(
        "INSERT INTO audit_exceptions VALUES (?, ?, ?, ?, ?, ?, ?)",
        [issue_id, entity, severity, source, detail, resolution, now_utc()],
    )
    return issue_id


def add_metric(
    con: duckdb.DuckDBPyConnection,
    metric_id: str,
    value: float | None,
    *,
    run_id: str,
    label: str = "observed",
    unit: str | None = None,
    numerator: float | None = None,
    denominator: float | None = None,
    scenario: str = "phase1",
    geography: str = "Boston",
    universe: str = "all",
    query: str | None = None,
    limitation: str | None = None,
) -> None:
    con.execute(
        "INSERT OR REPLACE INTO report_metric (metric_id, scenario, geography, universe, value, "
        "numerator, denominator, unit, label, query, run_id, limitation) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            metric_id,
            scenario,
            geography,
            universe,
            value,
            numerator,
            denominator,
            unit,
            label,
            query,
            run_id,
            limitation,
        ],
    )


PRESIGNED = re.compile(r"\?[^\s|\"']*X-Amz-[^\s|\"']*")


def public_url(u):
    """[D68] A URL as it may appear in committed files: a presigned query string (X-Amz-*,
    the data host's short-lived signed link) is removed, so no host credential ID or signature
    is published."""
    return PRESIGNED.sub("?[presigned query removed]", u) if isinstance(u, str) else u


def export_manifest(con: duckdb.DuckDBPyConnection, path: Path) -> int:
    """Write the manifest to CSV for the repo (paths and hashes only, no data)."""
    cur = con.execute(
        "SELECT run_id, source_id, label, release, source_date, fetched_utc, url, resource, "
        "method, path, sha256, bytes, row_count, schema_signature, license_note, status, note "
        "FROM source_manifest ORDER BY source_id, label, fetched_utc"
    )
    rows = cur.fetchall()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow([d[0] for d in cur.description])
        cols = [d[0] for d in cur.description]
        iu, ir = cols.index("url"), cols.index("resource")
        writer.writerows(
            [[public_url(v) if i in (iu, ir) else v for i, v in enumerate(r)] for r in rows]
        )
    return len(rows)


def logged_runs(runs_dir: Path) -> set[str]:
    """Run IDs that have at least one run log in reports/runs."""
    return {p.name.split("_", 1)[0] for p in Path(runs_dir).glob("r*_*.json")}


def mark_superseded_metrics(con: duckdb.DuckDBPyConnection, runs_dir: Path) -> list[tuple]:
    """Mark metric rows whose run log was not kept as superseded, naming the later run.

    Returns (run_id, rows, later_run) for each run marked. Rows are kept, never deleted.
    """
    ensure_tables(con)
    logged = logged_runs(runs_dir)
    runs = [
        r
        for (r,) in con.execute(
            "SELECT DISTINCT run_id FROM report_metric WHERE status IS NULL ORDER BY 1"
        ).fetchall()
    ]
    marked = []
    for run in (r for r in runs if r not in logged):
        later = con.execute(
            "SELECT min(b.run_id) FROM report_metric a JOIN report_metric b "
            "USING (metric_id, scenario, geography, universe) WHERE a.run_id = ? AND b.run_id > ?",
            [run, run],
        ).fetchall()[0][0]
        note = (
            f"run log not kept; the same metric was rerun in {later}"
            if later
            else "run log not kept; no later run of this metric"
        )
        n = con.execute("SELECT COUNT(*) FROM report_metric WHERE run_id = ?", [run]).fetchall()[0][
            0
        ]
        con.execute(
            "UPDATE report_metric SET status = 'superseded', status_note = ? WHERE run_id = ?",
            [note, run],
        )
        marked.append((run, n, later))
    return marked


def untraced_metrics(con: duckdb.DuckDBPyConnection, runs_dir: Path) -> list[tuple]:
    """Metric rows with no run log that are not marked superseded: must be empty."""
    has_status = con.execute(
        "SELECT COUNT(*) FROM information_schema.columns "
        "WHERE table_name = 'report_metric' AND column_name = 'status'"
    ).fetchall()[0][0]
    where = "WHERE status IS NULL" if has_status else ""
    logged = logged_runs(runs_dir)
    return [
        r
        for r in con.execute(
            f"SELECT run_id, COUNT(*) FROM report_metric {where} GROUP BY 1"
        ).fetchall()
        if r[0] not in logged
    ]


def resolve_exception(con: duckdb.DuckDBPyConnection, issue_id: str, resolution: str) -> None:
    """Close an open exception with its resolution (the row and its date stay)."""
    n = con.execute(
        "SELECT COUNT(*) FROM audit_exceptions WHERE issue_id = ? AND "
        "(resolution IS NULL OR resolution = '')",
        [issue_id],
    ).fetchall()[0][0]
    if n != 1:
        raise ValueError(f"{issue_id} is not an open exception")
    con.execute(
        "UPDATE audit_exceptions SET resolution = ? WHERE issue_id = ?", [resolution, issue_id]
    )
