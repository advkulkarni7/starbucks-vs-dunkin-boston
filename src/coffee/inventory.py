"""Phase 2: ``python -m coffee inventory`` runs the store-inventory steps in plan order.

Each step is registered in BUILT when its task lands. ``--steps all`` runs every built step and
lists the ones still to come; asking for an unbuilt step by name exits with status 2.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

# step -> the Phase 2 task (docs/phase-2-task-plan.md) that builds it, in run order
STEPS: dict[str, int] = {
    "normalize": 2,
    "evidence": 3,
    "locators": 3,
    "geography": 4,
    "pairs": 5,
    "match": 5,
    "resolve": 6,
    "cases": 7,
    "entrances": 8,
    "competitors": 9,
    "history": 10,
    "qa": 11,
}


def _normalize(cfg, con, run_id, args):
    from coffee.identity.license_parse import run_normalize

    return run_normalize(cfg, con, run_id, args)


def _evidence(cfg, con, run_id, args):
    from coffee.identity.evidence import run_evidence

    return run_evidence(cfg, con, run_id, args)


def _locators(cfg, con, run_id, args):
    from coffee.identity.locators import import_locators

    return import_locators(cfg, con, run_id, args)


def _geography(cfg, con, run_id, args):
    from coffee.identity.geography import run_geography

    return run_geography(cfg, con, run_id, args)


def _pairs(cfg, con, run_id, args):
    from coffee.identity.pairs import run_pairs

    return run_pairs(cfg, con, run_id, args)


def _match(cfg, con, run_id, args):
    from coffee.identity.matching import run_match

    return run_match(cfg, con, run_id, args)


# step -> callable(cfg, con, run_id, args) returning a JSON-serializable run log payload
BUILT: dict[str, Callable] = {
    "normalize": _normalize,
    "evidence": _evidence,
    "locators": _locators,
    "geography": _geography,
    "pairs": _pairs,
    "match": _match,
}


def parse_steps(value: str) -> list[str]:
    if value == "all":
        return [s for s in STEPS if s in BUILT]
    steps = [s.strip() for s in value.split(",") if s.strip()]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        raise SystemExit(f"unknown step(s): {', '.join(unknown)}; choose from {', '.join(STEPS)}")
    return steps


def run(args) -> int:
    from coffee.audit import write_run_log
    from coffee.config import load_config
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = parse_steps(args.steps)
    pending = [s for s in STEPS if s not in BUILT]
    if args.steps == "all" and pending:
        print(f"inventory: steps not built yet: {', '.join(pending)}")
    unbuilt = [s for s in steps if s not in BUILT]
    if unbuilt:
        for step in unbuilt:
            print(
                f"inventory step '{step}' is built in Phase 2 task {STEPS[step]}; "
                "not available yet.",
                file=sys.stderr,
            )
        return 2
    cfg = load_config(args.config)
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    print(f"inventory {run_id}: steps {', '.join(steps) or 'none'}")
    for step in steps:
        try:
            payload = BUILT[step](cfg, con, run_id, args)
        except Exception as exc:  # a failed step still leaves a run log for its metric rows
            write_run_log(
                run_id,
                f"inventory_{step}",
                {"run_id": run_id, "status": "failed", "error": repr(exc)},
            )
            raise
        write_run_log(run_id, f"inventory_{step}", {"run_id": run_id, **payload})
    return 0
