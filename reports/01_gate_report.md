# Phase 1 gate report: Setup and source proof

Prepared 24 Dec 2026 (UTC) under the plan’s session pattern. **Approved on 23 Dec 2026 (Boston time)** with decisions D34–D38. The fixes requested at approval were made before tagging `phase-1`; see “Changes at approval” below.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| License counts reproduced, or every difference explained | **Met** | See note 1 below the table. |
| 675,647 residents reproduced, or the revision documented | **Met** | Boston’s 5,975 blocks (MassGIS TOWN) sum to exactly 675,647. `reports/01_controls.md` |
| Job totals reconcile | **Met** | See note 2 below the table. |
| Every core source loaded, or flagged with what it disables | **Met** | See note 3 below the table. |
| Go or no-go recorded for the survival, foot-traffic and population models | **Met** | Your calls: survival conditional go [D34], foot traffic no-go on Boston labels with the regional route next [D35], population go [D36]. `reports/01_ml_feasibility.md` |
| Fixture tests pass | **Met** | Python and SQL both reproduce every Appendix row; the known wrong answers (280 and 490) cannot occur. `tests/test_fixture_unions.py` |

1. **License counts.**
   - The playbook’s substring rule reproduces the earlier check exactly: 109 / 44 / 20.
   - The portal’s own prefix search reproduces every 23 Dec value:
     - 107 / 42 / 18 matches and missing coordinates;
     - 92 / 39 coordinate pairs;
     - 102 / 37 distinct addresses;
     - Logan 11 / 7 / 18 rows, with 5 / 2 / 7 missing coordinates.
   - The gap is four slash-joined names that the portal’s word search misses. Classified as scope (search semantics). Details in `reports/01_license_audit.md`.
2. **Job totals.** LODES 2024 has 3,332,120 Massachusetts jobs: 653,942 in Boston (crosswalk), 2,678,178 elsewhere in Massachusetts and 0 unresolved. Boston by MassGIS town is 653,873. The 69-job difference sits in 102 Boston blocks that are in the crosswalk but absent from the MassGIS layer; all 69 jobs are in one of them, block 250250606042013. Those blocks now get origin points from the crosswalk’s internal-point coordinates, so the Boston job weight keeps all 653,942 jobs in 6,077 origin points. Their 2020 residents are not observed in S10, so they are stored as unknown, not zero; the 5,975 MassGIS blocks already sum to the control.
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
| r20261224T015750Z to r20261224T015901Z | `python -m coffee audit --steps feasibility --offline` | Wording and bug fixes; the feasibility note at the gate. |
| r20261224T035121Z | `python -m coffee audit --steps feasibility --offline` | After approval: the 10-K line check [D38]. |
| r20261224T035412Z | `python -m coffee audit --steps controls --offline` | After approval: origin points for the 102 crosswalk-only blocks. |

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
| origin_block_point | 6,077 |

On disk: data/raw is 1.9 GB and data/marts 288 MB, both gitignored.

## Test results

- `python -m pytest`: **72 passed** offline (70 at the gate, plus two origin-point tests added at approval). This covers scaffold, config, fixture, acquisition, license audit, controls, vintage and feasibility.
- `python -m pytest -m network`: **5 passed** against live endpoints (CKAN, ArcGIS, Overture, LODES, MassGIS).
- `ruff check .`: clean.
- SQL reconciliation checks: `01_sources.sql` 6 of 6, `04_origins.sql` 13 of 13, `01_sources_labels.sql` 3 of 3.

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
5. Reports in `reports/01_*.md` and the numbers in `report_metric`: 102 rows, 29 metric IDs, each with its query, run and label

## Decisions at the gate

The open decisions in this report were settled on 23 Dec 2026:

1. **Go or no-go.** Survival: conditional go, with store-life rules and at least 50 real closures [D34]. Foot traffic: Boston labels fail; Phase 4 checks the regional MPO route first, then the index fallback [D35]. Population: go, with a harmonized FY11 backtest [D36].
2. **D24.** Count year is a feature [D35].
3. **Primary license count.** Phase 2 starts from the substring set (109 / 44), with the portal search as a cross-check.
4. **S08.** The Boston\_Outline polygon decides membership; the water-excluded polygon is for display [D37]. “Water included” is the publisher’s name: the polygon covers 126.7 km², takes in inland water and islands but not the harbor, and holds 5 of the 102 crosswalk-only block points. Origins are assigned by block, so this does not affect them.
5. **S19 and MassGIS.** Keyless ACS summary files and the MassGIS public bucket [D37].
6. **Benchmarks.** Starbucks $2.41M per North America company-operated coffeehouse, derived; the 10-K line is confirmed as company-operated coffeehouse revenue, 91.2% of the $28,897.8M segment total. Dunkin’ is unverified until the document is obtained. The NCA prior is about 18% of adults per day [D38].

Still open: **S23.** The GTFS version stays pinned at reference date 2025-10-01 (Fall 2025, version D) unless you choose another.

## Changes at approval

- Decisions D34–D38 logged in `docs/plan.md` and the local working notes, with tagged edits and a live-endpoint column in the Data sources table [D37].
- 102 crosswalk-only Boston blocks given origin points (`origin_block_point`, `sql/04_origins.sql`), with five new SQL checks. The label reads “absent from the MassGIS layer”.
- 10-K parser reads the segment total, so the line check is reproducible.
- `ruff format` applied once, as its own commit.

## Manual tasks still open

- Confirm the MPO count-type codebook with CTPS ((the data contact listed at www.ctps.org)). P = pedestrians is inferred from session notes.
- Retrieve the Dunkin’ FDD Item 19 from a public state franchise registry. Only secondary summaries were seen.
- The S03, S04 and S06 dated checks begin in Phase 2.

Tagged `phase-1` after the changes above.
