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
from coffee.identity.normalize import (
    address_key,
    mark_repeated_franchisees,
    mask_franchisee,
    norm_address,
    norm_text,
    parse_license_name,
)
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "02_identity.sql"
FIELDS = ("store_number", "gate", "terminal", "terminal_area", "security_side", "format_hint",
          "host", "location_label")  # fmt: skip
BRANDS = ("Dunkin", "Starbucks")


def _sql_norm_text(text: str | None) -> str | None:
    return None if text is None else norm_text(text)  # NULL stays NULL in SQL, never ''


def register_udfs(con) -> None:
    """norm_text(VARCHAR) and address_key(VARCHAR) for SQL, the same rules as Python."""
    for name, fn in (("norm_text", _sql_norm_text), ("address_key", address_key)):
        with contextlib.suppress(Exception):  # not registered yet
            con.remove_function(name)
        con.create_function(name, fn, ["VARCHAR"], "VARCHAR", null_handling="special")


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


def build_license_norm(
    con, hits: list[dict], portal: dict[str, set[tuple[str, str]]]
) -> list[dict]:
    """Parse every hit, write stg_license_norm and rst_license_franchisee, return full rows."""
    parses = [
        parse_license_name(h["businessname_raw"], h["brand"], is_logan=bool(h["is_logan"]),
                           address=h["address_raw"], city=h["city_raw"])
        for h in hits
    ]  # fmt: skip
    mark_repeated_franchisees(parses, [h["address_raw"] for h in hits], [h["brand"] for h in hits])
    full, stg, rst = [], [], []
    for h, p in zip(hits, parses, strict=True):
        addr = norm_address(h["address_raw"])
        row = {
            "snapshot_id": h["snapshot_id"], "row_number": h["row_number"], "brand": h["brand"],
            "name_raw": h["businessname_raw"], "dba_raw": h["dbaname_raw"],
            "name_norm": norm_text(h["businessname_raw"]), "dba_norm": norm_text(h["dbaname_raw"]),
            "address_raw": h["address_raw"], "city_raw": h["city_raw"], "zip_raw": h["zip_raw"],
            **addr, "is_logan": bool(h["is_logan"]),
            "in_portal_set": (h["businessname_raw"], h["address_raw"]) in portal[h["brand"]],
            **{f: p[f] for f in FIELDS},
            "has_franchisee_label": p["franchisee"] is not None,
            "unclassified": "; ".join(p["unclassified"]) or None,
            "parse_rules": ",".join(dict.fromkeys(p["rules"])) or None,
        }  # fmt: skip
        stg.append(row)
        full.append({**row, "franchisee": p["franchisee"]})
        if p["franchisee"]:
            rst.append({"snapshot_id": h["snapshot_id"], "row_number": h["row_number"],
                        "brand": h["brand"], "franchisee_label": p["franchisee"]})  # fmt: skip
    frame = pd.DataFrame(stg)
    con.register("_stg_license_norm", frame)
    con.execute("CREATE OR REPLACE TABLE stg_license_norm AS SELECT * FROM _stg_license_norm")
    con.unregister("_stg_license_norm")
    rst_frame = pd.DataFrame(
        rst, columns=["snapshot_id", "row_number", "brand", "franchisee_label"]
    )
    con.register("_rst", rst_frame)
    con.execute("CREATE OR REPLACE TABLE rst_license_franchisee AS SELECT * FROM _rst")
    con.unregister("_rst")
    return full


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
    full = build_license_norm(con, hits, portal_keys(con))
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
    write_outputs(full, summary, run_id, checks, report_dir or ROOT / "reports",
                  review_dir or ROOT / "data" / "interim" / "review")  # fmt: skip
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
    if r["is_logan"]:
        reasons.append("Logan")
    if not r["in_portal_set"]:
        reasons.append("outside portal set")
    if r["format_hint"]:
        reasons.append("format")
    return "; ".join(reasons)


def write_outputs(full, summary, run_id, checks, report_dir: Path, review_dir: Path) -> None:
    cols = [
        "row_number",
        "brand",
        "name",
        "address_raw",
        "address_key_norm",
        "store_number",
        "host",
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
        "# Phase 2 task 2: license name and address parse (review 2)",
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
        f"| Location label (matches the address or city) | {s['location_labels']} |",
        f"| Franchisee label (restricted) | {s['franchisee']} |",
        f"| Format hint | {s['format_hints']} |",
        f"| Logan rows (gate, terminal, security side parsed where named) | {s['logan_rows']} |",
        f"| **Unclassified label: your call** | **{s['unclassified']}** |",
        "",
        "## Rows that need your check",
        "",
        "| Row | Brand | Name (masked) | Address | Parse | Why |",
        "| ---: | --- | --- | --- | --- | --- |",
    ]
    for r in masked:
        if not r["check"]:
            continue
        parse = "; ".join(f"{k}={r[k]}" for k in ("store_number", "host", "location_label",
                          "gate", "terminal", "terminal_area", "security_side", "format_hint",
                          "franchisee", "unclassified") if r[k])  # fmt: skip
        lines.append(
            f"| {r['row_number']} | {r['brand']} | {cell(r['name'])} | "
            f"{cell(r['address_raw'])} | {cell(parse)} | {cell(r['check'])} |"
        )
    lines += [
        "",
        "## Reconciliation checks (sql/02\\_identity.sql, part 1)",
        "",
        *[f"- {c.name}: {'passed' if c.passed else 'FAILED'}" for c in checks],
        "",
        "Every row, including the plain ones, is in `reports/02_license_parse.csv`.",
    ]
    (report_dir / "02_license_parse.md").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                                    newline="\n")  # fmt: skip
