"""D31 shortlist rule and the desk field report (synthetic corridors)."""

import pandas as pd

from coffee.scenarios.assemble import shortlist


def _robust(rows):
    return pd.DataFrame(rows, columns=["corridor_id", "runs_2020", "runs_modeled"])


def _best(ids, status=None):
    status = status or {}
    return pd.DataFrame({"corridor_id": ids, "candidate_id": [f"K-{i}" for i in ids],
                         "status": [status.get(i, "candidate") for i in ids]})  # fmt: skip


def test_shortlist_roles():
    r = _robust([("C1", 90, 90), ("C2", 80, 70), ("C3", 70, 64), ("C4", 66, 63), ("C5", 70, 10),
                 ("C6", 10, 70), ("C7", 30, 30), ("C8", 90, 90)])  # fmt: skip
    s = shortlist(r, _best([f"C{i}" for i in range(1, 9)], {"C8": "shore_review"}), pop_kept=True)
    role = dict(zip(s["corridor_id"], s["role"], strict=True))
    assert [c for c, x in role.items() if x == "shortlisted"] == ["C1", "C2", "C3"]
    assert role["C4"] == "robust, beyond the three-corridor limit"
    assert role["C5"].startswith("reserve at most")
    assert role["C6"].startswith("baseline-sensitive")
    assert role["C7"] == "not robust"
    assert role["C8"].startswith("excluded: access dispute")


def test_shortlist_population_dropped():
    s = shortlist(_robust([("C6", 10, 70)]), _best(["C6"]), pop_kept=False)
    assert s["role"].iloc[0] == "not eligible: population model dropped"


def test_fewer_than_three():
    s = shortlist(_robust([("C1", 63, 63), ("C2", 62, 90)]), _best(["C1", "C2"]), pop_kept=True)
    assert (s["role"] == "shortlisted").sum() == 1


def test_confirmed_baseline_sensitive_takes_a_free_slot():
    r = _robust([("C1", 90, 90), ("C6", 10, 70), ("C9", 20, 80)])
    s = shortlist(r, _best(["C1", "C6", "C9"]), pop_kept=True, confirmed={"C6"})
    role = dict(zip(s["corridor_id"], s["role"], strict=True))
    assert role["C1"] == "shortlisted"
    assert role["C6"].startswith("shortlisted (baseline-sensitive")
    assert role["C9"] == "baseline-sensitive: eligible only after the housing change is confirmed"
