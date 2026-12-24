# Phase 3: the walking graph

Run `r20261224T090223Z`. Built from `data/raw/S11/r20261224T013847Z/massachusetts.osm.pbf` (Geofabrik Massachusetts extract) under the D55 rules, for Boston (S08) plus 4000 m. EPSG:26986. Graph hash `8c32723ceb661d157486a32e622e2be8dc6ef769c5db97f71941f30d311c1a55`. (c) OpenStreetMap contributors, ODbL.

- Nodes 631,863; directed or two-way edges 716,893.
- Barrier nodes removed (turnstile, fence, wall, private gate): 169.
- Crossing nodes on primary, secondary or trunk ways: 7,746 (the +15 s scenario).
- Components: 714; the main one holds 617,021 nodes, the others 14,618. They are kept, never patched (a point on one is a real disconnection, D56).

| Highway | Edges | km |
| --- | ---: | ---: |
| footway | 323,035 | 4,598.1 |
| residential | 117,995 | 2,597.7 |
| service | 122,373 | 1,782.7 |
| secondary | 31,419 | 522.4 |
| tertiary | 23,172 | 431.6 |
| primary | 23,838 | 375.3 |
| path | 31,179 | 337.6 |
| cycleway | 23,193 | 270.6 |
| unclassified | 5,971 | 83.0 |
| track | 3,201 | 44.0 |
| trunk | 2,881 | 39.2 |
| pedestrian | 1,381 | 18.3 |
| steps | 2,485 | 17.1 |
| primary_link | 1,996 | 12.4 |
| corridor | 962 | 10.1 |
| secondary_link | 948 | 5.4 |
| living_street | 255 | 3.5 |
| trunk_link | 293 | 2.5 |
| tertiary_link | 316 | 1.6 |

| Main component | Components | Nodes |
| --- | ---: | ---: |
| True | 1 | 617,021 |
| False | 714 | 14,842 |
