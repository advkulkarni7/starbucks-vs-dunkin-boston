# Phase 5G: optimization and robustness

Run `r20261224T202811Z`. Decided by the automated process, not human-reviewed (D51). Scores are **modeled** shares of new reach (100 × [α R + (1 − α) J]); sales objectives are **projected**. Grid: 3 walk limits × 3 speeds × 5 weights × 2 venue sets = 90 runs per resident baseline, 180 per brand (D27). Runs whose limit exceeds the stored 900 s catchment (15 min at 96 m/min) are truncated at 900 s: 40 of 360 runs.

## Dunkin

- Base-setting pick (10 min, 80 m/min, α 0.5, primary, 2020 residents): **K-0500828000** on Warren Avenue #1 (score 1.70); top site in 4 of 180 runs.
- Regret (best score minus the pick's, per run): worst 5.33, median 1.76.
- Reversal (one setting changed from the base flips the pick): limit_min = 5 (new top site K-0401115000); speed = 60 (new top site K-0500706000); alpha = 1.0 (new top site K-1202530000); venue_set = secondary_set (new top site K-2100470000); alpha = 0.25 (new top site K-2101595000); alpha = 0.0 (new top site K-2100480000).
- Best pair, access (unconstrained): K-0500828000 + K-2100480000 (3.40); distinct corridors: K-0500828000 + K-2100480000 (3.40).
- Pair baselines: naive top two 3.40; greedy 3.40; random pairs mean 0.61 (P90 1.29).
- Best pair, projected net new sales (P50): K-2100404000 + K-0401850000 (383.7; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo).
- Best pair, commuter detour gain (residents within 15 min of rapid transit newly able to pass the brand within 2 extra minutes, modeled): K-0305550000 + K-0106342000 (23,286 residents); best single K-0106342000 (13,210).
- Pairs enumerated: 1,502,511 (every pair of the brand's candidates). Pareto frontier on new residents and new jobs: 7 candidates; the best single site is on it.
- H2 (residents against jobs): corridor-score Spearman between α = 1 and α = 0 is 0.66; top three at α = 1: Blue Hill Avenue #1, Stanwood Street #1, Waltham Street #1; at α = 0: Alcorn Street #1, Commonwealth Avenue Frontage Road Eastbound #4, Braves Field Way #1; the leading corridor flips.

Robust and baseline-sensitive corridors (top three in at least 63 of 90 runs):

| Corridor | Runs (2020 residents) | Runs (modeled residents) | Label |
| --- | ---: | ---: | --- |
| none | | | |

## Starbucks

- Base-setting pick (10 min, 80 m/min, α 0.5, primary, 2020 residents): **K-0801948000** on Washington Street #2 (score 2.35); top site in 6 of 180 runs.
- Regret (best score minus the pick's, per run): worst 6.00, median 0.91.
- Reversal (one setting changed from the base flips the pick): limit_min = 5 (new top site K-0304599000); speed = 60 (new top site K-0402246000); alpha = 1.0 (new top site K-0901063000); alpha = 0.75 (new top site K-0901063000); alpha = 0.0 (new top site K-2101595000); speed = 96 (new top site K-0901150000).
- Best pair, access (unconstrained): K-0801948000 + K-2101595000 (4.35); distinct corridors: K-0801948000 + K-2101595000 (4.35).
- Pair baselines: naive top two 2.50; greedy 4.35; random pairs mean 1.10 (P90 1.96).
- Best pair, projected net new sales (P50): K-2100404000 + K-0800990000 (13,365,781.2; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo).
- Best pair, commuter detour gain (residents within 15 min of rapid transit newly able to pass the brand within 2 extra minutes, modeled): K-0106342000 + K-0105367000 (24,810 residents); best single K-0106342000 (13,210).
- Pairs enumerated: 1,502,511 (every pair of the brand's candidates). Pareto frontier on new residents and new jobs: 9 candidates; the best single site is on it.
- H2 (residents against jobs): corridor-score Spearman between α = 1 and α = 0 is 0.48; top three at α = 1: Camden Street #1, Tremont Street #5, Northampton Street #1; at α = 0: Commonwealth Avenue Frontage Road Eastbound #4, Alcorn Street #1, Braves Field Way #1; the leading corridor flips.

Robust and baseline-sensitive corridors (top three in at least 63 of 90 runs):

| Corridor | Runs (2020 residents) | Runs (modeled residents) | Label |
| --- | ---: | ---: | --- |
| none | | | |
