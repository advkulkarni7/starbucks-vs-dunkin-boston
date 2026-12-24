"""D46 link decisions: Logan gate and terminal naming, and the review 6 draft logic."""

from coffee.identity import decisions


def rec(name="", address="", gate=None, terminal=None):
    return {"name": name, "address": address, "gate": gate, "terminal": terminal}


def test_logan_names_gates_and_terminals():
    assert decisions.logan_names(rec(gate="C29")) == ("C29", "C")
    assert decisions.logan_names(rec(gate="C")) == (None, "C")  # a concourse letter only
    assert decisions.logan_names(rec(name="Starbucks", address="Terminal B, near Gate B18")) == (
        "B18", "B")  # fmt: skip
    assert decisions.logan_names(rec(name="Dunkin'", address="1 Harborside Dr")) == (None, None)


def test_logan_decisions():
    assert decisions.logan_decision(rec(gate="B18"), rec(address="Terminal B, near Gate B18"))[
        0] == "auto_accept"  # fmt: skip
    assert decisions.logan_decision(rec(gate="B27"), rec(gate="B18"))[0] == "auto_reject"
    assert decisions.logan_decision(rec(terminal="E"), rec(gate="C25"))[0] == "auto_reject"
    assert decisions.logan_decision(rec(gate="C"), rec(name="Dunkin'"))[0] == "review_7"


def test_drafts_follow_parcel_evidence(monkeypatch):
    cases = {
        ("a", "b"): ("match", "D47: same parcel (1 Main), 1 same-brand license on it"),
        ("c", "d"): (
            "unsure",
            "D47: same parcel (9 Elm) but 2 same-brand licenses on it signal a second counter",
        ),  # fmt: skip
        ("e", "f"): ("unsure", "D47: different parcels (1 Oak vs 5 Oak)"),
        ("g", "h"): ("unsure", "D47: different parcels (2 Pine vs 2 Pine Rear)"),
    }
    monkeypatch.setattr(decisions.d47mod, "d47", lambda con, a, b: cases[(a, b)])
    diff = {"house_number": "different", "street": "same", "distance_m": 90.0}
    same = {"house_number": "same", "street": "same", "distance_m": 90.0}
    assert decisions.draft(None, "a", "b", diff)[0] == "match"
    assert decisions.draft(None, "c", "d", same)[0] == "unsure"
    assert decisions.draft(None, "e", "f", diff)[0] == "non_match"
    assert decisions.draft(None, "g", "h", same)[0] == "unsure"  # same address, two parcels
