# Phase 4A: access baseline

Run `r20261225T021324Z`. Walk times are **modeled** (80 m/min on the D55 OSM graph, connectors at both ends); residents and jobs are **observed**; current residents, where shown, are **modeled** (4B). Every call is decided by the automated process, not human-reviewed (D51). Unknown weight (failed or excluded snaps) stays in every denominator: the lower bound counts it as not reached, the upper bound as reached.

## Gate checks

- The four groups plus unknown add up to the base for every weight: **yes**.
- At least 98% of each weight sits in a reviewed route state: **yes** (2020 residents (observed) 100.0%, jobs (observed, LODES 2024) 99.7%, current residents (modeled) 100.0%).
- Bounds ordered: **yes**; reach never falls as the threshold grows: **yes**.

## Q1: who has the shorter walk citywide

Decision rule (D59): the leader is the brand with the higher 10-minute resident reach under the primary set; within 1 percentage point is a tie. **Leader: Dunkin.**

| Set | Weight | Minutes | Dunkin' reach | Starbucks reach | Dunkin' only | Starbucks only | Both | Neither | Unknown |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| primary | 2020 residents (observed) | 5 | 17.1% | 6.6% | 14.5% | 4.0% | 2.6% | 78.9% | 0.0% |
| primary | 2020 residents (observed) | 10 | 52.3% | 22.4% | 33.7% | 3.8% | 18.5% | 43.9% | 0.0% |
| primary | 2020 residents (observed) | 15 | 77.4% | 35.9% | 43.2% | 1.7% | 34.2% | 20.8% | 0.0% |
| primary | jobs (observed, LODES 2024) | 5 | 44.6% | 32.0% | 29.0% | 16.5% | 15.5% | 38.6% | 0.3% |
| primary | jobs (observed, LODES 2024) | 10 | 76.7% | 65.2% | 15.6% | 4.1% | 61.0% | 18.9% | 0.3% |
| primary | jobs (observed, LODES 2024) | 15 | 88.2% | 73.1% | 17.1% | 2.0% | 71.1% | 9.5% | 0.3% |
| primary | current residents (modeled) | 5 | 17.3% | 7.0% | 14.6% | 4.3% | 2.7% | 78.4% | 0.0% |
| primary | current residents (modeled) | 10 | 52.6% | 23.0% | 33.5% | 4.0% | 19.0% | 43.4% | 0.0% |
| primary | current residents (modeled) | 15 | 77.6% | 36.6% | 42.8% | 1.8% | 34.8% | 20.6% | 0.0% |
| primary + secondary | 2020 residents (observed) | 5 | 21.0% | 8.9% | 16.9% | 4.8% | 4.1% | 74.2% | 0.0% |
| primary + secondary | 2020 residents (observed) | 10 | 60.5% | 24.1% | 38.8% | 2.4% | 21.8% | 37.1% | 0.0% |
| primary + secondary | 2020 residents (observed) | 15 | 85.1% | 37.6% | 49.0% | 1.5% | 36.1% | 13.4% | 0.0% |
| primary + secondary | jobs (observed, LODES 2024) | 5 | 58.0% | 38.6% | 29.1% | 9.8% | 28.9% | 32.0% | 0.3% |
| primary + secondary | jobs (observed, LODES 2024) | 10 | 84.4% | 66.7% | 18.8% | 1.1% | 65.6% | 14.2% | 0.3% |
| primary + secondary | jobs (observed, LODES 2024) | 15 | 91.3% | 76.5% | 15.3% | 0.5% | 76.0% | 7.9% | 0.3% |
| primary + secondary | current residents (modeled) | 5 | 21.2% | 9.3% | 16.9% | 4.9% | 4.3% | 73.9% | 0.0% |
| primary + secondary | current residents (modeled) | 10 | 61.0% | 24.7% | 38.7% | 2.5% | 22.3% | 36.5% | 0.0% |
| primary + secondary | current residents (modeled) | 15 | 85.3% | 38.2% | 48.7% | 1.6% | 36.6% | 13.1% | 0.0% |

Relative walk advantage (Starbucks seconds minus Dunkin' seconds; ±60 s is a tie):

| Set | Weight | Dunkin' closer | Starbucks closer | Tie | Neither within 20 min | Unknown |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| primary | 2020 residents (observed) | 78.0% | 13.8% | 7.8% | 0.4% | 0.0% |
| primary | jobs (observed, LODES 2024) | 61.8% | 24.7% | 13.1% | 0.2% | 0.3% |
| primary | current residents (modeled) | 77.5% | 14.1% | 8.0% | 0.3% | 0.0% |
| primary + secondary | 2020 residents (observed) | 80.4% | 11.8% | 7.8% | 0.0% | 0.0% |
| primary + secondary | jobs (observed, LODES 2024) | 64.8% | 20.6% | 14.2% | 0.1% | 0.3% |
| primary + secondary | current residents (modeled) | 79.8% | 12.2% | 8.1% | 0.0% | 0.0% |

Median and 90th-percentile walk to the nearest door (2020 residents):

| Set | Brand | Median | 90th percentile |
| --- | --- | ---: | ---: |
| primary | Dunkin | 9.6 min | over 20 min |
| primary | Starbucks | over 20 min | over 20 min |
| primary + secondary | Dunkin | 8.6 min | 17.0 min |
| primary + secondary | Starbucks | over 20 min | over 20 min |

Options within 10 minutes (primary set, 2020 residents):

| Brand | 0 | 1 | 2+ |
| --- | ---: | ---: | ---: |
| Dunkin | 47.7% | 34.2% | 18.1% |
| Starbucks | 77.6% | 13.0% | 9.3% |

Café gap: no Dunkin', Starbucks or narrow coffee-first competitor (D53) within reach (primary set): 5 min: 2020 residents (observed) 59.4%, jobs (observed, LODES 2024) 24.1%, current residents (modeled) 58.7%; 10 min: 2020 residents (observed) 27.6%, jobs (observed, LODES 2024) 7.2%, current residents (modeled) 27.0%; 15 min: 2020 residents (observed) 11.5%, jobs (observed, LODES 2024) 2.3%, current residents (modeled) 11.0%.

## Q2: the equal-footprint test

k = the smaller chain's in-city outlet count; 1,000 draws of k from the larger chain (seed 20261223); 10-minute reach. The lead splits into extra stores (full larger chain minus the mean draw) and placement (mean draw minus the smaller chain).

| Set | Weight | External stores | Larger chain (n) | k | Lead | Extra stores | Placement | Draws beating the smaller chain |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| primary | 2020 residents (observed) | none | Dunkin (65) | 24 | 29.9% | 26.9% | 3.0% | 88.6% |
| primary | 2020 residents (observed) | fixed | Dunkin (65) | 24 | 31.0% | 26.2% | 4.8% | 97.0% |
| primary | jobs (observed, LODES 2024) | none | Dunkin (65) | 24 | 11.5% | 27.3% | -15.7% | 0.4% |
| primary | jobs (observed, LODES 2024) | fixed | Dunkin (65) | 24 | 11.7% | 26.9% | -15.2% | 0.6% |
| primary | current residents (modeled) | none | Dunkin (65) | 24 | 29.5% | 26.9% | 2.6% | 86.2% |
| primary | current residents (modeled) | fixed | Dunkin (65) | 24 | 30.6% | 26.2% | 4.4% | 96.5% |
| primary + secondary | 2020 residents (observed) | none | Dunkin (87) | 31 | 36.4% | 30.6% | 5.9% | 98.5% |
| primary + secondary | 2020 residents (observed) | fixed | Dunkin (87) | 31 | 37.4% | 29.7% | 7.7% | 99.9% |
| primary + secondary | jobs (observed, LODES 2024) | none | Dunkin (87) | 31 | 17.7% | 25.4% | -7.7% | 9.5% |
| primary + secondary | jobs (observed, LODES 2024) | fixed | Dunkin (87) | 31 | 17.9% | 25.0% | -7.1% | 11.8% |
| primary + secondary | current residents (modeled) | none | Dunkin (87) | 31 | 36.2% | 30.6% | 5.6% | 98.0% |
| primary + secondary | current residents (modeled) | fixed | Dunkin (87) | 31 | 37.3% | 29.8% | 7.5% | 99.9% |

## Q3: where the leader changes (by neighborhood, 10 minutes, primary set)

| Neighborhood | Residents | Leader (residents) | Leader (jobs) | Leader (2-minute detour) |
| --- | ---: | --- | --- | --- |
| Dorchester | 122,151 | Dunkin | Dunkin | Dunkin |
| Roxbury | 54,090 | Dunkin | Dunkin | Dunkin |
| Brighton | 49,565 | Dunkin | Dunkin | Dunkin |
| East Boston | 42,893 | Dunkin | Dunkin | Dunkin |
| Jamaica Plain | 41,147 | Dunkin | Dunkin | Dunkin |
| South Boston | 38,754 | Dunkin | Dunkin | Dunkin |
| Fenway | 37,589 | Dunkin | Dunkin | Dunkin |
| Hyde Park | 32,273 | Dunkin | Dunkin | Dunkin |
| West Roxbury | 31,567 | Dunkin | Starbucks | no eligible origins |
| Roslindale | 29,863 | Dunkin | Dunkin | tie |
| South End | 27,812 | Dunkin | Dunkin | Dunkin |
| Allston | 27,390 | Dunkin | Dunkin | Dunkin |
| Mattapan | 23,949 | Dunkin | Dunkin | Dunkin |
| Back Bay | 19,683 | Starbucks | Starbucks | Starbucks |
| Charlestown | 19,098 | Dunkin | Dunkin | Starbucks |
| Mission Hill | 17,760 | Dunkin | Dunkin | Dunkin |
| Downtown | 13,985 | tie | tie | Dunkin |
| North End | 10,805 | Starbucks | Starbucks | Starbucks |
| Beacon Hill | 9,336 | Starbucks | tie | Dunkin |
| West End | 7,705 | Dunkin | Dunkin | tie |
| Chinatown | 5,984 | Dunkin | Dunkin | Dunkin |
| South Boston Waterfront | 5,452 | Dunkin | Dunkin | Dunkin |
| Longwood | 4,356 | Starbucks | Starbucks | Dunkin |
| Bay Village | 1,475 | Starbucks | Starbucks | tie |
| Leather District | 625 | tie | tie | Dunkin |
| (outside the S09 neighborhoods) | 340 | Dunkin | Dunkin | tie |
| Harbor Islands | 0 | no weight | no weight | no eligible origins |

## Signature question: coffee on the way to rapid transit

Eligible origins: within 15 minutes of a rapid-transit entrance (GTFS route types 0 and 1), the nearest entrance fixed for both brands; 3,346 origin points, 407,575 residents. Share of eligible weight whose extra walk to pass the brand's door is within each budget:

| Set | Weight | Brand | 1 min | 2 min | 3 min | 5 min |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| primary | 2020 residents (observed) | Dunkin | 20.6% | 29.2% | 38.5% | 50.3% |
| primary | 2020 residents (observed) | Starbucks | 2.2% | 4.4% | 7.4% | 13.8% |
| primary | current residents (modeled) | Dunkin | 20.5% | 29.0% | 38.2% | 50.3% |
| primary | current residents (modeled) | Starbucks | 2.4% | 4.8% | 7.8% | 14.1% |
| primary | jobs (observed, LODES 2024) | Dunkin | 21.1% | 31.3% | 44.3% | 57.9% |
| primary | jobs (observed, LODES 2024) | Starbucks | 5.2% | 16.8% | 26.7% | 37.8% |
| primary + secondary | 2020 residents (observed) | Dunkin | 23.9% | 33.1% | 43.2% | 56.4% |
| primary + secondary | 2020 residents (observed) | Starbucks | 2.3% | 6.6% | 9.8% | 18.0% |
| primary + secondary | current residents (modeled) | Dunkin | 23.5% | 32.8% | 42.8% | 56.4% |
| primary + secondary | current residents (modeled) | Starbucks | 2.5% | 6.9% | 10.1% | 18.4% |
| primary + secondary | jobs (observed, LODES 2024) | Dunkin | 27.8% | 41.6% | 55.3% | 70.2% |
| primary + secondary | jobs (observed, LODES 2024) | Starbucks | 5.4% | 20.2% | 30.3% | 45.8% |

Origins where the nearest door is not the smallest detour (primary set): Dunkin 653, Starbucks 213.
Alternate scenarios (2-minute budget, residents, primary set): alternate entrance: Dunkin' 34.9%, Starbucks 2.5% of 2,459 origins; alternate station: Dunkin' 31.3%, Starbucks 10.9% of 2,307 origins.

## Diagnostics

- Head-to-head: 18.5% of Dunkin' outlets have a Starbucks within 5 minutes; 25.0% of Starbucks outlets have a Dunkin' within 5 minutes.
- Same-brand density: on average 0.46 other Dunkin' and 0.42 other Starbucks outlets within 5 minutes.
- Straight-line error (residents): Dunkin: 800 m radius 477,942 vs 600 s by network 353,204 (radius only 124,737, network only 0); Starbucks: 800 m radius 213,902 vs 600 s by network 151,098 (radius only 62,804, network only 0).
- Border effect, 10-minute resident reach: boston only: Dunkin' 353,204, Starbucks 151,098; plus 2 5km: Dunkin' 364,873, Starbucks 155,758; plus 4km: Dunkin' 364,873, Starbucks 155,758. Allston only: boston only: Dunkin' 16,110, Starbucks 10,687; plus 2 5km: Dunkin' 20,214, Starbucks 14,426; plus 4km: Dunkin' 20,214, Starbucks 14,426.
- Backup access (10 minutes): Dunkin: 122,243 of 353,204 reached residents have a second option; Starbucks: 63,113 of 151,098 reached residents have a second option.
- Remove-one-outlet impact (residents who lose their only 10-minute door): Starbucks D-N-8f4ec3adb8bfc1b9 14,773; Dunkin D-N-bc4c9910a5c4c50b 12,998; Dunkin D-N-a3d24efc6b209be8 12,800; Starbucks D-N-1ba7a33b2693dd06 12,776; Starbucks D-N-4e15ac4b0736ae02 12,709.
- Logan: of 42,893 East Boston residents, the street-only map gives Dunkin' 33,078 and Starbucks 802 within 10 minutes; a naive map that treats Logan counters as walk-up gives 33,674 and 2,704.
