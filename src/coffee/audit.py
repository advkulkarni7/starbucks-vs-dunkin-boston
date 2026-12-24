"""Phase 1 audit runner: dispatches the steps of ``python -m coffee audit``."""

from __future__ import annotations

import sys
from pathlib import Path

STEPS = ("acquire", "license", "controls", "vintage", "feasibility")


def parse_steps(value: str) -> list[str]:
    if value == "all":
        return list(STEPS)
    steps = [s.strip() for s in value.split(",") if s.strip()]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        raise SystemExit(f"unknown step(s): {', '.join(unknown)}; choose from {', '.join(STEPS)}")
    return steps


def run(args) -> int:
    from coffee.config import load_config

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"config not found: {config_path}", file=sys.stderr)
        return 1
    steps = parse_steps(args.steps)
    cfg = load_config(config_path)
    print(f"audit: config {config_path} (version {cfg.version}, {len(cfg.sources)} sources)")
    print(f"steps: {', '.join(steps)}")
    print("audit steps are added task by task in Phase 1.")
    return 0
