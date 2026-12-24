# Phase 2 task 6: outlets, venues and evidence

Run `r20261224T082046Z`. Tables: `dim_outlet` (261 rows), `dim_venue` (228), `bridge_outlet_evidence` (532, one per in-scope record). Counts are **observed** records resolved by rule (D52) and by per-outlet calls decided by the automated process, not human-reviewed (D51).

- Licensed outlets: 153 (every active brand license is one counter).
- Evidence-only candidates (Overture or OSM, no license): 108; never in an access set, carried to the sensitivity check (task 11).
- Logan points with no counter named: 34 kept as terminal-level evidence, not outlets.
- Listings at a brand license's street address but not linked to it: 10 attached to that outlet as unconfirmed duplicates (D52).

## Access tiers

| Tier | Dunkin' | Starbucks |
| --- | --- | --- |
| controlled_campus | 4 | 2 |
| primary | 68 | 27 |
| secondary | 20 | 5 |
| travel_view | 13 | 8 |
| unresolved | 59 | 55 |

Eligible now (operating, in Boston): Dunkin: 68 primary, 88 primary or secondary; Starbucks: 26 primary, 31 primary or secondary. Primary still needs a plausible public entrance (task 8).

## Evidence-only candidates by plausibility

| Plausibility | Brand | Candidates |
| --- | --- | --- |
| corroborated | Dunkin | 4 |
| corroborated | Starbucks | 6 |
| listed_closed | Dunkin | 7 |
| listed_closed | Starbucks | 4 |
| other_license_at_address | Dunkin | 17 |
| other_license_at_address | Starbucks | 19 |
| single_source | Dunkin | 27 |
| single_source | Starbucks | 24 |

Other businesses' names at an address are never copied out (D42); the report gives the S01 row only.

## Venues

| Venue type | Venues | Outlets |
| --- | --- | --- |
| street_building | 168 | 172 |
| host_building | 23 | 25 |
| large_site | 18 | 23 |
| campus | 7 | 13 |
| hospital | 6 | 7 |
| airport_terminal | 4 | 16 |
| airport | 2 | 5 |

## Link groups split into one outlet per license

| Venue | Venue id | Outlets |
| --- | --- | --- |
| north station | V-P0301925000 | 2 |
| boston childrens hospital | V-P0401870000 | 2 |

## Per-outlet calls (case studies and desk checks; decided by the automated process, not human-reviewed)

None yet.

Locator checks (D51): no store-locator page was fetched. The Starbucks terms of use (last revised September 2024, read 24 Dec 2026) prohibit automated systems that access the site; the Dunkin' terms page could not be read on 24 Dec 2026 (it served a promotion), so permission is unverified. Brand presence without a license therefore stays unverified and is carried as evidence-only candidates.
