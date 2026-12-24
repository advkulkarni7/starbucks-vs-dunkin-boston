"""The vectorized Huff loop agrees with the readable reference (synthetic stores and origins)."""

import numpy as np
import pandas as pd

from coffee.scenarios import sales as S


def _rows(rng, origins, stores, brand, kind):
    n = len(origins) * len(stores)
    return pd.DataFrame({
        "origin_id": np.repeat(origins, len(stores)), "store_id": np.tile(stores, len(origins)),
        "brand": brand, "kind": kind, "total_s": rng.uniform(60, 1200, n),
        "detour_s": np.where(rng.random(n) < 0.2, np.nan, rng.uniform(0, 600, n)),
        "ft": np.where(rng.random(n) < 0.1, np.nan, rng.uniform(0, 500, n)),
        "pool_passby": rng.uniform(0, 30, n), "pool_home": rng.uniform(0, 80, n),
        "pool_work": rng.uniform(0, 200, n),
    })  # fmt: skip


def test_fast_matches_reference():
    rng = np.random.default_rng(20261223)
    o = [f"O{i}" for i in range(12)]
    parts = [_rows(rng, o, ["D1", "D2"], "Dunkin", "primary"),
             _rows(rng, o, ["S1"], "Starbucks", "secondary"),
             _rows(rng, o, ["C1", "C2"], "competitor", "competitor")]  # fmt: skip
    base = pd.concat(parts, ignore_index=True)
    cand = _rows(rng, o[:8] + ["O99"], ["K-1", "K-2", "K-3"], "Dunkin", "candidate")
    d = S._draw(np.random.default_rng(1), 7)
    med = float(np.nanmedian(base["ft"]))
    a = S.project_reference(base, cand, "Dunkin", d, range(7), med)
    b = S.project(base, cand, "Dunkin", d, range(7), med)
    assert a["candidates"] == b["candidates"] and a["n_own"] == b["n_own"] == 2
    for k in ("own_mean", "visits", "cannibalized"):
        np.testing.assert_allclose(b[k], a[k], rtol=1e-12, atol=1e-12)
    assert (b["visits"] >= b["cannibalized"] - 1e-12).all()
