"""Phase 4B and 4C: unit rules (D61), the baseline design and the index fallback (D35)."""

import numpy as np
import pandas as pd

from coffee.db import connect
from coffee.models import foot_traffic as ft
from coffee.models import population as pop


def test_assessment_units_never_turn_unknown_into_zero(tmp_path):
    cols = pop.FIELDS["FY21"]
    rows = [
        ["0100000001", "", "0100000001", "R2", "", "", "1800", "4", "1910", "1"],  # 2 units
        ["0100000002", "", "0100000002", "CM", "", "12", "", "", "1990", "1"],  # condo main: 0
        ["0100000003", "0100000002", "0100000002", "CD", "", "", "800", "2", "1990", "1"],
        ["0100000004", "", "0100000004", "CP", "", "1", "", "", "", "1"],  # parking: 0
        ["0100000005", "", "0100000005", "A", "", "", "9000", "", "1925", "1"],  # unknown
    ]
    path = tmp_path / "fy21.csv"
    pd.DataFrame(rows, columns=cols).to_csv(path, index=False)
    a = pop._assessment(connect(":memory:"), path, "FY21").set_index("PID")["units"]
    assert a["0100000001"] == 2 and a["0100000002"] == 0 and a["0100000003"] == 1
    assert a["0100000004"] == 0 and np.isnan(a["0100000005"])


def test_foot_traffic_baseline_uses_the_five_density_features():
    rng = np.random.default_rng(1)
    X = pd.DataFrame(rng.uniform(0, 100, (30, len(ft.FEATURES))), columns=ft.FEATURES)
    y = np.log1p(X["jobs_400"].to_numpy())
    pred = ft._baseline(X.iloc[:20], y[:20], X.iloc[20:])
    assert pred.shape == (10,) and len(ft.DENSITY) == 5


def test_index_fallback_is_labeled_index():
    edges = pd.DataFrame({"edge_id": [1, 2], "x": [0.0, 1.0], "y": [0.0, 1.0]})
    EX = pd.DataFrame(np.ones((2, len(ft.FEATURES))), columns=ft.FEATURES)
    out = ft._index_frame(edges, EX)
    assert set(out["label"]) == {"index"} and "p50" not in out.columns
