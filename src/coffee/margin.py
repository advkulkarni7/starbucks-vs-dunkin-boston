"""Keep rules need a margin [D70].

A model is kept only if it meets its register rule on the point estimate and beats its baseline in
at least 80% of 4,000 paired bootstrap resamples of its test set (seed 20261223). Paired: the model
and the baseline are scored on the same resampled rows. Strictly better counts as beating; a tie
does not. A model that meets the point rule but not the margin is "tied" and used only as context;
one that fails the point rule stays "dropped". Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from coffee import SEED

N_BOOT = 4000
MARGIN = 0.80


def _draw(rng, n_items, strata, clusters):
    if clusters is not None:
        keys = list(clusters)
        pick = rng.integers(0, len(keys), len(keys))
        return np.concatenate([clusters[keys[k]] for k in pick])
    if strata is not None:
        return np.concatenate([rng.choice(m, len(m), replace=True) for m in strata])
    return rng.integers(0, n_items, n_items)


def paired_share(
    metric: Callable[[np.ndarray], tuple[float | None, float | None]],
    n_items: int,
    *,
    higher_is_better: bool = True,
    strata: Sequence[np.ndarray] | None = None,
    clusters: dict | None = None,
    n: int = N_BOOT,
    seed: int = SEED,
) -> dict:
    """Share of paired resamples in which the model beats, ties or trails the baseline.

    ``metric(idx)`` returns (model value, baseline value) on the resampled row indices. ``strata``
    resamples each group of row indices separately (positives and unlabeled points keep their
    counts); ``clusters`` maps a cluster to its row indices and resamples whole clusters. A resample
    on which either value is undefined is skipped and counted.
    """
    rng = np.random.default_rng(seed)
    wins = ties = valid = 0
    for _ in range(n):
        idx = _draw(rng, n_items, strata, clusters)
        m, b = metric(idx)
        if m is None or b is None or not (np.isfinite(m) and np.isfinite(b)):
            continue
        d = (m - b) if higher_is_better else (b - m)
        wins += d > 0
        ties += d == 0
        valid += 1
    if not valid:
        return {"resamples": n, "valid": 0, "higher": None, "tied": None, "lower": None,
                "margin": MARGIN}  # fmt: skip
    return {
        "resamples": n,
        "valid": valid,
        "higher": round(wins / valid, 4),
        "tied": round(ties / valid, 4),
        "lower": round(1 - (wins + ties) / valid, 4),
        "margin": MARGIN,
    }


def status(point_ok: bool, share: float | None) -> str:
    """kept, tied (point rule met, margin not) or dropped (point rule failed)."""
    if not point_ok:
        return "dropped"
    return "kept" if share is not None and share >= MARGIN else "tied"


def describe(st: str, share: float | None) -> str:
    pct = "n/a" if share is None else f"{share:.0%}"
    return {
        "kept": f"kept: beats its baseline in {pct} of paired resamples (margin 80%, D70)",
        "tied": f"tied, context only: beats its baseline in only {pct} of paired resamples "
        "(margin 80%, D70)",
        "dropped": "dropped: fails its register rule on the point estimate (D17)",
    }[st]
