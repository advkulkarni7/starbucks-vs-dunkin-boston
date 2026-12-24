# Case study: Logan Airport counters

**Provenance [D51]: decided by the automated process, not human-reviewed.** This is a desk check from public sources read on 24 Dec 2026, in place of the manual Massport map check (S06). No starbucks.com or dunkindonuts.com page was used.

## Question

How many Dunkin' and Starbucks counters are at Logan, where are they, and how many would an ordinary street map make look available to neighbors?

## What the records say (observed)

There are 21 active license rows at Logan: 13 Dunkin' and 8 Starbucks. Each one is a counter outlet (D52) kept in the travel view. The terminal comes from the license's own words, or from its Terminal Road number where the named rows agree (100 = A, 200 = B, 300 = C).

| Terminal | Dunkin' licenses | Starbucks licenses |
| --- | --- | --- |
| A | 3 (arrival, departure, satellite) | 1 |
| B | 2 (one American Airlines landside, pre-security) | 4 (B18; B1-B3 pre-security; B27; one unnamed) |
| C | 3 (C29; C baggage claim, pre-security; C25, Hudson) | 2 (C10, C28) |
| E | 1 ("Term E airside") | 0 |
| Not placed | 4 (400 Terminal airside; 500 Terminal; 1 Harborside, store 1916; 15 Transportation Way) | 1 (45 Transportation Way) |
| **Total** | **13** | **8** |

The street-map sources hold 35 more points at Logan (16 Overture, 19 OSM). Review 7 (108 pairs) could tie none of them to a specific counter beyond the one shared gate (B18). They stay as terminal-level evidence: A 6, B 11, C 8, E 3, not placed 6.

## What Massport and other public sources say

Massport's public map data feed (`feeds.massport.com/v2/maps/<id>/assetviews/`) gives per-record modified dates from 2025-01 to 2026-12. It lists 20 counters:

| Terminal | Dunkin' | Starbucks |
| --- | --- | --- |
| A | 3 (2 post-security incl. "Near Gate A9"; 1 pre-security at Arrivals, 24 h) | 1 (post) |
| B | 3 (1 pre "Near Door B211", 24 h; 2 post incl. "Near Gate B5") | 4 (1 pre, "4:30a - 7p"; 3 post incl. "Near Gate B8") |
| C | 6 (5 post incl. "At Rotunda and Near Gate C12"; 1 pre at Arrivals, 24 h) | 2 (post, "Near Gate C10", "Across from C27") |
| E | 1 (pre, Level 1 Arrivals, 24 h) | 0 |
| **Total** | **13** | **7** |

Other sources:
- Marketplace, the concessions operator, says Dunkin' "has a whopping 13 locations in the airport" (sponsored.bostonglobe.com, no date).
- "Presecurity dining is limited to a Dunkin' on the east side of the terminal and a Starbucks on the west" (Terminal B; upgradedpoints.com, 16 Dec 2026).
- No Rental Car Center map shows a Dunkin' or Starbucks (Massport maps 11, 12 and 14, modified 2017–2021).

Source caveat: massport.com's HTML pages and PDFs returned a bot check and were not used or bypassed. The JSON feed answered without one. Only its 38 Dunkin' and Starbucks rows were kept (`data/interim/case_evidence/logan_massport_feed_20261224.csv`), the pipeline never re-fetches it, and Massport's terms of use were not reviewed.

## Reconciliation

- **Dunkin':** 13 licenses and 13 Massport counters, but split differently.
  - The licenses place 3 in A, 2 in B, 3 in C and 1 in E, with 4 unplaced. Massport has 3, 3, 6 and 1.
  - The 4 unplaced licenses most plausibly fill one B and three C counters. "400 Terminal" is likely the former Terminal D, now part of C. This is unverified.
- **Starbucks:** the licenses and Massport agree for A (1), B (4) and C (2).
  - Massport has none in E. A 2019 guide listed one, so it probably closed (unverified).
  - The 8th license, at 45 Transportation Way, is on no Massport map. Its status is unresolved.
- **Conflict:** license 1018 says "Term E airside" (post-security), but Massport's only Terminal E Dunkin' is pre-security, at Level 1 Arrivals. Both dated observations are kept.
- **Gate numbers disagree between sources:**
  - Starbucks C: C27 vs C26 vs 28.
  - Starbucks B: B8 vs B7/B29.
  - Dunkin' A: A9 vs A10 vs A1–A4.

  No outlet is moved on a gate number alone.

## Answer

- **Counter count:** 20 counters by Massport's current maps (13 Dunkin', 7 Starbucks). There are 21 active licenses; the extra one is the Starbucks at 45 Transportation Way.
- **Pre-security:** 5 counters are reachable without a boarding pass (Dunkin' at A Arrivals, B Door B211, C Arrivals and E Level 1; Starbucks pre-security in B). The other 15 are post-security.
- **Neighbors:** an ordinary street map shows 21 license points and 35 listing points at "1 Harborside Dr" or the terminals. None is a neighborhood walk-up. Even the pre-security counters are inside terminals cut off from East Boston by the airport perimeter and highways.
- **Access tiers:** every Logan outlet stays in the travel view, out of both neighborhood access sets (playbook 4.2).

## What would change this

- A Massport floor plan or concession list that ties each license to a gate.
- Confirmation of whether the arrivals-level pre-security Dunkin' counters still operate. They appear in the interactive feed but not on Massport's 2026 non-interactive maps.
- The status of the 45 Transportation Way Starbucks.
