# Phase 3: hand-checked routes (desk check)

Run `r20261224T094559Z`. **Desk check by the automated process, not human-reviewed (D51)**: each route was rendered over the graph and judged from the image and its numbers, not in QGIS and not on site. Valid means the route follows walkable ways, crosses rail, water and limited-access roads only on a bridge, underpass or crossing, and is not shorter than the straight line.

| Route | Test | Target | Network m | Straight m | Minutes | Verdict | Reason |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| [R01](../reports/figures/03_route_01.png) | Mass Pike barrier, Lower Allston | Dunkin | 126.9 | 94.8 | 1.79 | valid | follows walkways to a door on the same side of the Pike (the Pike, a motorway, is not in the graph); the barrier itself is not exercised here (see R17) |
| [R02](../reports/figures/03_route_02.png) | Allston/Brookline border | Starbucks | 707.0 | 520.2 | 9.24 | valid | crosses Commonwealth Ave at an intersection and follows Harvard Ave into Brookline to a context store |
| [R03](../reports/figures/03_route_03.png) | Brighton Center, major road crossing | Starbucks | 540.0 | 525.1 | 7.02 | valid | follows Washington St; crosses side streets at intersections |
| [R04](../reports/figures/03_route_04.png) | West End to the North Station counters | Dunkin | 563.1 | 447.3 | 7.12 | valid | Charles River Park footways to Causeway St and the door; no barrier crossed off a crossing |
| [R05](../reports/figures/03_route_05.png) | West End to a station entrance | North Station | 379.6 | 329.3 | 4.91 | valid | Lomasney Way and Causeway St to the Valenti Way station entrance |
| [R06](../reports/figures/03_route_06.png) | Charlestown, bridge over the Charles | Starbucks | 465.3 | 319.9 | 5.92 | valid | Charlestown streets to a Charlestown door; the Charles bridge is not exercised here (see R16) |
| [R07](../reports/figures/03_route_07.png) | East Boston, harbor barrier | Dunkin | 141.7 | 51.4 | 2.14 | valid | walks around the block to the door's street frontage (network 142 m vs 51 m straight) |
| [R08](../reports/figures/03_route_08.png) | South End, Southwest Corridor rail | Starbucks | 1044.9 | 902.5 | 13.15 | valid | crosses the Southwest Corridor rail and Huntington on the Mass Ave bridge into Back Bay |
| [R09](../reports/figures/03_route_09.png) | Longwood campus | Dunkin | 207.1 | 179.2 | 2.98 | valid | Longwood footways to the Galleria door |
| [R10](../reports/figures/03_route_10.png) | Savin Hill, I-93 and Red Line barrier | Dunkin | 619.7 | 446.5 | 8.21 | valid | Savin Hill streets west to Dorchester Ave; stays west of I-93 (not exercised) |
| [R11](../reports/figures/03_route_11.png) | Seaport, Fort Point Channel bridges | Starbucks | 142.4 | 68.3 | 1.81 | valid | two blocks of Seaport streets; the Fort Point Channel bridges are not exercised |
| [R12](../reports/figures/03_route_12.png) | Back Bay, Storrow and the Pike | Dunkin | 318.6 | 197.7 | 4.07 | valid | crosses two major roads at intersections to the door |
| [R13](../reports/figures/03_route_13.png) | Jamaica Plain, Arborway | Starbucks | 3694.0 | 3048.7 | 46.34 | valid | a 3.7 km street route through Jamaica Plain to the nearest included Starbucks door (MassArt) |
| [R14](../reports/figures/03_route_14.png) | Charlestown Navy Yard | Dunkin | 224.0 | 191.5 | 3.06 | valid | Navy Yard walkways to the door |
| [R15](../reports/figures/03_route_15.png) | Harbor barrier, East Boston to Downtown | Dunkin | nan | 1739.0 | inf | valid | no walkable route within 60 minutes: the harbor is not crossed (no pedestrian link from East Boston to Downtown), as required |
| [R16](../reports/figures/03_route_16.png) | Charles River bridge, Charlestown to North Station | Dunkin | 1113.6 | 727.4 | 14.16 | valid | crosses the Charles on the North Washington Street bridge to the North Station counter (fixed after D58) |
| [R17](../reports/figures/03_route_17.png) | Mass Pike barrier, Allston north to south | Dunkin | 1001.0 | 821.8 | 12.63 | valid | crosses the Pike on the Cambridge St overpass and follows Harvard Ave south to the door |
