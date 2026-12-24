"""Phase 1 acquisition: run every source's Phase 1 action and record the results.

Actions (config ``phase1``):
- download: fetch with the source's adapter and write one manifest row per accepted file;
- check: confirm the endpoint answers (HEAD) and record a source_check row;
- manual: record that a dated manual check is pending (locators, menus, Massport maps);
- later: nothing in Phase 1.

Reuse: an accepted input is reused, not downloaded again, when the publisher's date and size are
unchanged (HTTP Last-Modified and Content-Length, CKAN last_modified, Overture release) or when it
was fetched earlier the same UTC day. A rejected response is quarantined under
data/raw/_rejected and logged in audit_exceptions; the last accepted version stays in force.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path

from coffee import ROOT
from coffee.acquire import adapters
from coffee.acquire.http import RejectedDownload, check_expected, make_session, sha256_file
from coffee.acquire.inspect import describe, signature
from coffee.acquire.overture import fetch_overture
from coffee.governance import (
    add_check,
    add_exception,
    add_manifest_row,
    ensure_tables,
    export_manifest,
    latest_accepted,
    now_utc,
)

ADAPTERS: dict[str, Callable] = {
    "ckan": adapters.fetch_ckan,
    "arcgis": adapters.fetch_arcgis,
    "http": adapters.fetch_http,
    "lodes": adapters.fetch_lodes,
    "census_api": adapters.fetch_census_api,
    "gtfs_archive": adapters.fetch_gtfs_archive,
}


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _accepted_rows(con, source_id: str) -> list[dict]:
    cur = con.execute(
        "SELECT * FROM source_manifest WHERE source_id = ? AND status = 'accepted' "
        "QUALIFY ROW_NUMBER() OVER (PARTITION BY label ORDER BY fetched_utc DESC) = 1",
        [source_id],
    )
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def _files_intact(rows: list[dict]) -> bool:
    for row in rows:
        path = ROOT / row["path"]
        if not path.exists() or sha256_file(path) != row["sha256"]:
            return False
    return True


def _missing_configured(src, rows: list[dict]) -> bool:
    """A configured file with no accepted row (the file list grew) forces a download."""
    have = {Path(r["path"]).name for r in rows}
    extra = src.access.model_extra
    if src.access.method == "http":
        return any(f["name"] not in have for f in extra["files"])
    if src.access.method == "lodes":
        return any(extra["file_pattern"].format(year=y) not in have for y in extra["years"])
    return False


def _reusable(session, src, rows: list[dict], today: str, offline: bool) -> bool:
    if not rows or not _files_intact(rows):
        return False
    if _missing_configured(src, rows) and not offline:
        return False
    if offline or all(r["fetched_utc"][:10] == today for r in rows):
        return True
    method = src.access.method
    if method == "overture":
        return rows[0]["release"] == src.access.model_extra["release"]
    if method == "ckan":
        by_res = {r["resource"]: r for r in rows}
        for res in src.access.model_extra["resources"]:
            meta = adapters.ckan_resource(
                session, src.access.model_extra["base"], res["resource_id"]
            )
            row = by_res.get(res["resource_id"])
            if (
                row is None
                or (meta.get("last_modified") or meta.get("metadata_modified"))
                != row["source_date"]
            ):
                return False
        return True
    if method in ("http", "lodes"):
        extra = src.access.model_extra
        specs = (
            extra["files"]
            if method == "http"
            else [
                {"url": extra["base"] + extra["file_pattern"].format(year=y)}
                for y in extra["years"]
            ]
        )
        by_url = {r["resource"]: r for r in rows}
        for spec in specs:
            row = by_url.get(spec["url"])
            if row is None:
                return False
            head = session.head(spec["url"], allow_redirects=True, timeout=60)
            size = head.headers.get("Content-Length")
            if head.headers.get("Last-Modified") != row["source_date"] or (
                size and int(size) != row["bytes"]
            ):
                return False
        return True
    return False


def _record_item(con, src, item: adapters.Item, run_id: str, interim: Path) -> dict:
    info = {"rows": item.row_count, "schema": item.schema, "detail": None}
    if item.row_count is None or item.schema is None:
        info = describe(item.fetched.path, item.kind, interim / src.id / item.label)
    detail = dict(item.detail or {}) | (info.get("detail") or {})
    row = {
        "run_id": run_id,
        "source_id": src.id,
        "label": item.label,
        "release": item.release,
        "source_date": item.source_date,
        "fetched_utc": now_utc(),
        "url": item.fetched.final_url,
        "resource": item.resource,
        "method": item.method,
        "path": rel(item.fetched.path),
        "sha256": item.fetched.sha256,
        "bytes": item.fetched.bytes,
        "row_count": info["rows"],
        "schema": json.dumps(info["schema"]) if info["schema"] else None,
        "schema_signature": signature(info["schema"]),
        "detail": json.dumps(detail, default=str),
        "license_note": src.license_note,
        "status": "accepted",
        "note": item.note,
    }
    add_manifest_row(con, row)
    return row


def _quarantine(path: Path | None, raw_root: Path, src_id: str, run_id: str) -> Path | None:
    if path is None or not path.exists():
        return None
    target = raw_root / "_rejected" / src_id / run_id / path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), target)
    return target


def _check_http(con, session, src) -> str:
    status = "available"
    for spec in src.access.model_extra.get("files", []):
        try:
            head = session.head(spec["url"], allow_redirects=True, timeout=60)
            ok = head.status_code == 200
            size = head.headers.get("Content-Length")
            add_check(
                con,
                src.id,
                spec["name"],
                "available" if ok else "unavailable",
                url=spec["url"],
                http_status=head.status_code,
                size=int(size) if size else None,
                last_modified=head.headers.get("Last-Modified"),
            )
            status = status if ok else "unavailable"
        except Exception as exc:  # network failure is recorded, not fatal
            add_check(
                con, src.id, spec["name"], "error", url=spec["url"], detail={"error": repr(exc)}
            )
            status = "error"
    return status


def _register_manual(con, src, path: Path, run_id: str, raw_root: Path, interim: Path) -> dict:
    expect = {
        ".csv": "csv",
        ".zip": "zip",
        ".gz": "gzip",
        ".json": "json",
        ".pbf": "pbf",
        ".parquet": "parquet",
        ".xlsx": "xlsx",
    }.get(path.suffix.lower(), "csv")
    target = raw_root / src.id / run_id / f"manual_{path.name}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    kind = check_expected(target, expect)
    from coffee.acquire.http import Fetched

    item = adapters.Item(
        label=f"manual_{path.stem}",
        expect=expect,
        kind=kind,
        method="manual",
        fetched=Fetched(str(path), str(path), target, sha256_file(target), target.stat().st_size),
        note="manually downloaded official file",
    )
    return _record_item(con, src, item, run_id, interim)


def run_acquire(
    cfg,
    con,
    *,
    run_id: str,
    ids: list[str] | None = None,
    offline: bool = False,
    manual: dict[str, Path] | None = None,
    session=None,
    raw_root: Path | None = None,
    interim_root: Path | None = None,
    manifest_csv: Path | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, str]:
    """Run Phase 1 actions for the selected sources; return {source_id: outcome}."""
    ensure_tables(con)
    session = session or make_session()
    manual = manual or {}
    raw_root = raw_root or ROOT / cfg.project["raw_dir"]
    interim = interim_root or ROOT / "data" / "interim" / "acquire"
    today = now_utc()[:10]
    chosen = [s for s in cfg.sources if (s.id in ids if ids else s.phase1 != "later")]
    chosen.sort(key=lambda s: s.access.method == "overture")  # Overture needs S08 first
    outcomes: dict[str, str] = {}
    for src in chosen:
        method = src.access.method
        try:
            if src.id in manual:
                _register_manual(con, src, manual[src.id], run_id, raw_root, interim)
                outcomes[src.id] = "manual file registered"
            elif method == "manual":
                extra = src.access.model_extra
                add_check(
                    con,
                    src.id,
                    "manual",
                    "manual-pending",
                    url=extra.get("url"),
                    detail={"instructions": extra.get("instructions")},
                )
                outcomes[src.id] = "manual check pending"
            elif src.phase1 == "check":
                outcomes[src.id] = "checked: " + (
                    "skipped (offline)" if offline else _check_http(con, session, src)
                )
            else:
                rows = _accepted_rows(con, src.id)
                if _reusable(session, src, rows, today, offline):
                    outcomes[src.id] = f"reused ({len(rows)} file(s))"
                elif offline:
                    add_exception(
                        con, src.id, "error", "offline run: no accepted input", source=src.id
                    )
                    outcomes[src.id] = "missing (offline)"
                else:
                    dest = raw_root / src.id / run_id
                    if method == "overture":
                        boundary = latest_accepted(
                            con, src.access.model_extra["boundary_source"], "water_included"
                        )
                        if boundary is None:
                            raise RejectedDownload("Overture clip needs an accepted S08 boundary")
                        items = fetch_overture(
                            session, src.access.model_extra, dest, ROOT / boundary["path"]
                        )
                    else:
                        items = ADAPTERS[method](session, src.access.model_extra, dest)
                    for item in items:
                        row = _record_item(con, src, item, run_id, interim)
                        log(
                            f"  {src.id} {item.label}: {row['bytes']:,} bytes, "
                            f"rows {row['row_count']}"
                        )
                    outcomes[src.id] = f"downloaded ({len(items)} file(s))"
        except RejectedDownload as exc:
            moved = _quarantine(exc.path, raw_root, src.id, run_id)
            add_exception(
                con,
                src.id,
                "error",
                exc.reason,
                source=src.id,
                resolution=f"quarantined at {rel(moved)}" if moved else None,
            )
            outcomes[src.id] = f"rejected: {exc.reason}"
        except Exception as exc:
            add_exception(con, src.id, "error", f"{type(exc).__name__}: {exc}", source=src.id)
            outcomes[src.id] = f"error: {type(exc).__name__}: {exc}"
        log(f"{src.id}: {outcomes[src.id]}")
    export_manifest(con, manifest_csv or ROOT / "reports" / "source_manifest.csv")
    return outcomes
