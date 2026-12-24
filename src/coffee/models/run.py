"""``python -m coffee models --steps population,foot_traffic,matching_margin`` (Phase 4B, 4C; D70)."""

from __future__ import annotations

import json
import sys


def main(args) -> int:
    from coffee.audit import write_run_log
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = ["population", "foot_traffic"] if args.steps == "all" else args.steps.split(",")
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    print(f"models {run_id}: steps {', '.join(steps)}")
    for step in steps:
        if step == "population":
            from coffee.models.population import run
        elif step == "foot_traffic":
            from coffee.models.foot_traffic import run
        elif step == "matching_margin":  # [D70] Phase 2 is not rerun; the margin uses the frozen test set

            def run(con, run_id):
                from coffee.identity import training

                res = training.margin(con)
                training.patch_card(res)
                return res
        else:
            print(f"unknown step {step}", file=sys.stderr)
            return 2
        try:
            payload = run(con, run_id)
        except Exception as exc:
            write_run_log(run_id, f"models_{step}", {"run_id": run_id, "status": "failed",
                                                    "error": repr(exc)})  # fmt: skip
            raise
        write_run_log(run_id, f"models_{step}", json.loads(json.dumps(
            {"run_id": run_id, **payload}, default=str)))  # fmt: skip
        print(f"models {step}: {json.dumps(payload, default=str)[:800]}")
    return 0
