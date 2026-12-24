# Phase 2 task 8: entrances (desk check)

Run `r20261224T083116Z`. **Desk check, decided by the automated process, not human-reviewed (D51)**: QGIS review 8 is replaced by the rules below; no one has looked at these doors on site or on imagery. `dim_entrance` has one entrance per licensed outlet outside Logan (131); 131 pass the plausibility test (within 60 m of the outlet and inside S08 or its 100 m shore band). EPSG:26986.

OSM inputs: 1686 public entrance nodes and 115058 walkable street or path lines in the Boston box (indoor corridors excluded).

| Method | Access tier | Entrances | Median metres from the outlet point |
| --- | --- | ---: | ---: |
| osm_entrance | controlled_campus | 4 | 28.6 |
| osm_entrance | primary | 4 | 25.9 |
| osm_entrance | secondary | 5 | 25.2 |
| osm_entrance | unresolved | 1 | 20.1 |
| outlet_point_setback | primary | 2 | 0.0 |
| outlet_point_setback | secondary | 2 | 0.0 |
| parcel_frontage | controlled_campus | 4 | 29.8 |
| parcel_frontage | primary | 83 | 9.9 |
| parcel_frontage | secondary | 22 | 15.0 |
| parcel_frontage | unresolved | 4 | 30.3 |

Methods: `osm_entrance` is an OSM entrance node on the outlet's parcel; `parcel_frontage` is the parcel edge facing the street point nearest the store; `outlet_point_setback` is the outlet point where the frontage is over 60 m away (a plaza store or a counter deep in a large site).

Outlets with no entrance here: controlled_campus 4; travel_view 21; unresolved 103 (Logan counters are in the travel view; evidence-only candidates are in no access set; an unlocated license has no point).

Files for a later QGIS look: `reports/qgis/phase2_outlets.gpkg`, `reports/qgis/phase2_entrances.gpkg`. Snapping to the walking graph is Phase 3.
