"""D67: an entrance counts only if GTFS pathways lead from it to a boarding location."""

import pandas as pd

from coffee.baseline.matrix import enterable


def test_exit_only_doors_are_not_entrances():
    stops = pd.DataFrame({"stop_id": ["P1", "E_in", "E_out", "E_none", "N1", "N2"],
                          "location_type": ["0", "2", "2", "2", "3", "3"]})  # fmt: skip
    pw = pd.DataFrame({
        "from_stop_id": ["E_in", "N1", "P1", "N2", "E_out"],
        "to_stop_id": ["N1", "P1", "N2", "E_out", "N2"],
        "is_bidirectional": ["0", "0", "0", "0", "0"],
    })  # fmt: skip
    # E_in -> N1 -> P1 reaches the platform; E_out -> N2 is a dead end (N2 only leads out to E_out);
    # E_none has no pathway at all, so it is kept for lack of evidence
    assert enterable(stops, pw) == {"E_in", "E_none"}


def test_bidirectional_pathway_counts_both_ways():
    stops = pd.DataFrame({"stop_id": ["P1", "E1"], "location_type": ["0", "2"]})
    pw = pd.DataFrame({"from_stop_id": ["P1"], "to_stop_id": ["E1"], "is_bidirectional": ["1"]})
    assert enterable(stops, pw) == {"E1"}
