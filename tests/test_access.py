"""Phase 4A: bounds, the four groups, monotonicity, the tie band and the equal-footprint split."""

import numpy as np
import pandas as pd

from coffee.baseline import metrics as mt


def _origins():
    return pd.DataFrame({
        "point_id": ["a", "b", "c", "d", "e"], "pop": [10.0, 20.0, 30.0, 40.0, 5.0],
        "jobs": [1.0, 0.0, 2.0, 3.0, 4.0], "unknown": [False, False, False, False, True],
        "component": [0, 0, 0, 1, 0]})  # fmt: skip


def _times():
    return pd.DataFrame({"t_Dunkin": [100.0, 500.0, np.inf, np.inf, np.inf],
                         "t_Starbucks": [400.0, np.inf, 590.0, np.inf, np.inf]})  # fmt: skip


def test_groups_add_up_and_bounds_are_ordered():
    for th in mt.THRESHOLDS:
        rr = mt.reach(_origins(), _times(), "pop", th)
        assert abs(sum(rr["groups"].values()) - rr["total"]) < 1e-9
        for b in mt.BRANDS:
            assert rr[b]["lower"] <= rr[b]["upper"]
            assert rr[b]["upper"] - rr[b]["lower"] == 5.0  # the unknown origin's weight


def test_reach_never_falls_as_the_threshold_grows():
    seq = [mt.reach(_origins(), _times(), "pop", th)["Dunkin"]["reach"] for th in (300, 600, 900)]
    assert seq == sorted(seq)


def test_states_separate_disconnected_beyond_and_unknown():
    s = mt.state(_origins(), _times())
    assert list(s) == ["reached", "reached", "reached", "disconnected", "unknown"]


def test_advantage_tie_band():
    o = _origins()
    t = pd.DataFrame({"t_Dunkin": [100.0, 100.0, 100.0, np.inf, np.inf],
                      "t_Starbucks": [159.0, 161.0, 30.0, np.inf, 1.0]})  # fmt: skip
    a = mt.advantage(o, t, "pop")
    assert a["tie"] == 10.0 and a["dunkin_closer"] == 20.0 and a["starbucks_closer"] == 30.0
    assert a["neither_within_20_min"] == 40.0 and a["unknown"] == 5.0


def test_leader_tie_band_and_weighted_quantile():
    assert mt.leader(0.500, 0.495) == "tie" and mt.leader(0.52, 0.40) == "Dunkin"
    x = np.array([100.0, 200.0, np.inf])
    assert mt.wquantile(x, np.array([1.0, 1.0, 1.0]), 0.5) == 200.0
    assert not np.isfinite(mt.wquantile(x, np.array([1.0, 1.0, 5.0]), 0.5))  # over 20 min


def test_equal_footprint_split_sums_to_the_lead():
    o = pd.DataFrame({"point_id": [f"o{i}" for i in range(6)], "pop": [1.0] * 6,
                      "jobs": [1.0] * 6, "unknown": [False] * 6})  # fmt: skip
    doors = pd.DataFrame({"door_id": ["d1", "d2", "d3", "s1"], "kind": ["door"] * 4,
                          "brand": ["Dunkin", "Dunkin", "Dunkin", "Starbucks"],
                          "primary_set": [True] * 4, "context": [False] * 4})  # fmt: skip
    od = pd.DataFrame({"origin_id": ["o0", "o1", "o2", "o3", "o4", "o5"],
                       "door_id": ["d1", "d2", "d3", "s1", "d1", "s1"],
                       "total_s": [100.0] * 6})  # fmt: skip
    q = mt.equal_footprint(o, od, doors, "primary_set", "pop", 600.0, "none")
    assert q["k"] == 1 and q["larger"] == "Dunkin"
    assert abs(q["extra_stores"] + q["placement"] - q["lead"]) < 1e-9
