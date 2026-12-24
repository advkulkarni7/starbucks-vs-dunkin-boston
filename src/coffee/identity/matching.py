"""Phase 2 task 5, part 2: ``inventory --steps match``.

Fits a Fellegi–Sunter model with Splink on the records (no labels needed: u from random
sampling, m by expectation maximisation), scores every candidate pair, and writes the next
active-learning batch for review 5: the pairs the model is least sure about, never a test pair.
With labels (reviews 4 and 5) this module will also fit the logistic regression and compare both
against the rule on the frozen test set; that comes after the labels arrive.

Outputs: idn_pair_score (DuckDB), field/review5_batch1.csv, reports/02_matching.md, an MLflow run.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from coffee import ROOT, SEED
from coffee.governance import add_metric
from coffee.identity import training
from coffee.identity.license_parse import franchisee_labels
from coffee.identity.pairs import LABEL_COLS, TEST_SET, _rows, _side

MODEL = "splink_fs_unsupervised_v1"
BATCH_SIZE = 45
BAND_CAP = 15
DIST_KM = [0.025, 0.075, 0.15, 0.3]
NAME_JW = [0.95, 0.85]


def _settings():
    import splink.comparison_library as cl
    from splink import SettingsCreator, block_on

    return SettingsCreator(
        link_type="dedupe_only",
        unique_id_column_name="record_id",
        blocking_rules_to_generate_predictions=[block_on("brand")],
        comparisons=[
            cl.DistanceInKMAtThresholds("lat", "lng", DIST_KM),
            cl.JaroWinklerAtThresholds("name_norm", NAME_JW),
            cl.ExactMatch("house_number"),
            cl.ExactMatch("street_core"),
            cl.ExactMatch("zip5"),
            # gate is left out: only a few Logan rows carry one, so EM cannot estimate it; it stays
            # a pair feature for the labeled models.
        ],
    )


def fit_and_score(records: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Train without labels and return match probabilities for every same-brand record pair."""
    import splink
    from splink import Linker, block_on
    from splink.backends.duckdb import DuckDBAPI

    db = DuckDBAPI(":memory:")
    linker = Linker(db.register(records), _settings())
    # Prior: pairs that agree on brand, house number and street are near-certain matches.
    linker.training.estimate_probability_two_random_records_match(
        [block_on("brand", "house_number", "street_core")], recall=0.7
    )
    linker.training.estimate_u_using_random_sampling(max_pairs=1e6, seed=seed)
    linker.training.estimate_parameters_using_expectation_maximisation(
        block_on("brand", "street_core")
    )
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("brand", "zip5"))
    pred = linker.inference.predict().as_pandas_dataframe()
    out = pred[["record_id_l", "record_id_r", "match_weight", "match_probability"]].copy()
    out.attrs["splink_version"] = splink.__version__
    return out


def records_frame(con) -> pd.DataFrame:
    return pd.DataFrame(
        _rows(
            con,
            """
        SELECT record_id, brand, name_norm, house_number, street_core, zip5, gate,
               lat, lon AS lng FROM idn_record""",
        )
    )


def score_pairs(con, scored: pd.DataFrame) -> list[dict]:
    """Attach model scores to the candidate pairs (pairs are stored with a_id < b_id)."""
    lookup = {}
    for r in scored.itertuples(index=False):
        a, b = sorted((r.record_id_l, r.record_id_r))
        lookup[(a, b)] = (float(r.match_weight), float(r.match_probability))
    out = []
    for p in _rows(
        con,
        "SELECT pair_id, a_id, b_id, band, source_pair, in_test_set, "
        "rule_match FROM idn_pair ORDER BY pair_id",
    ):
        w, prob = lookup.get((p["a_id"], p["b_id"]), (None, None))
        out.append({**p, "model": MODEL, "match_weight": w, "match_probability": prob})
    return out


def select_batch(scored: list[dict], size: int = BATCH_SIZE, cap: int = BAND_CAP) -> list[dict]:
    """Most doubtful first (probability nearest 0.5), at most ``cap`` per distance band, never a
    test pair and never an unscored pair."""
    pool = [p for p in scored if not p["in_test_set"] and p["match_probability"] is not None]
    pool.sort(key=lambda p: (abs(p["match_probability"] - 0.5), p["pair_id"]))
    picks, per_band = [], {}
    for p in pool:
        if per_band.get(p["band"], 0) >= cap:
            continue
        picks.append(p)
        per_band[p["band"]] = per_band.get(p["band"], 0) + 1
        if len(picks) == size:
            break
    return picks


def write_batch(con, picks: list[dict], path: Path, prefix: str = "B1") -> int:
    """Write the review 5 batch; a file that already has labels is never overwritten."""
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            if any((r.get("label") or "").strip() for r in csv.DictReader(f)):
                print(f"match: {path} has labels; it is kept as is")
                return 0
    recs = {r["record_id"]: r for r in _rows(con, "SELECT * FROM idn_record")}
    names = {
        r["record_id"]: r["name"]
        for r in _rows(
            con,
            """
        SELECT l.observation_id AS record_id, n.name_raw AS name FROM obs_license l
        JOIN stg_license_norm n ON n.snapshot_id = l.snapshot_id
         AND n.row_number = l.row_number AND n.brand = l.brand
        UNION ALL SELECT observation_id, name FROM ev_brand_place""",
        )
    }
    labels = franchisee_labels(con)
    pair_rows = {p["pair_id"]: p for p in _rows(con, "SELECT * FROM idn_pair")}
    rows = []
    for i, p in enumerate(sorted(picks, key=lambda p: (p["band"], p["pair_id"])), 1):
        full = pair_rows[p["pair_id"]]
        sides = []
        for rid in (full["a_id"], full["b_id"]):
            r = dict(recs[rid])
            r.update(name=names.get(rid), address=r["address"])
            sides.append(_side(r, labels))
        rows.append(
            {
                "batch_id": f"{prefix}-{i:02d}",
                "pair_id": p["pair_id"],
                "brand": full["brand"],
                "distance_m": "" if full["distance_m"] is None else round(full["distance_m"]),
                **{f"a_{k}": v for k, v in sides[0].items()},
                **{f"b_{k}": v for k, v in sides[1].items()},
                **{c: "" for c in LABEL_COLS},
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def run_match(
    cfg,
    con,
    run_id: str,
    args=None,
    *,
    report_dir: Path | None = None,
    field_dir: Path | None = None,
) -> dict:
    test_ids = {p["pair_id"] for p in json.loads(TEST_SET.read_text(encoding="utf-8"))["pairs"]}
    scored_raw = fit_and_score(records_frame(con))
    scored = score_pairs(con, scored_raw)
    frame = pd.DataFrame(
        [
            {k: p[k] for k in ("pair_id", "model", "match_weight", "match_probability")}
            for p in scored
        ]
    )
    con.register("_s", frame)
    con.execute("CREATE OR REPLACE TABLE idn_pair_score AS SELECT * FROM _s")
    con.unregister("_s")
    field = field_dir or ROOT / "field"
    from coffee.identity import training

    labels, problems = training.load_labels(con, field)
    if not labels:
        picks = select_batch(scored)
        leaked = [p["pair_id"] for p in picks if p["pair_id"] in test_ids]
        if leaked:
            raise RuntimeError(f"test pairs in the training batch: {leaked}")
        n = write_batch(con, picks, field / "review5_batch1.csv")
        summary = summarize(scored, picks)
        summary["splink_version"] = scored_raw.attrs.get("splink_version")
        log_mlflow(run_id, summary)
        write_report(summary, picks, run_id, report_dir or ROOT / "reports")
        print(f"match: cold start; review 5 batch 1: {n} pairs -> field/review5_batch1.csv")
        return {"summary": summary}
    rule = training.score_rule_on_test(con)
    model, lr_pairs = training.fit_lr(con)
    frame = pd.DataFrame(
        [
            {
                "pair_id": p["pair_id"],
                "model": "logistic_regression_v1",
                "match_weight": None,
                "match_probability": p["lr_probability"],
            }
            for p in lr_pairs
        ]
    )
    con.register("_lr", frame)
    con.execute("DELETE FROM idn_pair_score WHERE model = 'logistic_regression_v1'")
    con.execute("INSERT INTO idn_pair_score SELECT * FROM _lr")
    con.unregister("_lr")
    batches = sorted(field.glob("review5_batch*.csv"))
    last = batches[-1] if batches else None
    pending = last is not None and not any(
        (r.get("label") or "").strip() for r in training._read(last)
    )
    n_train = sum(lb["set"] == "train" for lb in labels)
    pending = pending or n_train >= training.TRAIN_TARGET  # no new batch past the target
    nxt, picks, n = None, [], 0
    if not pending:
        nxt = len(batches) + 1
        picks = training.select_next(lr_pairs, BATCH_SIZE, BAND_CAP)
        leaked = [p["pair_id"] for p in picks if p["pair_id"] in test_ids]
        if leaked:
            raise RuntimeError(f"test pairs in the training batch: {leaked}")
        n = write_batch(con, picks, field / f"review5_batch{nxt}.csv", prefix=f"B{nxt}")
    summary = {
        "labels": _label_counts(labels),
        "problems": problems,
        "rule": rule,
        "lr_train": model.n_train_,
        "lr_train_match": model.n_train_match_,
        "next_batch": nxt,
        "next_batch_lines": n,
        "next_batch_bands": dict(__import__("collections").Counter(p["band"] for p in picks)),
        "next_batch_prob": (
            round(min(p["lr_probability"] for p in picks), 3),
            round(max(p["lr_probability"] for p in picks), 3),
        )
        if picks
        else None,
        "splink_version": scored_raw.attrs.get("splink_version"),
        "n_train_lines": n_train,
    }
    rows = training.test_frame(con)
    comp = training.compare(rows)
    sens = training.compare(training.test_frame(con, exclude=("T39", "T47")))
    best = max(("logistic", "splink"), key=lambda m: comp[m]["f1"] or 0)
    summary["paired"] = training.paired_bootstrap(rows)
    # [D70] kept only above the margin (80% of paired resamples); else tied, context only
    summary["d70"] = training.margin(con)
    beats = (comp[best]["f1"] or 0) > (comp["rule"]["f1"] or 0)
    keep = beats and summary["d70"]["status"] == "kept"
    summary.update(
        comparison=comp,
        sensitivity=sens,
        best=best,
        keep=keep,
        d45={
            "logistic": training.d45_threshold(rows, "lr_p"),
            "splink": training.d45_threshold(rows, "splink_p"),
        },
    )
    for m in ("rule", "splink", "logistic"):
        add_metric(
            con,
            f"match_test_f1_{m}",
            comp[m]["f1"],
            run_id=run_id,
            unit="share",
            label="observed",
            universe="frozen test set, sure non-Logan pairs",
            query="coffee.identity.training",
        )
    log_labeled_mlflow(run_id, summary)
    summary["history"] = record_evaluation(run_id, summary, field)
    for k, v in (
        ("precision", rule["unweighted"]["precision"]),
        ("recall", rule["unweighted"]["recall"]),
        ("f1", rule["unweighted"]["f1"]),
        ("f1_weighted", rule["weighted"]["f1"]),
    ):
        add_metric(
            con,
            f"match_rule_{k}",
            v,
            run_id=run_id,
            unit="share",
            label="observed",
            universe="frozen test set, unsure excluded",
            query="coffee.identity.training",
        )
    write_card(summary, run_id)
    training.patch_card(summary["d70"])
    write_labeled_report(summary, run_id, report_dir or ROOT / "reports")
    print(
        f"match: rule on the test set: precision {_f(rule['unweighted']['precision'])}, "
        f"recall {_f(rule['unweighted']['recall'])}, F1 {_f(rule['unweighted']['f1'])}; "
        + (f"review 5 batch {nxt}: {n} pairs" if nxt else "a batch is still unlabeled")
    )
    return {"summary": summary}


def summarize(scored: list[dict], picks: list[dict]) -> dict:
    from collections import Counter

    probs = [p["match_probability"] for p in scored if p["match_probability"] is not None]
    bins = Counter(
        "under 0.05"
        if x < 0.05
        else "0.05-0.5"
        if x < 0.5
        else "0.5-0.95"
        if x < 0.95
        else "0.95 and over"
        for x in probs
    )
    return {
        "pairs": len(scored),
        "scored": len(probs),
        "unscored": len(scored) - len(probs),
        "bins": dict(bins),
        "rule_vs_model": {
            "rule match, model >= 0.5": sum(
                p["rule_match"] and (p["match_probability"] or 0) >= 0.5 for p in scored
            ),
            "rule match, model < 0.5": sum(
                p["rule_match"] and (p["match_probability"] or 0) < 0.5 for p in scored
            ),
            "rule non-match, model >= 0.5": sum(
                not p["rule_match"] and (p["match_probability"] or 0) >= 0.5 for p in scored
            ),
        },
        "batch_by_band": dict(Counter(p["band"] for p in picks)),
        "batch_prob_range": (
            round(min(p["match_probability"] for p in picks), 3),
            round(max(p["match_probability"] for p in picks), 3),
        )
        if picks
        else None,
    }


def log_mlflow(run_id: str, summary: dict) -> None:
    import mlflow

    from coffee.tracking import ensure_experiment, use_local_store

    use_local_store()
    ensure_experiment("store_matching")
    with mlflow.start_run(run_name=f"{MODEL}-{run_id}"):
        mlflow.log_params(
            {
                "model": MODEL,
                "seed": SEED,
                "distance_km": DIST_KM,
                "name_jw": NAME_JW,
                "blocking": "brand",
                "splink": summary.get("splink_version"),
            }
        )
        mlflow.log_metrics(
            {"pairs_scored": summary["scored"], "pairs_unscored": summary["unscored"]}
        )
        mlflow.set_tags(
            {
                "stage": "cold start, no labels",
                "run_id": run_id,
                "keep_or_drop": "not decided: needs the labeled test set",
            }
        )


def write_report(s: dict, picks: list[dict], run_id: str, report_dir: Path) -> None:
    order = ["under 0.05", "0.05-0.5", "0.5-0.95", "0.95 and over"]
    lines = [
        "# Phase 2 task 5: matching model, cold start",
        "",
        f"Run `{run_id}`. Model `{MODEL}`: Splink {s.get('splink_version')} Fellegi–Sunter, "
        "trained without labels (u by random sampling, m by expectation maximisation blocked on "
        "brand + street and brand + ZIP). Comparisons: distance (25, 75, 150, 300 m), name "
        "Jaro–Winkler (0.95, 0.85), house number, street and ZIP (gate is too sparse for EM: only "
        "a "
        "few Logan rows carry one; it stays a feature for the labeled models). Scores are "
        "**modeled** "
        "match probabilities; they rank pairs and decide nothing [D05, D18, D45].",
        "",
        f"Scored {s['scored']} of {s['pairs']} candidate pairs ({s['unscored']} unscored).",
        "",
        "| Modeled match probability | Pairs |",
        "| --- | ---: |",
        *[f"| {b} | {s['bins'].get(b, 0)} |" for b in order],
        "",
        "Against the rule baseline (same brand within 75 m): "
        + "; ".join(f"{k}: {v}" for k, v in s["rule_vs_model"].items())
        + ".",
        "",
        f"Review 5, batch 1: {len(picks)} pairs, most doubtful first (modeled probability "
        f"{s['batch_prob_range'][0]} to {s['batch_prob_range'][1]}), at most {BAND_CAP} per "
        f"distance band ({s['batch_by_band']}), no test pair.",
        "",
        "Not yet possible: precision, recall and F1 for the rule and the model, the logistic "
        "regression, the keep-or-drop call and the D45 auto-accept threshold all need the "
        "labeled test set (review 4).",
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "02_matching.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )


def _f(x) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def _label_counts(labels: list[dict]) -> dict:
    from collections import Counter

    return {
        k: dict(Counter(lb["label"] for lb in labels if lb["set"] == k)) for k in ("test", "train")
    }


def _row(name: str, m: dict) -> str:
    lo, hi = m["f1_ci95"]
    return (
        f"| {name} | {_f(m['precision'])} | {_f(m['recall'])} | {_f(m['f1'])} "
        f"({lo:.3f}–{hi:.3f}) | {_f(m['weighted_f1'])} |"
    )


def _comparison_lines(s: dict) -> list[str]:
    c, z = s["comparison"], s["sensitivity"]
    return [
        f"Test pairs scored: {c['pairs']} (sure labels, Logan pairs left out: the Logan rule "
        f"decides those in review 7); {c['matches']} matches. Cut at probability "
        f"{training.KEEP_THRESHOLD} for the models, never tuned on the test set.",
        "",
        "| Model | Precision | Recall | F1 (95% bootstrap) | F1 weighted to all pairs |",
        "| --- | ---: | ---: | ---: | ---: |",
        _row("Rule: same brand within 75 m (baseline)", c["rule"]),
        _row("Splink Fellegi–Sunter, unsupervised", c["splink"]),
        _row(f"Logistic regression, {s['lr_train']} training labels", c["logistic"]),
        "",
        f"**Keep or drop:** the better model is the {s['best']} model; it "
        + (
            "scores a higher F1 than the rule, which meets the keep rule, so it is **kept**; the "
            "result is **statistically indistinguishable from the rule** (in 4,000 paired "
            f"resamples the model is higher {s['paired']['higher']:.0%}, tied "
            f"{s['paired']['tied']:.0%}, lower {s['paired']['lower']:.0%}). Under D46 it only "
            "orders the uncertain band."
            if s["keep"]
            else "**does not beat** the rule on F1, so under D17 it is **dropped and reported as "
            "dropped**; the rule orders the review queue."
        ),
        "",
        f"Sensitivity: if T39 and T47 (the two far-apart test matches, which D47 reads as unsure: "
        f"different parcels) were left out, {z['pairs']} pairs: rule F1 {_f(z['rule']['f1'])}, "
        "Splink "
        f"F1 {_f(z['splink']['f1'])}, logistic F1 {_f(z['logistic']['f1'])}. The test labels are "
        "unchanged: they are yours, and changing them after scoring would bias the comparison.",
    ]


def _d45_lines(s: dict) -> list[str]:
    out = []
    for m in ("logistic", "splink"):
        d = s["d45"][m]
        ch = d["choice"]
        out.append(
            f"- {m}: {d['agreeing_test_pairs']} test pairs agree on house number and street "
            f"({d['matches_among_them']} matches). "
            + (
                f"Threshold {ch['threshold']}: {ch['test_pairs_above']} pairs above it, "
                f"{ch['true_matches']} true matches, precision {ch['precision']}."
                if ch
                else "No threshold reaches precision 0.95."
            )
        )
    return out


def write_card(s: dict, run_id: str) -> None:
    lines = [
        "# Model card: store matching (Phase 2 task 5)",
        "",
        f"Last updated by run `{run_id}`. Status: "
        + (
            "**kept under the keep rule, statistically indistinguishable from the rule**"
            if s["keep"]
            else "**dropped (D17)**: the rule baseline orders the queue"
        )
        + ".",
        "",
        "## Purpose",
        "",
        "Rank candidate record pairs (license rows, Overture and OSM places) by how likely they "
        "are the same physical outlet. The model orders review and, under D45, auto-accepts only "
        "high-confidence links that also agree on house number and street. It never merges "
        "records by itself; outlet decisions stay with the user [D05, D18, D45].",
        "",
        "## Data",
        "",
        "S01 licenses (snapshot 24 Dec 2026), Overture places release 2026-12-16.0, OpenStreetMap "
        "Massachusetts extract of 23 Dec 2026, FY26 parcels (S12) for the far-apart rule. "
        "Candidate pairs: same brand within 300 m, or on the same street when one side has no "
        "coordinates.",
        "",
        "## Labels and their provenance",
        "",
        f"- Test set (review 4): 60 pairs frozen before any label; {s['labels']['test']}. **These "
        "labels were drafted by AI and confirmed by the user**, entered via chat on 24 Dec 2026. "
        "Test metrics measure agreement with AI-drafted, user-confirmed labels, not independent "
        "hand labels.",
        f"- Training (review 5, batches 1-2): {s['labels']['train']}. Drafted by the automated process and "
        "confirmed by the user; every change from the draft is noted on its line.",
        "- Unsure labels are counted but enter no metric.",
        "- Logan rule (all reviews): match only when both records name the same gate or counter; "
        "non_match when they name different gates or terminals; unsure otherwise. License points "
        "at Logan are shared terminal points, so distance proves nothing there; Logan pairs are "
        "left out of training, model scoring and auto-accept (review 7 decides).",
        "- Far-apart rule, corrected (D47): a point on no parcel takes the nearest parcel "
        "within 30 m; a second counter is signaled only by two or more same-brand licenses on "
        "the parcel. Same brand on the same parcel with no such signal: match, even far apart or "
        "with different house numbers; with the signal, or on different parcels: unsure. "
        "Applied to batch 2 (12 labels changed); the frozen test labels are not changed.",
        "",
        "## Validation on the frozen test set",
        "",
        *_comparison_lines(s),
        "",
        *_history_lines(s),
        "",
        *label_change_lines(),
        "## D45 auto-accept threshold (chosen on the test set, precision at least 0.95)",
        "",
        *_d45_lines(s),
        "",
        "The threshold is chosen and checked on the same 60 test pairs, so its precision is "
        "optimistic; the blind audit (20 accepted, 20 rejected links) checks it independently.",
        "",
        "## Limits",
        "",
        "- Few labels (60 test, 90 training; many unsure); intervals are wide.",
        "- Logan, 100 Legends, UMass Boston, Fenway Park and South Station need the case studies "
        "or the locator checklist.",
        "",
        "## Intended and prohibited uses",
        "",
        "Intended: ordering review and auto-accepting only clear links (D45). Prohibited: claims "
        "about sales, customer counts, market share or a chain’s intent.",
    ]
    path = ROOT / "models" / "matching" / "model_card.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


LABEL_CHANGES = ROOT / "models" / "matching" / "label_changes.json"
CHANGES_HEAD = "## Changes after the last evaluation"
OLD_HEADS = ("## Label changes after the last evaluation",)


def label_change_lines(path: Path = LABEL_CHANGES) -> list[str]:
    """The model card section for what changed after the last evaluation without a retrain:
    relabeled lines (which, from what to what, under which rule) and other changes (``text``),
    each with why there was no retrain."""
    if not path.exists():
        return []
    out = [CHANGES_HEAD, ""]
    for c in json.loads(path.read_text(encoding="utf-8")):
        if "text" in c:
            out.append(f"- {c['date']}: {c['text']}")
        else:
            out.append(
                f"- {c['date']}: {', '.join(c['lines'])} relabeled {c['from']} to {c['to']} under "
                f"{c['rule']}. {c['why']}"
            )
        out.append(f"  - **Not retrained.** {c['no_retrain']}")
    return out + [""]


def refresh_card_label_changes(card: Path | None = None, path: Path = LABEL_CHANGES) -> None:
    """Put the label-change section into the current card without rerunning the evaluation."""
    card = card or ROOT / "models" / "matching" / "model_card.md"
    text = card.read_text(encoding="utf-8")
    nxt = "## D45 auto-accept threshold"
    for head in (CHANGES_HEAD, *OLD_HEADS):
        if head in text:
            text = text[: text.index(head)] + text[text.index(nxt) :]
    section = "\n".join(label_change_lines(path))
    text = text.replace(nxt, section + "\n" + nxt if section else nxt, 1)
    card.write_text(text, encoding="utf-8", newline="\n")


def write_labeled_report(s: dict, run_id: str, report_dir: Path) -> None:
    lines = [
        "# Phase 2 task 5: matching, labeled stage",
        "",
        f"Run `{run_id}`. Labels: test {s['labels']['test']}, training {s['labels']['train']} "
        f"({s['n_train_lines']} training lines; the plan's target is {training.TRAIN_TARGET}, "
        "so no new batch is built).",
        *([f"Problem lines left out: {s['problems']}"] if s["problems"] else []),
        "",
        "## Keep or drop against the rule baseline",
        "",
        *_comparison_lines(s),
        "",
        *_history_lines(s),
        "",
        "## D45 auto-accept threshold",
        "",
        *_d45_lines(s),
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "02_matching_labeled.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )


def log_labeled_mlflow(run_id: str, s: dict) -> None:
    import mlflow

    from coffee.tracking import ensure_experiment, use_local_store

    use_local_store()
    ensure_experiment("store_matching")
    with mlflow.start_run(run_name=f"logistic_regression_v1-{run_id}"):
        mlflow.log_params(
            {
                "model": "logistic_regression_v1",
                "seed": SEED,
                "train_labels": s["lr_train"],
                "cut": training.KEEP_THRESHOLD,
            }
        )
        for m in ("rule", "splink", "logistic"):
            for k in ("precision", "recall", "f1"):
                v = s["comparison"][m][k]
                if v is not None:
                    mlflow.log_metric(f"{m}_{k}", v)
        mlflow.set_tags(
            {
                "run_id": run_id,
                "keep_or_drop": "keep" if s["keep"] else "drop",
                "best_model": s["best"],
                "labels": "AI-drafted, user-confirmed",
            }
        )


EVALS = ROOT / "models" / "matching" / "evaluations.json"


def record_evaluation(run_id: str, s: dict, field: Path) -> list[dict]:
    """Append this evaluation to models/matching/evaluations.json (earlier results are kept)."""
    import datetime as dt

    hist = json.loads(EVALS.read_text(encoding="utf-8")) if EVALS.exists() else []
    if any(h["run_id"] == run_id for h in hist):
        return hist
    notes = " ".join(
        (r.get("notes") or "") for p in field.glob("review5_batch*.csv") for r in training._read(p)
    )
    rule = "D47 (corrected far-apart rule)" if "D47" in notes else "review 5 parcel rule"
    c = s["comparison"]
    hist.append(
        {
            "run_id": run_id,
            "date": dt.date.today().isoformat(),
            "test_pairs": c["pairs"],
            "labeling_rule": rule,
            "train_labels": s["lr_train"],
            "f1": {
                m: round(c[m]["f1"], 3) if c[m]["f1"] is not None else None
                for m in ("rule", "splink", "logistic")
            },
            "best": s["best"],
            "keep": s["keep"],
            "note": (
                "Second evaluation, after a correction to the labeling rule (D47: batch 2 "
                "relabeled; test labels unchanged)."
                if len(hist) == 1
                else ""
            ),
        }
    )
    EVALS.write_text(json.dumps(hist, indent=2) + "\n", encoding="utf-8", newline="\n")
    return hist


def _history_lines(s: dict) -> list[str]:
    hist = s.get("history") or []
    if not hist:
        return []
    lines = [
        "## Evaluation history (every evaluation is kept)",
        "",
        "| Run | Labeling rule | Training labels | Test pairs | Rule F1 | Splink F1 | "
        "Logistic F1 | Result |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for h in hist:
        f = h["f1"]
        lines.append(
            f"| {h['run_id']} | {h['labeling_rule']} | {h['train_labels']} | "
            f"{h['test_pairs']} | {f['rule']} | {f['splink']} | {f['logistic']} | "
            f"{'kept' if h['keep'] else 'dropped'} ({h['best']}) |"
        )
    if len(hist) > 1:
        lines += [
            "",
            "The second evaluation followed a correction to the labeling rule (D47): "
            "batch 2 was relabeled and the model retrained once; the frozen test labels "
            "did not change. The first result stays above for comparison.",
        ]
    return lines
