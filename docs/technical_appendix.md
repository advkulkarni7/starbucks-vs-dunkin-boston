# Technical appendix

Written by the automated process, not human-reviewed (D51). Labels: observed, modeled, projected (honesty rules).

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
| `mart_candidate_card` | 9 |

## Routing assumptions

<!-- settings -->
- Walkable OpenStreetMap classes (D55); trunk roads only with foot access or a sidewalk; barriers removed; connections only at shared nodes; a crossing penalty at major-road crossings.
- Points snap to the nearest street-level segment (D56, D58); fragments within 100 m re-snap to the main graph (D60); quarantined origins move within their block or are excluded with a reason (D57).
- 80 m/min base walking speed; 60 and 96 m/min in the grid; walk limits 5, 10 and 15 minutes.
- A rapid-transit entrance counts only if the GTFS pathways lead from it to a platform (D67).
<!-- /settings -->

## ML validation

| Model | Test | Model | Baseline | Outcome |
| --- | --- | ---: | ---: | --- |
| Population (D19, D61) | held-out MAE by neighborhood | 16.84 | 20.55 | kept |
| Foot traffic (D35, D62) | leave-town-out Spearman | 0.790 | 0.637 | kept |
| Survival, Cox (D34, D39) | C-index | 0.645 | 0.618 | kept |
| Survival, random survival forest | C-index | 0.609 | 0.645 | dropped |
| Suitability, Dunkin' (D25, D32) | temporal AUC | 0.670 | 0.498 | kept |
| Suitability, Starbucks | temporal AUC | 0.731 | 0.730 | kept by the rule; adds nothing in practice |
| Corridor types | bootstrap ARI | 0.94 | — | kept (stable) |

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
| Exit-only doors excluded (D67) | no change |
| Plausible unresolved outlets counted as real (uncertain inventory) | no near-miss corridor fails the "missed store" stop check |

## Limitations

- No site visit, pedestrian count or price check (D63); hours are OSM tags (desk check).
- Every label and call is the automated process's (D51); agreement figures are agreement with automated labels.
- LODES job placement, the Huff model's lack of an outside option and the derived Starbucks benchmark (D38) shape the sales scenario; Dunkin' sales are an index.

## Runtime

<!-- settings -->
On the build machine: the Phase 4 matrices about 1 minute; the full Phase 5 chain about 9 minutes (the sales Monte Carlo about 6 minutes per brand at 10,000 draws); the Phase 6 export under 2 minutes.
<!-- /settings -->

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 259 | `rows_dim_outlet` | int | observed | `r20261224T115638Z` |
| 884 | `rows_idn_disposition` | int | observed | `r20261224T115638Z` |
| 7,348 | `rows_net_point` | int | observed | `r20261224T115638Z` |
| 49,009 | `rows_od_access` | int | observed | `r20261224T115638Z` |
| 34,878 | `rows_od_transit` | int | observed | `r20261224T115638Z` |
| 6,156 | `rows_mart_origin_access` | int | observed | `r20261224T115638Z` |
| 6,077 | `rows_pred_population` | int | observed | `r20261224T115638Z` |
| 268,394 | `rows_pred_foot_traffic` | int | observed | `r20261224T115638Z` |
| 1,737 | `rows_cand_point` | int | observed | `r20261224T115638Z` |
| 10,404 | `rows_cand_gain` | int | observed | `r20261224T115638Z` |
| 3,474 | `rows_pred_survival` | int | observed | `r20261224T115638Z` |
| 3,474 | `rows_pred_suitability` | int | observed | `r20261224T115638Z` |
| 400 | `rows_proj_sales` | int | observed | `r20261224T115638Z` |
| 319 | `rows_proj_growth` | int | observed | `r20261224T115638Z` |
| 360 | `rows_opt_runs` | int | observed | `r20261224T115638Z` |
| 9 | `rows_mart_candidate_card` | int | observed | `r20261224T115638Z` |
| 16.84 | `pop_mae_model` | f2 | modeled | `r20261224T115638Z` |
| 20.55 | `pop_mae_baseline_a` | f2 | modeled | `r20261224T115638Z` |
| 0.790 | `ft_spearman_ltwo` | f3 | modeled | `r20261224T115638Z` |
| 0.637 | `ft_spearman_ltwo_baseline` | f3 | modeled | `r20261224T115638Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261224T115638Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261224T115638Z` |
| 0.609 | `surv_cindex_rsf` | f3 | modeled | `r20261224T115638Z` |
| 0.670 | `suit_auc_dunkin` | f3 | modeled | `r20261224T115638Z` |
| 0.498 | `suit_auc_base_dunkin` | f3 | modeled | `r20261224T115638Z` |
| 0.731 | `suit_auc_starbucks` | f3 | modeled | `r20261224T115638Z` |
| 0.730 | `suit_auc_base_starbucks` | f3 | modeled | `r20261224T115638Z` |
| 0.94 | `corr_ari` | f2 | modeled | `r20261224T115638Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261224T113307Z` |
| 2 | `jobs_set_aside_pick_changes_dunkin` | int | modeled | `r20261224T115638Z` |
| 0 | `jobs_set_aside_pick_changes_starbucks` | int | modeled | `r20261224T115638Z` |
