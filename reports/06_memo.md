# Memo: where should each brand scout its next Boston store?

*Independent case study; neither chain commissioned it. Every call was decided by the automated process, not human-reviewed (D51). Walk times and gains are modeled, sales are projected, counts are observed.*

## The decision

**Neither brand has a corridor that holds up across the tested settings** (robust corridors: Dunkin' 0, Starbucks 0). The best Dunkin' corridor is in the top three in 38 of the 90 runs, the best Starbucks one in 20; robust needs 63 under each resident baseline.

**Choosing a strategy first does not rescue the ranking** (post hoc, D69). Rerun within each of the five residents/jobs weightings with the same 70% bar (13 of that weighting's 18 runs), only Braves Field Way at BU West holds, for Dunkin' under the mostly-jobs weighting (13 and 13 of 18 runs); robust corridor-strategy pairs: Dunkin' 1, Starbucks 0. That one rests on one job block: set aside only BU West's (17,908 jobs) and Braves Field Way drops out of every top three (top-three runs: 0; pairs left: 0). With all 23 job blocks that dominate a catchment set aside (142,433 jobs, 21.8% of Boston's; placement unknown), the pairs left are 0. So each brand should **fix its strategy (residents or office workers), then check zoning at one site**, not expect a stable corridor.

- **Dunkin':** Warren Avenue, South End (site K-0500828000). +10,385 residents and +12,209 jobs newly within a 10-minute walk, 6,108 of those residents near neither chain. Top site in only 4 of 180 runs, but it stays first with the flagged job blocks set aside (rank 1). On hold: the parcel is zoned multifamily residential.
- **Starbucks:** Washington Street, Newmarket (site K-0801948000). +13,297 residents and +17,832 jobs; projected net new sales $1.6M to $2.1M a year (P10 to P90). Top site in 6 of 180 runs. With the flagged job blocks set aside it falls to rank 64 and Camden Street (site K-0901063000) leads, so its case leans on where LODES places a few large employers. On hold: an industrial district.

![Corridors closest to the robust bar](figures/06_robustness.png)

## Three reasons

1. **Dunkin' already owns the short walk.** 52.3% of residents live within 10 minutes of a Dunkin' street entrance, 22.4% for Starbucks; 181,946 of the 202,106-resident lead comes from Dunkin' having more stores.
2. **The weighting decides the site.** The residents-only and jobs-only top-three corridors do not overlap for either brand, so a single ranked list would hide a strategy choice.
3. **An hour earlier can beat a new store.** Opening Dunkin's best outlet an hour earlier reaches 20,062 residents against 10,385 for the best new site over the same hour; for Starbucks, 14,773 against 13,297.

## Rejected alternative

The site that looks best on projected sales, Harry Agganis Way at BU West ($5.2M to $9.7M a year for Starbucks), rests on one census block that holds 17,908 jobs, 94% of the jobs within its 10-minute walk. LODES places an employer's jobs at one reported address. With the flagged job blocks set aside it falls to rank 190 of the 200 sites projected for Starbucks, so the projection is a ranking under stated assumptions, not revenue.

## What the models can carry

Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples (D70). Kept: population (100.0%), foot traffic (99.6%), Dunkin' suitability (98.7%) and Cox survival, only just (81.2% against Kaplan-Meier). **Tied, context only:** store matching (53.3%; the address rule decides links anyway) and Starbucks suitability (48.8%). No pick depended on either.

## Main uncertainty and next field action

- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where LODES places them. The Dunkin' pick moves under 8 single setting changes, the Starbucks pick under 8.
- **Next action:** a zoning check at both base-setting sites, then a storefront visit (entrance, availability signs), which no desk check can replace.

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 0 | `opt_robust_dunkin` | int | modeled | `r20261224T205626Z` |
| 0 | `opt_robust_starbucks` | int | modeled | `r20261224T205626Z` |
| 38 | `opt_best_runs_2020_dunkin` | int | modeled | `r20261224T205626Z` |
| 20 | `opt_best_runs_2020_starbucks` | int | modeled | `r20261224T205626Z` |
| 13 | `strat_best_2020_dunkin_025_all` | int | modeled | `r20261224T205626Z` |
| 13 | `strat_best_modeled_dunkin_025_all` | int | modeled | `r20261224T205626Z` |
| 1 | `strategy_robust_pairs_dunkin` | int | modeled | `r20261224T205626Z` |
| 0 | `strategy_robust_pairs_starbucks` | int | modeled | `r20261224T205626Z` |
| 17,908 | `strategy_one_block_jobs` | int | observed | `r20261224T205626Z` |
| 0 | `strategy_one_block_runs_2020` | int | modeled | `r20261224T205626Z` |
| 0 | `strategy_one_block_pairs_left` | int | modeled | `r20261224T205626Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261224T205626Z` |
| 142,433 | `job_blocks_flagged_jobs` | int | observed | `r20261224T205626Z` |
| 21.8% | `job_blocks_flagged_share` | pct1 | observed | `r20261224T205626Z` |
| 0 | `strategy_robust_pairs_set_aside_total` | int | modeled | `r20261224T205626Z` |
| 10,385 | `pick_new_residents_dunkin` | int | modeled | `r20261224T205626Z` |
| 12,209 | `pick_new_jobs_dunkin` | int | modeled | `r20261224T205626Z` |
| 6,108 | `pick_neither_residents_dunkin` | int | modeled | `r20261224T205626Z` |
| 4 | `pick_top_runs_dunkin` | int | modeled | `r20261224T205626Z` |
| 1 | `pick_rank_set_aside_dunkin` | int | modeled | `r20261224T205626Z` |
| 13,297 | `pick_new_residents_starbucks` | int | modeled | `r20261224T205626Z` |
| 17,832 | `pick_new_jobs_starbucks` | int | modeled | `r20261224T205626Z` |
| $1.6M | `pick_sales_p10_starbucks` | usd_m | projected | `r20261224T205626Z` |
| $2.1M | `pick_sales_p90_starbucks` | usd_m | projected | `r20261224T205626Z` |
| 6 | `pick_top_runs_starbucks` | int | modeled | `r20261224T205626Z` |
| 64 | `pick_rank_set_aside_starbucks` | int | modeled | `r20261224T205626Z` |
| 52.3% | `q1_reach_dunkin_primary_set_pop_600` | pct1 | modeled | `r20261224T115837Z` |
| 22.4% | `q1_reach_starbucks_primary_set_pop_600` | pct1 | modeled | `r20261224T115837Z` |
| 181,946 | `q2_extra_stores_primary_set_pop_none` | int | modeled | `r20261224T115837Z` |
| 202,106 | `q2_lead_primary_set_pop_none` | int | modeled | `r20261224T115837Z` |
| 20,062 | `early_people_dunkin` | int | modeled | `r20261224T205626Z` |
| 10,385 | `early_new_store_people_dunkin` | int | modeled | `r20261224T205626Z` |
| 14,773 | `early_people_starbucks` | int | modeled | `r20261224T205626Z` |
| 13,297 | `early_new_store_people_starbucks` | int | modeled | `r20261224T205626Z` |
| $5.2M | `sales_top_p10_starbucks` | usd_m | projected | `r20261224T205626Z` |
| $9.7M | `sales_top_p90_starbucks` | usd_m | projected | `r20261224T205626Z` |
| 17,908 | `jobs_top_block_allston` | int | observed | `r20261224T205626Z` |
| 94% | `sales_top_site_one_block_share` | pct0 | observed | `r20261224T205626Z` |
| 190 | `sales_set_aside_top_rank_starbucks` | int | projected | `r20261224T205626Z` |
| 100.0% | `margin_pop` | pct1 | modeled | `r20261224T205626Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261224T205626Z` |
| 98.7% | `margin_suit_dunkin` | pct1 | modeled | `r20261224T205626Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261224T205626Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261224T205626Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261224T205626Z` |
| 8 | `reversal_changes_dunkin` | int | modeled | `r20261224T205626Z` |
| 8 | `reversal_changes_starbucks` | int | modeled | `r20261224T205626Z` |
