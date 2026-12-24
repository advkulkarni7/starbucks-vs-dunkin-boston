# Phase 2 task 6: outlets, venues and evidence

Run `r20261224T083116Z`. Tables: `dim_outlet` (259 rows), `dim_venue` (228), `bridge_outlet_evidence` (532, one per in-scope record). Counts are **observed** records resolved by rule (D52) and by per-outlet calls decided by the automated process, not human-reviewed (D51).

- Licensed outlets: 153 (every active brand license is one counter).
- Evidence-only candidates (Overture or OSM, no license): 106; never in an access set, carried to the sensitivity check (task 11).
- Logan points with no counter named: 34 kept as terminal-level evidence, not outlets.
- Listings at a brand license's street address but not linked to it: 7 attached to that outlet as unconfirmed duplicates (D52).

## Access tiers

| Tier | Dunkin' | Starbucks |
| --- | --- | --- |
| controlled_campus | 5 | 7 |
| primary | 65 | 24 |
| secondary | 22 | 7 |
| travel_view | 13 | 8 |
| unresolved | 57 | 51 |

Eligible now (operating, in Boston): Dunkin: 65 primary, 87 primary or secondary; Starbucks: 24 primary, 31 primary or secondary. Primary still needs a plausible public entrance (task 8).

## Evidence-only candidates by plausibility

| Plausibility | Brand | Candidates |
| --- | --- | --- |
| corroborated | Dunkin | 4 |
| corroborated | Starbucks | 6 |
| listed_closed | Dunkin | 7 |
| listed_closed | Starbucks | 4 |
| other_license_at_address | Dunkin | 17 |
| other_license_at_address | Starbucks | 19 |
| single_source | Dunkin | 25 |
| single_source | Starbucks | 24 |

Other businesses' names at an address are never copied out (D42); the report gives the S01 row only.

## Venues

| Venue type | Venues | Outlets |
| --- | --- | --- |
| street_building | 168 | 172 |
| host_building | 23 | 25 |
| large_site | 18 | 23 |
| campus | 7 | 11 |
| hospital | 6 | 7 |
| airport_terminal | 4 | 16 |
| airport | 2 | 5 |

## Link groups split into one outlet per license

| Venue | Venue id | Outlets |
| --- | --- | --- |
| north station | V-P0301925000 | 2 |
| boston childrens hospital | V-P0401870000 | 2 |

## Per-outlet calls (case studies and desk checks; decided by the automated process, not human-reviewed)

| Outlet | Brand | Tier | Status | Reason |
| --- | --- | --- | --- | --- |
| E-13f38ec425ee | Dunkin | unresolved | duplicate_listing | Northeastern has two Dunkin' counters, both licensed (Hayden Hall row 997; Shillman Hall row 927); this listing is one of them |
| E-19204312f4e3 | Dunkin | unresolved | duplicate_listing | Northeastern has two Dunkin' counters, both licensed (Hayden Hall row 997; Shillman Hall, 115 Forsyth, row 927); this listing is one of them |
| E-44e499dc1992 | Starbucks | controlled_campus | operating | Boston University's Questrom Starbucks (595 Comm), licensed under the university; public access not stated |
| E-4b42c2fbb86a | Dunkin | unresolved | operating | BIDMC East campus Dunkin' between Feldberg lobby and Rabb, presented as visitor dining; hours not stated ('Open weekdays') |
| E-a2d5832d1865 | Starbucks | controlled_campus | operating | Boston University's George Sherman Union Starbucks (775 Comm), licensed under the university; public access not stated |
| E-a4594d092279 | Starbucks | controlled_campus | operating | one of Northeastern's two Starbucks counters (Curry Student Center; Churchill Hall), licensed under the university; public access not stated |
| E-e5add3c8233e | Starbucks | controlled_campus | operating | one of Northeastern's two Starbucks counters (Curry Student Center; Churchill Hall, opened Oct 2025), licensed under the university; public access not stated |
| O-2cf39556fcd016ff | Starbucks | controlled_campus | operating | inside Boston Children's Hospital at the Fresh Food Court entrance, weekdays 6 a.m.; the hospital requires visitor ID badges on campus; public walk-in not stated |
| O-414ec98ee9b7d061 | Dunkin | controlled_campus | operating | Northeastern's Hayden Hall Dunkin'; public access not stated |
| O-658f59992e869dd9 | Dunkin | controlled_campus | temporarily_closed | Wentworth's Sodexo Dunkin' in Beatty Hall (weekdays 7-5) is closed 16 Dec 2026 - 11 Jan 2027; opening date unverified ('coming late Fall 2026') |
| O-66f42868ce85fc05 | Starbucks | secondary | operating | Starbucks on the 2nd floor of the Boston Marriott Copley Place, opens 6 a.m.; non-guest access not stated |
| O-6751f7c7802bc92c | Dunkin | secondary | operating | North Station concourse counter, public station side; no Dunkin' among TD Garden's arena stands; opens 6 a.m. weekdays |
| O-7d6c8e93ee545e72 | Dunkin | secondary | operating | Longwood Galleria food court (public mall); the Galleria opens 6:30 a.m. Mon-Sat; a street door is not stated |
| O-83a90fe54771eb47 | Dunkin | controlled_campus | operating | Northeastern's Shillman Hall Dunkin' (115 Forsyth); public access not stated |
| O-abe2d22b68954fc5 | Dunkin | controlled_campus | temporarily_closed | UMass Boston Campus Center Dunkin' (weekdays 7-5) is closed 21 Dec 2026 - 22 Jan 2027 (winter break); public access not stated |
| O-b6bea9dd1abfec50 | Starbucks | controlled_campus | operating | one of Boston University's three licensed Starbucks stores (700 Comm); public access not stated; closed 25-30 Dec |
| O-c4d6679c126378d3 | Starbucks | secondary | operating | MassArt Kennedy Building: 'All of our dining facilities are open to the general public'; visitors check in at the main entrance; opens 7:00 a.m. weekdays (fall) |
| O-cc525f4a35d22710 | Dunkin | secondary | operating | the Prudential Center's one Dunkin' (Hynes Court), opens 6 a.m. Mon-Sat; mall shops open 10-11 a.m.; the route in at 6:30 is not stated |
| O-d21a14fd9ad6a825 | Dunkin | unresolved | operating | BIDMC West lists no Dunkin' (its West End Café serves Starbucks coffee); Dana-Farber lists a Dunkin' at 457 Brookline Ave; which counter this license is stays unverified |
| O-d9665a597e860307 | Dunkin | secondary | operating | CityPlace food court Dunkin', opens 5:30 a.m. weekdays (third-party listing 18 Nov 2026); a 2020 directions sheet says photo ID is required for building entry, unclear for the public atrium |
| O-ec49ee13bbdd96d0 | Starbucks | unresolved | operating | Starbucks Bike: no source describes it (mobile format, no fixed entrance) |
| O-fee454c58e2cded2 | Dunkin | secondary | operating | second North Station counter (two station counters per a 2019 report); current count unverified, license active |

Locator checks (D51): no store-locator page was fetched. The Starbucks terms of use (last revised September 2024, read 24 Dec 2026) prohibit automated systems that access the site; the Dunkin' terms page could not be read on 24 Dec 2026 (it served a promotion), so permission is unverified. Brand presence without a license therefore stays unverified and is carried as evidence-only candidates.
