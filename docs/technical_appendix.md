# Technical appendix

By Advait Kulkarni. The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels. Labels: observed, modeled, projected (honesty rules).

## Data model

DuckDB warehouse, EPSG:26986 for analysis and EPSG:4326 for exchange; one stated grain per table (docs/plan.md, Data model). Tables built in this project, with exact row counts at the Phase 6 export:

| Table | Rows |
| --- | ---: |
| `dim_outlet` | 259 |
| `idn_disposition` | 884 |
| `net_point` | 7,348 |
| `od_access` | 49,009 |
| `od_transit` | 34,878 |
| `mart_origin_access` | 6,156 |
| `pred_population` | 6,077 |
| `pred_foot_traffic` | 268,394 |
| `cand_point` | 1,737 |
| `cand_gain` | 10,404 |
| `pred_survival` | 3,474 |
| `pred_suitability` | 3,474 |
| `proj_sales` | 400 |
| `proj_growth` | 319 |
| `opt_runs` | 360 |
| `mart_candidate_card` | 12 |
| `opt_strategy_robust` | 1,104 |
| `diag_job_block` | 23 |
| `proj_sales_set_aside` | 400 |
| `diag_job_place` | 23 |
| `proj_sales_d73` | 400 |

## Routing assumptions

<!-- settings -->
- Walkable OpenStreetMap classes (D55); trunk roads only with foot access or a sidewalk; barriers removed; connections only at shared nodes; a crossing penalty at major-road crossings.
- Points snap to the nearest street-level segment (D56, D58); fragments within 100 m re-snap to the main graph (D60); quarantined origins move within their block or are excluded with a reason (D57).
- 80 m/min base walking speed; 60 and 96 m/min in the grid; walk limits 5, 10 and 15 minutes.
- A rapid-transit entrance counts only if the GTFS pathways lead from it to a platform (D67).
<!-- /settings -->

## ML validation

Every keep rule carries a margin (D70): the model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples of its test set; otherwise it is tied and used only as context.

| Model | Test | Model | Baseline | Ahead in resamples | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| Store matching (D45, D46) | F1, frozen test pairs | 0.955 | 0.952 | 53.3% | tied, context only |
| Population (D19, D61) | held-out MAE by neighborhood | 16.84 | 20.55 | 100.0% | kept |
| Foot traffic (D35, D62) | leave-town-out Spearman | 0.790 | 0.637 | 99.6% | kept |
| Survival, Cox (D34, D39) | C-index | 0.645 | 0.618 | 81.2% | kept |
| Survival, random survival forest | C-index | 0.609 | 0.645 | 16.8% | dropped (below Cox) |
| Suitability, Dunkin' (D25, D32) | temporal AUC | 0.670 | 0.498 | 98.7% | kept |
| Suitability, Starbucks | temporal AUC | 0.731 | 0.730 | 48.8% | tied, context only |
| Corridor types | bootstrap ARI (median) | 0.94 | — | 90.0% of refits stable | kept |

## One wrong calculation and its correction

<!-- settings -->
Dated history, quoted from the archived report (`reports/04_gate_report.md`, erratum), not a live metric: the first transit build let 43 of 3,346 eligible origins walk to an exit-only door. The feed's own pathways settle which doors can be entered, so 18 of 270 rapid-transit entrances were excluded (D67) and everything downstream was rerun. The 2-minute detour share for Dunkin' moved from 28.0% to 29.2%; picks, pairs and sales did not change.
<!-- /settings -->

Current value: 29.2% (Dunkin', 2 minutes).

## Sensitivity

| Assumption changed | Effect on the base-setting picks |
| --- | --- |
| Walk limit 5 or 15 minutes; speed 60 or 96 m/min; residents-only or jobs-only weighting | each moves the top site for both brands (reversal lists in `reports/05_decision.md`) |
| Modeled current residents instead of 2020 counts | moves the Starbucks top site, not the Dunkin' one |
| Each of the three largest job blocks set aside | moves the Dunkin' pick for 2 of the 3 blocks, the Starbucks pick for 0 |
| Main reading (D73): the 7 likely-administrative job blocks set aside | Dunkin' pick unchanged; Starbucks pick Camden Street (Newmarket ranks 69); no robust corridor (best 15 and 24 of 90) |
| The 23 job blocks that dominate a catchment set aside (D69) | Dunkin' pick stays first (rank 1); the Starbucks pick falls to rank 64; the D27 grid still finds no robust corridor (best 21 and 14 of 90) |
| The same 70% bar within one weighting (post hoc, D69) | 1 corridor-strategy pair for Dunkin', 0 for Starbucks; 0 with the flagged blocks set aside |
| Exit-only doors excluded (D67) | no change |
| Plausible unresolved outlets counted as real (uncertain inventory) | no near-miss corridor fails the "missed store" stop check |

## Limitations

- No site visit, pedestrian count or price check (D63); hours are OSM tags (desk check).
- The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels.
- LODES job placement, the sales model's equal brand appeal everywhere and its lack of a store capacity limit (D76), and the derived Starbucks benchmark (D38) shape the sales scenario; Dunkin' sales are an index.

## Runtime

<!-- settings -->
On the build machine: the Phase 4 matrices about 1 minute; the full Phase 5 chain about 70 minutes (the sales Monte Carlo about 8 minutes per brand at 10,000 draws with the D76 choice set; its three job-reading reruns about 50 minutes); the Phase 6 export under 2 minutes, plus about 2 minutes for the video.
<!-- /settings -->

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 259 | `rows_dim_outlet` | int | observed | `r20261225T021522Z` |
| 884 | `rows_idn_disposition` | int | observed | `r20261225T021522Z` |
| 7,348 | `rows_net_point` | int | observed | `r20261225T021522Z` |
| 49,009 | `rows_od_access` | int | observed | `r20261225T021522Z` |
| 34,878 | `rows_od_transit` | int | observed | `r20261225T021522Z` |
| 6,156 | `rows_mart_origin_access` | int | observed | `r20261225T021522Z` |
| 6,077 | `rows_pred_population` | int | observed | `r20261225T021522Z` |
| 268,394 | `rows_pred_foot_traffic` | int | observed | `r20261225T021522Z` |
| 1,737 | `rows_cand_point` | int | observed | `r20261225T021522Z` |
| 10,404 | `rows_cand_gain` | int | observed | `r20261225T021522Z` |
| 3,474 | `rows_pred_survival` | int | observed | `r20261225T021522Z` |
| 3,474 | `rows_pred_suitability` | int | observed | `r20261225T021522Z` |
| 400 | `rows_proj_sales` | int | observed | `r20261225T021522Z` |
| 319 | `rows_proj_growth` | int | observed | `r20261225T021522Z` |
| 360 | `rows_opt_runs` | int | observed | `r20261225T021522Z` |
| 12 | `rows_mart_candidate_card` | int | observed | `r20261225T021522Z` |
| 1,104 | `rows_opt_strategy_robust` | int | observed | `r20261225T021522Z` |
| 23 | `rows_diag_job_block` | int | observed | `r20261225T021522Z` |
| 400 | `rows_proj_sales_set_aside` | int | observed | `r20261225T021522Z` |
| 23 | `rows_diag_job_place` | int | observed | `r20261225T021522Z` |
| 400 | `rows_proj_sales_d73` | int | observed | `r20261225T021522Z` |
| 0.955 | `match_test_f1_logistic_d70` | f3 | observed | `r20261225T021522Z` |
| 0.952 | `match_test_f1_rule_d70` | f3 | observed | `r20261225T021522Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261225T021522Z` |
| 16.84 | `pop_mae_model` | f2 | modeled | `r20261225T021522Z` |
| 20.55 | `pop_mae_baseline_a` | f2 | modeled | `r20261225T021522Z` |
| 100.0% | `margin_pop` | pct1 | modeled | `r20261225T021522Z` |
| 0.790 | `ft_spearman_ltwo` | f3 | modeled | `r20261225T021522Z` |
| 0.637 | `ft_spearman_ltwo_baseline` | f3 | modeled | `r20261225T021522Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261225T021522Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261225T021522Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261225T021522Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261225T021522Z` |
| 0.609 | `surv_cindex_rsf` | f3 | modeled | `r20261225T021522Z` |
| 16.8% | `margin_rsf_cox` | pct1 | modeled | `r20261225T021522Z` |
| 0.670 | `suit_auc_dunkin` | f3 | modeled | `r20261225T021522Z` |
| 0.498 | `suit_auc_base_dunkin` | f3 | modeled | `r20261225T021522Z` |
| 98.7% | `margin_suit_dunkin` | pct1 | modeled | `r20261225T021522Z` |
| 0.731 | `suit_auc_starbucks` | f3 | modeled | `r20261225T021522Z` |
| 0.730 | `suit_auc_base_starbucks` | f3 | modeled | `r20261225T021522Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261225T021522Z` |
| 0.94 | `corr_ari` | f2 | modeled | `r20261225T021522Z` |
| 90.0% | `corr_stable_share` | pct1 | modeled | `r20261225T021522Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261225T021324Z` |
| 2 | `jobs_set_aside_pick_changes_dunkin` | int | modeled | `r20261225T021522Z` |
| 0 | `jobs_set_aside_pick_changes_starbucks` | int | modeled | `r20261225T021522Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T021522Z` |
| 69 | `pick_rank_d73_starbucks` | int | modeled | `r20261225T021522Z` |
| 15 | `d73_d27_best_2020_dunkin` | int | modeled | `r20261225T021522Z` |
| 24 | `d73_d27_best_2020_starbucks` | int | modeled | `r20261225T021522Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261225T021522Z` |
| 1 | `pick_rank_set_aside_dunkin` | int | modeled | `r20261225T021522Z` |
| 64 | `pick_rank_set_aside_starbucks` | int | modeled | `r20261225T021522Z` |
| 21 | `d27_set_aside_best_2020_dunkin` | int | modeled | `r20261225T021522Z` |
| 14 | `d27_set_aside_best_2020_starbucks` | int | modeled | `r20261225T021522Z` |
| 1 | `strategy_robust_pairs_dunkin` | int | modeled | `r20261225T021522Z` |
| 0 | `strategy_robust_pairs_starbucks` | int | modeled | `r20261225T021522Z` |
| 0 | `strategy_robust_pairs_set_aside_total` | int | modeled | `r20261225T021522Z` |
