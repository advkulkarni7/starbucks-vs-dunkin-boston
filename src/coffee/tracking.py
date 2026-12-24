"""Local MLflow tracking store: a SQLite file at the repo root, artifacts beside it.

Both paths are gitignored. Models log data hashes, parameters, seed, metrics, baseline
metrics and the keep-or-drop decision here (plan: ML standards).
"""

from __future__ import annotations

from pathlib import Path

from coffee import ROOT

STORE = ROOT / "mlflow.db"
ARTIFACTS = ROOT / "mlartifacts"


def tracking_uri(store: Path = STORE) -> str:
    return f"sqlite:///{store.as_posix()}"


def use_local_store(store: Path = STORE, artifacts: Path = ARTIFACTS):
    """Point MLflow at the local store and return the mlflow module."""
    import mlflow

    artifacts.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(tracking_uri(store))
    return mlflow


def ensure_experiment(name: str, store: Path = STORE, artifacts: Path = ARTIFACTS) -> str:
    """Create the experiment if needed (artifacts stored under ``artifacts``); return its ID."""
    mlflow = use_local_store(store, artifacts)
    found = mlflow.get_experiment_by_name(name)
    if found is not None:
        return found.experiment_id
    return mlflow.create_experiment(name, artifact_location=(artifacts / name).as_uri())
