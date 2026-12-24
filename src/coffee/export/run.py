"""``python -m coffee export``: Phase 6 [D51, D68].

Steps: metrics (register the Phase 2-5 headline numbers), extracts (public_data/ and the data
dictionary), charts (static previews), excel (SQL, Python and Excel cross-checks), docs (memo,
README case study, resume bullets, walkthrough script, technical appendix), site (the static web
dashboard, D71), video (the captioned walkthrough, D71), trace (every public
number traces to a metric), scrub (public-release checks) and report (reports/06_export.md).
Every call is decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import json
import sys

from coffee import ROOT

STEPS = ["metrics", "extracts", "charts", "excel", "docs", "site", "tableau", "video", "trace", "scrub", "report"]
STATE: dict = {}


def step_metrics(con, run_id):
    from coffee.export.metrics import register

    return register(con, run_id)


def step_extracts(con, run_id):
    from coffee.export.extracts import build

    return {k: v["rows"] for k, v in build(con).items()}


def step_charts(con, run_id):
    from coffee.export.charts import build
    from coffee.export.metrics import latest_values

    return build(con, latest_values(con))


def step_excel(con, run_id):
    from coffee.export.excel import run

    return run(con)


def step_docs(con, run_id):
    from coffee.export.docs import write_all
    from coffee.export.metrics import latest_values

    return write_all(con, latest_values(con))


def step_site(con, run_id):
    from coffee.export.site import write

    return write()


def step_tableau(con, run_id):
    from coffee.export.tableau import write

    return write()


def step_video(con, run_id):
    from coffee.export.video import render

    return render()


def step_trace(con, run_id):
    from coffee.export.metrics import latest_values
    from coffee.export.trace import check_docs, check_extracts

    res = {"docs": check_docs(latest_values(con)), "extracts": check_extracts(con)}
    res["pass"] = not (res["docs"]["problems"] or res["extracts"]["problems"])
    return res


def step_scrub(con, run_id):
    from coffee.export.scrub import run

    return run(con)


def step_report(con, run_id):
    from coffee.export.report import write

    return write(run_id, STATE)


FNS = {"metrics": step_metrics, "extracts": step_extracts, "charts": step_charts, "excel": step_excel,
       "docs": step_docs, "site": step_site, "tableau": step_tableau, "video": step_video, "trace": step_trace, "scrub": step_scrub, "report": step_report}  # fmt: skip


def main(args) -> int:
    from coffee.audit import write_run_log
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = STEPS if args.steps == "all" else args.steps.split(",")
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    print(f"export {run_id}: steps {', '.join(steps)}")
    for step in steps:
        if step not in FNS:
            print(f"step {step} is not built", file=sys.stderr)
            return 2
        try:
            payload = FNS[step](con, run_id)
        except Exception as exc:
            write_run_log(
                run_id, f"export_{step}", {"run_id": run_id, "status": "failed", "error": repr(exc)}
            )
            raise
        STATE[step] = payload
        write_run_log(
            run_id,
            f"export_{step}",
            json.loads(json.dumps({"run_id": run_id, **payload}, default=str)),
        )
        print(f"export {step}: {json.dumps(payload, default=str)[:600]}")
    return 0


__all__ = ["main", "ROOT"]
