"""Phase 2 task 5: scoring joins and the active-learning batch (Splink itself runs on real data)."""

import pandas as pd

from coffee.identity.matching import select_batch


def pair(i, prob, band="0-25 m", test=False):
    return {"pair_id": f"p{i:03d}", "match_probability": prob, "band": band, "in_test_set": test}


def test_batch_is_most_doubtful_first_and_never_a_test_pair():
    pool = [pair(1, 0.5, test=True), pair(2, 0.49), pair(3, 0.9), pair(4, 0.55), pair(5, None)]
    got = [p["pair_id"] for p in select_batch(pool, size=3, cap=10)]
    assert got == ["p002", "p004", "p003"]  # p001 is a test pair; p005 is unscored


def test_batch_caps_each_distance_band():
    pool = [pair(i, 0.5, band="0-25 m") for i in range(10)]
    pool += [pair(100 + i, 0.4, band="150-300 m") for i in range(10)]
    got = select_batch(pool, size=8, cap=3)
    assert sum(p["band"] == "0-25 m" for p in got) == 3
    assert sum(p["band"] == "150-300 m" for p in got) == 3 and len(got) == 6


def test_scores_join_whatever_order_splink_returns(monkeypatch):
    from coffee.identity import matching

    rows = [
        {
            "pair_id": "x",
            "a_id": "A",
            "b_id": "B",
            "band": "0-25 m",
            "source_pair": "S01-S02",
            "in_test_set": False,
            "rule_match": True,
        }
    ]
    monkeypatch.setattr(matching, "_rows", lambda con, sql: rows)
    scored = pd.DataFrame(
        {
            "record_id_l": ["B"],
            "record_id_r": ["A"],
            "match_weight": [3.2],
            "match_probability": [0.9],
        }
    )
    out = matching.score_pairs(None, scored)
    assert out[0]["match_probability"] == 0.9 and out[0]["match_weight"] == 3.2


def test_labeled_batch_file_is_never_overwritten(tmp_path):
    from coffee.identity.matching import write_batch

    path = tmp_path / "batch.csv"
    path.write_text("batch_id,pair_id,label\nB1-01,p1,match\n", encoding="utf-8")
    assert write_batch(None, [], path) == 0
    assert "match" in path.read_text(encoding="utf-8")


def test_label_changes_reach_the_card_without_a_retrain(tmp_path):
    import json

    from coffee.identity import matching

    changes = tmp_path / "label_changes.json"
    changes.write_text(json.dumps([{"date": "2026-12-24", "lines": ["B2-13"], "from": "match",
        "to": "unsure", "rule": "D48", "why": "Far apart on a campus parcel.",
        "no_retrain": "Ordering is done."}]), encoding="utf-8")  # fmt: skip
    card = tmp_path / "card.md"
    card.write_text("# Card\n\n## Evaluation\n\ntext\n\n## D45 auto-accept threshold\n\nx\n")
    matching.refresh_card_label_changes(card, changes)
    matching.refresh_card_label_changes(card, changes)  # idempotent
    text = card.read_text(encoding="utf-8")
    assert text.count(matching.CHANGES_HEAD) == 1
    assert "**Not retrained.** Ordering is done." in text
    assert text.index(matching.CHANGES_HEAD) < text.index("## D45 auto-accept threshold")
    assert matching.label_change_lines(tmp_path / "missing.json") == []
