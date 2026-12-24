# Phase 2 task 4: coordinates and city membership

Run `r20261224T075044Z`. Membership follows D37, D41 and D44: inside the S08 water-included polygon is Boston; outside it, a point inside another MassGIS town (S16) is a cross-border store (context set), a point inside S16’s Boston but not S08 goes to boundary review, and a point inside no town within 100 m goes to shore review. Nothing is excluded automatically.

## Membership

| State | License rows | Overture and OSM brand places |
| --- | ---: | ---: |
| boston | 145 | 378 |
| boundary_review | 0 | 1 |
| shore_review | 0 | 0 |
| cross_border | 0 | 352 |
| outside | 0 | 0 |
| unlocated | 8 | 0 |

The two Boston outlines disagree: S08 126.68 km², S16 129.52 km²; 1.44 km² is only in S08 and 4.28 km² only in S16. Points inside S08 that S16 puts in another town: 0 (S08 decides, D37).

Cross-border places by town (context set):

- evidence Dunkin: CAMBRIDGE (31)
- evidence Dunkin: QUINCY (22)
- evidence Dunkin: SOMERVILLE (19)
- evidence Dunkin: MEDFORD (18)
- evidence Dunkin: REVERE (18)
- evidence Starbucks: CAMBRIDGE (17)
- evidence Dunkin: NEWTON (17)
- evidence Dunkin: EVERETT (15)
- evidence Dunkin: CHELSEA (14)
- evidence Starbucks: NEWTON (13)
- evidence Starbucks: BROOKLINE (11)
- evidence Dunkin: BROOKLINE (10)
- evidence Dunkin: WATERTOWN (10)
- evidence Starbucks: SOMERVILLE (9)
- evidence Dunkin: DEDHAM (8)
- evidence Dunkin: WESTWOOD (8)
- evidence Starbucks: DEDHAM (7)
- evidence Dunkin: MALDEN (7)
- evidence Dunkin: WEYMOUTH (7)
- evidence Dunkin: CANTON (6)
- evidence Dunkin: NEEDHAM (6)
- evidence Starbucks: REVERE (6)
- evidence Dunkin: WALTHAM (6)
- evidence Dunkin: BRAINTREE (5)
- evidence Starbucks: MEDFORD (5)
- evidence Dunkin: ARLINGTON (4)
- evidence Starbucks: BELMONT (4)
- evidence Starbucks: CHELSEA (4)
- evidence Starbucks: NEEDHAM (4)
- evidence Starbucks: WATERTOWN (4)
- evidence Starbucks: WESTWOOD (4)
- evidence Dunkin: WINTHROP (4)
- evidence Dunkin: BELMONT (3)
- evidence Starbucks: EVERETT (3)
- evidence Starbucks: MILTON (3)
- evidence Dunkin: MILTON (3)
- evidence Starbucks: QUINCY (3)
- evidence Starbucks: ARLINGTON (2)
- evidence Starbucks: MALDEN (2)
- evidence Dunkin: RANDOLPH (2)
- evidence Starbucks: WALTHAM (2)
- evidence Starbucks: BRAINTREE (1)
- evidence Dunkin: COHASSET (1)
- evidence Starbucks: HINGHAM (1)
- evidence Dunkin: HULL (1)
- evidence Dunkin: LEXINGTON (1)
- evidence Dunkin: NORWOOD (1)

## Coordinates for license rows without them

Address points are matched on house number and street (the license gives a street type on 3 of 153 rows), then the ZIP. A match under another ZIP is kept but flagged. A same-brand Overture or OSM point within 150 m, or at the same street address, is the second source. Logan rows wait for the Logan case study (review 7).

| Row | Brand | Address | ZIP | Method | Candidates | State | Neighborhood | Point | Second source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 941 | Dunkin | 210 HARVARD | 02134 | address_point | HARVARD STREET 02124 (5 pt); HARVARD AVENUE 02134 (1 pt) | boston | Allston | 42.34989, -71.13029 | S02:0bc5f61d-0ce4-4a3c-835b-25d814a581bf S11:way/29934289 |
| 946 | Dunkin | 31 WM C KELLY | 02128 | address_point | WILLIAM C KELLY SQUARE 02128 (1 pt) | boston | East Boston | 42.37546, -71.03876 | S02:052a47db-3a30-44a0-a197-21d81234fcea S02:c7a39ff0-e671-423d-a47c-9596880f9d3b S11:node/7626593343 |
| 966 | Dunkin | 21 AUSTIN | 02129 | address_point | AUSTIN STREET 02129 (1 pt); AUSTIN STREET 02136 (6 pt) | boston | Charlestown | 42.37593, -71.06547 | S02:8a56af0a-3a72-48cf-b36a-5677171e83d2 S11:node/3938342558 |
| 994 | Dunkin | 100 Legends | 02114 | address_point | LEGENDS WAY 02114 (3 pt) | boston | West End | 42.36615, -71.06198 | S02:e35ed412-7684-4e43-868f-b10d53c7d39b S02:e500b362-106d-488f-8ff7-5987d3093987 S11:node/3310952563 S11:node/4840062091 S11:node/7821801619 |
| 1001 | Dunkin | 100 Legends | 02114 | address_point | LEGENDS WAY 02114 (3 pt) | boston | West End | 42.36615, -71.06198 | S02:e35ed412-7684-4e43-868f-b10d53c7d39b S02:e500b362-106d-488f-8ff7-5987d3093987 S11:node/3310952563 S11:node/4840062091 S11:node/7821801619 |
| 3081 | Starbucks | 425 Summer | 02210 | address_point | SUMMER STREET 02210 (1 pt) | boston | South Boston Waterfront | 42.34622, -71.0431 | S02:b45bf234-4c39-4c4d-97dd-3a9ff18b92fc S11:node/1718017588 |
| 924 | Dunkin | 16 KNEELAND | 02109 | address_point_other_zip | KNEELAND STREET 02111 (1 pt) | boston | Chinatown | 42.35097, -71.06224 | S02:58237f49-864a-4ee3-a3ee-94eb31539a20 S02:9c61b382-325d-4fcb-bfb5-421f6c1c984f S11:node/4074813875 S11:node/9219822039 S11:node/9219822049 |
| 939 | Dunkin | 1 Harbor | 02127 | address_point_other_zip | HARBOR STREET 02210 (1 pt) | boston | South Boston Waterfront | 42.34501, -71.03636 | S02:3c9bbb95-0203-46d4-b0d0-1c8f85846b89 |
| 997 | Dunkin | 330 HUNTINGTON | 02116 | address_point_other_zip | HUNTINGTON AVENUE 02115 (1 pt) | boston | Fenway | 42.33979, -71.08711 | S02:d19fbd4d-a324-4de1-ba80-f132b369e2b8 S11:node/6234789786 |
| 1002 | Dunkin | 66 CORNHILL | 02114 | address_point_other_zip | CORNHILL 02108 (1 pt) | boston | Downtown | 42.35952, -71.05866 | S02:64031e62-6da5-4ad3-ad7b-bf259adbf44e S02:afc43598-b649-4713-9041-b4a15c5ee49f S11:node/4454580326 S11:node/6974241986 |
| 1005 | Dunkin | 1100 MASSACHUSETTS | 02124 | address_point_other_zip | MASSACHUSETTS AVENUE 02125 (1 pt) | boston | Dorchester | 42.32645, -71.06549 | S02:e265b83c-3302-49bd-810a-dce3565f950d |
| 893 | Starbucks | 821 WASHINGTON | 02111 | address_point_other_zip | WASHINGTON STREET 02116 (1 pt) | boston | Downtown | 42.34894, -71.06432 | S02:258d2f14-43f3-4c57-8475-33b42120bb41 |
| 985 | Dunkin | 200 LOGAN AIRPORT TRMNL B | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 993 | Dunkin | 100 LOGAN AIRPORT TRMNL A | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 1013 | Dunkin | 300 Terminal | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 1014 | Dunkin | 300 Terminal | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 1015 | Dunkin | 300 Terminal | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 2697 | Starbucks | 100 LOGAN AIRPORT TRMNL A | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 2730 | Starbucks | 300 Terminal | 02128 | logan_case_study |  | unlocated |  |  | none yet |
| 2732 | Starbucks | 1 Financial | 02110 | unresolved |  | unlocated |  |  | none yet |

## For your review (decided in review 8, with QGIS)

| Observation | Kind | Brand | State | S16 town | Distance outside S08 (m) | Point |
| --- | --- | --- | --- | --- | ---: | --- |
| S02:defa2997-9e46-4723-8d11-bde13c206054 | evidence | Starbucks | boundary_review | BOSTON | 81.1 | 42.3672, -71.07015 |

## Neighborhoods (S09, inside S08 only)

- evidence: one (378)
- license: one (145)

## Reconciliation checks (sql/03\_geography.sql)

- logan_zone_built: passed
- every_logan_license_row_is_at_logan: passed
- neighborhoods_fully_read: passed
- one_geography_row_per_observation: passed
- every_observation_is_placed: passed
- license_coordinates_never_overwritten: passed
- logan_rows_never_placed_from_address_points: passed
- cross_border_names_another_town: passed
- recovered_points_inside_their_candidates: passed

Attribution: MassGIS (town boundaries, address points); City of Boston and BPDA (boundary, neighborhoods); OpenStreetMap contributors (ODbL); Overture Maps.
