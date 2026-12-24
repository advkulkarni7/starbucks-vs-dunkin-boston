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
    "parcels": 5,
    "match": 5,
    "decisions": 6,
    "logan": 6,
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


def _parcels(cfg, con, run_id, args):
    from coffee.identity.parcels import run_parcels

    return run_parcels(cfg, con, run_id, args)


def _decisions(cfg, con, run_id, args):
    from coffee.identity import decisions, training

    # labels as the field files stand now (a relabel needs no retrain to be the decision)
    labels, problems = training.load_labels(con)
    if problems:
        print(f"decisions: label problems: {problems}")
    out = decisions.run_decisions(cfg, con, run_id, args)
    order = {
        r[0]: r[1]
        for r in con.execute(
            "SELECT pair_id, match_probability FROM idn_pair_score "
            "WHERE model = 'logistic_regression_v1'"
        ).fetchall()
    }
    review6 = decisions.ROOT_FIELD / "review6_uncertain_band.csv"
    n = decisions.write_review6(con, review6, order)
    print(f"decisions: review 6 file: {n} lines -> field/review6_uncertain_band.csv")
    out = {**out, "review6_lines": n}
    if n == 0:  # review 6 carries the user's labels: queue D48 lines, build the blind audit
        queue = decisions.ROOT_FIELD / "short_locator_queue.csv"
        out["short_locator_queue_lines"] = decisions.write_locator_queue(con, review6, queue)
        audit = decisions.build_blind_audit(
            con,
            decisions.ROOT_FIELD / "review11_blind_audit.csv",
            decisions.ROOT / "data" / "interim" / "review" / "review11_blind_audit_key.csv",
        )
        out["blind_audit"] = {k: audit.get(k) for k in ("lines", "key_sha256", "draw_unchanged")}
        if audit["lines"]:
            report = decisions.ROOT / "reports" / "02_review6.md"
            decisions.write_review6_report(con, review6, queue, audit, report)
        if audit.get("kept"):  # the audit is labeled: score it against the key
            key = decisions.ROOT / "data" / "interim" / "review" / "review11_blind_audit_key.csv"
            scored = decisions.score_blind_audit(
                decisions.ROOT_FIELD / "review11_blind_audit.csv", key
            )
            decisions.write_audit_report(
                con, scored, audit["key_sha256"], decisions.ROOT / "reports" / "02_blind_audit.md"
            )
            out["blind_audit"]["agreement"] = scored["groups"]
    return out


def _logan(cfg, con, run_id, args):
    from coffee.identity.logan import run_logan

    return run_logan(cfg, con, run_id, args)


def _resolve(cfg, con, run_id, args):
    from coffee.identity.resolve import run_resolve

    return run_resolve(cfg, con, run_id, args)


def _entrances(cfg, con, run_id, args):
    from coffee.identity.entrances import run_entrances

    return run_entrances(cfg, con, run_id, args)


def _cases(cfg, con, run_id, args):
    from coffee.identity.resolve import check_calls

    return check_calls(con)


def _competitors(cfg, con, run_id, args):
    from coffee.competitors import run_competitors

    return run_competitors(cfg, con, run_id, args)


def _history(cfg, con, run_id, args):
    from coffee.history import run_history

    return run_history(cfg, con, run_id, args)


def _qa(cfg, con, run_id, args):
    from coffee.qa import run_qa

    return run_qa(cfg, con, run_id, args)


# step -> callable(cfg, con, run_id, args) returning a JSON-serializable run log payload
BUILT: dict[str, Callable] = {
    "normalize": _normalize,
    "evidence": _evidence,
    "locators": _locators,
    "geography": _geography,
    "pairs": _pairs,
    "parcels": _parcels,
    "decisions": _decisions,
    "logan": _logan,
    "resolve": _resolve,
    "cases": _cases,
    "entrances": _entrances,
    "competitors": _competitors,
    "history": _history,
    "qa": _qa,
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
