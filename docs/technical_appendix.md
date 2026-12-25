# Technical appendix

By Advait Kulkarni. The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels. Every number is labeled observed, modeled or projected. The plan and every decision, numbered D01 onward, are in [`docs/plan.md`](plan.md).

## Data model

A DuckDB warehouse, in EPSG:26986 (meters) for analysis and EPSG:4326 for exchange, with one stated grain per table. The tables and their row counts:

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
- The walking network uses walkable OpenStreetMap ways. Trunk roads count only where foot access or a sidewalk is tagged. Barriers are removed, ways connect only at shared nodes, and crossing a major road adds a penalty.
- Each home or job point joins the nearest street-level segment. Points on a small fragment within 100 m of the main network join the main network. Points that cannot be placed move within their block or are dropped, with a reason logged.
- Walking speed is 80 m/min, with 60 and 96 m/min tested. Reach uses walk limits of 5, 10 and 15 minutes. In the sales model a new site wins people within 15 minutes, and rival stores compete up to 20 minutes away.
- A rapid-transit entrance counts only if the transit feed's own pathways lead from it to a platform.
<!-- /settings -->

## Model checks

Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples of its test set. Otherwise it is tied and used only as context.

| Model | Test | Model | Baseline | Ahead in resamples | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| Store matching | F1, frozen test pairs | 0.955 | 0.952 | 53.3% | tied, context only |
| Population | held-out error by neighborhood (MAE) | 16.84 | 20.55 | 100.0% | kept |
| Foot traffic | rank correlation, towns held out (Spearman) | 0.790 | 0.637 | 99.6% | kept |
| Survival, Cox | C-index | 0.645 | 0.618 | 81.2% | kept |
| Survival, random survival forest | C-index | 0.609 | 0.645 | 16.8% | dropped (below Cox) |
| Site suitability, Dunkin' | AUC on later openings | 0.670 | 0.498 | 98.7% | kept |
| Site suitability, Starbucks | AUC on later openings | 0.731 | 0.730 | 48.8% | tied, context only |
| Corridor types | bootstrap ARI (median) | 0.94 | — | 90.0% of refits stable | kept |

Sales and growth are projected ranges. Low, middle and high are the 10th, 50th and 90th percentiles of 10,000 simulations.

## One wrong calculation and its correction

<!-- settings -->
An early transit build let 43 of 3,346 eligible starting points walk in through an exit-only door. The transit feed's own pathways show which doors can be entered, so 18 of 270 rapid-transit entrances were excluded and everything downstream was rerun. The Dunkin' 2-minute detour share moved from 28.0% to 29.2%, and picks, pairs and sales did not change. Source: the erratum in `reports/04_gate_report.md`.
<!-- /settings -->

## Sensitivity

| Assumption changed | Effect on the picks |
| --- | --- |
| Walk limit 5 or 15 minutes, speed 60 or 96 m/min, or a residents-only or jobs-only weighting | each moves the top site for both brands (lists in `reports/05_decision.md`) |
| Current residents (modeled) instead of 2020 counts | moves the Starbucks top site, not the Dunkin' one |
| Each of the three largest job blocks left out | moves the Dunkin' pick for 2 of the 3 blocks, the Starbucks pick for 0 |
| Default job data: the 7 likely payroll-address blocks left out | Dunkin' pick unchanged, Starbucks pick Camden Street (Newmarket ranks 69), no consistent corridor (best 15 and 24 of 90) |
| All 23 blocks that hold most of some site's nearby jobs left out | Dunkin' pick stays first (rank 1), the Starbucks pick falls to rank 64, still no consistent corridor (best 21 and 14 of 90) |
| The same 70% bar within one weighting | 1 corridor and weighting pair for Dunkin', 0 for Starbucks, 0 with the flagged blocks left out |
| Exit-only doors excluded | no change |
| Uncertain unlicensed listings counted as real stores | no runner-up corridor is undone by a missed store |

## Limitations

- No site visit, pedestrian count or price check. Store hours come from OpenStreetMap tags (desk check).
- Sales depend on where census job data place jobs, assume both brands are equally liked and stores have no size limit, and use a Starbucks average store derived from its annual report. Dunkin' sales are an index.

## Runtime

<!-- settings -->
On the build machine a full rebuild of the scenarios takes about 70 minutes, mostly the sales simulation (10,000 draws per brand, rerun for each job data option). The walking matrices take about 1 minute and the export under 2 minutes.
<!-- /settings -->

<details><summary>Number sources</summary>

Each number above and the metric it comes from, checked by `python -m coffee export --steps trace`.

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 259 | `rows_dim_outlet` | int | observed | `r20261225T041628Z` |
| 884 | `rows_idn_disposition` | int | observed | `r20261225T041628Z` |
| 7,348 | `rows_net_point` | int | observed | `r20261225T041628Z` |
| 49,009 | `rows_od_access` | int | observed | `r20261225T041628Z` |
| 34,878 | `rows_od_transit` | int | observed | `r20261225T041628Z` |
| 6,156 | `rows_mart_origin_access` | int | observed | `r20261225T041628Z` |
| 6,077 | `rows_pred_population` | int | observed | `r20261225T041628Z` |
| 268,394 | `rows_pred_foot_traffic` | int | observed | `r20261225T041628Z` |
| 1,737 | `rows_cand_point` | int | observed | `r20261225T041628Z` |
| 10,404 | `rows_cand_gain` | int | observed | `r20261225T041628Z` |
| 3,474 | `rows_pred_survival` | int | observed | `r20261225T041628Z` |
| 3,474 | `rows_pred_suitability` | int | observed | `r20261225T041628Z` |
| 400 | `rows_proj_sales` | int | observed | `r20261225T041628Z` |
| 319 | `rows_proj_growth` | int | observed | `r20261225T041628Z` |
| 360 | `rows_opt_runs` | int | observed | `r20261225T041628Z` |
| 12 | `rows_mart_candidate_card` | int | observed | `r20261225T041628Z` |
| 1,104 | `rows_opt_strategy_robust` | int | observed | `r20261225T041628Z` |
| 23 | `rows_diag_job_block` | int | observed | `r20261225T041628Z` |
| 400 | `rows_proj_sales_set_aside` | int | observed | `r20261225T041628Z` |
| 23 | `rows_diag_job_place` | int | observed | `r20261225T041628Z` |
| 400 | `rows_proj_sales_d73` | int | observed | `r20261225T041628Z` |
| 0.955 | `match_test_f1_logistic_d70` | f3 | observed | `r20261225T041628Z` |
| 0.952 | `match_test_f1_rule_d70` | f3 | observed | `r20261225T041628Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261225T041628Z` |
| 16.84 | `pop_mae_model` | f2 | modeled | `r20261225T041628Z` |
| 20.55 | `pop_mae_baseline_a` | f2 | modeled | `r20261225T041628Z` |
| 100.0% | `margin_pop` | pct1 | modeled | `r20261225T041628Z` |
| 0.790 | `ft_spearman_ltwo` | f3 | modeled | `r20261225T041628Z` |
| 0.637 | `ft_spearman_ltwo_baseline` | f3 | modeled | `r20261225T041628Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261225T041628Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261225T041628Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261225T041628Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261225T041628Z` |
| 0.609 | `surv_cindex_rsf` | f3 | modeled | `r20261225T041628Z` |
| 16.8% | `margin_rsf_cox` | pct1 | modeled | `r20261225T041628Z` |
| 0.670 | `suit_auc_dunkin` | f3 | modeled | `r20261225T041628Z` |
| 0.498 | `suit_auc_base_dunkin` | f3 | modeled | `r20261225T041628Z` |
| 98.7% | `margin_suit_dunkin` | pct1 | modeled | `r20261225T041628Z` |
| 0.731 | `suit_auc_starbucks` | f3 | modeled | `r20261225T041628Z` |
| 0.730 | `suit_auc_base_starbucks` | f3 | modeled | `r20261225T041628Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261225T041628Z` |
| 0.94 | `corr_ari` | f2 | modeled | `r20261225T041628Z` |
| 90.0% | `corr_stable_share` | pct1 | modeled | `r20261225T041628Z` |
| 2 | `jobs_set_aside_pick_changes_dunkin` | int | modeled | `r20261225T041628Z` |
| 0 | `jobs_set_aside_pick_changes_starbucks` | int | modeled | `r20261225T041628Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T041628Z` |
| 69 | `pick_rank_d73_starbucks` | int | modeled | `r20261225T041628Z` |
| 15 | `d73_d27_best_2020_dunkin` | int | modeled | `r20261225T041628Z` |
| 24 | `d73_d27_best_2020_starbucks` | int | modeled | `r20261225T041628Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261225T041628Z` |
| 1 | `pick_rank_set_aside_dunkin` | int | modeled | `r20261225T041628Z` |
| 64 | `pick_rank_set_aside_starbucks` | int | modeled | `r20261225T041628Z` |
| 21 | `d27_set_aside_best_2020_dunkin` | int | modeled | `r20261225T041628Z` |
| 14 | `d27_set_aside_best_2020_starbucks` | int | modeled | `r20261225T041628Z` |
| 1 | `strategy_robust_pairs_dunkin` | int | modeled | `r20261225T041628Z` |
| 0 | `strategy_robust_pairs_starbucks` | int | modeled | `r20261225T041628Z` |
| 0 | `strategy_robust_pairs_set_aside_total` | int | modeled | `r20261225T041628Z` |

</details>
