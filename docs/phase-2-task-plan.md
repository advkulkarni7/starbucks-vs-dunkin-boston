# Phase 2 task plan: Store inventory, matching model and store history

Status: **draft, awaiting your approval.** No Phase 2 pipeline code is written until you approve it. Phase 1 passed its gate on 23 Dec 2026 and is tagged `phase-1` (commit 9a17bfb), with decisions D34–D38.

## 1. What I read

- docs/plan.md: Phase 2, plus the parts it depends on: data model (identity tables, fact\_store\_history), 5B survival, the model register, tests, risks, Appendix, and decisions D01–D38.
- docs/playbook.md: §1 (case studies), §4 (store inventory: capture, resolution rules, quality checks) and §10.2 (02\_identity.sql and 03\_geography.sql milestones).
- Phase 1 outputs: reports/01\_license\_audit.md, 01\_ml\_feasibility.md, 01\_controls.md and the staging tables in data/marts/coffee.duckdb.

## 2. Goal and gate

Turn license rows into verified outlets with public entrances, build the competitor layer and the store-history table, and measure matching accuracy.

Gate (docs/plan.md, Phase 2):

- [ ] Every included outlet has a decision and a plausible public entrance.
- [ ] Matching precision, recall and F1 reported on held-out labeled pairs, against the rule baseline.
- [ ] Store-history coverage recorded and the survival go or no-go confirmed: at least 50 real closures after the store-life rules. [D34]
- [ ] Every source record has a disposition in the waterfall.

Questions it answers: Logan (counter count), North Station/West End, Longwood (access status) and H1 (records to outlets).

## 3. Starting point

**The inventory starts from the substring set.** Per the playbook rule, a `businessname` contains “dunkin” or “starbucks”, in the S01 snapshot of 24 Dec 2026 01:36 UTC (3,368 rows):

| Brand | Rows | Missing coordinates | Distinct addresses | Logan rows (missing) |
| --- | ---: | ---: | ---: | ---: |
| Dunkin’ | 109 | 15 | 104 | 11 (5) |
| Starbucks | 44 | 5 | 39 | 7 (2) |
| Both | 153 | 20 | — | 18 (7) |

- **Four slash-joined venue names** are in the substring set but missed by the portal’s prefix search. They stay in and are parsed as host plus brand:
  - Franciscan Children’s Hospital/Dunkin Donuts (30 Warren);
  - Stop & Shop/Dunkin Donuts #18 (535 Freeport);
  - Double Tree Club Hotel/Starbucks (821 Washington, no coordinates);
  - The Westin Boston Waterfront/Starbucks (425 Summer, no coordinates).
- **The portal-search set (107 / 42) is a cross-check.** Each row carries an `in_portal_set` flag, and the waterfall shows the four rows that only the substring rule finds. No row matches on `dbaname` alone.
- **Other slash names carry franchisee companies**, such as [franchisee], [franchisee] and [franchisee]. Following playbook §4.1, they are parsed into a franchisee field that stays in restricted staging, never a host and never public.

**Evidence already loaded:**
- S02 Overture: 98,529 places within 4 km.
- S05 MassGIS address points: 3,718,622.
- S11 OpenStreetMap: the Massachusetts extract.
- N01 inspections: 913,193 rows covering 11,459 licenses, of which 559 are coffee-first leads (Dunkin’ 205, Starbucks 97, other 257).
- S08 and S09 boundaries, and origin\_block\_point.

## 4. Findings that refine D34: your call before task 9

Phase 2 groundwork checked the D34 store-life inputs against N01. Two of D34’s premises don’t match the data:

1. **2007-01-01 is where the records begin, not a pile of placeholder issue dates.**
   - Only 3 of 11,459 licenses have that issue date, and none is a coffee-first lead. Their timestamps (15:15) are ordinary.
   - Inspection records effectively start in January 2007: 37 records in 2006, then 27,470 in 2007. The earliest coffee-lead inspection is 3 Jan 2007.
   - 2007-01-01 therefore works as the history start, but read literally, the D34 delayed-entry rule touches no coffee store.
2. **Issue dates are often reissues, not openings.**
   - Each license has one issue date.
   - 542 of 559 coffee-lead licenses were inspected before their issue date, 229 of them by a year or more.
   - The February 2012 re-licensing wave accounts for 201 of 559 coffee-lead licenses; 187 of those were inspected before 2012.
   - Treating the issue date as the opening would make stores look younger than they are.
3. **The 118 licenses with no issue date are across all licenses.** Only 3 are coffee-first leads. They are excluded and counted, as D34 says.

**Proposed D39** (it refines D34 and needs your approval):
- Opening evidence is the earlier of the issue date and the first inspection.
- The history start stays 2007-01-01 [D34], because that is where the records begin.
- A store whose earliest evidence falls before 2008-01-01 is treated as already open at the history start. It gets delayed entry from 2007-01-01, with its opening unobserved [D21].
  - The first 12 months cover the 90th-percentile gap between inspections of coffee leads: 304 days, median 144.
  - This rule applies to 141 coffee-lead licenses. Windows of 6 and 18 months run as sensitivities.

**“The same business”** needs a definition without owner names:
- **(a) Default.** The same brand for chains, or the same normalized business name for independents, at the same `address_key`.
  - Name changes at one address within 12 months are flagged, and you decide a sample.
  - Real closures are reported both ways, and the go or no-go uses the reading with fewer closures.
- **(b) Optional.** Also link name changes through a SHA-256 hash of the normalized legal-owner field.
  - The hash is computed in restricted staging and never stored in clear or exported.
  - It is derived from an owner field, so it needs your explicit OK.

## 5. Tasks

Each task ends with its tests passing and one commit. The tests run offline on small synthetic fixtures; live checks sit behind the `network` marker. The command is `python -m coffee inventory --config config/boston.json --steps …`, and each step writes `reports/runs/<run_id>_<step>.json`.

### Task 1: Phase 2 setup

- Install `splink`, `rapidfuzz` and `scikit-learn` from conda-forge, then re-export `conda-win-64.lock.txt` and `environment.yml`. All three are published there: 5.0.0, 4.0.0 and 1.10.0.
- Update the local working notes’s current phase. Add `config/brand_aliases.json`:
  - Dunkin’ and Starbucks name variants;
  - Wikidata IDs (Q847743 Dunkin’, Q37158 Starbucks) for Overture and OSM brand tags;
  - the competitor seed list: Tatte, Caffè Nero, Blue Bottle, Flour.
- Build the `inventory` CLI skeleton.
- Tests: the aliases load; the CLI parses its steps.

### Task 2: Standardize names and addresses (sql/02\_identity.sql, part 1)

- Normalize Unicode, punctuation, apostrophes, abbreviations (ST/Street, AV/AVE/Avenue, TRMNL/Terminal) and case. Every raw string is kept.
- Parse fields: unit, gate (C29, B18, B1–B3), floor, concourse and security side (“Pre-Security”, “Airside”, “Landside”). Also host (before or after a slash) and franchisee (restricted).
- Apply the parse to both `businessname` and `dbaname`.
- Output: `stg_license_norm` for the 153 rows, plus normalized address keys for every evidence source.
- Tests: about 30 tricky names taken from the real rows, each with its expected parse. The raw string always survives.

### Task 3: Gather evidence (sql/02\_identity.sql, part 2)

- `obs_*` tables, one row per observation, each with a source, date and observation\_id:
  - S01 license rows (substring set, portal flag);
  - Overture places matched on brand or name aliases in all categories;
  - OSM nodes and ways with brand tags, café tags or matching names;
  - MassGIS address points.
- Locators (S03, S04) enter only as your manual, dated outlet\_review rows; nothing is scraped. I generate the checklist for you.
- Tests: alias matching on synthetic Overture and OSM rows, and the Logan travel flag.

### Task 4: Coordinates and city membership (sql/03\_geography.sql)

- Recover the 20 missing coordinates (15 Dunkin’, 5 Starbucks) from MassGIS address points: house number + street + unit, then a second source.
  - Each recovered point records its method.
  - Unresolved rows stay off the map and are counted.
- City membership uses the S08 water-included polygon [D37]. Each outlet gets one S09 neighborhood, with ties flagged.
- Outlets outside the line stay in a separate context set.
- Tests: address-point match cases, a point on the boundary, and a check that no record multiplies its weight.

### Task 5: Store-matching model (src/coffee/identity/matching.py)

- **Candidate pairs:** the same brand alias within 300 m, or on the same normalized street when one side has no coordinates.
  - Pairs run across sources (license–Overture, license–OSM, Overture–OSM) and within the licenses, such as the two rows at 100 Legends.
- **Pair features:** Jaro–Winkler name similarity (RapidFuzz), address-token overlap, house-number match, unit or gate match, distance in meters, and source pair.
- **Baseline:** the rule “same brand name within 75 m”.
- **Labels, in two parts so the evaluation is unbiased:**
  1. A test set of 60 pairs, drawn at random and stratified by distance band and source pair. It is labeled first and frozen before any training.
  2. Training labels chosen by active learning, most doubtful first, in batches of about 40, until you have labeled 150–300 pairs in all.
- **Models:** Splink (Fellegi–Sunter on DuckDB) and a logistic regression.
  - Keep the one with the better held-out F1, and only if it beats the rule on F1. Otherwise the model is dropped and reported as dropped, and the rule orders the queue [D17].
  - Precision, recall and F1 carry bootstrap intervals. MLflow logs the data hashes, the seed (20261223) and the keep or drop decision.
- **Output:** a match probability per pair, a review queue sorted by doubt, and `models/matching/model_card.md`.
- **Rule:** you review every link. The model sets the order, never the decision [D05, D18].
- Tests: synthetic pairs with known answers, the frozen test set kept apart from training, and the baseline reproduced exactly.

### Task 6: Resolve outlets, venues and entrances (dim\_outlet, dim\_venue, dim\_entrance, bridge\_outlet\_evidence)

- Apply the playbook §4.2 rules:
  - a trusted store ID: one outlet;
  - the same brand within 75 m: a candidate only, merged only with independent confirmation;
  - the same building with a different gate or counter: separate outlets under one venue;
  - two brands in one host: keep both;
  - several doors: one outlet with several entrances;
  - disputed status: both dated observations kept.
- Format, access tier and operating status are separate fields:
  - primary: a verified public street entrance;
  - secondary: a public counter within its host’s limits;
  - kept apart: post-security, ticketed, controlled campus, drive-only, temporarily closed and unresolved.
- Logan outlets go to their own travel view.
- Tests: two gates at one address stay separate, two doors of one café count once, and a disputed status keeps both observations.

### Task 7: Case studies (reports/02\_case\_logan.md, 02\_case\_north\_station.md, 02\_case\_longwood.md)

- **Logan: 18 rows (11 Dunkin’, 7 Starbucks), 7 without coordinates.**
  - Seven address forms: 100 Logan Airport Trmnl A (2), 100 Terminal (3), 200 Logan Airport Trmnl B (1), 200 Terminal (5), 300 Terminal (5), 400 Terminal (1) and 500 Terminal (1).
  - For each row: terminal, concourse, gate and security side, from the Massport maps (S06, your dated check).
  - Answers how many counters an ordinary street map would make look available to neighbors. Pre-security counters are flagged.
- **100 Legends Way (North Station/TD Garden): two Dunkin’ rows, both active, with no coordinates and no property ID.**
  - The rows are DUNKIN DONUTS/[franchisee] and Dunkin Donuts North Station.
  - Question: two counters, such as a public concourse and an arena-only one, or one outlet listed twice.
  - Evidence: concourse access, entrances, arena-only restrictions and event hours.
- **300 Longwood (Boston Children’s Hospital): two Starbucks rows, both active, sharing one point (42.33702, −71.10561) and property 87170.**
  - The rows are Starbucks@Boston Children’s Hospital and Starbucks Bike.
  - Questions: is the hospital counter open to a passerby at 6:30 a.m. (host access policy, building entry, posted hours)? Is the “Bike” a mobile or seasonal format?
- Each note ends with the counter count, the access tiers and what would change them.

### Task 8: Entrances in QGIS

- Export `reports/qgis/phase2_outlets.gpkg` with outlets, candidate entrances and their evidence.
  - Candidates come from OSM entrance tags and locator notes. The orthoimagery (N04) is your QGIS basemap.
  - DuckDB writes the file through GDAL, so no new package is needed.
- You confirm or move each entrance, and I re-import with a dated method.
- Snapping is Phase 3.
- Tests: the export round-trips its IDs and CRS, and an edited point re-imports with its review date.

### Task 9: Competitor layer

- Inventory Overture category frequencies inside the 4 km buffer, license descriptions and OSM café tags, and propose a coffee-first mapping for your approval.
- A name containing “coffee” is only a lead. Missing brand metadata never means independent.
- Run the alias review: Tatte, Caffè Nero, Blue Bottle, Flour and local independents found.
- Audit 20 included and 20 excluded businesses.
- Output: the competitor layer. Its coffee-first universe also feeds the store history.
- Tests: the mapping applies to synthetic categories, and the audit sample is stratified and reproducible from the seed.

### Task 10: Store history (fact\_store\_history) and the survival go or no-go

- **Store lives [D34, plus D39 if approved]:**
  - the same business at the same address, reissued within 12 months, is one life, with “within 12 months” measured from the previous license’s last inspection;
  - opening evidence and left truncation per D39;
  - licenses with no issue date are excluded and counted (3 coffee leads, 118 in all);
  - the relocation rule: the same brand within 400 m and 12 months (proposed in the plan).
- **Closure dates are bounds, never a guessed day.** `closed_after` is the last inspection. `closed_by` is the earlier of the next business’s first evidence at that address and the license expiry.
- **A real closure** is a life that:
  - ends without a same-business reissue;
  - is not a relocation;
  - has its last evidence more than 12 months before the snapshot (otherwise it is censored);
  - is not contradicted by an active S01 license or a current Overture listing.
- **Cross-check** closures against the older Overture releases that are still hosted. The task first lists them; if only recent releases remain, the cross-check covers only recent closures, and the report says so.
- **Go or no-go:** go needs at least 50 real closures; otherwise survival is descriptive only [D34]. I report the count by brand and format, under both readings of “same business”, plus the D39 window sensitivity. You make the call.
- Tests:
  - the D34 cases: a reissue within 12 months, a 13-month gap, a 2012 re-licensing pair and a missing issue date;
  - left truncation: no entry before 2007-01-01, and none enters the observed-opening set;
  - a relocation is never a closure;
  - closure bounds stay ordered.

### Task 11: Quality checks (reports/02\_inventory.md)

- Blind recheck of 20 accepted and 20 excluded matches per brand, stratified by venue. It is labeled a repeat audit if you do both passes.
- A source overlap matrix, and unresolved cases by neighborhood.
- A waterfall from the 153 raw hits through added sources, adjudicated matches, outlet splits and exclusions to qualified street outlets. Every source record has a disposition, and the portal set is shown alongside.
- A sensitivity check: how the inventory changes if plausible unresolved outlets are included.
- Tests: every source record has exactly one disposition, and the waterfall sums at each step.

### Task 12: Gate report (reports/02\_gate\_report.md)

Commands run, exact row counts, test results, exceptions, data lineage and open decisions, as in Phase 1. Then I stop.

## 6. Reviews I need from you, in order

| # | When | What I hand you | What you decide | Size |
| --- | --- | --- | --- | --- |
| 1 | Now | This plan | Approve it; D39; the “same business” option; test-set size (60) | 4 calls |
| 2 | After task 2 | Parse table for the 153 rows; brand alias file | Host, franchisee and gate parses look right | ~153 rows to skim |
| 3 | After task 3, in parallel with 4–6 | Locator checklist (S03, S04) | Dated manual checks, recorded on outlet\_review | ~150 outlets |
| 4 | After task 5 builds pairs | The 60-pair test set | Match, non-match or unsure: labeled first, then frozen | 60 pairs |
| 5 | Task 5 training | Active-learning batches of ~40 | Labels until 150–300 in all | 2–6 batches |
| 6 | After task 6 | Review queue, most doubtful first | Every link and every outlet decision [D18] | Every link |
| 7 | With task 7 | Logan, 100 Legends and 300 Longwood worksheets | Massport map check (S06); host access; counter counts | 22 rows |
| 8 | After task 7 | phase2\_outlets.gpkg in QGIS | Confirm or move each entrance | One per included outlet |
| 9 | Task 9 | Coffee-first category mapping; 40-business audit | Approve the mapping; audit verdicts | 1 mapping + 40 |
| 10 | Task 10 | Store-life join sample, every proposed relocation, closure list | Join and relocation calls; the survival go or no-go | Sample + call |
| 11 | Task 11 | Blind recheck sample | Recheck verdicts | 80 matches |
| 12 | Gate | reports/02\_gate\_report.md | Tick the gate; tag `phase-2` | — |

Reviews 3 and 7 can start as soon as their worksheets exist. Review 4 must come before review 5, so the test set never sees the training labels.

## 7. Open decisions

1. **D39** (section 4): opening evidence, history start and the 12-month window.
2. **“The same business”**: option (a) alone, or (a) with the hashed owner key (b).
3. **Test-set size**: 60 pairs, drawn and frozen before training.
4. **QGIS**: I could not find it on this machine. I checked Program Files, C:\OSGeo4W, the uninstall registry, the conda environments and PATH. Nothing I build depends on finding it, since you open the GeoPackage yourself, but please tell me the version so the gate report can record it.
5. **S23** (still open from Phase 1): GTFS pinned at reference date 2025-10-01. It is not needed until Phase 3.

## 8. Outputs

- dim\_outlet, dim\_venue, dim\_entrance, bridge\_outlet\_evidence.
- The competitor layer, fact\_store\_history and the completed outlet\_review forms.
- The matching model card with precision, recall and F1.
- Case notes for Logan, North Station/West End and Longwood.
- reports/02\_inventory.md, reports/02\_store\_history.md and reports/02\_gate\_report.md.

## 9. Out of scope for Phase 2

- Snapping entrances to the walking graph, and every walk time (Phase 3).
- Posted hours beyond what the locator checks show. Hours are collected only for outlets that can change a result (D13, Phase 5).
- Survival model fitting (Phase 5). Phase 2 builds the table and the go or no-go only.
- The regional foot-traffic check (start of Phase 4) [D35].
