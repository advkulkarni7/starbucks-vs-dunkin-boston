# Phase 1 controls: residents and jobs

Run `r20261224T041536Z`. Every number here is **observed** in the published files.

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
| Boston by MassGIS town | 653,873 | 3,845 |
| … of which in zero-resident Boston blocks | 226,201 | 400 |
| Boston origin points (MassGIS town plus crosswalk-only blocks) | **653,942** | 6,077 |
| Work blocks not in the MassGIS block layer | 69 jobs | |

Reconciliation: 3,332,120 = 653,942 + 2,678,178 + 0 (holds).

Publisher checksums: S17 verified (uncompressed content); S18 verified (uncompressed content). LODES publishes the SHA-256 of the uncompressed CSV.

### Where the two Boston definitions disagree

The LODES crosswalk lists 107,278 Massachusetts blocks; the MassGIS layer has 106,164. Blocks assigned to Boston by only one source:

| Assigned by | Blocks | 2020 residents | 2024 jobs | Absent from the MassGIS layer |
| --- | ---: | ---: | ---: | ---: |
| LODES subdivision only | 102 | 0 (N02) | 69 | 102 |

Residents in blocks absent from the MassGIS layer come from the 2020 P.L. 94-171 block file (N02) [D40]. They are 0, as the control implies: the MassGIS Boston blocks alone already sum to 675,647.

## Origin points (Phase 1 seed of dim\_origin)

Every block that either source assigns to Boston gets one origin point. MassGIS blocks use their internal point; blocks the crosswalk assigns to Boston that are absent from the MassGIS layer use the crosswalk's internal-point coordinates, so no job weight is dropped. Phase 4 adds the weights and snapping.

| Point source | Blocks | 2020 residents | 2024 jobs | Blocks with jobs |
| --- | ---: | ---: | ---: | ---: |
| S10 internal point | 5,975 | 675,647 | 653,873 | 3,691 |
| S18 crosswalk internal point | 102 | 0 (N02) | 69 | 1 |
| **Total** | **6,077** | 675,647 | **653,942** | |

Boston job weight: 653,942 jobs = 653,873 in MassGIS town blocks + 69 in crosswalk-only blocks. The crosswalk's own Boston total is 653,942 (the same). The 102 crosswalk-only blocks hold 69 jobs (LODES lists only blocks with jobs, so a block with no WAC row has zero primary jobs):

| GEOID20 | 2024 jobs | Crosswalk point (lat, lon) |
| --- | ---: | --- |
| 250250606042013 | 69 | 42.35134, -71.05130 |

Point check: where both sources give a point (5,975 Boston blocks), the crosswalk point is within 1 m of the MassGIS internal point for 4,560 blocks and within 50 m for 5,563; median 0.0 m, 95th percentile 69.1 m, maximum 922 m. The crosswalk points are therefore close to, but not always the same as, the MassGIS internal points.

Inside the S08 water-included polygon [D37]: S10 internal point: 5,924 of 5,975; S18 crosswalk internal point: 5 of 102. That polygon takes in inland water and islands but not the harbor, so harbor and pier blocks fall outside it. Origins are assigned to Boston by block, not by polygon; Phase 3 snaps every point and flags long snaps.

## N02 cross-check (2020 P.L. 94-171 block file) [D40]

N02 lists 107,278 Massachusetts blocks with 7,029,917 residents. Boston (Suffolk, county subdivision 07000) has 6,077 blocks, 675,647 residents and 301,702 housing units. The 5,975 MassGIS Boston blocks differ from N02 in residents or housing units in 0 blocks. The 102 crosswalk-only blocks have 0 residents. Statewide, the 1,114 blocks absent from the MassGIS layer hold 0 residents.

Input: `data/raw/N02/r20261224T041057Z/ma2020.pl.zip`, SHA-256 `9857362fbc1162d3…`.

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
- origin_keys_unique: passed
- every_origin_has_a_point: passed
- xwalk_boston_blocks_not_in_another_town: passed
- no_boston_job_weight_dropped: passed
- origin_residents_match_control: passed
- no_origin_with_unknown_residents: passed
- crosswalk_only_blocks_have_zero_residents: passed
- n02_boston_blocks_match_control: passed
- s10_matches_n02_per_block: passed
