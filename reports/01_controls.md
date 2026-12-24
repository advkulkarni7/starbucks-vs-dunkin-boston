# Phase 1 controls: residents and jobs

Run `r20261224T015451Z`. Every number here is **observed** in the published files.

## Resident control (S10, 2020 Census blocks from MassGIS)

| Measure | Value |
| --- | ---: |
| Boston blocks (TOWN = BOSTON) | 5,975 |
| Boston 2020 residents (sum of POP20) | **675,647** |
| Published control | 675,647 |
| Result | reproduced exactly |
| Boston 2020 housing units (HOUSING20) | 301,702 |
| Zero-population Boston blocks kept | 1,383 |
| Statewide blocks / residents | 106,164 / 7,029,917 |

Input: `data/raw/S10/r20261224T013847Z/CENSUS2020_BLK_BG_TRCT.zip`, layer `CENSUS2020BLOCKS_POLY` (EPSG:26986), SHA-256 `2ac8269bff94f71d…`. GEOID20 is stored as a 15-character string.

## Job control (S17 LODES 8.5 WAC 2024, primary jobs JT01; S18 crosswalk)

| Measure | Jobs | Blocks |
| --- | ---: | ---: |
| Massachusetts total | **3,332,120** | 50,433 |
| Boston by LODES county subdivision (2502507000) | 653,942 | |
| Other Massachusetts (excluded from Boston) | 2,678,178 | |
| Unresolved (work block not in the crosswalk) | 0 | |
| Boston by MassGIS town (the origin universe) | 653,873 | 3,845 |
| … of which in zero-resident Boston blocks | 226,201 | 400 |
| Work blocks not in the MassGIS block layer | 69 jobs | |

Reconciliation: 3,332,120 = 653,942 + 2,678,178 + 0 (holds).

Publisher checksums: S17 verified (uncompressed content); S18 verified (uncompressed content). LODES publishes the SHA-256 of the uncompressed CSV.

### Where the two Boston definitions disagree

The LODES crosswalk lists 107,278 Massachusetts blocks; the MassGIS layer has 106,164. Blocks assigned to Boston by only one source:

| Assigned by | Blocks | 2020 residents | 2024 jobs | Absent from the MassGIS layer |
| --- | ---: | ---: | ---: | ---: |
| LODES subdivision only | 102 | 0 | 69 | 102 |

The origin universe uses the MassGIS town assignment, the same one that reproduces the resident control. Jobs in blocks that only the crosswalk calls Boston are listed above and stay out of the Boston job weight.

## Massachusetts WAC file schema (first-milestone acceptance)

`w_geocode`, `C000`, `CA01`, `CA02`, `CA03`, `CE01`, `CE02`, `CE03`, `CNS01`, `CNS02`, `CNS03`, `CNS04`, `CNS05`, `CNS06`, `CNS07`, `CNS08`, `CNS09`, `CNS10`, `CNS11`, `CNS12`, `CNS13`, `CNS14`, `CNS15`, `CNS16`, `CNS17`, `CNS18`, `CNS19`, `CNS20`, `CR01`, `CR02`, `CR03`, `CR04`, `CR05`, `CR07`, `CT01`, `CT02`, `CD01`, `CD02`, `CD03`, `CD04`, `CS01`, `CS02`, `CFA01`, `CFA02`, `CFA03`, `CFA04`, `CFA05`, `CFS01`, `CFS02`, `CFS03`, `CFS04`, `CFS05`, `createdate`

## N09 availability (2010 blocks and the 2010–2020 block relationship file)

- `CENSUS2010_BLK_BG_TRCT_SHP.zip`: available, 86,188,588 bytes, last modified Wed, 08 Sep 2021 15:54:23 GMT.
- `TAB2010_TAB2020_ST25.zip`: available, 2,161,581 bytes, last modified Mon, 08 Feb 2021 15:10:36 GMT.

## Reconciliation checks (sql/04_origins.sql)

- boston_pop20_matches_control: passed
- block_geoid_is_15_chars: passed
- wac_geoid_is_15_chars: passed
- xwalk_geoid_is_15_chars: passed
- block_keys_unique: passed
- wac_keys_unique: passed
- join_kept_every_wac_block: passed
- jobs_partition_reconciles: passed
