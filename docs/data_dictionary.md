# Data dictionary: public extracts (`public_data/`)

Built by `python -m coffee export --steps extracts`. Every file is aggregated or public-geometry data. None holds personal or owner fields, business or franchisee names, or store addresses. Every row carries `label`, `metric_id`, `scenario` and `source_dates`. A missing value is empty, never zero. Low, middle and high (p10, p50, p90) are the 10th, 50th and 90th percentiles of 10,000 simulations. Built by the automated process, not human-reviewed.

## `access_by_neighborhood.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `neighborhood` | text | Boston neighborhood |
| `minutes` | integer | walk limit at 80 m/min |
| `weight` | text | pop (2020), pop_now, jobs |
| `both` | integer | people within the walk of both brands |
| `dunkin_only` | integer | people within the walk of Dunkin' only |
| `neither` | number | people within the walk of neither brand |
| `starbucks_only` | integer | people within the walk of Starbucks only |
| `unknown` | integer | people whose walk could not be placed (a bound, never counted as zero) |
| `total` | number | all people counted in the neighborhood |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `candidates.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `corridor_type` | text | corridor type from the clustering (for example commuter hub, medical) |
| `street` | text | street of the site's frontage point |
| `status` | text | candidate, or a site under shore review or cross-border context outside Boston |
| `lon` | number | longitude (EPSG:4326) |
| `lat` | number | latitude (EPSG:4326) |
| `score_a50` | number | score with residents and jobs weighted equally: average % of city residents and jobs newly within 10 minutes (street stores, 2020 residents) |
| `new_residents` | integer | residents newly within a 10-minute walk if the site opened (modeled) |
| `new_jobs` | integer | jobs newly within a 10-minute walk, all jobs counted (modeled) |
| `pareto` | true/false | on the residents-jobs Pareto frontier |
| `new_jobs_d73` | integer | new jobs with the default job data (likely payroll addresses left out) |
| `new_jobs_d73_6` | integer | new jobs with the stricter payroll test (6 jobs per 1,000 sq ft) applied |
| `new_jobs_set_aside` | integer | new jobs with every flagged block left out |
| `pareto_all` | true/false | True if no other site beats it on both new residents and new jobs, all jobs counted |
| `pareto_d73` | true/false | True if no other site beats it on both new residents and new jobs, default job data |
| `pareto_d73_6` | true/false | the same, with the stricter payroll test |
| `pareto_set_aside` | true/false | the same, every flagged block left out |
| `site_label` | text | plain site name: the corridor and, where it has several sites, the site's number west to east |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `coverage_curves.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `weight` | text | people counted: pop = 2020 residents, pop_now = current residents (modeled), jobs = jobs |
| `minutes` | integer | walk limit in minutes |
| `brand` | text | dunkin or starbucks |
| `venue_set` | text | stores counted: primary_set = street stores only, secondary_set = also counters in other businesses |
| `share` | number | share of the weight within the walk limit |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `decision_corridors.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `role` | text | the site's role: pick, runner-up, top projected sales or ruled out |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `corridor_type` | text | corridor type from the clustering (for example commuter hub, medical) |
| `street` | text | street of the site's frontage point |
| `new_residents_10min_modeled` | integer | residents newly within 10 minutes (modeled) |
| `new_jobs_10min_modeled` | integer | jobs newly within 10 minutes, all jobs counted (modeled) |
| `neither_residents_modeled` | integer | of those residents, how many are near neither chain |
| `rival_only_residents_modeled` | integer | of those residents, how many are near only the rival |
| `survival_5y_modeled` | number | 5-year survival probability (modeled) |
| `suitability_pct_modeled` | number | site suitability percentile among candidates (modeled) |
| `net_sales_p10_projected` | number | projected net new sales, low (10th percentile), all jobs counted |
| `net_sales_p50_projected` | number | projected net new sales, middle (50th percentile), all jobs counted |
| `net_sales_p90_projected` | number | projected net new sales, high (90th percentile), all jobs counted |
| `sales_unit` | text | Starbucks: dollars a year; Dunkin': index, average existing street store = 100 |
| `field_zoning` | text | zoning from the city map (desk check) |
| `field_barriers` | text | major-road crossings within 100 m |
| `field_nearby_cafes` | text | coffee shops within 400 m |
| `field_availability` | text | storefront availability (not observable at a desk) |
| `main_reading` | true/false | True for the pick under the default job data |
| `net_sales_p10_d73` | number | projected net new sales, low, default job data |
| `net_sales_p50_d73` | number | projected net new sales, middle, default job data |
| `net_sales_p90_d73` | number | projected net new sales, high, default job data |
| `new_jobs_10min_d73` | integer | new jobs within 10 minutes, default job data |
| `best_sales_main` | true/false | True for the brand's top projected-sales site, default job data |
| `cannibalized_share_d73` | number | share of the middle projection taken from the brand's own stores |
| `runs_2020` | integer | top-three runs of 90, 2020 residents |
| `runs_modeled` | integer | top-three runs of 90, modeled residents |
| `robust_label` | text | whether the corridor ranks consistently (63 of 90 runs under both resident counts) |
| `lon` | number | frontage point longitude (EPSG:4326) |
| `lat` | number | frontage point latitude (EPSG:4326) |
| `site_label` | text | plain site name; sites on one corridor numbered west to east |
| `map_no` | integer | the site's number on the decision map |
| `survival_status` | text | how the survival model fared |
| `suitability_status` | text | how the suitability model fared |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `equal_footprint.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `part` | text | lead, extra stores or placement (weight units) |
| `venue_set` | text | stores counted: primary_set = street stores only, secondary_set = also counters in other businesses |
| `border` | text | cross-border stores: none or fixed |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `value` | number | people (or jobs) within 10 minutes in this part of the lead (modeled) |
| `denominator` | integer | city total of the people counted |
| `unit` | text | unit of the value |
| `weight` | text | people counted: pop = 2020 residents, pop_now = current residents (modeled), jobs = jobs |
| `limitation` | text | the comparison: Dunkin' cut to as many stores as Starbucks (k) |
| `run_id` | text | pipeline run that produced the row |
| `label` | text | observed, modeled or projected |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `field_desk_review.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `why_finalist` | text | why the site was reviewed |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `entrance` | text | where the entrance point comes from |
| `frontage` | text | parcel land use and whether the frontage is usable |
| `barriers` | text | major-road crossings within 100 m |
| `availability_signs` | text | storefront availability (not observable at a desk) |
| `nearby_cafes` | text | coffee shops within 400 m |
| `zoning` | text | zoning from the city map (desk check) |
| `flood` | text | flood overlay (not checked) |
| `status` | text | candidate status |
| `review` | text | desk check, decided by the automated process, not human-reviewed |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `growth_corridors.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `jobs` | text | job data option the row uses |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `new_residents_now_modeled` | number | residents newly within 10 minutes today (modeled) |
| `growth_p10` | number | residents added by 2030, low (10th percentile) |
| `growth_p50` | number | projected residents added in the new reach by 2030 |
| `growth_p90` | number | residents added by 2030, high (90th percentile) |
| `completed_units_since_2018` | integer | completed housing units approved since 2018 in the site's new reach |
| `runs_2020` | integer | runs in which the corridor is top three, counting 2020 residents |
| `runs_modeled` | integer | runs in which the corridor is top three, counting current residents (modeled) |
| `future_p50` | number | new reach in 2030, middle projection |
| `rank_now` | integer | rank today |
| `rank_2030` | integer | rank in 2030 |
| `case` | text | effect of growth on the rank: strengthens, holds or weakens |
| `housing_change_confirmed` | true/false | True if completed housing lies in the new reach (desk check) |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `headline_metrics.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `value` | number | the metric's latest value |
| `unit` | text | unit of the value |
| `scenario` | text | the scenario or setting the row was computed under |
| `run_id` | text | pipeline run that produced the row |
| `label` | text | observed, modeled or projected |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `job_blocks.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `geoid20` | integer | 2020 census block |
| `neighborhood` | text | Boston neighborhood |
| `jobs` | integer | LODES 2024 jobs at the block (observed) |
| `share_city_jobs` | number | share of all Boston jobs |
| `candidates_dominated` | integer | sites whose nearby jobs this block dominates |
| `max_share` | number | largest share of a candidate's 10-minute jobs held by the block |
| `nonres_sqft` | number | non-residential gross floor area of the overlapping parcels (FY26, area-weighted) |
| `floor_area_is_lower_bound` | true/false | a built parcel has no recorded area, so the floor area is a lower bound |
| `jobs_per_1000sqft` | number | jobs per 1,000 sq ft of non-residential floor space |
| `plausibility` | text | floor-space check at 10 jobs per 1,000 sq ft: likely payroll address, plausible density or floor space unknown |
| `plausibility_at_6` | text | the same check at 6 jobs per 1,000 sq ft |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `model_status.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `model` | text | model and the baseline it must beat |
| `measure` | text | the test score used |
| `model_value` | number | the model's score |
| `baseline_value` | number | the baseline's score |
| `beats_share` | number | share of 4,000 paired resamples in which the model beats its baseline (kept at 80%) |
| `resampled` | text | what was resampled |
| `status` | text | kept, tied (context only) or dropped |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `label` | text | observed, modeled or projected |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `model_validation.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `value` | number | validation figure |
| `unit` | text | unit of the value |
| `query` | text | where it comes from |
| `label` | text | observed, modeled or projected |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `outlet_waterfall.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `step` | text | reconciliation step |
| `dunkin` | integer | Dunkin' count |
| `starbucks` | integer | Starbucks count |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `pair_partners.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `first_site` | text | first site |
| `first_score` | number | first site's score: average % of city residents and jobs newly reached |
| `best_partner` | text | the second site that adds the most |
| `union_score` | number | pair score, union of new origins first |
| `naive_partner` | text | the next-best single site |
| `naive_union_score` | number | pair score with the next-best single site (average % of residents and jobs) |
| `jobs` | text | job data option ("likely administrative set aside" is the default) |
| `first_site_corridor` | text | corridor of the first site |
| `first_site_label` | text | first site, plain name |
| `best_partner_corridor` | text | corridor of the best partner |
| `best_partner_label` | text | best partner, plain name |
| `naive_partner_corridor` | text | corridor of the naive partner |
| `naive_partner_label` | text | next-best single site, plain name |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `rank_heatmap.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `resident_baseline` | text | resident count: pop = 2020, pop_now = current (modeled) |
| `limit_min` | integer | walk limit in minutes |
| `speed` | integer | walking speed, m/min |
| `alpha` | integer | residents' share of the weight (1 = residents only, 0 = jobs only) |
| `venue_set` | text | stores counted: primary_set = street stores only, secondary_set = also counters in other businesses |
| `truncated` | true/false | True if the walk limit exceeds the stored 15-minute catchment |
| `top_site` | text | the run's top site |
| `top_score` | number | its score |
| `pick` | text | the pick with default settings |
| `pick_score` | number | the pick's score in this run |
| `regret` | number | how far the pick falls short of the run's top site |
| `corridor` | text | corridor: a named street spine, numbered when one street has several |
| `rank` | integer | rank among the run's top three corridors |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `robust_counts.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `runs_2020` | integer | runs in which the corridor is top three, counting 2020 residents |
| `runs_modeled` | integer | runs in which the corridor is top three, counting current residents (modeled) |
| `robust_label` | text | robust: top three in 63 of 90 runs under both resident counts; baseline-sensitive: under one only; not robust: neither |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `robust_readings.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `jobs` | text | job data option ("likely administrative set aside" is the default) |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `runs_2020` | integer | runs in which the corridor is top three, counting 2020 residents |
| `runs_modeled` | integer | runs in which the corridor is top three, counting current residents (modeled) |
| `robust_label` | text | robust: top three in 63 of 90 runs under both resident counts; baseline-sensitive: under one only; not robust: neither |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `sales_finalists.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `brand` | text | Dunkin or Starbucks |
| `unit` | text | USD a year or index |
| `net_p10` | number | projected net new sales, low (10th percentile) |
| `net_p50` | number | projected net new sales, middle |
| `net_p90` | number | projected net new sales, high |
| `gross_p50` | number | projected gross new sales, middle (before sales taken from own stores) |
| `cannibalized_share_p50` | number | share of the middle projection taken from the brand's own stores |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `sales_set_aside.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `candidate_id` | text | candidate site ID (K- and the parcel ID) |
| `brand` | text | Dunkin or Starbucks |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `p10_all` | number | projected net new sales, low, all jobs counted |
| `p50_all` | number | middle, all jobs counted |
| `p90_all` | number | high, all jobs counted |
| `p10_set_aside` | number | low, every flagged block left out |
| `p50_set_aside` | number | projected net new sales, middle, every flagged block left out |
| `p90_set_aside` | number | high, every flagged block left out |
| `rank_all` | integer | rank, all jobs counted |
| `rank_set_aside` | integer | rank, every flagged block left out |
| `p10_d73` | number | low, default job data |
| `p50_d73` | number | middle, default job data |
| `p90_d73` | number | high, default job data |
| `rank_d73` | integer | rank, default job data |
| `p50_d73_6` | number | middle, stricter payroll test |
| `cannibalized_share_d73` | number | share of the middle projection taken from the brand's own stores |
| `top_block_share` | number | largest block's share of the candidate's 10-minute jobs |
| `unit` | text | unit of the value |
| `site_label` | text | plain site name: the corridor and, where it has several sites, the site's number west to east |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `signature_detour.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | dunkin or starbucks |
| `venue_set` | text | stores counted: primary_set = street stores only, secondary_set = also counters in other businesses |
| `budget_s` | integer | extra walking seconds allowed |
| `share` | number | share of eligible weight |
| `numerator` | integer | people who can stop on the way |
| `denominator` | integer | people walking to rapid transit |
| `weight` | text | people counted: pop = 2020 residents, pop_now = current residents (modeled), jobs = jobs |
| `run_id` | text | pipeline run that produced the row |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `source_dates.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `source_id` | text | source ID (key in ATTRIBUTION.md) |
| `file_label` | text | file within the source |
| `source_date` | text | date the source states |
| `fetched_utc` | text | when it was downloaded (UTC) |
| `license_note` | text | the publisher's license or terms |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | number | source IDs (key in ATTRIBUTION.md) and their source dates |

## `strategy_robust.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `brand` | text | Dunkin or Starbucks |
| `alpha` | integer | residents' weight (1 residents only, 0 jobs only) |
| `jobs` | text | all blocks, or flagged job blocks left out |
| `corridor_id` | text | corridor: a named street spine, numbered when one street has several |
| `runs_2020` | integer | runs in which the corridor is top three, counting 2020 residents |
| `runs_modeled` | integer | runs in which the corridor is top three, counting current residents (modeled) |
| `runs_per_baseline` | integer | runs per weighting under each resident count |
| `bar` | integer | runs needed to count as consistent |
| `robust_label` | text | whether the corridor is top three in 13 of 18 runs under both resident counts, within one weighting (a later check) |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |

## `survival_curves.csv`

| Column | Type | Meaning |
| --- | --- | --- |
| `category` | text | Dunkin, Starbucks or other coffee-first stores |
| `years` | number | years since opening |
| `survival` | number | share of store lives still open |
| `stores` | integer | stores still being followed at that point |
| `label` | text | observed, modeled or projected |
| `metric_id` | text | the metric family the row belongs to (report_metric) |
| `scenario` | text | the scenario or setting the row was computed under |
| `source_dates` | text | source IDs (key in ATTRIBUTION.md) and their source dates |
