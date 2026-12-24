"""Review 7 [D51]: Logan terminals from a record's words, the road-number map and the labels."""

from coffee.identity import logan


def rec(name="", address="", gate=None, terminal=None):
    return {"name": name, "address": address, "gate": gate, "terminal": terminal}


def test_named_terminal_reads_words_gates_and_claims():
    assert logan.named_terminal(rec(address="Logan Airport, Near Legal - Terminal B")) == "B"
    assert logan.named_terminal(rec(address="Logan Airport, Gate A10")) == "A"
    assert logan.named_terminal(rec(address="Logan Airport,C Bag Claim")) == "C"
    assert logan.named_terminal(rec(name="DUNKIN DONUTS SATELLITE")) == "A"
    assert logan.named_terminal(rec(gate="C29")) == "C"
    assert logan.named_terminal(rec(address="1 Harborside Dr")) is None


def test_road_number_map_needs_agreement():
    rows = [rec(address="200 Terminal", gate="B18"), rec(address="200 Terminal", gate="B27"),
            rec(address="100 Terminal", terminal="A"), rec(address="100 Terminal", terminal="E"),
            rec(address="300 Terminal", gate="C10")]  # fmt: skip
    assert logan.road_number_map(rows) == {"200": "B"}  # 100 splits 1:1; 300 has one row


def test_review7_labels():
    t = lambda term, how="named": {"terminal": term, "how": how}  # noqa: E731
    a, b = rec(name="Dunkin'"), rec(name="Dunkin'")
    assert logan.review7_label(a, b, t("A"), t("B", "osm_outline"))[0] == "non_match"
    assert logan.review7_label(a, b, t("B"), t("B"))[0] == "unsure"  # several counters per terminal
    assert logan.review7_label(a, b, t(None, "none"), t("B"))[0] == "unsure"
    assert logan.review7_label(rec(gate="B18"), rec(address="near Gate B18"), t("B"), t("B"))[
        0] == "match"  # fmt: skip
