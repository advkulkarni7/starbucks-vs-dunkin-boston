"""Phase 1 audit runner: dispatches the steps of ``python -m coffee audit``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from coffee import ROOT

STEPS = ("acquire", "license", "controls", "vintage", "feasibility")


def parse_steps(value: str) -> list[str]:
    if value == "all":
        return list(STEPS)
    steps = [s.strip() for s in value.split(",") if s.strip()]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        raise SystemExit(f"unknown step(s): {', '.join(unknown)}; choose from {', '.join(STEPS)}")
    return steps


def parse_manual(values: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for value in values:
        source_id, _, path = value.partition("=")
        if not path or not Path(path).exists():
            raise SystemExit(f"--manual-file needs SOURCE_ID=PATH to an existing file: {value}")
        out[source_id.strip()] = Path(path)
    return out


def write_run_log(run_id: str, step: str, payload: dict) -> Path:
    path = ROOT / "reports" / "runs" / f"{run_id}_{step}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, default=str) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def run(args) -> int:
    from coffee.config import load_config
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"config not found: {config_path}", file=sys.stderr)
        return 1
    steps = parse_steps(args.steps)
    cfg = load_config(config_path)
    run_id = new_run_id()
    print(
        f"audit {run_id}: config {config_path} (version {cfg.version}, "
        f"{len(cfg.sources)} sources); steps {', '.join(steps)}"
    )
    con = connect(ROOT / cfg.project["database"])
    ensure_tables(con)
    status = 0
    for step in steps:
        if step == "acquire":
            from coffee.acquire import run_acquire

            ids = [s.strip() for s in args.sources.split(",")] if args.sources else None
            outcomes = run_acquire(
                cfg,
                con,
                run_id=run_id,
                ids=ids,
                offline=args.offline,
                manual=parse_manual(args.manual_file),
            )
            write_run_log(run_id, "acquire", {"run_id": run_id, "outcomes": outcomes})
            if any(v.startswith(("rejected", "error", "missing")) for v in outcomes.values()):
                status = 3
        elif step == "license":
            from coffee.license_audit import run_license_audit

            result = run_license_audit(cfg, con, run_id, offline=args.offline)
            failed = [n for n, ok in result["checks"] if not ok]
            print(
                f"license audit: {result['summary']['Dunkin']['matched_rows']} Dunkin', "
                f"{result['summary']['Starbucks']['matched_rows']} Starbucks, "
                f"{result['summary']['Both']['missing_both']} missing both coordinates; "
                f"checks failed: {failed or 'none'} -> reports/01_license_audit.md"
            )
            write_run_log(
                run_id,
                "license",
                {
                    "run_id": run_id,
                    "checks": result["checks"],
                    "summary": result["summary"],
                    "rows": result["rows"],
                },
            )
            status = status or (4 if failed else 0)
        elif step == "controls":
            from coffee.controls import run_controls

            result = run_controls(cfg, con, run_id)
            failed = [n for n, ok in result["checks"] if not ok]
            print(
                f"controls: Boston POP20 {result['residents']['pop20']:,} "
                f"(control {result['residents']['control_pop20']:,}); MA jobs "
                f"{result['jobs']['ma_total']:,}, Boston origin jobs "
                f"{result['origin_total']['jobs']:,} in {result['origin_total']['blocks']:,} "
                f"blocks; checks failed: {failed or 'none'} -> reports/01_controls.md"
            )
            write_run_log(
                run_id,
                "controls",
                {
                    "run_id": run_id,
                    "checks": result["checks"],
                    "residents": result["residents"],
                    "jobs": result["jobs"],
                    "origins": result["origin_total"],
                },
            )
            status = status or (4 if failed else 0)
        elif step == "feasibility":
            from coffee.feasibility import run_feasibility

            result = run_feasibility(cfg, con, run_id, offline=args.offline)
            failed = [n for n, ok in result["checks"] if not ok]
            print(
                f"feasibility: survival {result['rec']['survival']}, foot traffic "
                f"{result['rec']['foot_traffic']}, population {result['rec']['population']}; "
                f"checks failed: {failed or 'none'} -> reports/01_ml_feasibility.md"
            )
            write_run_log(
                run_id,
                "feasibility",
                {
                    "run_id": run_id,
                    "rec": result["rec"],
                    "ped": result["ped"],
                    "checks": result["checks"],
                    "survival": result["survival"],
                },
            )
            status = status or (4 if failed else 0)
        elif step == "vintage":
            from coffee.vintage import run_vintage

            rows = run_vintage(cfg, con, run_id)
            loaded = sum(r["status"].startswith("loaded") for r in rows)
            print(
                f"vintage matrix: {len(rows)} sources, {loaded} loaded "
                "-> reports/01_vintage_matrix.md"
            )
        else:
            print(f"step '{step}' is not built yet in this task.")
    con.close()
    return status
