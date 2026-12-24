# Sales projection (a scenario, not a prediction), Phase 5D

Run `r20261224T105919Z`. Decided by the automated process, not human-reviewed (D51). **Every number is projected** from the assumption ranges below; none is predicted from sales data. Starbucks values are dollars calibrated so the brand's average modeled existing store matches the derived $2.41M a year (N06, D38); Dunkin' values are an index (its average existing store = 100), with no dollars until its franchise disclosure document is obtained (D38).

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
| K-2100404000 | $5,154,750 | $7,433,124 | $9,666,678 | $7,440,130 | 0% |
| K-2100407000 | $4,298,824 | $6,101,681 | $7,809,322 | $6,110,367 | 0% |
| K-0800990000 | $4,400,684 | $5,934,226 | $7,897,110 | $6,851,509 | 13% |
| K-0801028001 | $4,175,442 | $5,492,181 | $7,106,631 | $6,137,101 | 10% |
| K-0800969000 | $3,929,040 | $5,395,116 | $7,275,943 | $6,332,780 | 14% |
| K-0801016000 | $4,030,115 | $5,298,852 | $6,862,732 | $5,936,640 | 11% |
| K-0801021000 | $3,746,257 | $5,093,875 | $6,826,643 | $5,843,346 | 12% |
| K-0800966000 | $3,764,133 | $5,076,483 | $6,740,201 | $6,038,245 | 16% |
| K-0800933001 | $3,867,890 | $4,975,764 | $6,364,005 | $5,676,247 | 12% |
| K-2100470000 | $3,589,349 | $4,833,425 | $5,993,722 | $4,843,625 | 0% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.955.

Tornado for K-2100404000 (midpoint $7,634,426): each driver low → high, the others at their midpoints:

- beta_per_min: $4,581,953 → $9,948,767
- p_work: $6,641,305 → $8,100,283
- p_home: $8,419,503 → $7,032,640
- a_starbucks: $8,026,593 → $7,295,541
- a_dunkin: $7,368,247 → $7,888,548
- a_competitor: $7,297,899 → $7,792,888
- secondary_factor: $7,860,768 → $7,430,816
- foot_traffic_gamma: $7,531,717 → $7,768,275
- p_passby: $7,636,012 → $7,632,890
- ticket_starbucks: $7,634,426 → $7,634,426

## Dunkin: top 10 projected net new (of 200 projected)

| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-2100404000 | 158.7 | 240.3 | 343.0 | 250.0 | 4% |
| K-2100407000 | 132.3 | 196.5 | 277.8 | 204.9 | 4% |
| K-2100470000 | 109.4 | 155.7 | 213.6 | 162.9 | 4% |
| K-0401850000 | 108.8 | 143.5 | 183.8 | 170.4 | 15% |
| K-1401494000 | 101.2 | 140.4 | 183.7 | 205.3 | 31% |
| K-0401894000 | 99.0 | 134.3 | 174.3 | 157.5 | 14% |
| K-1500774000 | 97.8 | 131.6 | 170.7 | 213.6 | 38% |
| K-1700068000 | 97.5 | 131.1 | 169.9 | 213.4 | 38% |
| K-1700078000 | 93.1 | 125.7 | 162.6 | 192.6 | 35% |
| K-0800990000 | 86.4 | 123.2 | 175.4 | 232.9 | 46% |

Rank stability: median Spearman between a draw's ranking and the P50 ranking 0.930.

Tornado for K-2100404000 (midpoint 252.4): each driver low → high, the others at their midpoints:

- beta_per_min: 148.4 → 335.0
- p_work: 181.2 → 297.4
- p_home: 315.2 → 213.4
- p_passby: 263.5 → 242.5
- secondary_factor: 259.5 → 246.5
- foot_traffic_gamma: 246.9 → 257.4
- a_starbucks: 249.5 → 255.1
- a_competitor: 250.0 → 247.1
- a_dunkin: 252.6 → 250.3
- ticket_starbucks: 252.4 → 252.4

Break-even orders per day: **insufficient inputs** (no sourced cost inputs; plan 5D.8).
