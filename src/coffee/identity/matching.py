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


def write_batch(con, picks: list[dict], path: Path) -> int:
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
                "batch_id": f"B1-{i:02d}",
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
    picks = select_batch(scored)
    leaked = [p["pair_id"] for p in picks if p["pair_id"] in test_ids]
    if leaked:
        raise RuntimeError(f"test pairs in the training batch: {leaked}")
    n = write_batch(con, picks, (field_dir or ROOT / "field") / "review5_batch1.csv")
    summary = summarize(scored, picks)
    summary["splink_version"] = scored_raw.attrs.get("splink_version")
    log_mlflow(run_id, summary)
    add_metric(
        con,
        "inv_match_unscored_pairs",
        summary["unscored"],
        run_id=run_id,
        unit="pairs",
        universe="candidate pairs",
        query="coffee.identity.matching",
    )
    write_report(summary, picks, run_id, report_dir or ROOT / "reports")
    print(
        f"match: {MODEL} scored {summary['scored']} of {summary['pairs']} candidate pairs; "
        f"review 5 batch 1: {n} pairs -> field/review5_batch1.csv"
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
