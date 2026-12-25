# Sales projection (a scenario, not a prediction), Phase 5D

Run `r20261225T000937Z`. Decided by the automated process, not human-reviewed (D51). **Every number is projected** from the assumption ranges below; none is predicted from sales data. These figures compare sites with one another; they are not revenue forecasts (D78). Starbucks values are dollars calibrated so the brand's average modeled existing street store matches the derived $2.41M a year (N06, D38; street stores only, D76); Dunkin' values are an index (its average existing street store = 100), with no dollars until its franchise disclosure document is obtained (D38).

Demand occasions (non-overlapping, D22): pass-by (residents within 15 minutes of a rapid-transit entrance times their block group's transit-commuting share, ACS B08301; cost = the extra detour), home-based (other 2020 residents; cost = walk), work-based (LODES 2024 jobs; cost = walk). Huff choice across every coffee option within 20 minutes (candidates: 15 minutes): both brands' Boston and cross-border stores, coffee-first competitors, the comparison set of bakeries, donut, bagel and tea shops (weaker), and an outside option for coffee bought anywhere not modeled (D76).

Monte Carlo: 10,000 draws, seed 20261223. Assumption ranges (uniform):

- beta_per_min: 0.15 to 0.35
- a_dunkin: 0.8 to 1.2
- a_starbucks: 0.8 to 1.2
- a_competitor: 0.4 to 1.0
- secondary_factor: 0.4 to 0.8
- foot_traffic_gamma: 0.0 to 0.3
- p_passby: 0.05 to 0.15
- p_home: 0.03 to 0.1
- p_work: 0.05 to 0.15
- ticket_starbucks: 5.5 to 8.5
- a_comparison: 0.1 to 0.4
- a_outside: 0.4 to 1.0
- outside_min: 3.0 to 8.0

The common calibration factor scales the three occasion purchase probabilities together (D33); because of it the Starbucks ticket cancels out of candidate dollars, which are the benchmark times the candidate's net visits over the average existing store's visits.

## Starbucks: top 10 projected net new (of 200 projected)

| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-0800990000 | $4,346,600 | $5,673,299 | $7,336,986 | $6,004,911 | 6% |
| K-0800969000 | $3,996,438 | $5,317,534 | $6,935,549 | $5,659,979 | 6% |
| K-2100404000 | $3,230,750 | $4,950,321 | $6,897,436 | $5,492,994 | 9% |
| K-0801028001 | $3,987,769 | $4,930,217 | $6,114,658 | $5,150,578 | 4% |
| K-0800966000 | $3,715,074 | $4,758,348 | $6,081,301 | $5,103,629 | 7% |
| K-0801021000 | $3,614,225 | $4,670,907 | $5,992,834 | $4,925,009 | 5% |
| K-0801016000 | $3,791,730 | $4,643,536 | $5,733,356 | $4,853,040 | 4% |
| K-0800933001 | $3,635,802 | $4,356,728 | $5,285,573 | $4,585,860 | 5% |
| K-0903151000 | $3,637,485 | $4,128,891 | $4,645,454 | $4,133,071 | 0% |
| K-0801038000 | $3,250,133 | $4,109,321 | $5,188,370 | $4,331,203 | 5% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.934.

Tornado for K-0800990000 (midpoint $5,929,273): each driver low → high, the others at their midpoints:

- beta_per_min: $4,205,572 → $7,357,610
- a_competitor: $5,162,020 → $6,599,436
- p_work: $5,105,268 → $6,300,369
- p_home: $6,449,003 → $5,516,277
- outside_min: $5,465,404 → $6,212,231
- a_starbucks: $6,234,332 → $5,662,024
- a_outside: $6,189,472 → $5,689,648
- a_comparison: $5,645,374 → $6,133,452
- foot_traffic_gamma: $6,068,232 → $5,839,963
- p_passby: $6,014,888 → $5,846,151
- secondary_factor: $5,973,237 → $5,885,948
- a_dunkin: $5,939,384 → $5,918,145
- ticket_starbucks: $5,929,273 → $5,929,273

## Dunkin: top 10 projected net new (of 200 projected)

| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-0800990000 | 142.6 | 207.3 | 293.3 | 258.5 | 20% |
| K-2100404000 | 125.9 | 202.0 | 307.7 | 234.3 | 13% |
| K-0401850000 | 150.0 | 200.2 | 263.1 | 224.6 | 11% |
| K-0800969000 | 131.1 | 193.5 | 277.2 | 243.4 | 20% |
| K-0401894000 | 139.6 | 187.3 | 247.2 | 209.4 | 10% |
| K-0801028001 | 130.3 | 180.6 | 245.7 | 222.5 | 19% |
| K-0800966000 | 123.5 | 174.0 | 240.0 | 220.2 | 21% |
| K-0801021000 | 118.3 | 170.4 | 238.4 | 212.4 | 20% |
| K-0801016000 | 123.7 | 169.8 | 228.4 | 209.7 | 19% |
| K-0401855000 | 126.9 | 164.0 | 204.2 | 183.9 | 11% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.920.

Tornado for K-0800990000 (midpoint 217.9): each driver low → high, the others at their midpoints:

- beta_per_min: 142.3 → 291.8
- p_work: 158.8 → 252.0
- p_home: 253.8 → 192.5
- a_competitor: 193.0 → 238.7
- a_dunkin: 236.5 → 202.0
- p_passby: 234.7 → 203.3
- a_comparison: 200.8 → 228.2
- foot_traffic_gamma: 209.9 → 232.5
- secondary_factor: 229.6 → 207.2
- outside_min: 219.6 → 212.4
- a_outside: 213.0 → 219.6
- a_starbucks: 217.0 → 218.7
- ticket_starbucks: 217.9 → 217.9

Break-even orders per day: **insufficient inputs** (no sourced cost inputs; plan 5D.8).
