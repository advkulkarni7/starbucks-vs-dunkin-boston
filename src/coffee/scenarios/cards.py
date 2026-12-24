"""Model cards for the Phase 5 models (decided by the automated process, not human-reviewed, D51)."""

from __future__ import annotations

from coffee import ROOT


def survival_card(res: dict, run_id: str) -> None:
    sc = res.get("scores", {})
    status = ("random survival forest kept" if res.get("keep_rsf") else
              "Cox kept (the random survival forest did not beat it)" if res.get("keep_cox") else
              "dropped: descriptive Kaplan-Meier curves only (D26)")  # fmt: skip
    L = [
        "# Model card: survival (store success), Phase 5B",
        "",
        f"Run `{run_id}`. Status: **{status}**. Decided by the automated process, not human-reviewed (D51). "
        "Outputs are **modeled** survival probabilities, not predictions of any real store's fate.",
        "",
        f"Data: {res['lives']} store lives (joined reading, D34, D39) with a point; {res['observed_openings']} "
        f"with an observed opening (2008 or later) enter the models; {res['events']} real closures among them.",
        "",
        "Features as of the opening year (D20): jobs within 10 minutes from that year's LODES; other "
        "coffee-first and same-category stores open within 400 m on the opening date. **Static** "
        "(no history): betweenness and intersection density at the nearest edge, distance to the "
        "nearest rapid-transit entrance and to downtown. No 2025 model output is a feature (D20).",
        "",
    ]
    if sc:
        L += ["## Validation (5 spatial folds by neighborhood, out of fold)", "",
              "| Model | C-index | Integrated Brier (1-5 years) | Mean predicted 5-year survival | Kaplan-Meier 5-year (all) |",
              "| --- | ---: | ---: | ---: | ---: |",
              *[f"| {k} | {v['c_index']:.3f} | {v['ibs'] if v['ibs'] is None else round(v['ibs'], 3)} | "
                f"{v['mean_s5_predicted']:.3f} | {v['km_s5_observed']:.3f} |"
                for k, v in sc.items()],  # fmt: skip
              "",
              "Keep rules (D26): Cox needs a C-index of at least 0.60 and must beat Kaplan-Meier by "
              "category; the random survival forest must beat Cox. Proportional-hazards test, smallest "
              f"p-value: {res.get('ph_test_min_p')}.",
              "",
              "Cox hazard ratios (standardized features; above 1 means a higher closure hazard):", "",
              *[f"- {k}: {v:.3f}" for k, v in res.get("cox_hazard_ratios", {}).items()], ""]  # fmt: skip
    L += ["## Kaplan-Meier survival by category (observed openings)", "",
          "| Category | 1 year | 3 years | 5 years |", "| --- | ---: | ---: | ---: |",
          *[f"| {k} | {v['s1']:.3f} | {v['s3']:.3f} | {v['s5']:.3f} |" for k, v in res["km_by_category"].items()],
          "", f"Candidates scored (3- and 5-year survival, both brands): {res.get('candidates_scored', 0):,}.", ""]  # fmt: skip
    p = ROOT / "models" / "survival" / "model_card.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")


def suitability_card(res: dict, run_id: str) -> None:
    L = [
        "# Model card: suitability (where to open), Phase 5C",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). Positive-unlabeled learning "
        "(Elkan-Noto) with LightGBM, one model per brand; the score is a **modeled** percentile among "
        "candidates, not a probability that a store would succeed.",
        "",
        "Features (environment only): jobs and 2020 residents within a 10-minute walk, distance to "
        "rapid transit and downtown, other coffee-first stores within 400 m, commercial parcel. "
        "Excluded: same-brand distance and density (D08); predicted foot traffic (D32). Income and "
        "renter context are not loaded.",
        "",
        "## Temporal holdout (cutoff 1 Jan 2016, features as of 2016, D25)",
        "",
        "| Brand | Train positives | Test openings | Unlabeled | AUC model | AUC baseline (jobs + residents) "
        "| Precision in top 10% | Kept |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        *[
            f"| {b} | {v['train_positives']} | {v['test_openings']} | {v['unlabeled']:,} | "
            f"{v['auc_model']:.3f} | {v['auc_baseline']:.3f} | {v['precision_top10pct']:.3f} | "
            f"{'yes' if v['keep'] else 'no (context only)'} |"
            for b, v in res.items()
        ],  # fmt: skip
        "",
        "Keep rule (D26): temporal AUC at least 0.60 and above the baseline. A brand whose model "
        "is not kept shows its score as context only. With few test openings the AUC is noisy; a "
        "margin of a few hundredths over the baseline (Starbucks) means the score adds little beyond "
        "jobs plus residents. Unlabeled points include good sites no brand has used, so the AUC "
        "understates skill.",
        "",
    ]
    p = ROOT / "models" / "suitability" / "model_card.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")
