"""Phase 2 task 5: label loading, metrics and the next batch."""

import json

import pytest

from coffee.db import connect
from coffee.identity import training


def test_metrics_and_weights():
    m = training.metrics([1, 1, 0, 0], [1, 0, 1, 0])
    assert (m["precision"], m["recall"], m["f1"]) == (0.5, 0.5, 0.5)
    w = training.metrics([1, 1, 0], [1, 0, 0], [2.0, 1.0, 1.0])
    assert w["recall"] == pytest.approx(2 / 3) and w["precision"] == 1.0


def setup(tmp_path, train_pair="p2"):
    con = connect(":memory:")
    con.execute("CREATE TABLE idn_pair AS SELECT * FROM (VALUES ('p1'), ('p2'), ('p3')) t(pair_id)")
    test_set = tmp_path / "test_set.json"
    test_set.write_text(json.dumps({"pairs": [{"pair_id": "p1", "weight": 2.5}]}), encoding="utf-8")
    (tmp_path / "review4_test_pairs.csv").write_text(
        "test_id,pair_id,label,labeled_date,notes\nT01,p1,match,12/24/2026,entered via chat\n",
        encoding="utf-8",
    )
    (tmp_path / "review5_batch1.csv").write_text(
        f"batch_id,pair_id,label,labeled_date,notes\nB1-01,{train_pair},Non_Match,2026-12-24,x\n"
        "B1-02,p3,,,\n",
        encoding="utf-8",
    )
    return con, test_set


def test_labels_load_with_provenance_and_weights(tmp_path):
    con, test_set = setup(tmp_path)
    labels, problems = training.load_labels(con, tmp_path, test_set)
    assert problems == []
    got = {(lb["pair_id"], lb["set"], lb["label"], lb["weight"]) for lb in labels}
    assert got == {("p1", "test", "match", 2.5), ("p2", "train", "non_match", 1.0)}
    assert all("confirmed by the user" in lb["provenance"] for lb in labels)


def test_a_test_pair_can_never_be_a_training_label(tmp_path):
    con, test_set = setup(tmp_path, train_pair="p1")
    with pytest.raises(RuntimeError, match="test pair"):
        training.load_labels(con, tmp_path, test_set)


def test_next_batch_skips_test_labeled_and_logan_pairs():
    def p(i, prob, **kw):
        return {
            "pair_id": f"p{i}",
            "lr_probability": prob,
            "band": "0-25 m",
            "in_test_set": False,
            "train_label": None,
            "logan_pair": False,
            **kw,
        }

    pool = [
        p(1, 0.5, in_test_set=True),
        p(2, 0.5, train_label="match"),
        p(3, 0.5, logan_pair=True),
        p(4, 0.45),
        p(5, 0.9),
    ]
    assert [x["pair_id"] for x in training.select_next(pool, size=5, cap=5)] == ["p4", "p5"]


def test_compare_and_d45_threshold():
    def row(i, label, rule, lr, house="same", street="same"):
        return {"line_id": f"T{i:02d}", "label": label, "weight": 1.0, "rule_match": rule,
                "splink_p": lr, "lr_p": lr, "house_number": house, "street": street}  # fmt: skip

    rows = [
        row(1, "match", True, 0.9),
        row(2, "match", False, 0.7),
        row(3, "non_match", False, 0.2),
        row(4, "non_match", False, 0.6, house="different"),
        row(5, "non_match", True, 0.55),
    ]
    c = training.compare(rows)
    assert c["rule"]["precision"] == 0.5 and c["rule"]["recall"] == 0.5
    assert c["logistic"]["recall"] == 1.0
    d = training.d45_threshold(rows, "lr_p")
    assert d["agreeing_test_pairs"] == 4 and d["choice"]["threshold"] == 0.7
    assert d["choice"]["precision"] == 1.0  # 0.55 (a non-match) is below the chosen cut
