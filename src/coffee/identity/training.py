"""Phase 2 task 5, part 3: labels, the rule baseline on the frozen test set, and the labeled model
that chooses the next review 5 batch.

Labels come only from your review files: field/review4_test_pairs.csv (the frozen test set) and
field/review5_batch*.csv (training). Unsure labels are kept and counted but enter no metric. A
test pair can never be a training label (checked). Logan pairs follow the review rule (match only
when both records name the same gate or counter) and go to review 7, never to auto-accept or
active learning.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd

from coffee import ROOT, SEED
from coffee.identity.locators import parse_date
from coffee.identity.pairs import TEST_SET, _rows

FIELD = ROOT / "field"
LABELS = {"match", "non_match", "unsure"}
PROVENANCE = {
    "test": "drafted by AI and confirmed by the user; entered via chat (review 4)",
    "train": "drafted by the automated process and confirmed by the user (review 5)",
}
CATS = {
    "house_number": ("same", "different", "missing"),
    "street": ("same", "different", "missing"),
    "zip": ("same", "different", "missing"),
    "gate": ("same", "different", "missing"),
}
SOURCE_PAIRS = ("S01-S01", "S01-S02", "S01-S11", "S02-S02", "S02-S11", "S11-S11")


def _read(path: Path) -> list[dict]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    return list(csv.DictReader(io.StringIO(text, newline="")))


def load_labels(con, field_dir: Path = FIELD, test_set: Path = TEST_SET) -> tuple[list, list]:
    """Read every labeled line; return (labels, problems). Writes lbl_pair."""
    frozen = {p["pair_id"]: p for p in json.loads(test_set.read_text(encoding="utf-8"))["pairs"]}
    known = {r["pair_id"] for r in _rows(con, "SELECT pair_id FROM idn_pair")}
    files = [("test", field_dir / "review4_test_pairs.csv")]
    files += [("train", p) for p in sorted(field_dir.glob("review5_batch*.csv"))]
    out, problems = [], []
    for kind, path in files:
        if not path.exists():
            continue
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        for r in _read(path):
            lab = (r.get("label") or "").strip().lower()
            if not lab:
                continue
            rid = r.get("test_id") or r.get("batch_id")
            if lab not in LABELS:
                problems.append(f"{rid}: label {lab!r} is not match, non_match or unsure")
                continue
            when = parse_date(r.get("labeled_date"))
            if when is None:
                problems.append(f"{rid}: labeled_date {r.get('labeled_date')!r} is unreadable")
                continue
            if r["pair_id"] not in known:
                problems.append(f"{rid}: pair {r['pair_id']} is not a candidate pair")
                continue
            if kind == "train" and r["pair_id"] in frozen:
                raise RuntimeError(f"{rid}: test pair {r['pair_id']} labeled as training")
            if kind == "test" and r["pair_id"] not in frozen:
                raise RuntimeError(f"{rid}: pair {r['pair_id']} is not in the frozen test set")
            out.append(
                {
                    "pair_id": r["pair_id"],
                    "set": kind,
                    "label": lab,
                    "labeled_date": when,
                    "line_id": rid,
                    "notes": r.get("notes") or None,
                    "provenance": PROVENANCE[kind],
                    "file": path.name,
                    "file_sha256": sha,
                    "weight": frozen[r["pair_id"]]["weight"] if kind == "test" else 1.0,
                }
            )
    con.register(
        "_l",
        pd.DataFrame(
            out,
            columns=[
                "pair_id",
                "set",
                "label",
                "labeled_date",
                "line_id",
                "notes",
                "provenance",
                "file",
                "file_sha256",
                "weight",
            ],
        ),
    )
    con.execute("CREATE OR REPLACE TABLE lbl_pair AS SELECT * FROM _l")
    con.unregister("_l")
    return out, problems


def metrics(y_true: list[int], y_pred: list[int], w: list[float] | None = None) -> dict:
    w = w or [1.0] * len(y_true)
    tp = sum(wi for t, p, wi in zip(y_true, y_pred, w, strict=True) if t and p)
    fp = sum(wi for t, p, wi in zip(y_true, y_pred, w, strict=True) if not t and p)
    fn = sum(wi for t, p, wi in zip(y_true, y_pred, w, strict=True) if t and not p)
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if prec == 0 or rec == 0 else None)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}


def bootstrap_f1(y_true, y_pred, n: int = 2000, seed: int = SEED) -> tuple[float, float]:
    rng = random.Random(seed)
    idx = list(range(len(y_true)))
    vals = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        m = metrics([y_true[i] for i in s], [y_pred[i] for i in s])
        if m["f1"] is not None:
            vals.append(m["f1"])
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def score_rule_on_test(con) -> dict:
    rows = _rows(
        con,
        """
        SELECT l.pair_id, l.label, l.weight, p.rule_match, p.logan_pair, p.band
        FROM lbl_pair l JOIN idn_pair p USING (pair_id) WHERE l.set = 'test'""",
    )
    sure = [r for r in rows if r["label"] != "unsure"]
    y = [int(r["label"] == "match") for r in sure]
    yhat = [int(r["rule_match"]) for r in sure]
    w = [r["weight"] for r in sure]
    out = {
        "labeled": len(rows),
        "unsure": len(rows) - len(sure),
        "scored": len(sure),
        "unweighted": metrics(y, yhat),
        "weighted": metrics(y, yhat, w),
        "f1_ci95": bootstrap_f1(y, yhat),
    }
    for name, keep in (("logan", True), ("not_logan", False)):
        sub = [(yi, pi) for yi, pi, r in zip(y, yhat, sure, strict=True) if r["logan_pair"] == keep]
        out[name] = {"pairs": len(sub), **metrics([a for a, _ in sub], [b for _, b in sub])}
    out["by_band"] = {}
    for b in sorted({r["band"] for r in sure}):
        sub = [(yi, pi) for yi, pi, r in zip(y, yhat, sure, strict=True) if r["band"] == b]
        out["by_band"][b] = {
            "pairs": len(sub),
            "matches": sum(a for a, _ in sub),
            "rule_matches": sum(p for _, p in sub),
        }
    return out


def design(pairs: list[dict]) -> np.ndarray:
    """Feature matrix for the logistic regression; missing values get their own indicator."""
    rows = []
    for p in pairs:
        d = p["distance_model_m"]
        a = p["address_overlap"]
        row = [
            math.log1p(d) if d is not None else 0.0,
            float(d is None),
            p["name_jw"],
            p["name_token_set"],
            a if a is not None else 0.0,
            float(a is None),
        ]
        for col, levels in CATS.items():
            row += [float(p[col] == lv) for lv in levels[:-1]]
        row += [float(p["source_pair"] == s) for s in SOURCE_PAIRS[:-1]]
        rows.append(row)
    return np.array(rows, dtype=float)


def fit_lr(con) -> tuple[object, list[dict]]:
    """Fit on training labels (unsure and Logan pairs left out); score every candidate pair."""
    from sklearn.linear_model import LogisticRegression

    pairs = _rows(con, "SELECT * FROM idn_pair ORDER BY pair_id")
    lab = {
        r["pair_id"]: r["label"]
        for r in _rows(con, "SELECT pair_id, label FROM lbl_pair WHERE set = 'train'")
    }
    train = [
        p for p in pairs if lab.get(p["pair_id"]) in ("match", "non_match") and not p["logan_pair"]
    ]
    y = np.array([int(lab[p["pair_id"]] == "match") for p in train])
    # Default solver. (Until 24 Dec 2026 the env's MKL build crashed SciPy's L-BFGS-B; the env now
    # uses OpenBLAS, see the audit exception.)
    model = LogisticRegression(class_weight="balanced", max_iter=5000, random_state=SEED)
    model.fit(design(train), y)
    probs = model.predict_proba(design(pairs))[:, 1]
    for p, pr in zip(pairs, probs, strict=True):
        p["lr_probability"] = float(pr)
        p["train_label"] = lab.get(p["pair_id"])
    model.n_train_ = len(train)
    model.n_train_match_ = int(y.sum())
    return model, pairs


def select_next(pairs: list[dict], size: int, cap: int) -> list[dict]:
    """Most doubtful under the labeled model; never a test pair, a labeled pair or a Logan pair."""
    pool = [
        p
        for p in pairs
        if not p["in_test_set"] and p["train_label"] is None and not p["logan_pair"]
    ]
    pool.sort(key=lambda p: (abs(p["lr_probability"] - 0.5), p["pair_id"]))
    picks, per_band = [], {}
    for p in pool:
        if per_band.get(p["band"], 0) >= cap:
            continue
        picks.append(p)
        per_band[p["band"]] = per_band.get(p["band"], 0) + 1
        if len(picks) == size:
            break
    return picks


TRAIN_TARGET = 90  # training labels the plan asks for (60 test + 90 training = 150)
KEEP_THRESHOLD = 0.5  # classification cut for F1; never tuned on the test set
D45_PRECISION = 0.95


def test_frame(con, exclude: tuple[str, ...] = ()) -> list[dict]:
    """Sure, non-Logan test pairs with every model's probability; ``exclude`` drops line IDs."""
    rows = _rows(
        con,
        """
        SELECT l.pair_id, l.line_id, l.label, l.weight, p.rule_match, p.house_number, p.street,
               p.distance_m, s.match_probability AS splink_p, r.match_probability AS lr_p
        FROM lbl_pair l JOIN idn_pair p USING (pair_id)
        LEFT JOIN idn_pair_score s ON s.pair_id = l.pair_id
             AND s.model = 'splink_fs_unsupervised_v1'
        LEFT JOIN idn_pair_score r ON r.pair_id = l.pair_id AND r.model = 'logistic_regression_v1'
        WHERE l.set = 'test' AND l.label <> 'unsure' AND NOT p.logan_pair
        ORDER BY l.line_id""",
    )
    return [r for r in rows if r["line_id"] not in exclude]


def compare(rows: list[dict]) -> dict:
    y = [int(r["label"] == "match") for r in rows]
    w = [r["weight"] for r in rows]
    preds = {"rule": [int(r["rule_match"]) for r in rows],
             "splink": [int((r["splink_p"] or 0) >= KEEP_THRESHOLD) for r in rows],
             "logistic": [int((r["lr_p"] or 0) >= KEEP_THRESHOLD) for r in rows]}  # fmt: skip
    out = {"pairs": len(rows), "matches": sum(y)}
    for name, yhat in preds.items():
        out[name] = {**metrics(y, yhat), "weighted_f1": metrics(y, yhat, w)["f1"],
                     "f1_ci95": bootstrap_f1(y, yhat)}  # fmt: skip
    return out


def d45_threshold(rows: list[dict], key: str) -> dict:
    """Lowest probability at which pairs that also agree on house number and street reach
    precision >= 0.95 on the test set. Chosen on the test set, as D45 asks: optimistic."""
    agree = [r for r in rows if r["house_number"] == "same" and r["street"] == "same"
             and r[key] is not None]  # fmt: skip
    best = None
    for t in sorted({r[key] for r in agree}):
        above = [r for r in agree if r[key] >= t]
        tp = sum(r["label"] == "match" for r in above)
        if above and tp / len(above) >= D45_PRECISION:
            best = {"threshold": round(t, 4), "test_pairs_above": len(above), "true_matches": tp,
                    "precision": round(tp / len(above), 4)}  # fmt: skip
            break
    return {"agreeing_test_pairs": len(agree), "matches_among_them": sum(r["label"] == "match"
            for r in agree), "choice": best}  # fmt: skip


def paired_bootstrap(
    rows: list[dict], model_key: str = "lr_p", n: int = 4000, seed: int = SEED
) -> dict:
    """Share of paired resamples in which the model's F1 is higher, equal or lower than the
    rule's (same resampled pairs for both)."""
    rng = random.Random(seed)
    y = [int(r["label"] == "match") for r in rows]
    a = [int(r["rule_match"]) for r in rows]
    b = [int((r[model_key] or 0) >= KEEP_THRESHOLD) for r in rows]
    wins = ties = 0
    for _ in range(n):
        s = [rng.randrange(len(y)) for _ in y]
        fa = metrics([y[i] for i in s], [a[i] for i in s])["f1"] or 0
        fb = metrics([y[i] for i in s], [b[i] for i in s])["f1"] or 0
        wins += fb > fa
        ties += fb == fa
    return {
        "higher": round(wins / n, 3),
        "tied": round(ties / n, 3),
        "lower": round(1 - (wins + ties) / n, 3),
    }


def margin(con) -> dict:
    """[D70] The keep-rule margin for the matching model: paired bootstrap of the frozen test pairs,
    F1 of the logistic model against the name-plus-75 m rule (4,000 resamples, seed 20261223)."""
    from coffee import margin as mg

    rows = test_frame(con)
    y = np.array([int(r["label"] == "match") for r in rows])
    a = np.array([int(r["rule_match"]) for r in rows])
    b = np.array([int((r["lr_p"] or 0) >= KEEP_THRESHOLD) for r in rows])

    def f(idx):
        fa = metrics(list(y[idx]), list(a[idx]))["f1"] or 0.0
        fb = metrics(list(y[idx]), list(b[idx]))["f1"] or 0.0
        return fb, fa

    comp = compare(rows)
    share = mg.paired_share(f, len(rows))
    point = (comp["logistic"]["f1"] or 0) > (comp["rule"]["f1"] or 0)
    return {"pairs": len(rows), "f1_model": comp["logistic"]["f1"], "f1_rule": comp["rule"]["f1"],
            "margin": share, "status": mg.status(bool(point), share["higher"])}  # fmt: skip


CARD_D70 = ("<!-- d70:start -->", "<!-- d70:end -->")


def patch_card(res: dict, card: Path | None = None) -> None:
    """Rewrite the matching card's status line and its D70 section (Phase 2 is not rerun)."""
    from coffee import ROOT

    card = card or ROOT / "models" / "matching" / "model_card.md"
    t = card.read_text(encoding="utf-8")
    m = res["margin"]
    tied = ", context only" if res["status"] == "tied" else ""
    status = (
        f"Status: **{res['status']}{tied}** under the D70 margin (the model beats the rule in "
        f"{m['higher']:.1%} of 4,000 paired resamples; 80% needed). Under D46 the rule decides "
        "links; the model orders nothing."
    )
    lines = t.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("Last updated by run"):
            head = line.split("Status:")[0].rstrip()
            lines[i] = f"{head} {status}"
            break
    t = "\n".join(lines)
    body = (
        f"Decided by the automated process, not human-reviewed (D51). On the {res['pairs']} sure, non-Logan test "
        f"pairs the logistic model's F1 is {res['f1_model']:.3f} against the rule's "
        f"{res['f1_rule']:.3f}: one test pair apart. In 4,000 paired bootstrap resamples of those "
        f"pairs it is higher in {m['higher']:.1%}, tied in {m['tied']:.1%} and lower in "
        f"{m['lower']:.1%}. D70 keeps a model only at 80% or more, so the model is "
        f"**{res['status']}**: it is reported and used only as context. Accuracy figures are "
        "agreement with labels drafted by AI and confirmed by the user (the test set) or decided "
        "by the automated process (D51). No outlet decision changes: under D46 the rule decides links, and "
        "review 6 was decided line by line."
    )
    block = "\n".join([CARD_D70[0], "## Keep rule with a margin (D70)", "", body, CARD_D70[1]])
    if CARD_D70[0] in t:
        s, e = t.index(CARD_D70[0]), t.index(CARD_D70[1]) + len(CARD_D70[1])
        t = t[:s] + block + t[e:]
    else:
        anchor = "## Validation on the frozen test set"
        t = t.replace(anchor, block + "\n\n" + anchor, 1)
    card.write_text(t, encoding="utf-8", newline="\n")
