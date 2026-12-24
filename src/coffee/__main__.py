"""Command line: ``python -m coffee <command>``.

Phase 1 built ``audit``, Phase 2 ``inventory`` and Phase 3 ``network``. The other commands from
the plan exist so
the interface is stable; each reports the phase that builds it.
"""

from __future__ import annotations

import argparse
import sys

from coffee import __version__
from coffee.inventory import STEPS as INVENTORY_STEPS

LATER: dict[str, int] = {}  # every planned command is built ("project" became "scenarios", Phase 5)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coffee",
        description="Boston's Morning Coffee Run: Dunkin' vs Starbucks pipeline",
    )
    parser.add_argument("--version", action="version", version=f"coffee {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser(
        "audit", help="Phase 1: acquire sources, write the manifest, run the audit and controls"
    )
    audit.add_argument("--config", default="config/boston.json", help="path to boston.json")
    audit.add_argument(
        "--steps",
        default="all",
        help="comma list of steps: acquire, license, controls, vintage, feasibility (default all)",
    )
    audit.add_argument("--sources", help="comma list of source IDs for the acquire step")
    audit.add_argument(
        "--manual-file",
        action="append",
        default=[],
        metavar="SOURCE_ID=PATH",
        help="register a manually downloaded official file for a source (repeatable)",
    )
    audit.add_argument(
        "--offline", action="store_true", help="reuse accepted inputs only; make no requests"
    )

    inventory = sub.add_parser(
        "inventory", help="Phase 2: store inventory, matching model and store history"
    )
    inventory.add_argument("--config", default="config/boston.json", help="path to boston.json")
    inventory.add_argument(
        "--steps",
        default="all",
        help="comma list of steps in plan order: "
        + ", ".join(INVENTORY_STEPS)
        + " (default: every step built so far)",
    )
    inventory.add_argument(
        "--offline", action="store_true", help="use accepted inputs only; make no requests"
    )

    network = sub.add_parser("network", help="Phase 3: walking network, snapping and routing")
    network.add_argument("--config", default="config/boston.json", help="path to boston.json")
    network.add_argument(
        "--steps",
        default="all",
        help="comma list: graph, snap, route, features, showcase, checks (default all)",
    )

    baseline = sub.add_parser("baseline", help="Phase 4A: citywide access baseline")
    baseline.add_argument("--config", default="config/boston.json", help="path to boston.json")
    baseline.add_argument(
        "--steps", default="all", help="comma list: matrix, metrics (default all)"
    )

    models = sub.add_parser("models", help="Phase 4B and 4C: population and foot-traffic models")
    models.add_argument("--config", default="config/boston.json", help="path to boston.json")
    models.add_argument("--steps", default="all", help="population, foot_traffic (default all)")

    scen = sub.add_parser("scenarios", help="Phase 5: candidates, models, projections, decisions")
    scen.add_argument("--config", default="config/boston.json", help="path to boston.json")
    scen.add_argument("--steps", default="all", help="comma list of Phase 5 steps (default all)")

    exp = sub.add_parser(
        "export", help="Phase 6: metrics, public extracts, documents, trace and scrub checks"
    )
    exp.add_argument("--config", default="config/boston.json", help="path to boston.json")
    exp.add_argument("--steps", default="all", help="comma list of Phase 6 steps (default all)")

    for name, phase in LATER.items():
        cmd = sub.add_parser(name, help=f"built in Phase {phase}")
        cmd.add_argument("rest", nargs=argparse.REMAINDER)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command in LATER:
        print(
            f"'{args.command}' is built in Phase {LATER[args.command]}; it is not available yet.",
            file=sys.stderr,
        )
        return 2
    if args.command == "export":
        from coffee.export.run import main as run_export

        return run_export(args)
    if args.command == "scenarios":
        from coffee.scenarios.run import main as run_scenarios

        return run_scenarios(args)
    if args.command == "models":
        from coffee.models.run import main as run_models

        return run_models(args)
    if args.command == "baseline":
        from coffee.baseline.run import main as run_baseline

        return run_baseline(args)
    if args.command == "network":
        from coffee.network.run import main as run_network

        return run_network(args)
    if args.command == "inventory":
        from coffee.inventory import run as run_inventory

        return run_inventory(args)
    from coffee.audit import run

    return run(args)


if __name__ == "__main__":
    sys.exit(main())
