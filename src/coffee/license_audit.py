"""Task 5: the license audit (sql/01_sources.sql → reports/01_license_audit.md).

Primary rule: the playbook's substring search of ``businessname`` (Example A). Diagnostic: the
portal's own datastore search (full-text and prefix), captured live, because the 23 Dec 2026
reference was a screen observation of the portal. Every difference from a reference is
classified as scope, spelling, address, status, coordinates or unresolved. New files are never
forced to match old counts.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from coffee import ROOT
from coffee.acquire.http import make_session
from coffee.governance import (
    add_exception,
    add_manifest_row,
    add_metric,
    latest_accepted,
    now_utc,
    public_url,
)
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "01_sources.sql"
BRANDS = {"Dunkin": "dunkin", "Starbucks": "starbucks"}
MEASURES = [  # (label, summary column, control key)
    ("Business-name matches", "matched_rows", "business_name_matches"),
    ("Missing both coordinates", "missing_both", "missing_both_coordinates"),
    ("Coordinate pairs present", "pairs_present", "coordinate_pairs_present"),
    ("Distinct address strings within brand", "distinct_addresses", "distinct_address_strings"),
    ("Address contains Terminal or Logan Airport", "logan_rows", "terminal_or_logan_rows"),
    (
        "Those rows also missing coordinates",
        "logan_missing_both",
        "terminal_or_logan_missing_coordinates",
    ),
]


def _summary(con) -> dict[str, dict]:
    cur = con.execute("SELECT * FROM audit_license_summary")
    cols = [d[0] for d in cur.description]
    return {r[0]: dict(zip(cols, r, strict=True)) for r in cur.fetchall()}


def _portal_stats(records: list[dict]) -> dict:
    def blank(v):
        return not (v or "").strip()

    is_logan = [
        (
            "terminal" in (r.get("address") or "").lower()
            or "logan airport" in (r.get("address") or "").lower()
        )
        for r in records
    ]
    miss = [blank(r.get("latitude")) and blank(r.get("longitude")) for r in records]
    return {
        "matched_rows": len(records),
        "missing_both": sum(miss),
        "pairs_present": sum(
            not blank(r.get("latitude")) and not blank(r.get("longitude")) for r in records
        ),
        "distinct_addresses": len({r.get("address") for r in records}),
        "logan_rows": sum(is_logan),
        "logan_missing_both": sum(a and b for a, b in zip(is_logan, miss, strict=True)),
    }


def portal_search(
    session, con, run_id: str, resource_id: str, raw_dir: Path, license_note: str
) -> dict:
    """Replicate the portal's businessname search (full-text and prefix); keep raw responses."""
    out: dict[str, dict] = {}
    url = "https://data.boston.gov/api/3/action/datastore_search"
    for brand, term in BRANDS.items():
        for variant, q, plain in (("full_text", term, "true"), ("prefix", f"{term}:*", "false")):
            resp = session.get(
                url,
                params={
                    "resource_id": resource_id,
                    "q": json.dumps({"businessname": q}),
                    "plain": plain,
                    "limit": 1000,
                },
                timeout=120,
            )
            resp.raise_for_status()
            body = resp.json()
            records = body["result"]["records"]
            if body["result"].get("total") != len(records):
                raise RuntimeError(f"portal search paged unexpectedly for {brand} {variant}")
            path = raw_dir / f"portal_search_{term}_{variant}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            data = resp.content
            path.write_bytes(data)
            import hashlib

            add_manifest_row(
                con,
                {
                    "run_id": run_id,
                    "source_id": "S01",
                    "label": f"portal_search_{term}_{variant}",
                    "release": None,
                    "source_date": None,
                    "fetched_utc": now_utc(),
                    "url": resp.url,
                    "resource": resource_id,
                    "method": "ckan_datastore_search",
                    "path": path.resolve().relative_to(ROOT).as_posix(),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "bytes": len(data),
                    "row_count": len(records),
                    "schema": None,
                    "schema_signature": None,
                    "detail": json.dumps({"q": q, "plain": plain}),
                    "license_note": license_note,
                    "status": "accepted",
                    "note": "diagnostic replica of the portal search box",
                },
            )
            out[f"{brand}|{variant}"] = {"records": records, **_portal_stats(records)}
    return out


def classify(measure: str, brand: str, observed, reference, portal: dict | None):
    if reference is None:
        return "no reference"
    if observed == reference:
        return "reproduced"
    if portal:
        for variant in ("full_text", "prefix"):
            stats = portal.get(f"{brand}|{variant}")
            if stats and stats.get(measure) == reference:
                return f"scope: portal {variant.replace('_', '-')} search semantics"
    return "unresolved"


def _both(portal: dict, variant: str, measure: str):
    vals = [portal.get(f"{b}|{variant}", {}).get(measure) for b in BRANDS]
    return None if None in vals or measure == "distinct_addresses" else sum(vals)


def disposition(row: dict) -> str:
    if row["is_logan"]:
        return (
            "Terminal counters: keep each gate or counter as a distinct outlet under one "
            "terminal venue; check security side on Massport maps (S06); exclude from the "
            "primary street map (terminal-only travel view)."
        )
    if row["brands"] > 1:
        return (
            "Two brands at one address: retain both (a shared host is not a duplicate); "
            "check host and access tier."
        )
    return (
        "Same brand, same address string: a candidate pair only. Keep separate unless a "
        "trusted store ID or locator confirms one outlet; never merge on address alone."
    )


def run_license_audit(
    cfg, con, run_id: str, *, session=None, offline: bool = False, report_path: Path | None = None
) -> dict:
    src = cfg.source("S01")
    lic = latest_accepted(con, "S01", "licenses")
    if lic is None:
        raise RuntimeError("no accepted S01 licenses file; run the acquire step first")
    checks = run_sql_file(
        con,
        SQL,
        {
            "licenses_path": (ROOT / lic["path"]).as_posix(),
            "snapshot_id": f"{lic['run_id']}:licenses",
            "source_rows": lic["row_count"],
        },
    )
    summary = _summary(con)
    total_rows = con.execute("SELECT COUNT(*) FROM stg_license").fetchone()[0]
    portal = None
    if not offline:
        resource_id = src.access.model_extra["resources"][0]["resource_id"]
        portal = portal_search(
            session or make_session(),
            con,
            run_id,
            resource_id,
            ROOT / cfg.project["raw_dir"] / "S01" / run_id,
            src.license_note,
        )
        # Which substring hits does each portal variant miss?
        hits = con.execute(
            "SELECT brand, businessname_raw, address_raw, lat_blank AND lon_blank "
            "FROM audit_license_hits"
        ).fetchall()
        for key, stats in portal.items():
            brand = key.split("|")[0]
            seen = Counter((r["businessname"], r["address"]) for r in stats["records"])
            missed = []
            for b, name, addr, nocoord in hits:
                if b != brand:
                    continue
                if seen[(name, addr)] > 0:
                    seen[(name, addr)] -= 1
                else:
                    missed.append((name, addr, nocoord))
            stats["substring_only"] = missed
            stats["portal_only"] = sum(seen.values())

    ref = cfg.controls["license_audit_2026_12_23"]
    earlier = cfg.controls["license_audit_earlier"]
    rows = []
    for label, col, key in MEASURES:
        for brand in ("Dunkin", "Starbucks", "Both"):
            obs = summary[brand][col]
            rkey = {"Dunkin": "dunkin", "Starbucks": "starbucks", "Both": "both"}[brand]
            r23 = ref.get(key, {}).get(rkey)
            if key == "business_name_matches":
                rearly = earlier["business_name_matches"].get(rkey)
                if brand == "Both":
                    rearly = sum(earlier["business_name_matches"].values())
            elif key == "missing_both_coordinates" and brand == "Both":
                rearly = earlier["missing_coordinates"]["both"]
            else:
                rearly = None
            if brand == "Both" and portal:
                pstats = {
                    f"Both|{v}": {col: _both(portal, v, col)} for v in ("full_text", "prefix")
                }
            else:
                pstats = portal
            rows.append(
                {
                    "measure": label,
                    "brand": brand,
                    "observed": obs,
                    "ref_2026_12_23": r23,
                    "class_2026_12_23": classify(col, brand, obs, r23, pstats),
                    "ref_earlier": rearly,
                    "class_earlier": classify(col, brand, obs, rearly, None),
                    "portal_full_text": (portal or {}).get(f"{brand}|full_text", {}).get(col)
                    if brand != "Both"
                    else (_both(portal, "full_text", col) if portal else None),
                    "portal_prefix": (portal or {}).get(f"{brand}|prefix", {}).get(col)
                    if brand != "Both"
                    else (_both(portal, "prefix", col) if portal else None),
                }
            )

    for r in rows:
        if r["observed"] is None:
            continue
        for which in ("2026_12_23", "earlier"):
            cls = r[f"class_{which}"]
            if cls not in ("reproduced", "no reference"):
                add_exception(
                    con,
                    "S01",
                    "warning",
                    f"{r['measure']} ({r['brand']}): observed {r['observed']}, "
                    f"reference {which} {r[f'ref_{which}']}",
                    source="S01",
                    resolution=f"classified: {cls}",
                )

    d, s, b = (summary[x] for x in ("Dunkin", "Starbucks", "Both"))
    share_all = d["matched_rows"] / b["matched_rows"]
    share_xy = d["pairs_present"] / b["pairs_present"]
    metric_rows = {
        "lic_rows_total": (total_rows, "rows"),
        "lic_match_dunkin": (d["matched_rows"], "rows"),
        "lic_match_starbucks": (s["matched_rows"], "rows"),
        "lic_missing_both_dunkin": (d["missing_both"], "rows"),
        "lic_missing_both_starbucks": (s["missing_both"], "rows"),
        "lic_pairs_dunkin": (d["pairs_present"], "rows"),
        "lic_pairs_starbucks": (s["pairs_present"], "rows"),
        "lic_logan_rows": (b["logan_rows"], "rows"),
        "lic_logan_missing_both": (b["logan_missing_both"], "rows"),
        "lic_share_dunkin_all_pct": (round(100 * share_all, 2), "%"),
        "lic_share_dunkin_coords_pct": (round(100 * share_xy, 2), "%"),
        "lic_share_shift_pp": (round(100 * share_xy, 2) - round(100 * share_all, 2), "pp"),
    }
    for metric_id, (value, unit) in metric_rows.items():
        add_metric(
            con,
            metric_id,
            value,
            run_id=run_id,
            unit=unit,
            label="observed",
            query="sql/01_sources.sql",
            universe="S01 snapshot " + lic["run_id"],
            limitation="License-record representation only; says nothing about market "
            "share, spending or purchases.",
        )

    cur = con.execute("SELECT * FROM audit_license_shared_address")
    cols = [c[0] for c in cur.description]
    shared = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
    dba_only = con.execute("SELECT COUNT(*) FROM audit_license_dba_only").fetchone()[0]
    out = {
        "license_row": lic,
        "summary": summary,
        "rows": rows,
        "portal": portal,
        "checks": [(c.name, c.passed) for c in checks],
        "shared": shared,
        "dba_only": dba_only,
        "total_rows": total_rows,
        "shares": {"all": share_all, "coords": share_xy},
    }
    from coffee.identity.license_parse import franchisee_labels

    out["mask"] = franchisee_labels(con)  # [D42] franchisee names never reach the report
    write_report(out, report_path or ROOT / "reports" / "01_license_audit.md", run_id)
    return out


def _fmt(v) -> str:
    return "—" if v is None else f"{v:,}" if isinstance(v, int) else str(v)


def write_report(a: dict, path: Path, run_id: str) -> None:
    from coffee.identity.license_parse import mask_all

    lic, portal = a["license_row"], a["portal"]
    labels = a.get("mask", [])
    lines = [
        "# Phase 1 license audit (S01)",
        "",
        f"Run `{run_id}`. All numbers are **observed** counts of license records. They describe "
        "how the two brands appear in the city license table and say nothing about market share, "
        "spending or purchases.",
        "",
        "## Snapshot",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Source | {public_url(lic['url'])} |",
        f"| CKAN resource | `{lic['resource']}` (resolved at run time) |",
        f"| Resource last modified | {lic['source_date']} |",
        f"| Retrieved (UTC) | {lic['fetched_utc']} |",
        f"| File | `{lic['path']}` |",
        f"| SHA-256 | `{lic['sha256']}` |",
        f"| Rows | {lic['row_count']:,} (staged: {a['total_rows']:,}) |",
        "",
        "## Search rule",
        "",
        "Playbook Example A: `LOWER(COALESCE(businessname, '')) LIKE '%dunkin%'`, and the same "
        "for `starbucks`, as two separate lists. A coordinate is missing when its trimmed text is "
        "empty. The SQL is `sql/01_sources.sql`.",
        "",
        "## Results against the dated references",
        "",
        "Reference A is the 23 Dec 2026 screen observation of the portal (playbook section 2, "
        "labeled by D29). Reference B is the earlier check recorded in the playbook handoff. "
        "Neither has a raw export.",
        "",
        "| Measure | Brand | Observed (substring) | Portal full-text | Portal prefix | "
        "Ref A 23 Dec | Class vs A | Ref B earlier | Class vs B |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for r in a["rows"]:
        lines.append(
            f"| {r['measure']} | {r['brand']} | {_fmt(r['observed'])} | "
            f"{_fmt(r['portal_full_text'])} | {_fmt(r['portal_prefix'])} | "
            f"{_fmt(r['ref_2026_12_23'])} | {r['class_2026_12_23']} | {_fmt(r['ref_earlier'])} | "
            f"{r['class_earlier']} |"
        )
    lines += ["", "## What explains the differences", ""]
    if portal:
        for key, stats in portal.items():
            brand, variant = key.split("|")
            missed = stats.get("substring_only", [])
            lines.append(
                f"- Portal {variant.replace('_', '-')} search for {brand}: "
                f"{stats['matched_rows']} rows. It misses {len(missed)} substring hit(s)"
                f" and adds {stats.get('portal_only', 0)}:"
            )
            for name, addr, nocoord in missed:
                lines.append(
                    f"  - {mask_all(name, labels)}, {addr}"
                    + (" (no coordinates)" if nocoord else "")
                )
        lines += [
            "",
            "The portal’s search tokenizes slash-joined names such as “Hotel/Starbucks” as one "
            "token, so a word search does not find them. The substring rule does. Where a portal "
            "variant reproduces a reference value, the difference is classified as scope (search "
            "semantics). Values that no rule reproduces stay unresolved.",
        ]
    else:
        lines.append("- Offline run: the portal search was not replicated.")
    sh = a["shares"]
    lines += [
        "",
        "## Record shares (H1 starts here)",
        "",
        f"- Dunkin’ share of the two name searches: {a['summary']['Dunkin']['matched_rows']} ÷ "
        f"{a['summary']['Both']['matched_rows']} = **{100 * sh['all']:.2f}%**.",
        f"- Rows with coordinates only: {a['summary']['Dunkin']['pairs_present']} ÷ "
        f"{a['summary']['Both']['pairs_present']} = **{100 * sh['coords']:.2f}%** "
        f"({round(100 * sh['coords'], 2) - round(100 * sh['all'], 2):+.2f} percentage points).",
        "- These shares measure representation among license records only.",
        "",
        "## Other checks",
        "",
        f"- Brand names found only in `dbaname`: {a['dba_only']} (Phase 2 reviews `dbaname`).",
        f"- Malformed non-blank coordinates: {a['summary']['Both']['malformed']}; points outside "
        f"the Boston plausibility box: {a['summary']['Both']['out_of_area']}.",
        "- Reconciliation checks in `sql/01_sources.sql`: "
        + ", ".join(f"{n} {'passed' if ok else 'FAILED'}" for n, ok in a["checks"])
        + ".",
        "",
        "## Row-disposition plan for shared addresses (for your Phase 2 adjudication)",
        "",
        "Rows from both searches that share one address string. The proposed disposition "
        "follows playbook section 4.2. Nothing is merged or excluded in Phase 1.",
        "",
        "| Address | City | Rows | Brands | Missing coords | Names | Proposed disposition |",
        "| --- | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for s in a["shared"]:
        lines.append(
            f"| {s['address_key']} | {s['city']} | {s['rows']} | {s['brands']} | "
            f"{s['missing_both']} | {mask_all(s['names'], labels).replace('|', '/')} | "
            f"{disposition(s)} |"
        )
    lines += [
        "",
        "## Lineage",
        "",
        f"`{lic['path']}` (manifest run `{lic['run_id']}`) → `stg_license` → "
        "`audit_license_hits` → `audit_license_summary` → this report and `report_metric` "
        "(metric IDs `lic_*`, scenario `phase1`).",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
