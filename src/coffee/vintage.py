"""Task 8: the vintage matrix (reports/01_vintage_matrix.md and .csv).

One row per source: what was pinned, the publisher's date, when it was retrieved, whether it is
live or pinned, and how it will be refreshed.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from coffee import ROOT

REFRESH = {
    "S01": "Live table: re-snapshot at the start of each phase that uses it; the Phase 7 refresh "
    "publishes a diff.",
    "N01": "Live history: re-snapshot before the Phase 2 store-history build and Phase 5.",
    "S02": "Pinned release 2026-12-16.0; Overture publishes monthly. Phase 7 moves to a newer "
    "release and logs the change.",
    "S10": "Fixed 2020 vintage; no refresh.",
    "N02": "Fixed 2020 vintage; no refresh.",
    "N09": "Fixed 2010 vintage; no refresh.",
    "S11": "Frozen at download (Geofabrik updates daily); refresh only by a logged decision.",
    "S17": "Pinned LODES 8.5, 2024; earlier years fetched by year for survival features [D20].",
    "S18": "Matches the LODES release; refresh with S17.",
    "S19": "2020–2024 pinned; refresh to 2021–2025 after its 21 Jan 2027 release (Phase 7 "
    "data refresh), rerun and publish a diff.",
    "N03": "FY21, FY26 and FY11 pinned (assessment dates 1 Jan 2020, 1 Jan 2025, 1 Jan 2010).",
    "S23": "Version pinned by reference date 2025-10-01; archive versions by opening year for "
    "survival [D20].",
    "S24": "Calendar 2025 pinned.",
    "S26": "Fall 2025 pinned (Phase 4).",
    "S27": "Static file (publisher last modified 21 Aug 2023); recheck before Phase 4.",
    "N05": "Vintage 2025 estimates; check for Vintage 2026 before Phase 4.",
    "N06": "Latest 10-K (FY2026); recheck before Phase 5.",
}
BY_METHOD = {
    "arcgis": "Snapshot at download; re-pull before the phase that uses it.",
    "http": "Pinned at download.",
    "manual": "Manual, dated check in the phase that uses it.",
}


def build_matrix(cfg, con) -> list[dict]:
    manifest = con.execute(
        "SELECT source_id, label, release, source_date, fetched_utc, run_id, path, bytes, "
        "row_count FROM source_manifest WHERE status = 'accepted' "
        "QUALIFY ROW_NUMBER() OVER (PARTITION BY source_id, label ORDER BY fetched_utc DESC) = 1"
    ).fetchall()
    checks = con.execute(
        "SELECT source_id, label, status, checked_utc, last_modified, bytes FROM source_check "
        "QUALIFY ROW_NUMBER() OVER (PARTITION BY source_id, label ORDER BY checked_utc DESC) = 1"
    ).fetchall()
    by_src: dict[str, list] = {}
    for row in manifest:
        by_src.setdefault(row[0], []).append(row)
    chk: dict[str, list] = {}
    for row in checks:
        chk.setdefault(row[0], []).append(row)
    rows = []
    for src in cfg.sources:
        files = by_src.get(src.id, [])
        if files:
            status = f"loaded ({len(files)} file(s))"
            release = "; ".join(sorted({f[2] for f in files if f[2]})) or None
            source_date = "; ".join(sorted({str(f[3]) for f in files if f[3]})) or None
            retrieved = max(f[4] for f in files)
        elif src.id in chk:
            status = "; ".join(sorted({c[2] for c in chk[src.id]}))
            release, retrieved = None, max(c[3] for c in chk[src.id])
            source_date = "; ".join(sorted({str(c[4]) for c in chk[src.id] if c[4]})) or None
        else:
            status, release, source_date, retrieved = "not used in Phase 1", None, None, None
        live = src.id in ("S01", "N01") or src.access.method in ("arcgis",)
        rows.append(
            {
                "id": src.id,
                "name": src.name,
                "tier": src.tier,
                "phase1": src.phase1,
                "status": status,
                "vintage": src.vintage,
                "release": release,
                "source_date": source_date,
                "retrieved_utc": retrieved,
                "pinned_or_live": "live (snapshotted)"
                if live
                else ("manual" if src.access.method == "manual" else "pinned"),
                "refresh_plan": REFRESH.get(src.id, BY_METHOD.get(src.access.method, "Pinned.")),
            }
        )
    return rows


def write_matrix(rows: list[dict], md_path: Path, csv_path: Path, run_id: str) -> None:
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Phase 1 vintage matrix",
        "",
        f"Run `{run_id}`. One row per source in config/boston.json. “Status” is the Phase 1 "
        "outcome; release, publisher date and retrieval time come from source_manifest or "
        "source_check. The CSV twin is `reports/01_vintage_matrix.csv`.",
        "",
        "| ID | Source | Tier | Phase 1 status | Release | Publisher date | Retrieved (UTC) | "
        "Pinned or live | Refresh plan |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            "| "
            + " | ".join(
                str(r[k] or "—").replace("|", "/")
                for k in (
                    "id",
                    "name",
                    "tier",
                    "status",
                    "release",
                    "source_date",
                    "retrieved_utc",
                    "pinned_or_live",
                    "refresh_plan",
                )
            )
            + " |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def run_vintage(cfg, con, run_id: str) -> list[dict]:
    rows = build_matrix(cfg, con)
    write_matrix(
        rows,
        ROOT / "reports" / "01_vintage_matrix.md",
        ROOT / "reports" / "01_vintage_matrix.csv",
        run_id,
    )
    (ROOT / "reports" / "runs").mkdir(parents=True, exist_ok=True)
    return json.loads(json.dumps(rows, default=str))
