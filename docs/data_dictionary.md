# Data dictionary: public extracts (`public_data/`)

Built by `python -m coffee export --steps extracts` (Phase 6, D68). Every file is aggregated or public-geometry data; none holds personal or owner fields, business or franchisee names, or store addresses (D42). Every row carries `label`, `metric_id`, `scenario` and `source_dates`. A missing value is empty, never zero. Built by the automated process, not human-reviewed (D51).

## `access_by_neighborhood.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `neighborhood` | object |  |
| `minutes` | int64 | walk limit at 80 m/min |
| `weight` | object | pop (2020), pop_now, jobs |
| `both` | int64 |  |
| `dunkin_only` | int64 |  |
| `neither` | float64 |  |
| `starbucks_only` | int64 |  |
| `unknown` | int64 |  |
| `total` | float64 |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `candidates.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `candidate_id` | object |  |
| `corridor_id` | object |  |
| `corridor_type` | object |  |
| `street` | object |  |
| `status` | object |  |
| `lon` | float64 |  |
| `lat` | float64 |  |
| `score_a50` | float64 | new-reach score at alpha 0.5 (10 min, primary set, 2020) |
| `new_residents` | int64 |  |
| `new_jobs` | int64 |  |
| `pareto` | bool | on the residents-jobs Pareto frontier |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `coverage_curves.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `weight` | object |  |
| `minutes` | int64 |  |
| `brand` | object |  |
| `venue_set` | object |  |
| `share` | float64 | share of the weight within the walk limit |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `decision_corridors.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `candidate_id` | object |  |
| `role` | object | card role (pick, near miss, rejection) |
| `corridor_id` | object |  |
| `corridor_type` | object |  |
| `street` | object |  |
| `new_residents_10min_modeled` | int64 |  |
| `new_jobs_10min_modeled` | int64 |  |
| `neither_residents_modeled` | int64 |  |
| `rival_only_residents_modeled` | int64 |  |
| `survival_5y_modeled` | float64 |  |
| `suitability_pct_modeled` | float64 |  |
| `net_sales_p10_projected` | float64 |  |
| `net_sales_p50_projected` | float64 |  |
| `net_sales_p90_projected` | float64 |  |
| `sales_unit` | object |  |
| `field_zoning` | object |  |
| `field_barriers` | object |  |
| `field_nearby_cafes` | object |  |
| `field_availability` | object |  |
| `runs_2020` | float64 | top-three runs of 90, 2020 residents |
| `runs_modeled` | float64 | top-three runs of 90, modeled residents |
| `robust_label` | object |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `equal_footprint.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `part` | object | lead, extra stores or placement (weight units) |
| `venue_set` | object |  |
| `border` | object | cross-border stores: none or fixed |
| `metric_id` | object | report_metric family the row belongs to |
| `value` | float64 |  |
| `denominator` | int64 |  |
| `unit` | object |  |
| `weight` | object |  |
| `limitation` | object |  |
| `run_id` | object |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `field_desk_review.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `candidate_id` | object |  |
| `why_finalist` | object |  |
| `corridor_id` | object |  |
| `entrance` | object |  |
| `frontage` | object |  |
| `barriers` | object |  |
| `availability_signs` | object |  |
| `nearby_cafes` | object |  |
| `zoning` | object |  |
| `flood` | object |  |
| `status` | object |  |
| `review` | object | desk check, decided by the automated process, not human-reviewed |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `growth_corridors.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `corridor_id` | object |  |
| `candidate_id` | object |  |
| `new_residents_now_modeled` | float64 |  |
| `growth_p10` | float64 |  |
| `growth_p50` | float64 | projected residents added in the new reach by 2030 |
| `growth_p90` | float64 |  |
| `completed_units_since_2018` | int64 |  |
| `runs_2020` | int64 |  |
| `runs_modeled` | int64 |  |
| `future_p50` | float64 |  |
| `rank_now` | int64 |  |
| `rank_2030` | int64 |  |
| `case` | object |  |
| `housing_change_confirmed` | bool |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `model_validation.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `metric_id` | object | report_metric family the row belongs to |
| `value` | float64 | validation figure |
| `unit` | object |  |
| `query` | object | where it comes from |
| `label` | object | observed, modeled or projected (honesty rules) |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `outlet_waterfall.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `step` | object | reconciliation step |
| `dunkin` | int64 | Dunkin' count |
| `starbucks` | int64 | Starbucks count |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `pair_partners.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `first_site` | object |  |
| `first_score` | float64 |  |
| `best_partner` | object |  |
| `union_score` | float64 | pair score, union of new origins first |
| `naive_partner` | object |  |
| `naive_union_score` | float64 |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `rank_heatmap.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `resident_baseline` | object |  |
| `limit_min` | int64 |  |
| `speed` | int64 |  |
| `alpha` | int64 |  |
| `venue_set` | object |  |
| `truncated` | bool |  |
| `top_site` | object |  |
| `top_score` | float64 |  |
| `pick` | object |  |
| `pick_score` | float64 |  |
| `regret` | float64 |  |
| `corridor` | object |  |
| `rank` | int64 | rank among the run's top three corridors |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `sales_finalists.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `candidate_id` | object |  |
| `brand` | object |  |
| `unit` | object | USD a year or index |
| `net_p10` | float64 | projected net new, P10 |
| `net_p50` | float64 |  |
| `net_p90` | float64 |  |
| `gross_p50` | float64 |  |
| `cannibalized_share_p50` | float64 |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `signature_detour.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `venue_set` | object |  |
| `budget_s` | int64 | extra walking seconds allowed |
| `share` | float64 | share of eligible weight |
| `numerator` | int64 |  |
| `denominator` | int64 |  |
| `weight` | object |  |
| `run_id` | object |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `source_dates.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `source_id` | object |  |
| `file_label` | object |  |
| `source_date` | object |  |
| `fetched_utc` | object |  |
| `license_note` | object | the publisher's license or terms |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | float64 | source IDs and their source dates (docs/plan.md, Data sources) |

## `survival_curves.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `category` | object |  |
| `years` | float64 |  |
| `survival` | float64 | share of store lives still open |
| `stores` | int64 |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |
