# Phase 3: routing pilots

Run `r20261224T094559Z`. Shortest walks from every door on the reversed graph with a 1200 s network cutoff, connectors added at both ends; at least two doors per brand are kept for each origin (D29 cache key: graph hash, entrance set, speed, crossing penalty, origin hash). Doors: entrances of primary and secondary outlets and context stores across the border within 2.5 km. Residents are the 2020 Census (**observed**); walk times are **modeled** on the OSM graph.

| Pilot / scenario | Origins | Doors | Pairs | Results |
| --- | ---: | ---: | ---: | --- |
| allston_border/base | 210 | 70 | 1899 | {'within': 1769, 'beyond': 111, 'failed_snap': 19} |
| allston_border/speed_60 | 210 | 70 | 1222 | {'within': 1020, 'beyond': 194, 'failed_snap': 8} |
| allston_border/speed_96 | 210 | 70 | 2541 | {'beyond': 68, 'within': 2449, 'failed_snap': 24} |
| allston_border/crossing_penalty | 210 | 70 | 1815 | {'within': 1678, 'beyond': 119, 'failed_snap': 18} |
| north_station/base | 51 | 74 | 1174 | {'within': 1143, 'beyond': 31} |
| north_station/speed_60 | 51 | 74 | 613 | {'within': 588, 'beyond': 25} |
| north_station/speed_96 | 51 | 74 | 1739 | {'within': 1705, 'beyond': 34} |
| north_station/crossing_penalty | 51 | 74 | 997 | {'within': 980, 'beyond': 17} |

## Residents within 5, 10, 15 and 20 minutes of the nearest door, by brand

The nearest door may be a context store across the town line (D44): it is counted as an alternative a resident can walk to, not as a Boston outlet.

Pilot residents (2020): Allston 27,390; West End 7,705.

| Pilot | Scenario | Brand | 5 min | 10 min | 15 min | 20 min |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| allston_border | base | Dunkin | 11319 | 25497 | 27372 | 27372 |
| allston_border | base | Starbucks | 6017 | 14426 | 22224 | 24947 |
| allston_border | crossing_penalty | Dunkin | 11224 | 25497 | 27372 | 27372 |
| allston_border | crossing_penalty | Starbucks | 4698 | 14094 | 22118 | 24041 |
| allston_border | speed_60 | Dunkin | 5858 | 20162 | 26728 | 27372 |
| allston_border | speed_60 | Starbucks | 2663 | 8974 | 15778 | 22224 |
| allston_border | speed_96 | Dunkin | 13686 | 27358 | 27372 | 27372 |
| allston_border | speed_96 | Starbucks | 7130 | 17052 | 23353 | 27052 |
| north_station | base | Dunkin | 5637 | 7705 | 7705 | 7705 |
| north_station | base | Starbucks | 311 | 5192 | 7705 | 7705 |
| north_station | crossing_penalty | Dunkin | 4978 | 7705 | 7705 | 7705 |
| north_station | crossing_penalty | Starbucks | 311 | 4550 | 7705 | 7705 |
| north_station | speed_60 | Dunkin | 4672 | 7705 | 7705 | 7705 |
| north_station | speed_60 | Starbucks | 291 | 3680 | 7236 | 7705 |
| north_station | speed_96 | Dunkin | 6475 | 7705 | 7705 | 7705 |
| north_station | speed_96 | Starbucks | 970 | 7647 | 7705 | 7705 |

## Border test (Allston)

Allston origins that reach a store across the town line (a context store, D44) within the cutoff: base 186; crossing_penalty 177; speed_60 136; speed_96 205. Context stores count as alternatives, not as Boston outlets.
