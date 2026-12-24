# Sales projection (a scenario, not a prediction), Phase 5D

Run `r20261224T111623Z`. Decided by the automated process, not human-reviewed (D51). **Every number is projected** from the assumption ranges below; none is predicted from sales data. Starbucks values are dollars calibrated so the brand's average modeled existing store matches the derived $2.41M a year (N06, D38); Dunkin' values are an index (its average existing store = 100), with no dollars until its franchise disclosure document is obtained (D38).

Demand occasions (non-overlapping, D22): pass-by (residents within 15 minutes of a rapid-transit entrance times their block group's transit-commuting share, ACS B08301; cost = the extra detour), home-based (other 2020 residents; cost = walk), work-based (LODES 2024 jobs; cost = walk). Huff choice across every coffee option within 20 minutes (candidates: 15 minutes).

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

The common calibration factor scales the three occasion purchase probabilities together (D33); because of it the Starbucks ticket cancels out of candidate dollars, which are the benchmark times the candidate's net visits over the average existing store's visits.

## Starbucks: top 10 projected net new (of 200 projected)

| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-2100404000 | $5,155,082 | $7,432,118 | $9,664,786 | $7,439,010 | 0% |
| K-2100407000 | $4,298,908 | $6,101,455 | $7,806,701 | $6,109,678 | 0% |
| K-0800990000 | $4,401,091 | $5,933,663 | $7,893,542 | $6,851,190 | 13% |
| K-0801028001 | $4,175,617 | $5,491,581 | $7,105,541 | $6,136,478 | 10% |
| K-0800969000 | $3,929,120 | $5,395,000 | $7,274,420 | $6,331,930 | 14% |
| K-0801016000 | $4,030,464 | $5,297,963 | $6,861,346 | $5,936,274 | 11% |
| K-0801021000 | $3,746,377 | $5,093,480 | $6,825,306 | $5,842,816 | 12% |
| K-0800966000 | $3,764,658 | $5,075,973 | $6,739,306 | $6,037,249 | 16% |
| K-0800933001 | $3,868,132 | $4,975,257 | $6,362,576 | $5,675,916 | 12% |
| K-2100470000 | $3,589,392 | $4,833,247 | $5,992,417 | $4,843,252 | 0% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.955.

Tornado for K-2100404000 (midpoint $7,633,620): each driver low → high, the others at their midpoints:

- beta_per_min: $4,582,240 → $9,945,529
- p_work: $6,640,207 → $8,099,655
- p_home: $8,418,478 → $7,031,984
- a_starbucks: $8,025,635 → $7,294,860
- a_dunkin: $7,367,406 → $7,887,784
- a_competitor: $7,297,623 → $7,791,792
- secondary_factor: $7,859,918 → $7,430,053
- foot_traffic_gamma: $7,530,948 → $7,767,395
- p_passby: $7,635,602 → $7,631,700
- ticket_starbucks: $7,633,620 → $7,633,620

## Dunkin: top 10 projected net new (of 200 projected)

| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-2100404000 | 158.7 | 240.2 | 342.9 | 250.0 | 4% |
| K-2100407000 | 132.3 | 196.5 | 277.8 | 204.9 | 4% |
| K-2100470000 | 109.4 | 155.7 | 213.6 | 162.9 | 4% |
| K-0401850000 | 108.8 | 143.4 | 183.7 | 170.3 | 15% |
| K-1401494000 | 101.1 | 140.4 | 183.6 | 205.3 | 31% |
| K-0401894000 | 99.0 | 134.3 | 174.3 | 157.5 | 14% |
| K-1500774000 | 97.8 | 131.6 | 170.7 | 213.5 | 38% |
| K-1700068000 | 97.5 | 131.1 | 169.9 | 213.4 | 38% |
| K-1700078000 | 93.0 | 125.7 | 162.6 | 192.6 | 35% |
| K-0800990000 | 86.3 | 123.2 | 175.4 | 232.9 | 46% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.929.

Tornado for K-2100404000 (midpoint 252.4): each driver low → high, the others at their midpoints:

- beta_per_min: 148.4 → 335.0
- p_work: 181.1 → 297.4
- p_home: 315.2 → 213.4
- p_passby: 263.5 → 242.5
- secondary_factor: 259.5 → 246.5
- foot_traffic_gamma: 246.9 → 257.4
- a_starbucks: 249.5 → 255.1
- a_competitor: 250.0 → 247.1
- a_dunkin: 252.6 → 250.3
- ticket_starbucks: 252.4 → 252.4

Break-even orders per day: **insufficient inputs** (no sourced cost inputs; plan 5D.8).
