# Walkthrough video script (150 seconds)

The recording is **dropped under its stop rule** (D68): it needs a screen recording and narration. This is the script, timed to the plan's seven segments (D29). Written by the automated process, not human-reviewed (D51).

| Time | Screen | Narration |
| --- | --- | --- |
| 0–15 s | Memo, decision paragraph | Neither brand has a corridor that holds up across the tested settings, so each should pick its strategy first; both base-setting sites are on zoning hold. |
| 15–35 s | Outlet waterfall | 884 records become 153 license-backed outlets; only 65 Dunkin' and 24 Starbucks street entrances count for the walk. Record counts mislead. |
| 35–60 s | Showcase route | With 2 extra minutes, 29.2% of eligible residents can pass a Dunkin' on the way to the T, 4.4% a Starbucks. |
| 60–90 s | Foot traffic and survival | Foot traffic is modeled from regional counts (Spearman 0.79); survival from license history (Cox C-index 0.645). Sales are projected ranges, not predictions: Starbucks' Washington Street site projects $1.6M to $2.1M a year (P10 to P90). |
| 90–115 s | Pair view | For Starbucks the best pair beats the naive top two by 5,026 residents; for Dunkin' they tie. |
| 115–135 s | Rank heatmap | Change the weighting from residents to jobs and the leader flips; that is the reversal test. |
| 135–150 s | Desk review | No site was visited: zoning flags put both picks on hold; the next step is a zoning check and a storefront visit. |

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 884 | `inv_records_dispositioned` | int | observed | `r20261224T115917Z` |
| 153 | `out_licensed_total` | int | observed | `r20261224T115917Z` |
| 65 | `out_primary_dunkin` | int | observed | `r20261224T115917Z` |
| 24 | `out_primary_starbucks` | int | observed | `r20261224T115917Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261224T115837Z` |
| 4.4% | `sig_detour_starbucks_primary_set_pop_120` | pct1 | modeled | `r20261224T115837Z` |
| 0.79 | `ft_spearman_ltwo` | f2 | modeled | `r20261224T115917Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261224T115917Z` |
| $1.6M | `pick_sales_p10_starbucks` | usd_m | projected | `r20261224T115917Z` |
| $2.1M | `pick_sales_p90_starbucks` | usd_m | projected | `r20261224T115917Z` |
| 5,026 | `pair_gain_residents_starbucks` | int | modeled | `r20261224T115917Z` |
