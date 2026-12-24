# Phase 2 task 3: evidence for every possible outlet

Run `r20261224T075044Z`. Counts are **observed** records in each source. Nothing is matched or merged here; candidate pairs and the matching model are task 5. Locators enter only as your dated manual checks (review 3).

## Observation tables

| Source | Table | Rows | Notes |
| --- | --- | ---: | --- |
| S01 licenses | obs_license | 153 | The parsed substring set |
| S02 Overture 2026-12-16.0 | obs_overture | 428 | Brand name 263, Wikidata 4, name only 161; Dunkin’ 275, Starbucks 153; all categories |
| S11 OpenStreetMap | obs_osm | 790 | 303 brand nodes and ways, 487 other `amenity=cafe` (for task 9) |
| S05 MassGIS address points | stg_address_point | 449,904 | Boston only; 0 carry a building name |

OSM brand Wikidata tags: Starbucks Q37158 on 88 features, Dunkin’ Q847743 on 212.

Brand places by city membership (S08 water-included polygon; shore review = outside but within 100 m [D41]):

| Brand | Source | In Boston | Shore review | Outside (buffer only) |
| --- | --- | ---: | ---: | ---: |
| Dunkin | S02 | 149 | 5 | 121 |
| Dunkin | S11 | 94 | 3 | 118 |
| Starbucks | S02 | 89 | 3 | 61 |
| Starbucks | S11 | 46 | 0 | 42 |

Top Overture categories among brand places (the brand also appears on non-coffee places, which the matching review sorts out):

- Dunkin: coffee_shop (219)
- Starbucks: coffee_shop (153)
- Dunkin: casual_eatery (47)
- Dunkin: fast_food_restaurant (4)
- Dunkin: restaurant (2)
- Dunkin: corporate_or_business_office (1)
- Dunkin: financial_service (1)
- Dunkin: legal_service (1)

## Row 1004 check (review 2)

No franchisee label among the license rows matches a building name, Overture place or OSM name at or near its address, so row 1004 stays a masked franchisee.

## Review 3: the locator checklist

`field/review3_locator_checklist.csv` has 281 lines: 153 license rows (127 already have Overture or OSM evidence within 75 m or at the same street address) and 128 evidence-only lines, where Overture or OSM shows a brand place in Boston (or within 100 m of it) with no same-brand license row within 75 m or at the same street address. Evidence-only places of one brand within 60 m share a line.

## Reconciliation checks (sql/02\_identity\_evidence.sql)

- obs_license_covers_every_parsed_row: passed
- observation_ids_unique: passed
- osm_points_have_coordinates: passed
- address_points_have_geometry: passed
- evidence_points_in_massachusetts_meters: passed

Attribution: OpenStreetMap data (c) OpenStreetMap contributors, ODbL; Overture Maps Places, CDLA Permissive 2.0 with source credits; MassGIS address points.
