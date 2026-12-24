# Phase 1 task plan: Setup and source proof

Status: **approved 23 Dec 2026**, with decisions D31–D33 added to the plan at approval. Prepared under the plan’s session pattern (docs/plan.md → the automated pipeline workflow).

## 1. What I read

- docs/plan.md: the Phase 1 section, plus every section it depends on: data sources, architecture, data model, appendix, ML standards, tests, and decisions D01–D33.
- docs/playbook.md: all of it. For Phase 1 the key parts are §2 (the dated license finding), §3 (the source register and retrieval instructions), §10 (tables, SQL milestones, commands) and §14 (handoff and first-milestone acceptance).
- the local working notes does not exist yet. Writing it is task 1.

## 2. Phase 1 goal and gate

Prove that every core source loads, reconciles to its control and is versioned, and record go or no-go for each ML label source.

Gate (docs/plan.md, Phase 1):

- [ ] License counts reproduced, or every difference explained.
- [ ] 675,647 residents reproduced, or the revision documented.
- [ ] Job totals reconcile.
- [ ] Every core source loaded, or flagged with what it disables.
- [ ] Go or no-go recorded for the survival, foot-traffic and population models.
- [ ] Fixture tests pass.

I will also meet the playbook’s first-milestone acceptance:
- the versioned source manifest;
- the two license search results;
- the coordinate comparison;
- a row-disposition plan for the shared venues;
- the Boston population control;
- the Massachusetts job file schema.

## 3. Already done in setup (before this plan)

| Item | Result |
| --- | --- |
| Environment [D30] | `coffee` env under Anaconda: Python 3.12.16 from conda-forge only. It has duckdb 2.0.1 (spatial and httpfs extensions installed and loading), pyarrow 26.0.1, pandas 3.1.2, requests, pydantic 2.14, pytest 9.2, ruff and mlflow 3.19. The base env is untouched. |
| Lockfiles | `conda-win-64.lock.txt` (explicit, 273 conda-forge packages) and `environment.yml` (conda-forge, nodefaults) |
| Repo | `git init -b main`, the plan’s folder layout with `.gitkeep`, and a `.gitignore` (data/raw, data/interim, data/marts, MLflow stores, `*.duckdb`, `.env`). **Nothing is committed yet.** |
| Docs | docs/plan.md (D01–D30), docs/playbook.md, docs/img/ diagrams |

Quirk found while testing: DuckDB 2.0 refuses `ST_Transform` until axis order is set. Every connection will run `SET geometry_always_xy = true`, with coordinates in (lon, lat) order as the playbook requires. The smoke test put Boston City Hall at (236 337 m, 901 161 m) in EPSG:26986, which is correct.

## 4. Tasks

Each task ends with its tests passing and one commit. Tests that need the network sit behind a `network` pytest marker. The default `python -m pytest` runs offline on small fixtures. Every request uses a generic User-Agent (`coffee-pipeline/0.1`) and no personal details.

### Task 1: Finish the repo scaffold

- First commit, before any task work: the plan, playbook, images, lockfiles, folder skeleton and `.gitignore`. This task plan is committed with task 1.
- **The local working notes** holds:
  - the honesty rules and D01–D33;
  - the current phase (1) and the never-invent list;
  - the model stop rules;
  - Windows commands;
  - the conda rule: install only with `-c conda-forge --override-channels`;
  - the DuckDB rule: `geometry_always_xy = true`.
- `pyproject.toml`: the `coffee` package under `src/`, plus ruff and pytest settings and the `network` marker.
- `src/coffee/__init__.py` and `__main__.py`: a CLI skeleton where `python -m coffee audit --config config/boston.json` parses arguments and loads the config. The other commands report “not built in Phase 1”.
- A local MLflow store at the repo root (gitignored), with one smoke run logged and then deleted.
- Tests: `python -m pytest` runs; `ruff check` is clean; `python -m coffee --help` exits 0.
- Commits: “Setup: plan D01–D33, playbook, environment lock, layout”, then “Phase 1.1: the local working notes, package and tool config”.

### Task 2: Rebuild config/boston.json [D15]

- **Source register:** all 38 v1 sources and the 2 Phase 7 sources. Each entry records:
  - ID, publisher URL and access method;
  - pinned vintage;
  - core or optional, and the module it switches off when missing;
  - phase.
- **URLs:** for S-IDs they come from the playbook. N01–N09 have no URL in either document, so I will find each official publisher page and mark it `confirmed: false` until an adapter resolves it in task 3.
- **Settings:** the full Appendix table, including the D23, D24, D27 and D28 rows.
- **Forms:** the five templates (outlet_review, posted_hours, field_observation, price_check, site_review) as column lists with types.
- **Fixture:** the eight-origin fixture from the Appendix.
- `src/coffee/config.py`: pydantic models that validate the file.
- Tests:
  - the config validates;
  - every source ID in the docs/plan.md table appears in the config and nowhere else, checked by parsing the Markdown table;
  - fixture totals are 450 residents and 370 jobs, with 50 residents and 115 jobs already served.

### Task 3: Fixture tests (moved up: they need no data or network)

- A Python set-union function (`src/coffee/optimize/sets.py`) and its SQL twin, playbook Example B, run in DuckDB on the fixture only.
- Tests:
  - Python and SQL each return every Appendix row exactly: X 250/45, Y 240/120, Z 150/210, X+Y 310/125, X+Z 400/255, Y+Z 330/250, X+Y+Z 400/255;
  - assertions that the known wrong answers (X = 280, X+Y = 490) cannot occur;
  - a test that the fixture never reads Boston tables.

### Task 4: Acquisition adapters and manifest

- `src/coffee/acquire/`:
  - **http:** streamed download; SHA-256, bytes and content type; rejects challenge pages (HTML or wrong magic bytes when CSV, ZIP, gzip, Parquet or PBF was expected).
  - **ckan:** Analyze Boston resource lookup at run time, never a hard-coded file name. Used for S01 (resource `f1e13724-…`), N01 and N03.
  - **arcgis:** layer metadata, then count, then object IDs, then batches no larger than maxRecordCount (2,000 for the FY26 parcels), then a check that the returned unique IDs equal the count. Used for S08, S09, S12, S13, S14, S15, S31, S35, S24 and S26.
  - **massgis:** zip bundles (S10, S05, S16, S32, S34).
  - **lodes:** WAC, RAC and crosswalk, with the year as a parameter [D20].
  - **acs:** summary files, keyless.
  - **overture:** pinned release 2026-12-16.0 through DuckDB httpfs; bounding box first, then the buffered clip.
  - **geofabrik:** PBF plus its published MD5.
  - **mbta:** LAMP GTFS, gate entries and bus ridership.
  - **mpo:** counts.
- Every adapter takes `--manual-file <path>` as an explicit fallback, recorded as `method = manual`.
- **Manifest:** a `source_manifest` table in `data/marts/coffee.duckdb`, plus `reports/source_manifest.csv`. One row per file: run_id, URL, resource ID, retrieval time, source date, SHA-256, bytes, rows, schema signature and license note. An input with the same hash is reused, not downloaded again.
- **Downloads in this phase:**
  - every core source (S01–S06, S08–S13, S17, S18, S23);
  - the Phase 1 check sources: N01, N03 (plus an earlier year if one exists [D19]), S19, S24, S27 and the N09 availability check.
  - The locators S03 and S04 and the Massport maps S06 stay manual and dated. For those three, Phase 1 records only their access method and a dated check.
  - Large files: the statewide MassGIS address points (S05) and the Geofabrik extract (S11) are several hundred MB each. D: has 401 GB free.
- Tests: offline, against recorded small responses:
  - pager math and the unique-ID check;
  - challenge-page rejection;
  - hash and manifest rows;
  - manual fallback;
  - reuse of an unchanged input.
  - Live smoke tests run only with `-m network`.
- Commit: “Phase 1.4: acquisition adapters and source manifest”.

### Task 5: License audit (sql/01_sources.sql → reports/01_license_audit.md)

- `stg_license`: typed staging, with IDs, ZIPs and property IDs stored as strings and raw strings kept.
- Reproduce the `businessname` searches for “dunkin” and “starbucks” with the playbook’s substring rule (Example A). Count:
  - matches per brand;
  - missing both coordinates and missing either coordinate;
  - coordinate pairs present;
  - distinct addresses per brand;
  - Terminal or Logan Airport rows, and those rows that are missing coordinates.
- Compare with the dated references:
  - 23 Dec 2026: 107 / 42 / 18 = Dunkin’ / Starbucks / missing coordinates [D29], and 3,368 table rows.
  - Logan: 18 rows (11 Dunkin’, 7 Starbucks), 7 of them missing coordinates [D29].
  - The earlier check: 109 / 44 / 20.
- Recompute the 71.81% and 70.23% record shares, which starts H1.
- Classify every difference as scope, spelling, address, status, coordinates or unresolved. With no earlier raw export, a difference against 109 / 44 / 20 can only be called unresolved unless the data itself explains it. The new files are never forced to match the old counts.
- **Row-disposition plan for the shared venues:** list the rows at shared addresses (200 Terminal, 300 Terminal, North Station) with a proposed Phase 2 disposition. That disposition is for you to adjudicate in Phase 2.
- Tests: on a synthetic `stg_license` fixture, check search counts and missing-coordinate logic (NULL, blank, whitespace and malformed values).
- Commit: “Phase 1.5: license audit”.

### Task 6: Resident control (reports/01_controls.md, part 1)

- S10 blocks read through DuckDB spatial: filter to TOWN = Boston, then sum POP20 (target 675,647), along with HOUSING20, the block count and the zero-population block count.
- If the sum differs, document the reason (geography, water, group quarters or version) rather than adjusting.
- Check N09 availability: 2010 blocks and the Census 2010–2020 block relationship file [D19, D20].
- Tests: GEOID20 is a 15-character string, plus sum and filter logic on a fixture.

### Task 7: Job control (reports/01_controls.md, part 2)

- LODES 2024 WAC (Massachusetts, JT01) C000 total, reconciled as: Massachusetts = Boston blocks + other Massachusetts + excluded + unresolved. The join goes through the S18 crosswalk on a 15-digit `w_geocode`.
- Keep zero-resident job blocks and report their jobs. Record the WAC schema, which is part of the first-milestone acceptance.
- List the earlier LODES8 years published for Massachusetts [D20].
- Tests: ID padding and type, the reconciliation identity, and zero-resident block survival on a fixture.
- Commit (tasks 6–7): “Phase 1.6–1.7: resident and job controls”.

### Task 8: Vintage matrix (reports/01_vintage_matrix.md)

- For every source: release, source date, retrieval time, pinned or live, and refresh plan. That includes the ACS 2021–2025 refresh after 21 Jan 2027 and the Overture pin.
- Commit: “Phase 1.8: vintage matrix”.

### Task 9: ML label feasibility (reports/01_ml_feasibility.md)

Each line is measured and then recommended. You make the call.

- **Survival:**
  - N01: closures by status and year, for the two brands and for a provisional coffee-first lead list (labeled provisional; the real classification comes in Phase 2);
  - go with at least 50 closures;
  - the history start date and how many stores were already open at that date [D21].
- **Foot traffic:**
  - S27: Boston weekday-morning pedestrian count locations by count year, with and without 2020–2021 [D24];
  - go with at least 40 locations.
- **Population:**
  - N03: the needed fields in FY21 and FY26, and whether an earlier year exists for the backtest [D19];
  - N09 availability.
- **Feature history:** which LODES and ACS years exist for opening-year survival features [D20].
- **Benchmarks:**
  - what Starbucks’ 10-K discloses on store revenue (N06);
  - whether a Dunkin’ Item 19 is publicly obtainable (N07);
  - what National Coffee Association data summaries are published (N08).
- Commit: “Phase 1.9: ML label feasibility note”.

### Task 10: Gate report

I stop at the gate and report:
- commands run;
- exact row counts;
- test results;
- exceptions (in `audit_exceptions`);
- data lineage (manifest rows to report numbers);
- open decisions.

You then review the gate checklist, tick it and tag `phase-1`.

## 5. Your manual tasks in Phase 1

- Download any file a portal blocks. The license portal may serve a challenge page, and the MPO “download all data” app may need a browser. I will name the exact page and the file to save in `data/raw/manual/`.
- Approve go or no-go for the survival, foot-traffic and population models.
- Choose the D24 option (exclude 2020–2021, or add count year as a feature) once you see the count-year table.

## 6. Out of scope for Phase 1

- No name standardization beyond the raw search.
- No matching, graph, routing or models.
- No Boston results beyond the controls.
- No publishing.
- QGIS (Phase 2) and Tableau Public (Phase 6) are not installed [D30].
