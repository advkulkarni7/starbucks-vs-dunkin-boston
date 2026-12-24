"""v1 review rules on synthetic data: the D70 margin, D69 per-strategy and job-block tests."""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
import pytest

from coffee import margin as mg
from coffee.scenarios import optimize as O
from coffee.scenarios import strategy as S


def test_margin_always_better_is_kept():
    err_m, err_b = np.full(50, 1.0), np.full(50, 2.0)
    f = lambda i: (err_m[i].mean(), err_b[i].mean())  # noqa: E731
    r = mg.paired_share(f, 50, higher_is_better=False, n=200)
    assert r["higher"] == 1.0 and mg.status(True, r["higher"]) == "kept"


def test_margin_identical_is_tied_not_kept():
    e = np.arange(30, dtype=float)
    r = mg.paired_share(lambda i: (e[i].mean(), e[i].mean()), 30, n=200)
    assert r["tied"] == 1.0 and r["higher"] == 0.0
    assert mg.status(True, r["higher"]) == "tied"
    assert mg.status(False, r["higher"]) == "dropped"


def test_margin_strata_keep_their_sizes():
    y = np.r_[np.ones(5), np.zeros(95)]
    strata = [np.flatnonzero(y == 1), np.flatnonzero(y == 0)]
    seen = []

    def f(idx):
        seen.append(int(y[idx].sum()))
        return 1.0, 0.0

    mg.paired_share(f, len(y), strata=strata, n=50)
    assert set(seen) == {5}


def test_margin_clusters_resample_whole_groups():
    groups = np.repeat(["a", "b", "c"], [2, 3, 4])
    cl = {g: np.flatnonzero(groups == g) for g in np.unique(groups)}
    sizes = set()

    def f(idx):
        sizes.add(len(idx))
        return 1.0, 0.0

    mg.paired_share(f, len(groups), clusters=cl, n=100)
    assert sizes <= {2 * 3, 3 * 3, 4 * 3, 2 + 3 + 4, 2 + 2 + 3, 2 + 2 + 4, 3 + 3 + 2, 3 + 3 + 4,
                     4 + 4 + 2, 4 + 4 + 3}  # fmt: skip


def _runs(counts: dict, brand="Dunkin") -> pd.DataFrame:
    """18 runs per alpha and baseline; ``counts`` gives how many of them list corridor X first."""
    rows = []
    for a in O.ALPHAS:
        for rb in ("pop", "pop_now"):
            n = counts.get((a, rb), 0)
            for k, (L, s, v) in enumerate(itertools.product(O.LIMITS, O.SPEEDS, O.SETS)):
                top3 = ["X", "Y", "Z"] if k < n else ["Y", "Z", "W"]
                rows.append({"brand": brand, "resident_baseline": rb, "limit_min": L,
                             "speed": s, "alpha": a, "venue_set": v,
                             "top3_corridors": "; ".join(top3)})  # fmt: skip
    return pd.DataFrame(rows)


def test_strategy_bar_is_13_of_18():
    assert S.STRATEGY_BAR == 13


def test_strategy_labels_robust_sensitive_and_not():
    counts = {(0.5, "pop"): 13, (0.5, "pop_now"): 13, (0.25, "pop"): 13, (0.25, "pop_now"): 12,
              (1.0, "pop"): 12, (1.0, "pop_now"): 12}  # fmt: skip
    lab = S.strategy_labels(_runs(counts))
    x = lab[lab["corridor_id"] == "X"].set_index("alpha")["label"]
    assert x[0.5] == "robust" and x[0.25] == "baseline-sensitive" and x[1.0] == "not robust"
    assert (lab["runs_per_baseline"] == 18).all()


def test_strategy_labels_refuse_a_short_grid():
    r = _runs({})
    with pytest.raises(RuntimeError):
        S.strategy_labels(r.iloc[1:])


def test_concentration_flags_majority_large_blocks_only():
    mart = pd.DataFrame({"geoid20": ["b1", "b2", "b3", "b4", "b4"],
                         "jobs": [3000.0, 500.0, 400.0, 600.0, 600.0],
                         "neighborhood": ["n"] * 5},
                        index=["o1", "o2", "o3", "o4", "o5"])  # fmt: skip
    catch = pd.DataFrame({"candidate_id": ["k1", "k1", "k2", "k2", "k3", "k3", "k4"],
                          "origin_id": ["o1", "o2", "o2", "o3", "o4", "o5", "o3"]})  # fmt: skip
    cand, blocks = S.concentration(catch, mart)
    c = cand.set_index("candidate_id")
    assert c.loc["k1", "dominated"]  # 3,000 of 3,500 jobs, >= 1,000
    assert not c.loc["k2", "dominated"]  # majority 500 of 900, but under 1,000 jobs
    assert c.loc["k3", "dominated"]  # two points of one block sum to 1,200 = 100%
    assert not c.loc["k4", "dominated"]  # 400 jobs only
    assert set(blocks["geoid20"]) == {"b1", "b4"}
    jobs_u = S.set_aside_jobs(mart, set(blocks["geoid20"]))
    assert list(jobs_u) == [0.0, 500.0, 400.0, 0.0, 0.0]


def test_concentration_no_jobs_is_missing_not_zero():
    mart = pd.DataFrame({"geoid20": ["b1"], "jobs": [0.0], "neighborhood": ["n"]}, index=["o1"])
    cand, _ = S.concentration(pd.DataFrame({"candidate_id": ["k"], "origin_id": ["o1"]}), mart)
    assert cand["top_share"].isna().all() and not cand["dominated"].any()
