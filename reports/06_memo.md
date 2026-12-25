# Decision memo: no corridor ranks consistently, so test two sites

*By Advait Kulkarni, an independent case study that neither chain commissioned. The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels. Counts are observed, walk times modeled and sales projected.*

## The decision

**Neither brand has a corridor that ranks consistently, whatever the job data.** A corridor needs a top-three finish in 63 of 90 runs under both resident counts. With the default job data the best managed 15 for Dunkin' and 24 for Starbucks (38 and 20 with all jobs counted).

**Targeting residents or workers first does not change this.** Within a single weighting of residents against jobs, a corridor needs 13 of its 18 runs. Only Braves Field Way at BU West gets there, for Dunkin' when jobs weigh most (13 and 13 of 18 runs). It depends on one block of 17,908 jobs: without that block it makes the top three in 0 runs. Each brand still has to choose whom to serve, because the weighting decides the site. Either way, **treat each pick as one site to test, starting with a zoning check.** Picks are ranked by people newly within a 10-minute walk, not by projected sales. The dashboard shows each brand's top projected-sales site beside its pick.

**Which job counts to believe.** Census job data (LODES) sometimes place all of an employer's jobs at its payroll address. 23 census blocks each hold most of some site's nearby jobs. 7 of them have more than 10 jobs per 1,000 sq ft of non-residential floor space (FY26 assessment), which points to a payroll address: BU West at 30.0, a Roxbury block at 70.3. 14 are plausibly that dense, such as the West End hospital block (26,982 jobs, 7.7 per 1,000 sq ft), and 2 cannot be checked. The default job data leave out only those 7. Results with all jobs counted, and with all 23 blocks left out, are shown as checks.

- **Dunkin': Warren Avenue, South End**, first with every job data option. It brings 10,385 residents and 12,209 jobs newly within a 10-minute walk, 6,108 of those residents near neither chain. It is the top site in only 6 of 180 runs. On hold: the parcel is zoned multifamily residential.
- **Starbucks: Camden Street, not Newmarket.** Newmarket's Washington Street site led only because 12,944 of its 17,832 nearby jobs sit on one Roxbury block, with about 14 sq ft of floor space per worker. Without that block Newmarket falls to rank 69. Camden Street, on the edge of the South End and Lower Roxbury, ranks 12 with all jobs counted and first with every other option. It brings 23,700 residents and 2,959 jobs newly within 10 minutes and projects net new sales of $1.3M to $2.3M a year, low to high. It is the top site in 22 of 180 runs. On hold too: the parcel is zoned multifamily residential.

Low, middle and high are the 10th, 50th and 90th percentiles of 10,000 simulations.

![Top-three finishes of the leading corridors](figures/06_robustness.png)

## Three reasons

1. **More residents live near a Dunkin'.** 52.3% of residents live within 10 minutes of a Dunkin' street entrance, against 22.4% for Starbucks. Of Dunkin's 202,106-resident lead, 181,946 comes from having more stores.
2. **The weighting decides the site.** The top three corridors for residents only and for jobs only do not overlap for either brand, so a single ranked list would hide a choice of strategy.
3. **For Dunkin', opening an hour earlier reaches more people than a new store.** Opening its best existing store an hour earlier reaches 20,062 residents, against 10,385 for the Warren Avenue site over the same hour. For Starbucks the new site wins: an hour earlier reaches 14,773, Camden Street 23,700.

## Rejected alternative

Massachusetts Avenue #2 has the highest projected Starbucks sales ($4.3M to $7.3M a year with all jobs counted) but is not a pick. Picks are ranked by people newly within a 10-minute walk, and 50% of its 16,415 nearby jobs sit on one census block whose floor space cannot be checked. Its projection is also well above the $2.41M average store, where the model is least reliable: it assumes both brands are equally liked and stores have no size limit. BU West's Harry Agganis Way site rests on the block of 17,908 jobs that its floor space cannot hold. It ranks 196 of the 200 sites projected for Starbucks with the default job data. These sales figures compare sites with one another; they are not revenue forecasts.

**Why Dunkin' figures rose and Starbucks figures fell when the sales model was corrected.** New Dunkin' stores now take about a tenth of their sales from existing Dunkin' stores, not a fifth, because buyers can also come from shops outside the model. The average Dunkin' store they are measured against also lost visits to those shops. Starbucks has few stores to take from, and its average-store yardstick got stricter, so its figures fell.

## Which models were kept

Each model had to beat a simple baseline in at least 80% of 4,000 resamples of its test data. Four were kept: population (100.0%), foot traffic (99.6%), Dunkin' site suitability (98.7%) and store survival, only just (81.2% against Kaplan-Meier). Two tied and are context only: store matching (53.3%), where an address rule decides links anyway, and Starbucks site suitability (48.8%). The survival forest was dropped. No pick depended on a tied model.

## Main uncertainty and next step

- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where the census job data place them. With all jobs counted, Newmarket would lead for Starbucks. 7 single setting changes would each change the Dunkin' pick (6 for Starbucks).
- **Next step:** check zoning at Warren Avenue and Camden Street, then visit the storefronts (entrance, signs of availability). No desk check can replace that visit.

<details><summary>Number sources</summary>

Each number above and the metric it comes from, checked by `python -m coffee export --steps trace`.

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 15 | `d73_d27_best_2020_dunkin` | int | modeled | `r20261225T041628Z` |
| 24 | `d73_d27_best_2020_starbucks` | int | modeled | `r20261225T041628Z` |
| 38 | `opt_best_runs_2020_dunkin` | int | modeled | `r20261225T041628Z` |
| 20 | `opt_best_runs_2020_starbucks` | int | modeled | `r20261225T041628Z` |
| 13 | `strat_best_2020_dunkin_025_all` | int | modeled | `r20261225T041628Z` |
| 13 | `strat_best_modeled_dunkin_025_all` | int | modeled | `r20261225T041628Z` |
| 17,908 | `strategy_one_block_jobs` | int | observed | `r20261225T041628Z` |
| 0 | `strategy_one_block_runs_2020` | int | modeled | `r20261225T041628Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261225T041628Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T041628Z` |
| 30.0 | `d73_density_allston` | f1 | observed | `r20261225T041628Z` |
| 70.3 | `d73_density_roxbury` | f1 | observed | `r20261225T041628Z` |
| 14 | `d73_blocks_plausible` | int | observed | `r20261225T041628Z` |
| 26,982 | `d73_jobs_west_end` | int | observed | `r20261225T041628Z` |
| 7.7 | `d73_density_west_end` | f1 | observed | `r20261225T041628Z` |
| 2 | `d73_blocks_unknown` | int | observed | `r20261225T041628Z` |
| 10,385 | `main_new_residents_dunkin` | int | modeled | `r20261225T041628Z` |
| 12,209 | `main_new_jobs_dunkin` | int | modeled | `r20261225T041628Z` |
| 6,108 | `main_neither_residents_dunkin` | int | modeled | `r20261225T041628Z` |
| 6 | `main_top_runs_dunkin` | int | modeled | `r20261225T041628Z` |
| 12,944 | `d73_jobs_roxbury` | int | observed | `r20261225T041628Z` |
| 17,832 | `pick_new_jobs_starbucks` | int | modeled | `r20261225T041628Z` |
| 14 | `d73_sqft_per_job_roxbury` | int | observed | `r20261225T041628Z` |
| 69 | `pick_rank_d73_starbucks` | int | modeled | `r20261225T041628Z` |
| 12 | `main_pick_rank_all_starbucks` | int | modeled | `r20261225T041628Z` |
| 23,700 | `main_new_residents_starbucks` | int | modeled | `r20261225T041628Z` |
| 2,959 | `main_new_jobs_starbucks` | int | modeled | `r20261225T041628Z` |
| $1.3M | `main_sales_p10_starbucks` | usd_m | projected | `r20261225T041628Z` |
| $2.3M | `main_sales_p90_starbucks` | usd_m | projected | `r20261225T041628Z` |
| 22 | `main_top_runs_starbucks` | int | modeled | `r20261225T041628Z` |
| 52.3% | `q1_reach_dunkin_primary_set_pop_600` | pct1 | modeled | `r20261225T021324Z` |
| 22.4% | `q1_reach_starbucks_primary_set_pop_600` | pct1 | modeled | `r20261225T021324Z` |
| 202,106 | `q2_lead_primary_set_pop_none` | int | modeled | `r20261225T021324Z` |
| 181,946 | `q2_extra_stores_primary_set_pop_none` | int | modeled | `r20261225T021324Z` |
| 20,062 | `early_people_dunkin` | int | modeled | `r20261225T041628Z` |
| 10,385 | `early_new_store_people_dunkin` | int | modeled | `r20261225T041628Z` |
| 14,773 | `early_people_starbucks` | int | modeled | `r20261225T041628Z` |
| $4.3M | `sales_top_p10_starbucks` | usd_m | projected | `r20261225T041628Z` |
| $7.3M | `sales_top_p90_starbucks` | usd_m | projected | `r20261225T041628Z` |
| 50% | `sales_top_site_one_block_share` | pct0 | observed | `r20261225T041628Z` |
| 16,415 | `sales_top_jobs_10min_starbucks` | int | observed | `r20261225T041628Z` |
| 17,908 | `jobs_top_block_allston` | int | observed | `r20261225T041628Z` |
| 196 | `bu_west_sales_rank_d73_starbucks` | int | projected | `r20261225T041628Z` |
| 100.0% | `margin_pop` | pct1 | modeled | `r20261225T041628Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261225T041628Z` |
| 98.7% | `margin_suit_dunkin` | pct1 | modeled | `r20261225T041628Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261225T041628Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261225T041628Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261225T041628Z` |
| 7 | `main_reversal_changes_dunkin` | int | modeled | `r20261225T041628Z` |
| 6 | `main_reversal_changes_starbucks` | int | modeled | `r20261225T041628Z` |

</details>
