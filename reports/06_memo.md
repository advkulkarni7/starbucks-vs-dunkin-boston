# Memo: where should each brand scout its next Boston store?

*By Advait Kulkarni. Independent case study; neither chain commissioned it. The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels. Walk times and gains are modeled, sales are projected, counts are observed.*

## The decision

**Neither brand has a corridor that holds up across the tested settings, under any reading of the job data.** Robust corridors under the main reading (D73): Dunkin' 0, Starbucks 0; the best are in the top three in 15 and 24 of the 90 runs (with every job block counted: 38 and 20); robust needs 63 under each resident baseline.

**Choosing a strategy first does not rescue the ranking** (post hoc, D69). Within one residents/jobs weighting (13 of its 18 runs), only Braves Field Way at BU West ever holds, for Dunkin' under the mostly-jobs weighting (13 and 13 of 18 runs), and only while BU West's job block (17,908 jobs) is counted; set that block aside and it is in the top three in 0 runs. Under the main reading the robust corridor-strategy pairs are 0. The weighting still decides the site, so whom to serve (residents or office workers) stays each brand's call, but no choice of it makes a corridor robust: **treat each pick as one site to test, starting with a zoning check** (D77). Picks are ranked by people newly within a 10-minute walk, not by projected sales; the dashboard shows each brand's best projected-sales site beside its pick.

**Which job blocks to believe (D73).** LODES places an employer's jobs at its reported address. Of the 23 blocks that hold most of some site's 10-minute jobs, 7 have more than 10 jobs per 1,000 sq ft of non-residential floor area (FY26 assessment), the mark of a payroll recorded at one place: BU West at 30.0, a Roxbury block at 70.3. 14 are plausibly that dense, such as the hospital block in the West End (26,982 jobs, 7.7 per 1,000 sq ft), and 2 cannot be told. The main reading sets aside only the 7; every block counted, and every flagged block set aside, are sensitivity readings.

- **Dunkin':** Warren Avenue, South End (site K-0500828000), first under every job reading. +10,385 residents and +12,209 jobs newly within a 10-minute walk, 6,108 of those residents near neither chain. Top site in only 6 of 180 runs. On hold: the parcel is zoned multifamily residential.
- **Starbucks: Camden Street (site K-0901063000) leads under D73, not Newmarket.** Newmarket's Washington Street site (K-0801948000) led only because 12,944 of its 17,832 10-minute jobs sit on that one Roxbury block, whose 184,032 sq ft of non-residential floor area would give each worker about 14 sq ft. Set that block aside and Newmarket falls to rank 69. Camden Street, on the South End and Lower Roxbury edge, ranks 12 with every block counted and first under every other reading: +23,700 residents and +2,959 jobs, projected net new sales $1.3M to $2.3M a year (P10 to P90), top site in 22 of 180 runs. On hold too: the parcel is zoned multifamily residential.

![Corridors closest to the robust bar](figures/06_robustness.png)

## Three reasons

1. **Dunkin' already owns the short walk.** 52.3% of residents live within 10 minutes of a Dunkin' street entrance, 22.4% for Starbucks; 181,946 of the 202,106-resident lead comes from Dunkin' having more stores.
2. **The weighting decides the site.** The residents-only and jobs-only top-three corridors do not overlap for either brand, so a single ranked list would hide a strategy choice.
3. **For Dunkin', an hour earlier beats a new store.** Opening its best outlet an hour earlier reaches 20,062 residents against 10,385 for the Warren Avenue site over the same hour. For Starbucks the new site wins under the main reading: an hour earlier reaches 14,773, Camden Street 23,700 (Newmarket's figure was 13,297).

## Rejected alternative

The site that looks best on projected sales, Massachusetts Avenue #2 ($4.3M to $7.3M a year for Starbucks with every job block counted), is not a pick: picks are ranked by people newly within a 10-minute walk, and 50% of its 16,415 jobs within 10 minutes sit on one census block whose floor area cannot be checked (D73). Its projection also sits well above the $2.41M average store, where the model is least reliable: it gives every resident and worker the same chance of choosing either brand and sets no store capacity limit (D76). The site that led before the sales correction, Harry Agganis Way at BU West, rests on one block of 17,908 jobs that its floor area cannot hold and ranks 196 of the 200 sites projected for Starbucks under the main reading. These sales figures compare sites with one another; they are not revenue forecasts.

**Why the sales correction raised Dunkin' and lowered Starbucks (D76):** a new Dunkin' now draws part of its customers from coffee bought outside the modeled shops instead of from existing Dunkin' stores (the median share taken from its own stores fell from about a fifth to about a tenth), and the average Dunkin' street store it is measured against lost more visits to that outside option than the new sites did; Starbucks has few stores of its own to take customers from, so its stricter street-store average lowered its figures.

## What the models can carry

Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples (D70). Kept: population (100.0%), foot traffic (99.6%), Dunkin' suitability (98.7%) and Cox survival, only just (81.2% against Kaplan-Meier). **Tied, context only:** store matching (53.3%; the address rule decides links anyway) and Starbucks suitability (48.8%). No pick depended on either.

## Main uncertainty and next field action

- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where LODES places them: with every block counted, Newmarket would lead for Starbucks. Under the main reading the Dunkin' pick moves under 7 single setting changes, the Starbucks pick under 6.
- **Next action:** a zoning check at both base-setting sites, then a storefront visit (entrance, availability signs), which no desk check can replace.

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 0 | `d73_d27_robust_dunkin` | int | modeled | `r20261225T021522Z` |
| 0 | `d73_d27_robust_starbucks` | int | modeled | `r20261225T021522Z` |
| 15 | `d73_d27_best_2020_dunkin` | int | modeled | `r20261225T021522Z` |
| 24 | `d73_d27_best_2020_starbucks` | int | modeled | `r20261225T021522Z` |
| 38 | `opt_best_runs_2020_dunkin` | int | modeled | `r20261225T021522Z` |
| 20 | `opt_best_runs_2020_starbucks` | int | modeled | `r20261225T021522Z` |
| 13 | `strat_best_2020_dunkin_025_all` | int | modeled | `r20261225T021522Z` |
| 13 | `strat_best_modeled_dunkin_025_all` | int | modeled | `r20261225T021522Z` |
| 17,908 | `strategy_one_block_jobs` | int | observed | `r20261225T021522Z` |
| 0 | `strategy_one_block_runs_2020` | int | modeled | `r20261225T021522Z` |
| 0 | `strategy_robust_pairs_d73_total` | int | modeled | `r20261225T021522Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261225T021522Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T021522Z` |
| 30.0 | `d73_density_allston` | f1 | observed | `r20261225T021522Z` |
| 70.3 | `d73_density_roxbury` | f1 | observed | `r20261225T021522Z` |
| 14 | `d73_blocks_plausible` | int | observed | `r20261225T021522Z` |
| 26,982 | `d73_jobs_west_end` | int | observed | `r20261225T021522Z` |
| 7.7 | `d73_density_west_end` | f1 | observed | `r20261225T021522Z` |
| 2 | `d73_blocks_unknown` | int | observed | `r20261225T021522Z` |
| 10,385 | `main_new_residents_dunkin` | int | modeled | `r20261225T021522Z` |
| 12,209 | `main_new_jobs_dunkin` | int | modeled | `r20261225T021522Z` |
| 6,108 | `main_neither_residents_dunkin` | int | modeled | `r20261225T021522Z` |
| 6 | `main_top_runs_dunkin` | int | modeled | `r20261225T021522Z` |
| 12,944 | `d73_jobs_roxbury` | int | observed | `r20261225T021522Z` |
| 17,832 | `pick_new_jobs_starbucks` | int | modeled | `r20261225T021522Z` |
| 184,032 | `d73_sqft_roxbury` | int | observed | `r20261225T021522Z` |
| 14 | `d73_sqft_per_job_roxbury` | int | observed | `r20261225T021522Z` |
| 69 | `pick_rank_d73_starbucks` | int | modeled | `r20261225T021522Z` |
| 12 | `main_pick_rank_all_starbucks` | int | modeled | `r20261225T021522Z` |
| 23,700 | `main_new_residents_starbucks` | int | modeled | `r20261225T021522Z` |
| 2,959 | `main_new_jobs_starbucks` | int | modeled | `r20261225T021522Z` |
| $1.3M | `main_sales_p10_starbucks` | usd_m | projected | `r20261225T021522Z` |
| $2.3M | `main_sales_p90_starbucks` | usd_m | projected | `r20261225T021522Z` |
| 22 | `main_top_runs_starbucks` | int | modeled | `r20261225T021522Z` |
| 52.3% | `q1_reach_dunkin_primary_set_pop_600` | pct1 | modeled | `r20261225T021324Z` |
| 22.4% | `q1_reach_starbucks_primary_set_pop_600` | pct1 | modeled | `r20261225T021324Z` |
| 181,946 | `q2_extra_stores_primary_set_pop_none` | int | modeled | `r20261225T021324Z` |
| 202,106 | `q2_lead_primary_set_pop_none` | int | modeled | `r20261225T021324Z` |
| 20,062 | `early_people_dunkin` | int | modeled | `r20261225T021522Z` |
| 10,385 | `early_new_store_people_dunkin` | int | modeled | `r20261225T021522Z` |
| 14,773 | `early_people_starbucks` | int | modeled | `r20261225T021522Z` |
| 13,297 | `early_new_store_people_starbucks` | int | modeled | `r20261225T021522Z` |
| $4.3M | `sales_top_p10_starbucks` | usd_m | projected | `r20261225T021522Z` |
| $7.3M | `sales_top_p90_starbucks` | usd_m | projected | `r20261225T021522Z` |
| 50% | `sales_top_site_one_block_share` | pct0 | observed | `r20261225T021522Z` |
| 16,415 | `sales_top_jobs_10min_starbucks` | int | observed | `r20261225T021522Z` |
| 17,908 | `jobs_top_block_allston` | int | observed | `r20261225T021522Z` |
| 196 | `bu_west_sales_rank_d73_starbucks` | int | projected | `r20261225T021522Z` |
| 100.0% | `margin_pop` | pct1 | modeled | `r20261225T021522Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261225T021522Z` |
| 98.7% | `margin_suit_dunkin` | pct1 | modeled | `r20261225T021522Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261225T021522Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261225T021522Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261225T021522Z` |
| 7 | `main_reversal_changes_dunkin` | int | modeled | `r20261225T021522Z` |
| 6 | `main_reversal_changes_starbucks` | int | modeled | `r20261225T021522Z` |
