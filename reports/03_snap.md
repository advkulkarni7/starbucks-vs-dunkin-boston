# Phase 3: snapping

Run `r20261224T093827Z`. Every point snaps to the nearest walkable segment of any component (D56), with a straight-line connector at walking speed. Over 50 m is flagged; over 100 m, or outside the graph extent, is quarantined and never routed. Points: block internal points (Boston, S10 and the S18 crosswalk), extra points for large blocks (D55), outlet doors (desk-check entrances), context stores across the border, active coffee-first competitors and GTFS station entrances (S23, feed of 25 Sep 2025).

| Kind | Status | Points | Median connector (m) | 95th percentile (m) | On a minor component |
| --- | --- | ---: | ---: | ---: | ---: |
| competitor | flagged | 2 | 60.5 | 69.8 | 0 |
| competitor | ok | 464 | 6.9 | 28.1 | 0 |
| competitor | quarantined | 28 | 908.1 | 6848.2 | 18 |
| context_store | flagged | 5 | 66.9 | 68.8 | 0 |
| context_store | ok | 185 | 6.7 | 28.5 | 0 |
| context_store | quarantined | 54 | 1971.7 | 7420.4 | 22 |
| door | flagged | 2 | 64.9 | 66.2 | 0 |
| door | ok | 129 | 1.8 | 9.5 | 0 |
| origin | flagged | 196 | 58.3 | 83.7 | 4 |
| origin | ok | 5809 | 19.2 | 41.0 | 11 |
| origin | quarantined | 72 | 181.5 | 1361.1 | 18 |
| origin_extra | flagged | 8 | 68.2 | 98.9 | 2 |
| origin_extra | ok | 64 | 7.1 | 40.2 | 4 |
| origin_extra | quarantined | 7 | 1020.6 | 1260.6 | 3 |
| station_entrance | ok | 285 | 1.5 | 16.3 | 0 |
| station_entrance | quarantined | 38 | 1235.5 | 40367.9 | 9 |

Points on a small OSM fragment (a driveway or parking aisle) with the main graph within 100 m were re-snapped to the main graph [D60]: 119. Points still on a minor component are real disconnections.

## Every quarantined snap resolved or excluded [D57]

| Kind | Resolution | Points | Residents (2020) | Jobs |
| --- | --- | ---: | ---: | ---: |
| competitor | excluded: no walkable way within 100 m | 2 | 0 | 0 |
| competitor | excluded: outside Boston plus 4 km | 26 | 0 | 0 |
| context_store | excluded: no walkable way within 100 m | 1 | 0 | 0 |
| context_store | excluded: outside Boston plus 4 km | 53 | 0 | 0 |
| origin | excluded: no residents or jobs | 71 | 0 | 0 |
| origin | excluded: outside Boston plus 4 km | 1 | 0 | 0 |
| origin | moved within block (D57) | 14 | 942 | 2,240 |
| origin_extra | excluded: no residents or jobs | 2 | 0 | 0 |
| origin_extra | excluded: no walkable way within 100 m | 5 | 4 | 1,913 |
| origin_extra | moved within block (D57) | 14 | 205 | 3,836 |
| station_entrance | excluded: outside Boston plus 4 km | 38 | 0 | 0 |

Moved within block: a weighted origin whose internal point lies deep in a park, yard or airfield is moved to the point of its own block nearest the walkable graph and snapped again; it stays quarantined, and excluded, if that still needs over 100 m.
