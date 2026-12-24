"""Boston's Morning Coffee Run: Dunkin' vs Starbucks location intelligence pipeline."""

from pathlib import Path

__version__ = "0.1.0"

# Repository root (src/coffee/__init__.py -> repo). The package is installed in editable mode.
ROOT = Path(__file__).resolve().parents[2]

# Generic client name for every HTTP request. Never add personal details.
USER_AGENT = "coffee-pipeline/0.1"

SEED = 20261223
