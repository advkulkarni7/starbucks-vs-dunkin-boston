# Phase 5E: growth projection (Article 80 pipeline)

Run `r20261224T111623Z`. Decided by the automated process, not human-reviewed (D51). Every number is **projected** from the scenario inputs below, at the 2030 horizon; none is an estimate of what will be built.

| Article 80 status | Pipeline group | Delivery share by the horizon (scenario input) |
| --- | --- | --- |
| Permitted / Under Construction | under_construction | 80%–100% |
| Board Approved | approved | 30%–70% |
| Under Review | filed | 5%–30% |
| Letter of Intent | filed | 5%–30% |
| Construction Complete | not added (assumed in the modeled current residents) | — |

- Projects: 1,000; in the pipeline: 401; residential units known: 43,778 (approved 28,114, filed 5,458, under_construction 10,206).
- Pipeline projects with no unit count (unknown, left out, never zero): 40.
- People per unit: ACS household size times occupancy by block group (the population model's factor).
- Each project joins its nearest origin point (95th percentile distance 125 m).
- Projected added residents, city: P10 39,568, P50 48,135, P90 56,806.

## Corridors closest to the robust bar: new reach now and in the horizon year

The ten corridors per brand with the most top-three runs in the 180-run grid (robust needs 63 of 90 under each resident baseline, D27; see 05_optimize.md for which, if any, pass).

New reach = modeled current residents newly within 10 minutes of the corridor's best site (modeled walk times). Growth = projected residents added in that new reach.

| Brand | Corridor | Site | New reach now (modeled) | Growth P10 | P50 | P90 | Rank now | Rank 2030 | Case | Completed units, approved since 2018 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Dunkin | Washington Street #5 | K-1400778000 | 10,620 | 411 | 533 | 657 | 1 | 1 | holds | 0 |
| Dunkin | Geneva Avenue #1 | K-1400663000 | 9,908 | 411 | 533 | 657 | 2 | 3 | weakens | 0 |
| Dunkin | Clarendon Street #1 | K-0500977000 | 9,823 | 614 | 834 | 1,057 | 3 | 2 | strengthens | 33 |
| Dunkin | Columbus Avenue #1 | K-0400548000 | 8,444 | 614 | 834 | 1,057 | 4 | 4 | holds | 0 |
| Dunkin | Stuart Street #1 | K-0401115000 | 7,194 | 614 | 834 | 1,057 | 5 | 5 | holds | 0 |
| Dunkin | Saint James Avenue #1 | K-0501153000 | 4,985 | 614 | 834 | 1,057 | 6 | 6 | holds | 0 |
| Dunkin | Braves Field Way #1 | K-2100470000 | 3,536 | 95 | 140 | 185 | 7 | 7 | holds | 55 |
| Dunkin | Commonwealth Avenue Frontage Road Eastbound #4 | K-2101595000 | 3,536 | 95 | 140 | 185 | 7 | 7 | holds | 55 |
| Dunkin | Alcorn Street #1 | K-2100480000 | 3,536 | 95 | 140 | 185 | 7 | 7 | holds | 55 |
| Dunkin | Harry Agganis Way #1 | K-2100404000 | 3,452 | 0 | 0 | 0 | 10 | 10 | holds | 55 |
| Starbucks | Camden Street #1 | K-0901063000 | 23,676 | 190 | 273 | 356 | 1 | 1 | holds | 844 |
| Starbucks | Gainsborough Street #1 | K-0402246000 | 20,373 | 63 | 96 | 129 | 2 | 2 | holds | 559 |
| Starbucks | Tremont Street #5 | K-0901426000 | 18,020 | 439 | 537 | 635 | 3 | 3 | holds | 1,083 |
| Starbucks | Ball Street #1 | K-0901710000 | 14,620 | 545 | 660 | 775 | 4 | 4 | holds | 630 |
| Starbucks | Washington Street #2 | K-0801948000 | 13,257 | 391 | 443 | 495 | 5 | 5 | holds | 630 |
| Starbucks | Northampton Street #2 | K-0800900020 | 5,923 | 199 | 218 | 237 | 6 | 6 | holds | 128 |
| Starbucks | Braves Field Way #1 | K-2100470000 | 5,411 | 115 | 169 | 223 | 7 | 7 | holds | 55 |
| Starbucks | Arch Street #1 | K-0304599000 | 61 | 114 | 125 | 137 | 8 | 8 | holds | 0 |
| Starbucks | Cambridge Street #2 | K-0300441000 | 0 | 0 | 0 | 0 | 9 | 9 | holds | 0 |
| Starbucks | Franklin Street #1 | K-0304157000 | 0 | 0 | 0 | 0 | 10 | 10 | holds | 0 |

Completed Article 80 housing approved since 2018 inside a corridor's new reach is the desk check of the housing change for corridors robust only under modeled current residents (D31, D65): public BPDA records, independent of the assessor data the population model uses.
