# Post hoc: robustness per strategy, and the job-block test (D69)

Run `r20261224T204734Z`. Decided by the automated process, not human-reviewed (D51). **Post hoc**: this analysis was asked for after the D27 result was seen. D27 stands exactly as reported: no corridor is in the top three in 63 of 90 runs under each resident baseline, and the D31 shortlist stays empty. Scores are **modeled**; sales are **projected**.

The residents/jobs weighting (alpha) is a strategy the director chooses, so each alpha's own 18 runs (3 walk limits x 3 speeds x 2 venue sets) get the same 70% bar: robust = top three in at least 13 of 18 runs under the 2020 residents and under the modeled current residents.

## Dunkin

| Strategy (alpha = residents' weight) | Robust, all blocks | Leader, all blocks (runs, 2020 and modeled) | Robust, flagged blocks set aside | Leader, set aside |
| --- | --- | --- | --- | --- |
| residents only (1) | none | Tileston Street #1 (6 and 6 of 18) | none | Tileston Street #1 (6 and 6 of 18) |
| mostly residents (0.75) | none | Harry Agganis Way #1 (4 and 5 of 18) | none | Washington Street #5 (4 and 4 of 18) |
| even (0.5) | none | Braves Field Way #1 (10 and 11 of 18) | none | Stuart Street #1 (5 and 5 of 18) |
| mostly jobs (0.25) | Braves Field Way #1 | Braves Field Way #1 (13 and 13 of 18) | none | Stuart Street #1 (6 and 6 of 18) |
| jobs only (0) | none | Braves Field Way #1 (12 and 12 of 18) | none | Jeffries Street #1 (6 and 6 of 18) |

Robust corridor-strategy pairs: 1 with all blocks, 0 with the flagged blocks set aside.

## Starbucks

| Strategy (alpha = residents' weight) | Robust, all blocks | Leader, all blocks (runs, 2020 and modeled) | Robust, flagged blocks set aside | Leader, set aside |
| --- | --- | --- | --- | --- |
| residents only (1) | none | Tremont Street #5 (5 and 8 of 18) | none | Tremont Street #5 (5 and 8 of 18) |
| mostly residents (0.75) | none | Washington Street #2 (6 and 7 of 18) | none | Camden Street #1 (5 and 6 of 18) |
| even (0.5) | none | Ball Street #1 (6 and 6 of 18) | none | Camden Street #1 (4 and 4 of 18) |
| mostly jobs (0.25) | none | Ball Street #1 (6 and 6 of 18) | none | Harrison Avenue #3 (5 and 6 of 18) |
| jobs only (0) | none | Northampton Street #2 (6 and 6 of 18) | none | Northampton Street #2 (5 and 5 of 18) |

Robust corridor-strategy pairs: 0 with all blocks, 0 with the flagged blocks set aside.

**One block at a time.** Braves Field Way #1 (Dunkin, alpha 0.25) with only its largest job block set aside (250250008071004, 17,908 jobs): 0 and 0 of 18 runs → not robust; robust corridor-strategy pairs left for both brands: 0.

## Job blocks that dominate a catchment

A block is flagged when it holds at least 50% of the jobs in some candidate's 10-minute catchment and at least 1,000 jobs (LODES 2024, **observed**): one employer's payroll reported at one place, not a small catchment's only shop. 23 blocks are flagged; they hold 142,433 jobs, 21.8% of Boston's, and dominate 181 of 1,734 candidates' catchments. Setting a block aside means its placement is unknown (out of numerator and denominator); the observed counts are not changed.

| Block (2020 GEOID) | Neighborhood | Jobs (observed) | Share of city jobs | Candidates dominated | Largest share |
| --- | --- | ---: | ---: | ---: | ---: |
| 250250203011008 | West End | 26,982 | 4.1% | 12 | 86% |
| 250250008071004 | Allston | 17,908 | 2.7% | 5 | 94% |
| 250250810015012 | Longwood | 17,004 | 2.6% | 14 | 95% |
| 250250810015006 | Longwood | 16,560 | 2.5% | 3 | 54% |
| 250250806013000 | Roxbury | 12,944 | 2.0% | 22 | 91% |
| 250250801001023 | South Boston | 8,285 | 1.3% | 19 | 69% |
| 250250104051006 | Fenway | 6,637 | 1.0% | 16 | 78% |
| 250259812022013 | South Boston Waterfront | 5,072 | 0.8% | 6 | 73% |
| 250250909012001 | Dorchester | 4,912 | 0.8% | 1 | 88% |
| 250250001022029 | Brighton | 3,882 | 0.6% | 17 | 72% |
| 250251207001000 | Jamaica Plain | 3,458 | 0.5% | 6 | 84% |
| 250250801001007 | South Boston | 2,597 | 0.4% | 1 | 58% |
| 250250102043003 | Fenway | 2,173 | 0.3% | 1 | 57% |
| 250250006031004 | Brighton | 1,810 | 0.3% | 6 | 68% |
| 250250006031000 | Brighton | 1,711 | 0.3% | 9 | 72% |
| 250251106074003 | Roslindale | 1,554 | 0.2% | 2 | 85% |
| 250250406001014 | Charlestown | 1,522 | 0.2% | 7 | 76% |
| 250250921011002 | Dorchester | 1,492 | 0.2% | 12 | 76% |
| 250250406001028 | Charlestown | 1,399 | 0.2% | 6 | 76% |
| 250250811021001 | Mission Hill | 1,272 | 0.2% | 3 | 58% |
| 250250910012005 | Dorchester | 1,204 | 0.2% | 6 | 61% |
| 250250801001002 | South Boston | 1,045 | 0.2% | 1 | 54% |
| 250250510002011 | East Boston | 1,010 | 0.2% | 6 | 70% |

## Rankings with and without the flagged blocks

Base setting: 10 minutes, 80 m/min, even weighting (alpha 0.5), street entrances, 2020 residents.

**Dunkin.** Base pick with all blocks K-0500828000; with the flagged blocks set aside K-0500828000 (unchanged; the original pick ranks 1 without them).

| Candidate | Corridor | Rank, all blocks | Rank, set aside | Score, all | Score, set aside |
| --- | --- | ---: | ---: | ---: | ---: |
| K-0500828000 | Warren Avenue #1 | 1 | 1 | 1.702 | 1.962 |
| K-2100407000 | Braves Field Way #1 | 2 | 580 | 1.701 | 0.349 |
| K-2100470000 | Braves Field Way #1 | 2 | 580 | 1.701 | 0.349 |
| K-2100480000 | Alcorn Street #1 | 2 | 580 | 1.701 | 0.349 |
| K-2101595000 | Commonwealth Avenue Frontage Road Eastbound #4 | 2 | 580 | 1.701 | 0.349 |
| K-2100404000 | Harry Agganis Way #1 | 6 | 590 | 1.693 | 0.341 |
| K-0500888000 | Gray Street #1 | 7 | 2 | 1.630 | 1.882 |
| K-0500974000 | Appleton Street #1 | 8 | 3 | 1.544 | 1.778 |
| K-0500977000 | Clarendon Street #1 | 9 | 4 | 1.533 | 1.764 |
| K-0500706000 | Chandler Street #1 | 10 | 5 | 1.505 | 1.751 |
| K-0500694000 | Appleton Street #1 | 11 | 6 | 1.488 | 1.718 |
| K-0501031000 | Saint Charles Street #1 | 12 | 7 | 1.487 | 1.718 |
| K-0400548000 | Columbus Avenue #1 | 14 | 8 | 1.473 | 1.715 |
| K-0500478010 | Paul Place #1 | 15 | 9 | 1.470 | 1.703 |
| K-0305895000 | Waltham Street #1 | 16 | 10 | 1.457 | 1.629 |

**Starbucks.** Base pick with all blocks K-0801948000; with the flagged blocks set aside K-0901063000 (changes; the original pick ranks 64 without them).

| Candidate | Corridor | Rank, all blocks | Rank, set aside | Score, all | Score, set aside |
| --- | --- | ---: | ---: | ---: | ---: |
| K-0801948000 | Washington Street #2 | 1 | 64 | 2.347 | 1.462 |
| K-0901710000 | Ball Street #1 | 2 | 74 | 2.345 | 1.439 |
| K-0801835000 | Newcomb Street #1 | 3 | 79 | 2.337 | 1.427 |
| K-0402246000 | Gainsborough Street #1 | 4 | 13 | 2.235 | 1.783 |
| K-0901340000 | Columbus Avenue #3 | 5 | 14 | 2.232 | 1.776 |
| K-0402249000 | Newcastle Court #1 | 6 | 15 | 2.217 | 1.768 |
| K-0402244010 | Saint Botolph Street #1 | 7 | 20 | 2.180 | 1.724 |
| K-0902130010 | Williams Street #1 | 8 | 125 | 2.166 | 1.269 |
| K-0401700000 | Huntington Avenue #3 | 9 | 45 | 2.010 | 1.553 |
| K-2101595000 | Commonwealth Avenue Frontage Road Eastbound #4 | 10 | 558 | 2.005 | 0.672 |
| K-0901063000 | Camden Street #1 | 12 | 1 | 1.980 | 2.043 |
| K-0900904000 | Tremont Street #5 | 15 | 3 | 1.930 | 2.014 |
| K-0900422000 | Rutland Street #1 | 19 | 2 | 1.890 | 2.017 |
| K-0900958000 | Northampton Street #1 | 20 | 6 | 1.881 | 1.962 |
| K-0900355000 | West Newton Street #1 | 24 | 5 | 1.859 | 1.995 |
| K-0900190000 | Washington Street #2 | 25 | 4 | 1.847 | 2.005 |
| K-0901206000 | People's Baptist Place #1 | 27 | 7 | 1.836 | 1.918 |
| K-0901120000 | Camden Street #1 | 31 | 8 | 1.805 | 1.890 |
| K-0900207000 | Newland Street #1 | 36 | 9 | 1.749 | 1.890 |
| K-0801243000 | East Brookline Street #1 | 44 | 10 | 1.688 | 1.884 |

## Projected sales with and without the flagged blocks

Same 10,000 draws and the same 200 candidates per brand; Starbucks in projected USD a year, Dunkin' as a projected index (average existing store = 100).

**Dunkin.** Top site with all blocks K-2100404000, set aside K-1401494000 (changes; the original top site ranks 173 without them). Spearman of the P50s 0.57; 4 of the top 10 stay in the top 10.

| Candidate | P50, all blocks | Rank | P50, set aside | Rank |
| --- | ---: | ---: | ---: | ---: |
| K-2100404000 | 240.2 | 1 | 37.6 | 173 |
| K-2100407000 | 196.5 | 2 | 37.0 | 174 |
| K-2100470000 | 155.7 | 3 | 35.7 | 180 |
| K-0401850000 | 143.4 | 4 | 81.7 | 25 |
| K-1401494000 | 140.4 | 5 | 156.0 | 1 |
| K-0401894000 | 134.3 | 6 | 58.3 | 89 |
| K-1500774000 | 131.6 | 7 | 146.0 | 2 |
| K-1700068000 | 131.1 | 8 | 145.6 | 3 |
| K-1700078000 | 125.7 | 9 | 139.7 | 4 |
| K-0800990000 | 123.2 | 10 | 52.3 | 127 |
| K-1702419000 | 122.1 | 11 | 135.7 | 5 |
| K-1700289000 | 107.1 | 18 | 119.0 | 7 |
| K-1501036000 | 107.0 | 19 | 119.1 | 6 |
| K-1502248020 | 104.4 | 22 | 116.0 | 8 |
| K-1501014000 | 91.5 | 30 | 101.6 | 9 |
| K-1401610000 | 88.1 | 34 | 97.9 | 10 |

**Starbucks.** Top site with all blocks K-2100404000, set aside K-0106261000 (changes; the original top site ranks 190 without them). Spearman of the P50s 0.56; 0 of the top 10 stay in the top 10.

| Candidate | P50, all blocks | Rank | P50, set aside | Rank |
| --- | ---: | ---: | ---: | ---: |
| K-2100404000 | $7.43M | 1 | $1.22M | 190 |
| K-2100407000 | $6.10M | 2 | $1.21M | 191 |
| K-0800990000 | $5.93M | 3 | $2.44M | 47 |
| K-0801028001 | $5.49M | 4 | $2.59M | 35 |
| K-0800969000 | $5.40M | 5 | $2.07M | 99 |
| K-0801016000 | $5.30M | 6 | $2.58M | 37 |
| K-0801021000 | $5.09M | 7 | $1.89M | 136 |
| K-0800966000 | $5.08M | 8 | $2.17M | 83 |
| K-0800933001 | $4.98M | 9 | $2.61M | 33 |
| K-2100470000 | $4.83M | 10 | $1.18M | 196 |
| K-0106261000 | $4.74M | 11 | $5.65M | 1 |
| K-0106410000 | $4.59M | 13 | $5.45M | 2 |
| K-0106342000 | $4.50M | 16 | $5.34M | 3 |
| K-0106190000 | $4.47M | 18 | $5.32M | 4 |
| K-0106699000 | $4.43M | 19 | $5.27M | 5 |
| K-0106586000 | $4.18M | 22 | $4.98M | 6 |
| K-0106646000 | $4.14M | 23 | $4.91M | 7 |
| K-0106797000 | $3.87M | 27 | $4.61M | 8 |
| K-0106674000 | $3.65M | 33 | $4.33M | 9 |
| K-0106178000 | $3.64M | 34 | $4.33M | 10 |

## D27 on the full grid with the flagged blocks set aside

Robust corridors (63 of 90 under each baseline): Dunkin' 0, Starbucks 0. Best counts: Dunkin' 21 and 20 of 90; Starbucks 14 and 16 of 90. Reported only; the D27 result is the one with all blocks.
