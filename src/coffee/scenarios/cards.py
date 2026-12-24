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
