"""Phase 5 steps beyond 5A."""

from __future__ import annotations


def survival(con, run_id: str) -> dict:
    from coffee.scenarios.survival import run

    return run(con, run_id)


def suitability(con, run_id: str) -> dict:
    from coffee.scenarios.suitability import run

    return run(con, run_id)


def sales(con, run_id: str) -> dict:
    from coffee.scenarios.sales import run

    return run(con, run_id)


def corridors(con, run_id: str) -> dict:
    from coffee.scenarios.corridors import run

    return run(con, run_id)


def optimize(con, run_id: str) -> dict:
    from coffee.scenarios.optimize import run

    return run(con, run_id)


def hours(con, run_id: str) -> dict:
    from coffee.scenarios.hours import run

    return run(con, run_id)


def field(con, run_id: str) -> dict:
    from coffee.scenarios.field import run

    return run(con, run_id)


def assemble(con, run_id: str) -> dict:
    from coffee.scenarios.assemble import run

    return run(con, run_id)


def checks(con, run_id: str) -> dict:
    from coffee.scenarios.crosscheck import run

    return run(con, run_id)


def growth(con, run_id: str) -> dict:
    from coffee.scenarios.growth import run

    return run(con, run_id)


def strategy(con, run_id: str) -> dict:
    from coffee.scenarios.strategy import run

    return run(con, run_id)


FNS: dict = {"strategy": strategy, "checks": checks, "growth": growth, "survival": survival, "suitability": suitability, "sales": sales,
             "corridors": corridors, "optimize": optimize, "hours": hours, "field": field,
             "assemble": assemble}  # fmt: skip
