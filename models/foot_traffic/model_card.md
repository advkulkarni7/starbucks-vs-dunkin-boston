# Model card: foot traffic

Run `r20261224T202657Z`. Status: **kept (beats its baseline in at least 80% of resamples)**. Every modeling call is decided by the automated process, not human-reviewed. Outputs are **modeled** (or an **index** when the model is dropped).

## Labels

MPO weekday pedestrian (P) counts, 7-9 a.m., every movement summed, pedestrians per hour; 2020-2021 excluded, count year a feature. 74 locations in 25 towns (16 in Boston), 195 sessions (regional counts, because Boston alone has too few count locations).

## Features (statewide coverage, straight-line buffers)

jobs_400, res_400, entries_400, food_retail_400, junctions_400, jobs_800, res_800, college_m, hospital_m, downtown_m, count_year. Station entries are 2025 gated entries, a feature only; they post-date most count years. No Boston-only layer is used.

## Validation (leave-town-out, 5 folds)

| Model | Spearman | RMSE (log1p pedestrians per hour) |
| --- | ---: | ---: |
| LightGBM, monotone density features | 0.790 | 1.037 |
| Baseline: log-linear direct demand (five features) | 0.637 | 1.343 |

Keep rule: beat the baseline on Spearman, in at least 80% of 4,000 paired bootstrap resamples of the 74 locations: it beats it in 99.6% → **kept**.

Final test on the 16 Boston locations (trained on the other towns): model Spearman 0.745 (RMSE 1.153); baseline 0.365 (1.520). The 18 planned field count sessions were not done (dropped under their stop rule).

## Prediction

LightGBM with monotone density features for the middle estimate; the low and high (10th and 90th percentile) estimates from its leave-town-out residuals (modeled pedestrians per hour, weekday 7-9 a.m.). Segments: every edge within 15 minutes of an outlet door (268,394). Table `pred_foot_traffic`.

## Interpretation (mean absolute SHAP, log scale)

- downtown_m: 0.4382
- res_800: 0.4225
- jobs_400: 0.3448
- jobs_800: 0.3115
- college_m: 0.195
- hospital_m: 0.1837
- junctions_400: 0.115
- count_year: 0.1019
- food_retail_400: 0.0834
- res_400: 0.0273
- entries_400: 0.0066
