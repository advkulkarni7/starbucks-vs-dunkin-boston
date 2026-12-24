# Phase 1 gate report: Setup and source proof

Prepared 24 Dec 2026 (UTC) under the plan’s session pattern. Phase 1 stops here. Phase 2 does not start until you tick the gate and tag `phase-1`.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| License counts reproduced, or every difference explained | **Met** | See note 1 below the table. |
| 675,647 residents reproduced, or the revision documented | **Met** | Boston’s 5,975 blocks (MassGIS TOWN) sum to exactly 675,647. `reports/01_controls.md` |
| Job totals reconcile | **Met** | See note 2 below the table. |
| Every core source loaded, or flagged with what it disables | **Met** | See note 3 below the table. |
| Go or no-go recorded for the survival, foot-traffic and population models | **Your call** | Recommended: survival conditional go, foot traffic no-go, population go. `reports/01_ml_feasibility.md` |
| Fixture tests pass | **Met** | Python and SQL both reproduce every Appendix row; the known wrong answers (280 and 490) cannot occur. `tests/test_fixture_unions.py` |

1. **License counts.**
   - The playbook’s substring rule reproduces the earlier check exactly: 109 / 44 / 20.
   - The portal’s own prefix search reproduces every 23 Dec value:
     - 107 / 42 / 18 matches and missing coordinates;
     - 92 / 39 coordinate pairs;
     - 102 / 37 distinct addresses;
     - Logan 11 / 7 / 18 rows, with 5 / 2 / 7 missing coordinates.
   - The gap is four slash-joined names that the portal’s word search misses. Classified as scope (search semantics). Details in `reports/01_license_audit.md`.
2. **Job totals.** LODES 2024 has 3,332,120 Massachusetts jobs: 653,942 in Boston (crosswalk), 2,678,178 elsewhere in Massachusetts and 0 unresolved. Boston by MassGIS town is 653,873. The 69-job difference sits in 102 blocks that appear only in the crosswalk, with no residents.
3. **Core sources.** All 12 downloadable core sources loaded. The other three core sources are manual, dated checks (S03 and S04 locators, S06 Massport maps). Until those checks are done, outlet verification, posted hours and the Logan security-side check stay open; they are Phase 2 and Phase 5 work. `reports/01_vintage_matrix.md`

## Commands run

Environment (D30):

```powershell
conda create -n coffee -c conda-forge --override-channels python=3.12 -y
conda install -n coffee -c conda-forge --override-channels -y python-duckdb pyarrow pandas requests pydantic pytest ruff mlflow
conda list -n coffee --explicit --md5 > conda-win-64.lock.txt
python -m pip install -e . --no-deps --no-build-isolation
```

Pipeline runs. Each writes `reports/runs/<run_id>_<step>.json`.

| Run | Command | Outcome |
| --- | --- | --- |
| r20261224T013629Z | `python -m coffee audit --steps acquire --sources S08,S09,S01,S18,S17` | S01, S08 and S09 loaded. S17 and S18 were falsely rejected (checksum), then fixed. |
| r20261224T013747Z | `python -m coffee audit --steps acquire --sources S17,S18,S19,S27,S23` | S17, S18, S23 and S27 loaded. S19 was rejected because the Census API now needs a key; it moved to the summary files. |
| r20261224T013847Z | `python -m coffee audit --steps acquire` | All Phase 1 sources ran. N06 was falsely rejected (inline-XBRL header), then fixed. |
| r20261224T015156Z | `python -m coffee audit --steps acquire --sources N06` | N06 loaded. |
| r20261224T015159Z, r20261224T015322Z | `python -m coffee audit --steps license,controls,vintage` | Reports written. The second run regenerated them with LF line endings. |
| r20261224T015451Z | `python -m coffee audit --steps controls` | Column label fix. |
| r20261224T015730Z | `python -m coffee audit --steps feasibility` | Online: ACS years probed. |
| r20261224T015750Z to r20261224T015901Z | `python -m coffee audit --steps feasibility --offline` | Wording and bug fixes; the final feasibility note. |

Checks:

```powershell
python -m pytest
python -m pytest -m network
ruff check .
```

## Exact row counts

Latest accepted file per source and label (`reports/source_manifest.csv` has every row with its SHA-256):

| Source | File | Rows | Bytes |
| --- | --- | ---: | ---: |
| S01 | licenses.csv (snapshot of 24 Dec 2026 01:36 UTC) | 3,368 | 539,560 |
| S01 | portal search captures (Dunkin’ full-text / prefix; Starbucks full-text / prefix) | 105 / 107 / 42 / 42 | — |
| N01 | inspections.csv | 913,193 | 390,026,518 |
| S02 | Overture places, release 2026-12-16.0, Boston + 4 km | 98,529 | 17,818,911 |
| S05 | MassGIS address points (layer MAD_ADDRESS_POINTS_GC) | 3,718,622 | 580,544,239 |
| S08 | Boston boundary: water included / water excluded | 18 / 1 features | 607,675 / 2,237,942 |
| S09 | Planning neighborhoods | 26 | 1,261,061 |
| S10 | 2020 blocks / block groups / tracts (Massachusetts) | 106,164 / 5,109 / 1,613 | 75,602,754 |
| S11 | OpenStreetMap Massachusetts, extract 2026-12-23 (MD5 verified) | 42,255,899 entities | 313,013,059 |
| S12 | FY26 parcels (IDs checked against the service count) | 184,548 | 162,357,528 |
| N03 | Assessments FY21 / FY26 / FY11 | 177,091 / 184,552 / 161,261 | 76,057,731 / 80,191,023 / 40,097,794 |
| S13 | Zoning subdistricts | 1,639 | 7,702,799 |
| S17 | LODES WAC 2024 JT01 (SHA-256 verified) | 50,433 | 1,179,362 |
| S18 | LODES crosswalk (SHA-256 verified) | 107,278 | 1,876,178 |
| S19 | ACS 2020–2024 B08301 / geography file | 616,690 / 616,690 | 88,492,616 / 90,707,242 |
| S23 | MBTA GTFS, Fall 2025 version D (10,280 stops; 323 entrances; 275 stations) | — | 19,972,278 |
| S24 | Gate entries 2014–2026 (2025: 1,110,629 rows) | 13 yearly files | 75,534,507 |
| S27 | MPO counts / count locations | 8,228 / 271 | 1,633,249 / 102,347 |
| N06 | Starbucks FY2026 10-K | — | 3,303,358 |

Endpoints checked without download: N02, N05 and N09 are all available.

Staging in `data/marts/coffee.duckdb`:

| Table | Rows |
| --- | ---: |
| stg_license | 3,368 |
| stg_inspection | 913,193 |
| stg_block2020 | 106,164 |
| stg_lodes_wac | 50,433 |
| stg_lodes_xwalk | 107,278 |
| stg_ped_count | 8,228 |
| stg_ped_location | 271 |

On disk: data/raw is 1.9 GB and data/marts 288 MB, both gitignored.

## Test results

- `python -m pytest`: **70 passed** offline. This covers scaffold, config, fixture, acquisition, license audit, controls, vintage and feasibility.
- `python -m pytest -m network`: **5 passed** against live endpoints (CKAN, ArcGIS, Overture, LODES, MassGIS).
- `ruff check .`: clean.
- SQL reconciliation checks: `01_sources.sql` 6 of 6, `04_origins.sql` 8 of 8, `01_sources_labels.sql` 3 of 3.

## Exceptions (audit_exceptions)

13 entries:
- **4 resolved.** The false rejections of S17, S18 and N06, and the move of S19 off the Census API. The rejected copies stay quarantined under `data/raw/_rejected/`.
- **9 warnings.** License-audit differences from the 23 Dec reference, each classified as scope (search semantics).

There are no open errors.

## Data lineage

1. Publisher endpoint (`config/boston.json`)
2. `data/raw/<source>/<run_id>/` (immutable, SHA-256 in `source_manifest`)
3. Staging (`stg_*`)
4. Audit and control tables (`audit_license_*`, `control_*`, `feas_*`), via `sql/01_sources.sql`, `sql/04_origins.sql` and `sql/01_sources_labels.sql`
5. Reports in `reports/01_*.md` and the numbers in `report_metric`: 68 rows, 25 metric IDs, each with its query, run and label

## Open decisions for you

1. **Go or no-go.**
   - Survival: conditional go. Confirm after Phase 2 builds store lives.
   - Foot traffic: no-go. 16 Boston locations against a threshold of 40, with the activity-index fallback.
   - Population: go.
   - If you accept the foot-traffic no-go, D06 cannot be met as written. A new decision row would record dropping the model under D17 and using the activity index.
2. **D24.** With the no-go, the year rule only affects validation of the fallback index. No count falls in 2020–2021, so either option gives the same data.
3. **Primary license count.** Keep the playbook substring rule (109 / 44) as the record count, with the portal search kept as a diagnostic.
4. **S08.** The playbook’s boundary service no longer exists. I used the water-included municipal polygon for city membership and kept water-excluded as an alternate.
5. **S23.** The GTFS version is pinned at reference date 2025-10-01 (Fall 2025, version D).
6. **S19.** Keyless ACS summary files replace the Census API. If you want the API, a key in `.env` stays out of Git.

## Manual tasks still open

- Confirm the MPO count-type codebook with CTPS ((the data contact listed at www.ctps.org)). P = pedestrians is inferred from session notes.
- Retrieve the Dunkin’ FDD Item 19 from a public state franchise registry. Only secondary summaries were seen.
- Install QGIS before Phase 2 [D30].
- The S03, S04 and S06 dated checks begin in Phase 2.

After your review: `git tag phase-1`.
