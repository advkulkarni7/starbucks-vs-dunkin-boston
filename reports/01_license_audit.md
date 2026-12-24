# Phase 1 license audit (S01)

Run `r20261224T015322Z`. All numbers are **observed** counts of license records. They describe how the two brands appear in the city license table and say nothing about market share, spending or purchases.

## Snapshot

| Field | Value |
| --- | --- |
| Source | https://s3.amazonaws.com:443/og-production-open-data-bostonma-892364687672/resources/f1e13724-284d-478c-b8bc-ef042aa5b70b/tmpuowgjm_f.csv?[presigned query removed] |
| CKAN resource | `f1e13724-284d-478c-b8bc-ef042aa5b70b` (resolved at run time) |
| Resource last modified | 2026-12-23T15:48:25.661110 |
| Retrieved (UTC) | 2026-12-24T01:36:35Z |
| File | `data/raw/S01/r20261224T013629Z/licenses.csv` |
| SHA-256 | `f4a4ce5ee0e6e0266cb62724b113898f7e718bdd9817166ed377ac4b45d6099d` |
| Rows | 3,368 (staged: 3,368) |

## Search rule

Playbook Example A: `LOWER(COALESCE(businessname, '')) LIKE '%dunkin%'`, and the same for `starbucks`, as two separate lists. A coordinate is missing when its trimmed text is empty. The SQL is `sql/01_sources.sql`.

## Results against the dated references

Reference A is the 23 Dec 2026 screen observation of the portal (playbook section 2, labeled by D29). Reference B is the earlier check recorded in the playbook handoff. Neither has a raw export.

| Measure | Brand | Observed (substring) | Portal full-text | Portal prefix | Ref A 23 Dec | Class vs A | Ref B earlier | Class vs B |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| Business-name matches | Dunkin | 109 | 105 | 107 | 107 | scope: portal prefix search semantics | 109 | reproduced |
| Business-name matches | Starbucks | 44 | 42 | 42 | 42 | scope: portal full-text search semantics | 44 | reproduced |
| Business-name matches | Both | 153 | 147 | 149 | 149 | scope: portal prefix search semantics | 153 | reproduced |
| Missing both coordinates | Dunkin | 15 | 14 | 15 | 15 | reproduced | — | no reference |
| Missing both coordinates | Starbucks | 5 | 3 | 3 | 3 | scope: portal full-text search semantics | — | no reference |
| Missing both coordinates | Both | 20 | 17 | 18 | 18 | scope: portal prefix search semantics | 20 | reproduced |
| Coordinate pairs present | Dunkin | 94 | 91 | 92 | 92 | scope: portal prefix search semantics | — | no reference |
| Coordinate pairs present | Starbucks | 39 | 39 | 39 | 39 | reproduced | — | no reference |
| Coordinate pairs present | Both | 133 | 130 | 131 | 131 | scope: portal prefix search semantics | — | no reference |
| Distinct address strings within brand | Dunkin | 104 | 101 | 102 | 102 | scope: portal prefix search semantics | — | no reference |
| Distinct address strings within brand | Starbucks | 39 | 37 | 37 | 37 | scope: portal full-text search semantics | — | no reference |
| Distinct address strings within brand | Both | — | — | — | — | no reference | — | no reference |
| Address contains Terminal or Logan Airport | Dunkin | 11 | 10 | 11 | 11 | reproduced | — | no reference |
| Address contains Terminal or Logan Airport | Starbucks | 7 | 7 | 7 | 7 | reproduced | — | no reference |
| Address contains Terminal or Logan Airport | Both | 18 | 17 | 18 | 18 | reproduced | — | no reference |
| Those rows also missing coordinates | Dunkin | 5 | 4 | 5 | 5 | reproduced | — | no reference |
| Those rows also missing coordinates | Starbucks | 2 | 2 | 2 | 2 | reproduced | — | no reference |
| Those rows also missing coordinates | Both | 7 | 6 | 7 | 7 | reproduced | — | no reference |

## What explains the differences

- Portal full-text search for Dunkin: 105 rows. It misses 4 substring hit(s) and adds 0:
  - DUNKIN/DONUT/[franchisee], 630 Washington
  - Dunkin/Hudson Gate C25, 300 Terminal (no coordinates)
  - Franciscan Children's Hospital/Dunkin Donuts, 30 Warren
  - Stop & Shop/Dunkin Donuts #18, 535 Freeport
- Portal prefix search for Dunkin: 107 rows. It misses 2 substring hit(s) and adds 0:
  - Franciscan Children's Hospital/Dunkin Donuts, 30 Warren
  - Stop & Shop/Dunkin Donuts #18, 535 Freeport
- Portal full-text search for Starbucks: 42 rows. It misses 2 substring hit(s) and adds 0:
  - Double Tree Club Hotel/Starbucks, 821 WASHINGTON (no coordinates)
  - The Westin Boston Waterfront/Starbucks, 425 Summer (no coordinates)
- Portal prefix search for Starbucks: 42 rows. It misses 2 substring hit(s) and adds 0:
  - Double Tree Club Hotel/Starbucks, 821 WASHINGTON (no coordinates)
  - The Westin Boston Waterfront/Starbucks, 425 Summer (no coordinates)

The portal’s search tokenizes slash-joined names such as “Hotel/Starbucks” as one token, so a word search does not find them. The substring rule does. Where a portal variant reproduces a reference value, the difference is classified as scope (search semantics). Values that no rule reproduces stay unresolved.

## Record shares (H1 starts here)

- Dunkin’ share of the two name searches: 109 ÷ 153 = **71.24%**.
- Rows with coordinates only: 94 ÷ 133 = **70.68%** (-0.56 percentage points).
- These shares measure representation among license records only.

## Other checks

- Brand names found only in `dbaname`: 0 (Phase 2 reviews `dbaname`).
- Malformed non-blank coordinates: 0; points outside the Boston plausibility box: 0.
- Reconciliation checks in `sql/01_sources.sql`: stg_row_count_matches_source passed, stg_key_unique passed, pairs_plus_missing_equal_matches passed, both_equals_sum_of_brands passed, logan_subsets passed, no_phone_column_in_staging passed.

## Row-disposition plan for shared addresses (for your Phase 2 adjudication)

Rows from both searches that share one address string. The proposed disposition follows playbook section 4.2. Nothing is merged or excluded in Phase 1.

| Address | City | Rows | Brands | Missing coords | Names | Proposed disposition |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 200 TERMINAL | East Boston | 5 | 2 | 0 | Dunkin: Dunkin Donuts / Starbucks: Starbucks / Starbucks: Starbucks - B18 / Starbucks: Starbucks - B27 / Starbucks: Starbucks B1-B3 Pre-Security | Terminal counters: keep each gate or counter as a distinct outlet under one terminal venue; check security side on Massport maps (S06); exclude from the primary street map (terminal-only travel view). |
| 300 TERMINAL | East Boston | 5 | 2 | 4 | Dunkin: Dunkin Gate C 29 / Dunkin: Dunkin Gate C Baggage Claim / Dunkin: Dunkin/Hudson Gate C25 / Starbucks: Starbucks Coffee-C10 / Starbucks: Starbucks Coffee-C28 | Terminal counters: keep each gate or counter as a distinct outlet under one terminal venue; check security side on Massport maps (S06); exclude from the primary street map (terminal-only travel view). |
| 100 TERMINAL | East Boston | 3 | 1 | 0 | Dunkin: DUNKIN DONUTS(ARRIVAL) / Dunkin: DUNKIN DONUTS(SATELLITE) / Dunkin: Dunkin-Term E Airside | Terminal counters: keep each gate or counter as a distinct outlet under one terminal venue; check security side on Massport maps (S06); exclude from the primary street map (terminal-only travel view). |
| 100 LEGENDS | Boston | 2 | 1 | 2 | Dunkin: DUNKIN DONUTS/[franchisee] / Dunkin: Dunkin Donuts North Station | Same brand, same address string: a candidate pair only. Keep separate unless a trusted store ID or locator confirms one outlet; never merge on address alone. |
| 100 LOGAN AIRPORT TRMNL A | EAST BOSTON | 2 | 2 | 2 | Dunkin: DUNKIN DONUTS(DEPARTURE) / Starbucks: Starbucks | Terminal counters: keep each gate or counter as a distinct outlet under one terminal venue; check security side on Massport maps (S06); exclude from the primary street map (terminal-only travel view). |
| 300 LONGWOOD | Boston | 2 | 1 | 0 | Starbucks: Starbucks Bike / Starbucks: Starbucks@Boston Children's Hospital | Same brand, same address string: a candidate pair only. Keep separate unless a trusted store ID or locator confirms one outlet; never merge on address alone. |

## Lineage

`data/raw/S01/r20261224T013629Z/licenses.csv` (manifest run `r20261224T013629Z`) → `stg_license` → `audit_license_hits` → `audit_license_summary` → this report and `report_metric` (metric IDs `lic_*`, scenario `phase1`).
