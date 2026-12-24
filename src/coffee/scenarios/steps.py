"""Phase 5 steps beyond 5A."""

from __future__ import annotations


def survival(con, run_id: str) -> dict:
    from coffee.scenarios.survival import run

    return run(con, run_id)


def suitability(con, run_id: str) -> dict:
    from coffee.scenarios.suitability import run

    return run(con, run_id)


FNS: dict = {"survival": survival, "suitability": suitability}
