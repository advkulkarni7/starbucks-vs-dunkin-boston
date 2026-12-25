# Walkthrough video script (150 seconds)

Rendered as a captioned video (D71): `site/media/walkthrough.mp4`, with captions burned in and in `site/media/walkthrough.vtt`. No narration is recorded, so the video is silent; each row's text is its caption, shown over the dashboard view named in the Screen column. Written by the automated process, not human-reviewed (D51).

| Time | Screen | Narration |
| --- | --- | --- |
| 0–15 s | Decision | Neither brand has a corridor that holds up across the tested settings. Choosing a strategy first does not change that, and both base-setting sites are on zoning hold. |
| 15–35 s | Outlet waterfall | 884 records become 153 license-backed outlets; only 65 Dunkin' and 24 Starbucks street entrances count for the walk. Record counts mislead. |
| 35–60 s | Showcase route | With 2 extra minutes, 29.2% of eligible residents can pass a Dunkin' on the way to the T, 4.4% a Starbucks. |
| 60–90 s | Models and projections | Each model must beat its baseline in 80% of bootstrap resamples. Foot traffic (99.6%) and survival (81.2%) pass; the matching model (53.3%) and Starbucks suitability (48.8%) tie and are context only. Sales are projected ranges, not predictions: Starbucks' main pick, Camden Street, projects $1.3M to $2.3M a year (P10 to P90). |
| 90–115 s | Pair view | For Starbucks the best pair beats the naive top two by 5,026 residents; for Dunkin' they tie. |
| 115–135 s | Rank heatmap | Change the weighting from residents to jobs and the leader flips. Within one weighting only Braves Field Way holds, for Dunkin', and only while BU's job block counts. Set aside the 7 blocks whose floor area cannot hold their jobs and nothing holds. |
| 135–145 s | Desk review | No site was visited: zoning flags put both picks on hold; the next step is a zoning check and a storefront visit. |
| 145–150 s | End card | Boston's Morning Coffee Run, by Advait Kulkarni. |

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 884 | `inv_records_dispositioned` | int | observed | `r20261225T021522Z` |
| 153 | `out_licensed_total` | int | observed | `r20261225T021522Z` |
| 65 | `out_primary_dunkin` | int | observed | `r20261225T021522Z` |
| 24 | `out_primary_starbucks` | int | observed | `r20261225T021522Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261225T021324Z` |
| 4.4% | `sig_detour_starbucks_primary_set_pop_120` | pct1 | modeled | `r20261225T021324Z` |
| 99.6% | `margin_ft` | pct1 | modeled | `r20261225T021522Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261225T021522Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261225T021522Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261225T021522Z` |
| $1.3M | `main_sales_p10_starbucks` | usd_m | projected | `r20261225T021522Z` |
| $2.3M | `main_sales_p90_starbucks` | usd_m | projected | `r20261225T021522Z` |
| 5,026 | `pair_gain_residents_starbucks` | int | modeled | `r20261225T021522Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T021522Z` |
