# Resume bullets (reproduced numbers only)

Filled from `report_metric` (D68). The plan's templates said "integer programming" and "published a Tableau Public dashboard"; neither happened (every pair was enumerated; nothing is published yet), so the wording below says what was done. Decided by the automated process, not human-reviewed (D51).

- Built an ML location-intelligence pipeline (Python, DuckDB Spatial, LightGBM, survival analysis) over 153 license-backed Dunkin' and Starbucks outlets in Boston, predicting street-level foot traffic (leave-town-out Spearman 0.79 against 0.64 for a log-linear baseline, 74 count locations) and 5-year store survival (Cox C-index 0.645 against 0.618); each model was kept only if it beat its baseline in at least 80% of 4,000 paired bootstrap resamples, and the two that did not were reported as tied.
- Enumerated all 1,502,511 two-site combinations per brand over 1,737 frontage candidates in 1,164 corridors, unioning covered blocks before summing; for Starbucks the best pair reached 5,026 more residents than the two top individual sites, and for Dunkin' it tied (0 more). Projected net sales are P10–P90 ranges after cannibalization (top Starbucks site $5.2M–$9.7M a year, which falls to rank 190 once the 23 job blocks that dominate a catchment are set aside).
- Reconciled 884 source records to 153 license-backed outlets and wrote a decision memo, public extracts and a static web dashboard (10 views, every number traced to a metric ID) with a captioned walkthrough video.

## Number sources

Every result number above, with the metric it comes from (`report_metric`; checked by `python -m coffee export --steps trace`).

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 153 | `out_licensed_total` | int | observed | `r20261224T205626Z` |
| 0.79 | `ft_spearman_ltwo` | f2 | modeled | `r20261224T205626Z` |
| 0.64 | `ft_spearman_ltwo_baseline` | f2 | modeled | `r20261224T205626Z` |
| 74 | `ft_locations` | int | observed | `r20261224T205626Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261224T205626Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261224T205626Z` |
| 1,502,511 | `pairs_enumerated` | int | modeled | `r20261224T205626Z` |
| 1,737 | `cand_total` | int | modeled | `r20261224T205626Z` |
| 1,164 | `cand_corridors` | int | modeled | `r20261224T205626Z` |
| 5,026 | `pair_gain_residents_starbucks` | int | modeled | `r20261224T205626Z` |
| 0 | `pair_gain_residents_dunkin` | int | modeled | `r20261224T205626Z` |
| $5.2M | `sales_top_p10_starbucks` | usd_m | projected | `r20261224T205626Z` |
| $9.7M | `sales_top_p90_starbucks` | usd_m | projected | `r20261224T205626Z` |
| 190 | `sales_set_aside_top_rank_starbucks` | int | projected | `r20261224T205626Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261224T205626Z` |
| 884 | `inv_records_dispositioned` | int | observed | `r20261224T205626Z` |
