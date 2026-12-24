"""Phase 2 task 3, review 3: ``inventory --steps locators`` imports the locator checks.

Each filled line of field/review3_locator_checklist.csv becomes one dated observation in
obs_locator (source S03 for Dunkin', S04 for Starbucks). A blank ``locator_listed`` means "not
checked", never "no". The filled file is copied unchanged to data/raw/S03 and data/raw/S04 with a
manifest row (method manual), so the observations trace back to the exact file.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import shutil
from pathlib import Path

import pandas as pd

from coffee import ROOT
from coffee.governance import add_exception, add_manifest_row, add_metric, now_utc

CHECKLIST = ROOT / "field" / "review3_locator_checklist.csv"
USER_COLS = ["locator_listed", "locator_store_number", "locator_address", "checked_date", "notes"]
ANSWERS = {"yes", "no", "unsure"}
OBS_COLS = [
    "observation_id",
    "source_id",
    "check_id",
    "priority",
    "brand",
    "kind",
    "license_row",
    "evidence",
    "listed",
    "locator_store_number",
    "locator_address",
    "checked_date",
    "notes",
    "run_id",
]


def read_checklist(path: Path = CHECKLIST) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def has_fills(rows: list[dict]) -> bool:
    return any((r.get(c) or "").strip() for r in rows for c in USER_COLS)


def validate(rows: list[dict], today: dt.date | None = None) -> tuple[list[dict], list[str]]:
    """Return (observations, problems). Lines with a problem are left out and reported."""
    today = today or dt.date.today()
    obs, problems = [], []
    for r in rows:
        listed = (r.get("locator_listed") or "").strip().lower()
        filled = any((r.get(c) or "").strip() for c in USER_COLS)
        if not listed:
            if filled:
                problems.append(f"{r['check_id']}: details filled but locator_listed is blank")
            continue  # blank = not checked
        if listed not in ANSWERS:
            problems.append(f"{r['check_id']}: locator_listed '{listed}' is not yes, no or unsure")
            continue
        try:
            checked = dt.date.fromisoformat((r.get("checked_date") or "").strip())
        except ValueError:
            problems.append(f"{r['check_id']}: checked_date missing or not YYYY-MM-DD")
            continue
        if checked > today:
            problems.append(f"{r['check_id']}: checked_date {checked} is in the future")
            continue
        obs.append(
            {
                "observation_id": f"{r['source_id']}:review3:{r['check_id']}",
                "source_id": r["source_id"],
                "check_id": r["check_id"],
                "priority": int(r["priority"]),
                "brand": r["brand"],
                "kind": r["kind"],
                "license_row": int(r["license_row"]) if r["license_row"] else None,
                "evidence": r["evidence"] or None,
                "listed": listed,
                "locator_store_number": (r["locator_store_number"] or "").strip() or None,
                "locator_address": (r["locator_address"] or "").strip() or None,
                "checked_date": checked,
                "notes": (r["notes"] or "").strip() or None,
            }
        )
    return obs, problems


def import_locators(
    cfg,
    con,
    run_id: str,
    args=None,
    *,
    path: Path = CHECKLIST,
    raw_root: Path | None = None,
    report_dir: Path | None = None,
) -> dict:
    rows = read_checklist(path)
    report = (report_dir or ROOT / "reports") / "02_locator_checks.md"
    modified = dt.datetime.fromtimestamp(Path(path).stat().st_mtime).isoformat(timespec="seconds")
    if not has_fills(rows):
        add_exception(
            con,
            "locators",
            "warning",
            f"{Path(path).name} has no filled lines (file last written {modified})",
            source="S03/S04",
        )
        _write_report(report, run_id, path, modified, rows, [], [], None)
        print(
            f"locators: no filled lines in {Path(path).name} (last written {modified}); "
            "nothing imported"
        )
        return {"filled": 0, "observations": 0, "problems": []}
    obs, problems = validate(rows)
    for o in obs:
        o["run_id"] = run_id
    data = Path(path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    raw_root = raw_root or ROOT / cfg.project["raw_dir"]
    for sid in ("S03", "S04"):
        target = raw_root / sid / run_id / Path(path).name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        dates = [o["checked_date"] for o in obs if o["source_id"] == sid]
        add_manifest_row(
            con,
            {
                "run_id": run_id,
                "source_id": sid,
                "label": "review3_locator_checklist",
                "source_date": max(dates).isoformat() if dates else None,
                "fetched_utc": now_utc(),
                "url": cfg.source(sid).access.model_extra.get("url"),
                "method": "manual",
                "path": target.relative_to(ROOT).as_posix()
                if target.is_relative_to(ROOT)
                else target.as_posix(),
                "sha256": sha,
                "bytes": len(data),
                "row_count": sum(r["source_id"] == sid for r in rows),
                "status": "accepted",
                "license_note": cfg.source(sid).license_note,
            },
        )
    frame = pd.DataFrame(obs, columns=OBS_COLS)
    con.register("_obs", frame)
    con.execute("CREATE OR REPLACE TABLE obs_locator AS SELECT * FROM _obs")
    con.unregister("_obs")
    for p in problems:
        add_exception(con, "locators", "warning", p, source="S03/S04")
    add_metric(
        con,
        "inv_locator_observations",
        len(obs),
        run_id=run_id,
        unit="checks",
        universe="review 3 checklist",
        query="coffee.identity.locators",
    )
    _write_report(report, run_id, path, modified, rows, obs, problems, sha)
    print(
        f"locators: {len(obs)} dated observations from {Path(path).name}; "
        f"{len(problems)} problem line(s) -> reports/02_locator_checks.md"
    )
    return {"filled": len(obs) + len(problems), "observations": len(obs), "problems": problems}


def _write_report(path: Path, run_id, src, modified, rows, obs, problems, sha) -> None:
    lines = [
        "# Phase 2 review 3: locator checks (S03, S04)",
        "",
        f"Run `{run_id}`. Input: `{Path(src).name}`, last written {modified}"
        + (f", SHA-256 `{sha[:16]}…`." if sha else "."),
        "A blank `locator_listed` means not checked, never “no”.",
        "",
    ]
    if not obs and not problems:
        lines += ["**No filled lines were found.** Nothing was imported.", ""]
    else:
        lines += [
            "| Priority | Lines | Yes | No | Unsure | Not checked |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for pri, label in (
            (1, "1 license rows"),
            (2, "2 evidence only, open"),
            (3, "3 evidence only, closed or unknown"),
        ):
            n = sum(int(r["priority"]) == pri for r in rows)
            got = [o for o in obs if o["priority"] == pri]
            counts = [sum(o["listed"] == a for o in got) for a in ("yes", "no", "unsure")]
            lines.append(
                f"| {label} | {n} | {counts[0]} | {counts[1]} | {counts[2]} | {n - len(got)} |"
            )
        if problems:
            lines += ["", "Lines left out (fix and save again):", "", *[f"- {p}" for p in problems]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
