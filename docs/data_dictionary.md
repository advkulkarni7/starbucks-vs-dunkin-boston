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
| `new_jobs_d73` | int64 | new jobs, likely payroll-address blocks set aside (D73, D77) |
| `new_jobs_d73_6` | int64 |  |
| `new_jobs_set_aside` | int64 |  |
| `pareto_all` | bool |  |
| `pareto_d73` | bool | on the frontier under that reading (D77) |
| `pareto_d73_6` | bool |  |
| `pareto_set_aside` | bool |  |
| `site_label` | object |  |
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
| `main_reading` | bool |  |
| `net_sales_p10_d73` | float64 |  |
| `net_sales_p50_d73` | float64 |  |
| `net_sales_p90_d73` | float64 |  |
| `new_jobs_10min_d73` | int64 | new jobs within 10 minutes, likely payroll-address blocks set aside (D73) |
| `best_sales_main` | bool | the brand's best projected-sales site under the main reading (D77) |
| `cannibalized_share_d73` | float64 |  |
| `runs_2020` | int64 | top-three runs of 90, 2020 residents |
| `runs_modeled` | int64 | top-three runs of 90, modeled residents |
| `robust_label` | object |  |
| `lon` | float64 | frontage point longitude (EPSG:4326) |
| `lat` | float64 | frontage point latitude (EPSG:4326) |
| `site_label` | object | plain site name; sites on one corridor numbered west to east (D77) |
| `map_no` | int64 | the site's number on the decision map (D77) |
| `survival_status` | object |  |
| `suitability_status` | object |  |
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
| `jobs` | object |  |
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

## `headline_metrics.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `metric_id` | object | report_metric family the row belongs to |
| `value` | int64 | the metric's latest value |
| `unit` | object |  |
| `scenario` | object | the scenario or setting the row was computed under |
| `run_id` | object |  |
| `label` | object | observed, modeled or projected (honesty rules) |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `job_blocks.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `geoid20` | int64 | 2020 census block |
| `neighborhood` | object |  |
| `jobs` | int64 | LODES 2024 jobs at the block (observed) |
| `share_city_jobs` | float64 |  |
| `candidates_dominated` | int64 |  |
| `max_share` | float64 | largest share of a candidate's 10-minute jobs held by the block |
| `nonres_sqft` | float64 | non-residential gross floor area of the overlapping parcels (FY26, area-weighted) |
| `floor_area_is_lower_bound` | bool | a built parcel has no recorded area, so the floor area is a lower bound |
| `jobs_per_1000sqft` | float64 |  |
| `plausibility` | object | D73 at 10 jobs per 1,000 sq ft |
| `plausibility_at_6` | object | D73 sensitivity at 6 jobs per 1,000 sq ft |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `model_status.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `model` | object |  |
| `measure` | object |  |
| `model_value` | float64 |  |
| `baseline_value` | float64 |  |
| `beats_share` | float64 | share of 4,000 paired resamples in which the model beats its baseline (D70) |
| `resampled` | object |  |
| `status` | object | kept, tied (context only) or dropped |
| `metric_id` | object | report_metric family the row belongs to |
| `label` | object | observed, modeled or projected (honesty rules) |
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
| `jobs` | object | job reading (D73 main) |
| `first_site_corridor` | object | corridor of the first site |
| `first_site_label` | object |  |
| `best_partner_corridor` | object | corridor of the best partner |
| `best_partner_label` | object |  |
| `naive_partner_corridor` | object | corridor of the naive partner |
| `naive_partner_label` | object |  |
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

## `robust_counts.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `corridor_id` | object |  |
| `runs_2020` | int64 |  |
| `runs_modeled` | int64 |  |
| `robust_label` | object | D27: robust, baseline-sensitive or not robust (63 of 90) |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

## `robust_readings.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `jobs` | object | job reading (D73 main: likely administrative set aside) |
| `corridor_id` | object |  |
| `runs_2020` | int64 |  |
| `runs_modeled` | int64 |  |
| `robust_label` | object | D27: robust, baseline-sensitive or not robust (63 of 90) |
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

## `sales_set_aside.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `candidate_id` | object |  |
| `brand` | object |  |
| `corridor_id` | object |  |
| `p10_all` | float64 |  |
| `p50_all` | float64 |  |
| `p90_all` | float64 |  |
| `p10_set_aside` | float64 |  |
| `p50_set_aside` | float64 | P50 with the flagged job blocks set aside (D69) |
| `p90_set_aside` | float64 |  |
| `rank_all` | int64 |  |
| `rank_set_aside` | int64 |  |
| `p10_d73` | float64 |  |
| `p50_d73` | float64 |  |
| `p90_d73` | float64 |  |
| `rank_d73` | int64 |  |
| `p50_d73_6` | float64 |  |
| `cannibalized_share_d73` | float64 |  |
| `top_block_share` | float64 | largest block's share of the candidate's 10-minute jobs |
| `unit` | object |  |
| `site_label` | object |  |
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

## `strategy_robust.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | object |  |
| `alpha` | int64 | residents' weight (1 residents only, 0 jobs only) |
| `jobs` | object | all blocks, or flagged job blocks set aside |
| `corridor_id` | object |  |
| `runs_2020` | int64 |  |
| `runs_modeled` | int64 |  |
| `runs_per_baseline` | int64 |  |
| `bar` | int64 |  |
| `robust_label` | object | 13 of 18 runs under each resident baseline (post hoc) |
| `label` | object | observed, modeled or projected (honesty rules) |
| `metric_id` | object | report_metric family the row belongs to |
| `scenario` | object | the scenario or setting the row was computed under |
| `source_dates` | object | source IDs and their source dates (docs/plan.md, Data sources) |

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
