"""``python -m coffee scenarios``: Phase 5 steps [D51, D63]. Every call is decided by the automated process, not
human-reviewed (D51). Walk times and gains are modeled; projections say "projected"."""

from __future__ import annotations

import json
import sys

import pandas as pd

from coffee import ROOT

STEPS = ["candidates", "survival", "suitability", "sales", "corridors", "optimize", "strategy",
         "growth", "hours", "field", "assemble", "checks"]  # fmt: skip


def _store(con, name: str, df: pd.DataFrame) -> None:
    con.register("_t", df)
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
    con.unregister("_t")


def step_candidates(con, run_id: str) -> dict:
    from coffee.network import route as r
    from coffee.scenarios import candidates as K

    nw = r.load(con)
    c = K.flag_and_corridor(con, K.build_candidates(con, nw), nw)
    catch, to_ent = K.catchments(con, nw, c)
    weights = ["pop", "jobs"] + (["pop_now"] if "pop_now" in con.execute(
        "SELECT * FROM mart_origin_access LIMIT 0").df().columns else [])  # fmt: skip
    g = K.gains(con, catch, weights)
    ident = K.identities(g)
    rk = K.rank(con, g, to_ent, catch, c)
    for name, df in (("cand_point", c), ("cand_catchment", catch), ("cand_entrance", to_ent),
                     ("cand_gain", g), ("cand_rank", rk)):  # fmt: skip
        _store(con, name, df)
    from coffee.scenarios import report

    report.candidates(con, c, g, rk, ident, run_id)
    if not (ident["gross_identity"] and ident["new_identity"]):
        raise RuntimeError(f"candidate identities fail: {ident}")
    return {"candidates": len(c), "status": c["status"].value_counts().to_dict(),
            "corridors": int(c["corridor_id"].nunique()), "identities": ident}  # fmt: skip


def main(args) -> int:
    from coffee.audit import write_run_log
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = STEPS if args.steps == "all" else args.steps.split(",")
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    print(f"scenarios {run_id}: steps {', '.join(steps)}")
    from coffee.scenarios import steps as more

    fns = {"candidates": step_candidates, **more.FNS}
    for step in steps:
        if step not in fns:
            print(f"step {step} is not built", file=sys.stderr)
            return 2
        try:
            payload = fns[step](con, run_id)
        except Exception as exc:
            write_run_log(run_id, f"scenarios_{step}", {"run_id": run_id, "status": "failed",
                                                       "error": repr(exc)})  # fmt: skip
            raise
        write_run_log(run_id, f"scenarios_{step}", json.loads(json.dumps(
            {"run_id": run_id, **payload}, default=str)))  # fmt: skip
        print(f"scenarios {step}: {json.dumps(payload, default=str)[:700]}")
    return 0


__all__ = ["main", "ROOT"]
