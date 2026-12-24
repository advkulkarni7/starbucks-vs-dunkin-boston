"""Phase 2 task 2: ``inventory --steps normalize``.

Builds stg_license_norm (one row per substring-set license row, raw strings kept) and
rst_license_franchisee (restricted: franchisee labels never reach staging columns, public data or
committed reports), runs the checks in sql/02_identity.sql part 1, and writes the review files:

- reports/02_license_parse.md and .csv: committed, franchisee labels masked;
- data/interim/review/02_license_parse_full.csv: local only (gitignored), unmasked, for review 2.
"""

from __future__ import annotations

import contextlib
import csv
import json
from pathlib import Path

import pandas as pd

from coffee import ROOT
from coffee.governance import add_exception, add_metric, latest_accepted
from coffee.identity.aliases import load_aliases
from coffee.identity.normalize import (
    address_key,
    mark_repeated_franchisees,
    mask_entities,
    mask_franchisee,
    norm_address,
    norm_text,
    parse_license_name,
)
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "02_identity.sql"
OVERRIDES = ROOT / "config" / "overrides" / "license_parse.csv"
FIELDS = ("store_number", "gate", "terminal", "terminal_area", "security_side", "format_hint",
          "host", "operator", "location_label")  # fmt: skip
REVIEW_FIELDS = ("venue_name", "brand_outlet_rule")  # set only by review overrides [D43]
BRANDS = ("Dunkin", "Starbucks")


def record_key(brand: str, name: str | None, address: str | None) -> str:
    """Stable row key across snapshots, without copying the raw name into committed files."""
    import hashlib

    return hashlib.sha256(f"{brand}|{name}|{address}".encode()).hexdigest()[:16]


def _sql_norm_text(text: str | None) -> str | None:
    return None if text is None else norm_text(text)  # NULL stays NULL in SQL, never ''


def _street_key(address: str | None) -> str | None:
    return norm_address(address)["street_key"]


def register_udfs(con) -> None:
    """norm_text(VARCHAR) and address_key(VARCHAR, VARCHAR) for SQL: the Python rules."""
    for name, fn, args in (("norm_text", _sql_norm_text, ["VARCHAR"]),
                           ("address_key", address_key, ["VARCHAR", "VARCHAR"]),
                           ("street_key", _street_key, ["VARCHAR"])):  # fmt: skip
        with contextlib.suppress(Exception):  # not registered yet
            con.remove_function(name)
        con.create_function(name, fn, args, "VARCHAR", null_handling="special")


def portal_keys(con) -> dict[str, set[tuple[str, str]]]:
    """(businessname, address) keys from the latest portal prefix-search captures (Phase 1)."""
    keys: dict[str, set[tuple[str, str]]] = {}
    for brand in BRANDS:
        row = latest_accepted(con, "S01", f"portal_search_{brand.lower()}_prefix")
        if row is None:
            raise RuntimeError(
                "normalize needs the Phase 1 portal captures; run audit --steps license"
            )
        body = json.loads((ROOT / row["path"]).read_text(encoding="utf-8"))
        keys[brand] = {(r["businessname"], r["address"]) for r in body["result"]["records"]}
    return keys


def load_overrides(path: Path = OVERRIDES) -> list[dict]:
    if not Path(path).exists():
        return []
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def apply_overrides(full: list[dict], overrides: list[dict]) -> list[dict]:
    """Apply dated review overrides to the parsed rows; return one log entry per override.

    Actions: resolve_unclassified (move the unclassified label into a field, or replace it with
    the reviewer's value), move (field <- from_field), set, confirm (the rule result must equal
    the reviewed value). A missing row or a mismatch is logged, never skipped silently.
    """
    by_key = {r["record_key"]: r for r in full}
    log = []
    for o in overrides:
        r = by_key.get(o["record_key"])
        field, value = o["field"], (o["value"] or None)
        status = "applied"
        if r is None:
            status = "not_found"
        elif o["action"] == "resolve_unclassified":
            if not r["unclassified"]:
                status = "mismatch"
            else:
                r[field] = value or r["unclassified"]
                r["unclassified"] = None
                if field == "franchisee":
                    r["has_franchisee_label"] = True
        elif o["action"] == "move":
            r[field], r[o["from_field"]] = r[o["from_field"]], None
        elif o["action"] == "set":
            r[field] = value
        elif o["action"] == "confirm":
            got = r.get(field)
            got = str(got).lower() if isinstance(got, bool) else got
            status = "confirmed" if (got or None) == value else "mismatch"
        else:
            status = "unknown_action"
        if r is not None and status in ("applied", "confirmed"):
            r["parse_rules"] = ",".join(
                x for x in (r["parse_rules"], f"override:{o['override_id']}") if x
            )
        log.append({"override_id": o["override_id"], "record_key": o["record_key"],
                    "row_number": int(o["row_number"]), "action": o["action"], "field": field,
                    "status": status})  # fmt: skip
    return log


def _table(con, name: str, rows: list[dict], columns: list[str]) -> None:
    frame = pd.DataFrame(rows, columns=columns)
    con.register("_frame", frame)
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _frame")
    con.unregister("_frame")


def parse_hits(
    hits: list[dict],
    portal: dict[str, set[tuple[str, str]]] | None = None,
    *,
    operators: tuple[str, ...] = (),
    overrides: list[dict] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Parse every hit and apply the review overrides; return (rows, override log). Pure."""
    portal = portal or {b: set() for b in BRANDS}
    parses = [
        parse_license_name(h["businessname_raw"], h["brand"], is_logan=bool(h["is_logan"]),
                           address=h["address_raw"], city=h["city_raw"], operators=operators)
        for h in hits
    ]  # fmt: skip
    mark_repeated_franchisees(parses, [h["address_raw"] for h in hits], [h["brand"] for h in hits])
    full = []
    for h, p in zip(hits, parses, strict=True):
        full.append({
            "snapshot_id": h["snapshot_id"], "row_number": h["row_number"], "brand": h["brand"],
            "record_key": record_key(h["brand"], h["businessname_raw"], h["address_raw"]),
            "name_raw": h["businessname_raw"], "dba_raw": h["dbaname_raw"],
            "name_norm": norm_text(h["businessname_raw"]), "dba_norm": norm_text(h["dbaname_raw"]),
            "address_raw": h["address_raw"], "city_raw": h["city_raw"], "zip_raw": h["zip_raw"],
            **norm_address(h["address_raw"], h["zip_raw"]), "is_logan": bool(h["is_logan"]),
            "in_portal_set": (h["businessname_raw"], h["address_raw"]) in portal[h["brand"]],
            **{f: p[f] for f in FIELDS}, **{f: None for f in REVIEW_FIELDS},
            "has_franchisee_label": p["franchisee"] is not None, "franchisee": p["franchisee"],
            "unclassified": "; ".join(p["unclassified"]) or None,
            "parse_rules": ",".join(dict.fromkeys(p["rules"])) or None,
        })  # fmt: skip
    return full, apply_overrides(full, overrides or [])


def build_license_norm(
    con,
    hits: list[dict],
    portal: dict[str, set[tuple[str, str]]],
    *,
    operators: tuple[str, ...] = (),
    overrides: list[dict] | None = None,
) -> list[dict]:
    """Parse every hit, apply overrides, write the staging and restricted tables, return rows."""
    full, log = parse_hits(hits, portal, operators=operators, overrides=overrides)
    stg_cols = [c for c in full[0] if c != "franchisee"] if full else []
    _table(con, "stg_license_norm", [{c: r[c] for c in stg_cols} for r in full], stg_cols)
    rst = [{"snapshot_id": r["snapshot_id"], "row_number": r["row_number"], "brand": r["brand"],
            "franchisee_label": r["franchisee"]} for r in full if r["franchisee"]]  # fmt: skip
    _table(con, "rst_license_franchisee", rst,
           ["snapshot_id", "row_number", "brand", "franchisee_label"])  # fmt: skip
    _table(con, "ovr_license_parse_applied", log,
           ["override_id", "record_key", "row_number", "action", "field", "status"])  # fmt: skip
    return full


def franchisee_labels(con) -> list[str]:
    """[D42] Every franchisee label among the substring hits, from the parser and the overrides.

    Report writers mask these in anything committed, even before the normalize step has run.
    """
    cur = con.execute("SELECT * FROM audit_license_hits")
    cols = [d[0] for d in cur.description]
    hits = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
    full, _ = parse_hits(hits, operators=load_aliases().operator_patterns(),
                         overrides=load_overrides())  # fmt: skip
    return sorted({r["franchisee"] for r in full if r["franchisee"]}, key=len, reverse=True)


def mask_all(text: str, labels: list[str]) -> str:
    """Mask every known franchisee label in a piece of report text [D42]."""
    for label in labels:
        text = mask_franchisee(text, label)
    return mask_entities(text)


def run_normalize(cfg, con, run_id: str, args=None, *, report_dir: Path | None = None,
                  review_dir: Path | None = None) -> dict:  # fmt: skip
    tables = {
        r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    }
    if "audit_license_hits" not in tables:
        raise RuntimeError("normalize needs audit_license_hits; run audit --steps license first")
    cur = con.execute("SELECT * FROM audit_license_hits ORDER BY brand, row_number")
    cols = [d[0] for d in cur.description]
    hits = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
    full = build_license_norm(con, hits, portal_keys(con),
                              operators=load_aliases().operator_patterns(),
                              overrides=load_overrides())  # fmt: skip
    register_udfs(con)
    checks = run_sql_file(con, SQL, {})
    for c in checks:
        if not c.passed:
            add_exception(con, "normalize", "error", f"check {c.name} failed", source="S01")
    summary = summarize(full)
    for mid, value, unit in (
        ("inv_license_rows", summary["rows"], "license rows"),
        ("inv_license_rows_outside_portal", summary["outside_portal"], "license rows"),
        ("inv_parse_unclassified", summary["unclassified"], "license rows"),
        ("inv_parse_hosts", summary["hosts"], "license rows"),
        ("inv_parse_franchisee_labels", summary["franchisee"], "license rows"),
    ):
        add_metric(con, mid, value, run_id=run_id, unit=unit, universe="S01 substring set",
                   query="coffee.identity.license_parse")  # fmt: skip
    cur = con.execute("SELECT * FROM ovr_license_parse_applied ORDER BY override_id")
    ocols = [d[0] for d in cur.description]
    olog = [dict(zip(ocols, r, strict=True)) for r in cur.fetchall()]
    summary["overrides"] = {s: sum(o["status"] == s for o in olog) for s in
                            ("applied", "confirmed", "mismatch", "not_found")}  # fmt: skip
    write_outputs(full, summary, run_id, checks, report_dir or ROOT / "reports",
                  review_dir or ROOT / "data" / "interim" / "review", olog)  # fmt: skip
    failed = [c.name for c in checks if not c.passed]
    print(f"normalize: {summary['rows']} rows parsed ({summary['by_brand']}); "
          f"{summary['unclassified']} unclassified; checks failed: {failed or 'none'} "
          "-> reports/02_license_parse.md")  # fmt: skip
    return {"summary": summary, "checks": [(c.name, c.passed) for c in checks]}


def summarize(full: list[dict]) -> dict:
    by_brand = {b: sum(r["brand"] == b for r in full) for b in BRANDS}
    return {
        "rows": len(full),
        "by_brand": by_brand,
        "in_portal": {b: sum(r["brand"] == b and r["in_portal_set"] for r in full) for b in BRANDS},
        "outside_portal": sum(not r["in_portal_set"] for r in full),
        "unclassified": sum(bool(r["unclassified"]) for r in full),
        "hosts": sum(bool(r["host"]) for r in full),
        "operators": sum(bool(r["operator"]) for r in full),
        "venue_names": sum(bool(r["venue_name"]) for r in full),
        "franchisee": sum(bool(r["franchisee"]) for r in full),
        "store_numbers": sum(bool(r["store_number"]) for r in full),
        "location_labels": sum(bool(r["location_label"]) for r in full),
        "logan_rows": sum(r["is_logan"] for r in full),
        "format_hints": sum(bool(r["format_hint"]) for r in full),
        "plain": sum(not r["parse_rules"] for r in full),
    }


def _attention(r: dict) -> str:
    reasons = []
    if r["unclassified"]:
        reasons.append("unclassified label")
    if r["franchisee"]:
        reasons.append("franchisee label")
    if r["host"]:
        reasons.append("host")
    if r["operator"]:
        reasons.append("operator")
    if r["venue_name"] or r["brand_outlet_rule"]:
        reasons.append("locator decides")
    if r["is_logan"]:
        reasons.append("Logan")
    if not r["in_portal_set"]:
        reasons.append("outside portal set")
    if r["format_hint"]:
        reasons.append("format")
    return "; ".join(reasons)


def write_outputs(
    full, summary, run_id, checks, report_dir: Path, review_dir: Path, olog=()
) -> None:
    cols = [
        "row_number",
        "brand",
        "name",
        "address_raw",
        "address_key_norm",
        "store_number",
        "host",
        "operator",
        "venue_name",
        "brand_outlet_rule",
        "location_label",
        "gate",
        "terminal",
        "terminal_area",
        "security_side",
        "format_hint",
        "franchisee",
        "unclassified",
        "in_portal_set",
        "parse_rules",
        "check",
    ]
    masked, unmasked = [], []
    for r in full:
        base = {c: r.get(c) for c in cols}
        base["check"] = _attention(r)
        unmasked.append({**base, "name": r["name_raw"]})
        masked.append({**base, "name": mask_franchisee(r["name_raw"], r["franchisee"]),
                       "franchisee": "[restricted]" if r["franchisee"] else None})  # fmt: skip
    review_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    for path, rows in ((review_dir / "02_license_parse_full.csv", unmasked),
                       (report_dir / "02_license_parse.csv", masked)):  # fmt: skip
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def cell(v):
        if v is None or v == "":
            return ""
        if isinstance(v, bool):
            return "yes" if v else "no"
        return str(v).replace("|", "\\|")

    s = summary
    lines = [
        "# Phase 2 task 2: license name and address parse (review 2 applied)",
        "",
        f"Run `{run_id}`. Input: the S01 substring set from the Phase 1 snapshot, "
        f"{s['rows']} rows ({s['by_brand']['Dunkin']} Dunkin’, {s['by_brand']['Starbucks']} "
        "Starbucks). Raw strings are kept unchanged in `stg_license_norm`; this file shows the "
        "parse beside them. Franchisee labels are masked here and stored only in restricted "
        "staging; the unmasked review copy is local, at `data/interim/review/"
        "02_license_parse_full.csv`.",
        "",
        "## Summary",
        "",
        "| Measure | Rows |",
        "| --- | ---: |",
        f"| In the portal prefix-search set | {s['in_portal']['Dunkin']} Dunkin’ / "
        f"{s['in_portal']['Starbucks']} Starbucks |",
        f"| Only in the substring set | {s['outside_portal']} |",
        f"| Plain brand name, nothing to parse | {s['plain']} |",
        f"| Store number | {s['store_numbers']} |",
        f"| Host | {s['hosts']} |",
        f"| Operator, never a host [D43] | {s['operators']} |",
        f"| Café name; the brand locator decides [D43] | {s['venue_names']} |",
        f"| Location label (matches the address or city) | {s['location_labels']} |",
        f"| Franchisee label (restricted) | {s['franchisee']} |",
        f"| Format hint | {s['format_hints']} |",
        f"| Logan rows (gate, terminal, security side parsed where named) | {s['logan_rows']} |",
        f"| Unclassified label | {s['unclassified']} |",
        f"| Review overrides applied / confirmed / mismatched / not found | "
        f"{s['overrides']['applied']} / {s['overrides']['confirmed']} / "
        f"{s['overrides']['mismatch']} / {s['overrides']['not_found']} |",
        "",
        "Address keys carry the street type when the record gives one, and the ZIP, so two "
        "streets with one base name (Dorchester St, Dorchester Ave) never share a key. The "
        "base key without type or ZIP is used only to pair candidates.",
        "",
        "## Flagged rows (after review 2)",
        "",
        "| Row | Brand | Name (masked) | Address | Parse | Why |",
        "| ---: | --- | --- | --- | --- | --- |",
    ]
    for r in masked:
        if not r["check"]:
            continue
        parse = "; ".join(f"{k}={r[k]}" for k in ("store_number", "host", "operator",
                          "venue_name", "brand_outlet_rule", "location_label", "gate",
                          "terminal", "terminal_area", "security_side", "format_hint",
                          "franchisee", "unclassified") if r[k])  # fmt: skip
        lines.append(
            f"| {r['row_number']} | {r['brand']} | {cell(r['name'])} | "
            f"{cell(r['address_raw'])} | {cell(parse)} | {cell(r['check'])} |"
        )
    lines += [
        "",
        "## Review overrides (config/overrides/license\\_parse.csv)",
        "",
        "| Override | Row | Action | Field | Status |",
        "| --- | ---: | --- | --- | --- |",
        *[
            f"| {o['override_id']} | {o['row_number']} | {o['action']} | {o['field']} | "
            f"{o['status']} |"
            for o in olog
        ],
        "",
        "## Reconciliation checks (sql/02\\_identity.sql, part 1)",
        "",
        *[f"- {c.name}: {'passed' if c.passed else 'FAILED'}" for c in checks],
        "",
        "Every row, including the plain ones, is in `reports/02_license_parse.csv`.",
    ]
    (report_dir / "02_license_parse.md").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                                    newline="\n")  # fmt: skip
