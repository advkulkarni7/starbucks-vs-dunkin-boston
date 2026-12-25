"""Phase 6F: every public number traces to a metric ID [D51, D68].

For each public document: every result number in the body must appear in its "Number sources"
table, and every row of that table must match the newest `report_metric` value (same format, same
run). Settings and dated history sit in `<!-- settings -->` blocks and are skipped; identifiers
(K-…, O-…, D51, S12, P10) are not numbers. Every public extract row must name a metric family in
`report_metric` or a warehouse table. Run by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import re

import pandas as pd

from coffee import ROOT
from coffee.export.docs import FMT

DOCS = ["reports/06_memo.md", "docs/technical_appendix.md", "README.md"]
PRIVATE = ["private/resume_bullets.md"]  # [D79] checked when present; not in the public repository
NUM = re.compile(r"(?<![\w.\-/#`$:])\$?\d[\d,]*(?:\.\d+)?(?:%|M)?(?![\w/])")
SETTINGS = {"0", "1", "2", "3", "4", "5", "6", "7", "10", "15", "20", "60", "63", "80", "90", "96", "100", "150", "180", "400",
            "800", "2018", "2020", "2024", "2030", "10,000",
            "13", "18", "200", "4,000", "1,000", "5,000", "50%", "70%", "80%",
            "$2.41M"}  # fmt: skip  [D69, D70 settings; D38 benchmark]
ROW = re.compile(
    r"^\| (?P<shown>[^|]+) \| `(?P<mid>[^`]+)` \| (?P<fmt>\w+) \| (?P<label>[^|]+) \| `(?P<run>[^`]+)` \|$"
)


def _body_and_sources(text: str, readme: bool) -> tuple[str, list[dict]]:
    if readme:
        a, b = text.find("<!-- case-study:start -->"), text.find("<!-- case-study:end -->")
        text = text[a:b] if a >= 0 and b > a else ""
    rows = [m.groupdict() for m in (ROW.match(line.strip()) for line in text.splitlines()) if m]
    body = re.split(r"## Number sources|<details><summary>Number sources", text)[0]
    body = re.sub(r"<!-- settings -->.*?<!-- /settings -->", " ", body, flags=re.S)
    body = re.sub(r"`[^`]*`", " ", body)  # code spans: IDs, paths
    body = re.sub(r"\]\([^)]*\)", "]", body)  # link targets
    body = re.sub(r"\b\d+–\d+ s\b", " ", body)  # script timings
    body = re.sub(r"\b(View|Chapter|Phase|Step|Task)\s+\d+", " ", body)  # structure labels
    body = re.sub(r"^#.*$", " ", body, flags=re.M)  # headings
    return body, rows


def check_docs(vals: dict) -> dict:
    problems, counted = [], 0
    for rel in DOCS + [d for d in PRIVATE if (ROOT / d).exists()]:
        p = ROOT / rel
        if not p.exists():
            problems.append(f"{rel}: missing")
            continue
        body, rows = _body_and_sources(p.read_text(encoding="utf-8"), rel == "README.md")
        shown = {r["shown"].strip() for r in rows}
        for r in rows:
            v = vals.get(r["mid"])
            if v is None:
                problems.append(f"{rel}: {r['mid']} not in report_metric")
                continue
            exp = FMT[r["fmt"]](float(v["value"]))
            if exp != r["shown"].strip():
                problems.append(f"{rel}: {r['mid']} shows {r['shown'].strip()}, metric gives {exp}")
            if r["run"] != v["run_id"]:
                problems.append(f"{rel}: {r['mid']} cites run {r['run']}, newest is {v['run_id']}")
        for tok in NUM.findall(body):
            counted += 1
            t = tok.rstrip(",")
            if t in shown or t in SETTINGS or t.lstrip("+") in shown:
                continue
            problems.append(f"{rel}: untraced number {t}")
    return {"documents": len(DOCS) + sum((ROOT / d).exists() for d in PRIVATE), "numbers_checked": counted,
            "problems": problems}


def check_extracts(con) -> dict:
    fams = [r[0] for r in con.execute("SELECT DISTINCT metric_id FROM report_metric").fetchall()]
    tables = {
        r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    }
    problems, files = [], 0
    for p in sorted((ROOT / "public_data").glob("*.csv")):
        files += 1
        df = pd.read_csv(p, usecols=lambda c: c in ("metric_id", "label"))
        if "metric_id" not in df or df["metric_id"].isna().any():
            problems.append(f"{p.name}: rows without metric_id")
            continue
        if "label" not in df or df["label"].isna().any():
            problems.append(f"{p.name}: rows without label")
        for mid in df["metric_id"].unique():
            if mid not in tables and not any(f.startswith(mid) for f in fams):
                problems.append(f"{p.name}: metric family {mid} not found")
    return {"files": files, "problems": problems}
