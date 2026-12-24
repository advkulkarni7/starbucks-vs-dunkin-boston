# Post hoc: robustness per strategy, job blocks and their plausibility (D69, D73)

Run `r20261224T214612Z`. Decided by the automated process, not human-reviewed (D51). **Post hoc**: asked for after the D27 result was seen. D27's bar (63 of 90 runs under each resident baseline) and D31's shortlist rule are applied the same way under every job reading; scores are **modeled**, sales **projected**, jobs **observed** (a block set aside has unknown placement: out of numerator and denominator; the counts are not changed).

## Job readings

| Reading | Blocks set aside | Jobs set aside | D27 robust (best runs of 90, 2020) | Robust corridor-strategy pairs | Dunkin' pick | Starbucks pick | Starbucks pick, projected P10–P90 |
| --- | ---: | ---: | --- | ---: | --- | --- | --- |
| All blocks (observed placement) | 0 | 0 | Dunkin' 0 (38), Starbucks 0 (20) | 1 | K-0500828000 | K-0801948000 | $1.55M–$2.09M |
| **Main (D73): likely administrative set aside** | 7 | 44,142 | Dunkin' 0 (15), Starbucks 0 (24) | 0 | K-0500828000 | K-0901063000 | $1.31M–$2.25M |
| D73 at 6 jobs per 1,000 sq ft | 9 | 50,765 | Dunkin' 0 (15), Starbucks 0 (24) | 0 | K-0500828000 | K-0901063000 | $1.31M–$2.25M |
| All flagged blocks set aside | 23 | 142,433 | Dunkin' 0 (21), Starbucks 0 (14) | 0 | K-0500828000 | K-0901063000 | $1.59M–$2.59M |

## D73: are the flagged blocks dense, or a payroll recorded at one address?

Non-residential gross floor area (FY26 assessment) of the parcels overlapping each block, in proportion to the parcel's area inside it. Above 10 jobs per 1,000 sq ft (about 100 sq ft per worker), or under 5,000 sq ft with none missing: likely administrative geocoding. A built parcel with no recorded area makes the floor area a lower bound (marked ≥): if the density is still above the threshold the block is "floor area unknown".

| Block (2020 GEOID) | Neighborhood | Jobs | Non-residential sq ft | Jobs per 1,000 sq ft | Label (10) | Label at 6 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 250250203011008 | West End | 26,982 | ≥ 3,522,132 | ≤ 7.7 | plausible density | floor area unknown |
| 250250008071004 | Allston | 17,908 | 596,960 | 30.0 | likely administrative geocoding | likely administrative geocoding |
| 250250810015012 | Longwood | 17,004 | ≥ 1,861,027 | ≤ 9.1 | plausible density | floor area unknown |
| 250250810015006 | Longwood | 16,560 | ≥ 2,355,618 | ≤ 7.0 | plausible density | floor area unknown |
| 250250806013000 | Roxbury | 12,944 | 184,032 | 70.3 | likely administrative geocoding | likely administrative geocoding |
| 250250801001023 | South Boston | 8,285 | ≥ 316,425 | ≤ 26.2 | floor area unknown | floor area unknown |
| 250250104051006 | Fenway | 6,637 | 299,923 | 22.1 | likely administrative geocoding | likely administrative geocoding |
| 250259812022013 | South Boston Waterfront | 5,072 | 1,581,015 | 3.2 | plausible density | plausible density |
| 250250909012001 | Dorchester | 4,912 | 608,645 | 8.1 | plausible density | likely administrative geocoding |
| 250250001022029 | Brighton | 3,882 | 1,709,175 | 2.3 | plausible density | plausible density |
| 250251207001000 | Jamaica Plain | 3,458 | 891,496 | 3.9 | plausible density | plausible density |
| 250250801001007 | South Boston | 2,597 | 84,315 | 30.8 | likely administrative geocoding | likely administrative geocoding |
| 250250102043003 | Fenway | 2,173 | 862,256 | 2.5 | plausible density | plausible density |
| 250250006031004 | Brighton | 1,810 | ≥ 759,749 | ≤ 2.4 | plausible density | plausible density |
| 250250006031000 | Brighton | 1,711 | 228,261 | 7.5 | plausible density | likely administrative geocoding |
| 250251106074003 | Roslindale | 1,554 | 73,846 | 21.0 | likely administrative geocoding | likely administrative geocoding |
| 250250406001014 | Charlestown | 1,522 | ≥ 102,694 | ≤ 14.8 | floor area unknown | floor area unknown |
| 250250921011002 | Dorchester | 1,492 | 32,002 | 46.6 | likely administrative geocoding | likely administrative geocoding |
| 250250406001028 | Charlestown | 1,399 | 650,348 | 2.2 | plausible density | plausible density |
| 250250811021001 | Mission Hill | 1,272 | 477,521 | 2.7 | plausible density | plausible density |
| 250250910012005 | Dorchester | 1,204 | 331,195 | 3.6 | plausible density | plausible density |
| 250250801001002 | South Boston | 1,045 | 688,828 | 1.5 | plausible density | plausible density |
| 250250510002011 | East Boston | 1,010 | 96,977 | 10.4 | likely administrative geocoding | likely administrative geocoding |

Labels: plausible density 14, likely administrative geocoding 7, floor area unknown 2; at 6: likely administrative geocoding 9, plausible density 9, floor area unknown 5.

**One block at a time.** Braves Field Way #1 (Dunkin, alpha 0.25) with only its largest job block set aside (250250008071004, 17,908 jobs, D73: likely administrative geocoding): 0 and 0 of 18 runs → not robust; robust corridor-strategy pairs left for both brands: 0.

## Dunkin: robust within one weighting (13 of 18 runs, both baselines)

| Strategy (alpha = residents' weight) | All blocks | Main (D73) | All flagged set aside |
| --- | --- | --- | --- |
| residents only (1) | none; leader Tileston Street #1 (6 and 6 of 18) | none; leader Tileston Street #1 (6 and 6 of 18) | none; leader Tileston Street #1 (6 and 6 of 18) |
| mostly residents (0.75) | none; leader Harry Agganis Way #1 (4 and 5 of 18) | none; leader Washington Street #5 (4 and 4 of 18) | none; leader Washington Street #5 (4 and 4 of 18) |
| even (0.5) | none; leader Braves Field Way #1 (10 and 11 of 18) | none; leader Stuart Street #1 (4 and 3 of 18) | none; leader Stuart Street #1 (5 and 5 of 18) |
| mostly jobs (0.25) | Braves Field Way #1; leader Braves Field Way #1 (13 and 13 of 18) | none; leader Mount Vernon Street #2 (5 and 5 of 18) | none; leader Stuart Street #1 (6 and 6 of 18) |
| jobs only (0) | none; leader Braves Field Way #1 (12 and 12 of 18) | none; leader Mount Vernon Street #2 (5 and 5 of 18) | none; leader Jeffries Street #1 (6 and 6 of 18) |

**Dunkin, base setting** (10 minutes, 80 m/min, even weighting, street entrances, 2020 residents). Main pick (D73) K-0500828000 (Warren Avenue #1); with all blocks K-0500828000, which ranks 1 under D73, 1 at 6 and 1 with every flagged block set aside.

| Candidate | Corridor | Rank, all blocks | Rank, D73 (main) | Rank, D73 at 6 | Rank, all flagged set aside |
| --- | --- | ---: | ---: | ---: | ---: |
| K-0500828000 | Warren Avenue #1 | 1 | 1 | 1 | 1 |
| K-0500888000 | Gray Street #1 | 7 | 2 | 2 | 2 |
| K-0500974000 | Appleton Street #1 | 8 | 3 | 3 | 3 |
| K-0500977000 | Clarendon Street #1 | 9 | 4 | 4 | 4 |
| K-0500706000 | Chandler Street #1 | 10 | 5 | 5 | 5 |
| K-0500694000 | Appleton Street #1 | 11 | 6 | 6 | 6 |
| K-0501031000 | Saint Charles Street #1 | 12 | 7 | 7 | 7 |
| K-0400548000 | Columbus Avenue #1 | 14 | 8 | 8 | 8 |
| K-2100407000 | Braves Field Way #1 | 2 | 589 | 587 | 580 |
| K-2100470000 | Braves Field Way #1 | 2 | 589 | 587 | 580 |
| K-2100480000 | Alcorn Street #1 | 2 | 589 | 587 | 580 |
| K-2101595000 | Commonwealth Avenue Frontage Road Eastbound #4 | 2 | 589 | 587 | 580 |
| K-2100404000 | Harry Agganis Way #1 | 6 | 600 | 599 | 590 |

**Dunkin, projected net sales P50** (same 10,000 draws, same 200 candidates; index, average existing store = 100), top 10 under D73:

| Candidate | All blocks | D73 (main) | D73 at 6 | All flagged set aside |
| --- | ---: | ---: | ---: | ---: |
| K-0401850000 | 143.4 | 148.6 | 148.7 | 81.7 |
| K-1401494000 | 140.4 | 145.3 | 145.5 | 156.0 |
| K-0401894000 | 134.3 | 139.0 | 139.1 | 58.3 |
| K-1500774000 | 131.6 | 135.9 | 136.0 | 146.0 |
| K-1700068000 | 131.1 | 135.6 | 135.7 | 145.6 |
| K-1700078000 | 125.7 | 130.0 | 130.1 | 139.7 |
| K-1702419000 | 122.1 | 126.3 | 126.5 | 135.7 |
| K-0401855000 | 118.8 | 123.0 | 123.1 | 63.4 |
| K-0401845000 | 112.6 | 114.8 | 114.9 | 72.3 |
| K-1700289000 | 107.1 | 110.8 | 110.9 | 119.0 |

## Starbucks: robust within one weighting (13 of 18 runs, both baselines)

| Strategy (alpha = residents' weight) | All blocks | Main (D73) | All flagged set aside |
| --- | --- | --- | --- |
| residents only (1) | none; leader Tremont Street #5 (5 and 8 of 18) | none; leader Tremont Street #5 (5 and 8 of 18) | none; leader Tremont Street #5 (5 and 8 of 18) |
| mostly residents (0.75) | none; leader Washington Street #2 (6 and 7 of 18) | none; leader Camden Street #1 (6 and 6 of 18) | none; leader Camden Street #1 (5 and 6 of 18) |
| even (0.5) | none; leader Ball Street #1 (6 and 6 of 18) | none; leader Northampton Street #2 (6 and 6 of 18) | none; leader Camden Street #1 (4 and 4 of 18) |
| mostly jobs (0.25) | none; leader Ball Street #1 (6 and 6 of 18) | none; leader Northampton Street #2 (9 and 9 of 18) | none; leader Harrison Avenue #3 (5 and 6 of 18) |
| jobs only (0) | none; leader Northampton Street #2 (6 and 6 of 18) | none; leader Northampton Street #2 (9 and 9 of 18) | none; leader Northampton Street #2 (5 and 5 of 18) |

**Starbucks, base setting** (10 minutes, 80 m/min, even weighting, street entrances, 2020 residents). Main pick (D73) K-0901063000 (Camden Street #1); with all blocks K-0801948000, which ranks 69 under D73, 70 at 6 and 64 with every flagged block set aside.

| Candidate | Corridor | Rank, all blocks | Rank, D73 (main) | Rank, D73 at 6 | Rank, all flagged set aside |
| --- | --- | ---: | ---: | ---: | ---: |
| K-0901063000 | Camden Street #1 | 12 | 1 | 1 | 1 |
| K-0900904000 | Tremont Street #5 | 15 | 2 | 2 | 3 |
| K-0900422000 | Rutland Street #1 | 19 | 3 | 3 | 2 |
| K-0900958000 | Northampton Street #1 | 20 | 4 | 4 | 6 |
| K-0900355000 | West Newton Street #1 | 24 | 5 | 5 | 5 |
| K-0900190000 | Washington Street #2 | 25 | 6 | 6 | 4 |
| K-0901206000 | People's Baptist Place #1 | 27 | 7 | 7 | 7 |
| K-0901120000 | Camden Street #1 | 31 | 8 | 8 | 8 |
| K-0402246000 | Gainsborough Street #1 | 4 | 11 | 12 | 13 |
| K-0901340000 | Columbus Avenue #3 | 5 | 13 | 13 | 14 |
| K-0402249000 | Newcastle Court #1 | 6 | 14 | 14 | 15 |
| K-0402244010 | Saint Botolph Street #1 | 7 | 17 | 17 | 20 |
| K-0801948000 | Washington Street #2 | 1 | 69 | 70 | 64 |
| K-0901710000 | Ball Street #1 | 2 | 73 | 72 | 74 |
| K-0801835000 | Newcomb Street #1 | 3 | 76 | 78 | 79 |
| K-0902130010 | Williams Street #1 | 8 | 134 | 134 | 125 |

**Starbucks, projected net sales P50** (same 10,000 draws, same 200 candidates; USD a year), top 10 under D73:

| Candidate | All blocks | D73 (main) | D73 at 6 | All flagged set aside |
| --- | ---: | ---: | ---: | ---: |
| K-0800990000 | $5.93M | $5.13M | $5.13M | $2.44M |
| K-0800969000 | $5.40M | $4.82M | $4.83M | $2.07M |
| K-0106261000 | $4.74M | $4.77M | $4.78M | $5.65M |
| K-0800966000 | $5.08M | $4.64M | $4.65M | $2.17M |
| K-0106410000 | $4.59M | $4.61M | $4.62M | $5.45M |
| K-0106342000 | $4.50M | $4.52M | $4.53M | $5.34M |
| K-0106190000 | $4.47M | $4.50M | $4.51M | $5.32M |
| K-0106699000 | $4.43M | $4.46M | $4.46M | $5.27M |
| K-0801028001 | $5.49M | $4.40M | $4.41M | $2.59M |
| K-0801016000 | $5.30M | $4.37M | $4.38M | $2.58M |
