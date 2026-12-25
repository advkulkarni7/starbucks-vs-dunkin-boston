# Phase 2 task plan: Store inventory, matching model and store history

Status: **approved 23 Dec 2026**, with decisions D39–D41 added to the plan at approval. Phase 1 passed its gate on 23 Dec 2026 and is tagged `phase-1` (commit 9a17bfb), with decisions D34–D38. I pause at each review in section 6 and say exactly what to check; QGIS reviews wait for your QGIS version.

## 1. What I read

- docs/plan.md: Phase 2, plus the parts it depends on: data model (identity tables, fact\_store\_history), 5B survival, the model register, tests, risks, Appendix, and decisions D01–D38.
- docs/playbook.md: §1 (case studies), §4 (store inventory: capture, resolution rules, quality checks) and §10.2 (02\_identity.sql and 03\_geography.sql milestones).
- Phase 1 outputs: reports/01\_license\_audit.md, 01\_ml\_feasibility.md, 01\_controls.md and the staging tables in data/marts/coffee.duckdb.

## 2. Goal and gate

Turn license rows into verified outlets with public entrances, build the competitor layer and the store-history table, and measure matching accuracy.

Gate (docs/plan.md, Phase 2), ticked 24 Dec 2026 by the automated process under D51 (not human-reviewed):

- [x] Every included outlet has a decision and a plausible public entrance.
- [x] Matching precision, recall and F1 reported on held-out labeled pairs, against the rule baseline.
- [x] Store-history coverage recorded and the survival go or no-go confirmed: at least 50 real closures after the store-life rules. [D34]
- [x] Every source record has a disposition in the waterfall.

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
- **Other slash names carry franchisee companies**, shown here as `[franchisee]` [D42]. Following playbook §4.1, they are parsed into a franchisee field that stays in restricted staging, never a host and never in anything committed.

**Evidence already loaded:**
- S02 Overture: 98,529 places within 4 km.
- S05 MassGIS address points: 3,718,622.
- S11 OpenStreetMap: the Massachusetts extract.
- N01 inspections: 913,193 rows covering 11,459 licenses, of which 559 are coffee-first leads (Dunkin’ 205, Starbucks 97, other 257).
- S08 and S09 boundaries, and origin\_block\_point.

## 4. Findings that refined D34, and the decisions taken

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
3. **The 118 licenses with no issue date are across all licenses.** Only 3 are coffee-first leads.

**Decided at approval:**

- **D39.** It supersedes D34’s history-start and no-issue-date rules; the 12-month store-life rule and the 50-closure threshold stand.
  - Opening = the earlier of the issue date and the first inspection. The 3 coffee licenses with no issue date use their first inspection, so none is excluded for that reason.
  - The history starts 2007-01-01 because inspection records begin then.
  - Stores first seen before 2008-01-01 (141 coffee-lead licenses) have unknown openings. They stay out of the Cox and random survival forest models and appear only in descriptive closure counts by calendar year.
  - The 12-month window’s reason is the 304-day 90th-percentile gap between inspections.
  - The go or no-go counts closures only among stores with an observed opening (first seen 2008 or later), using the lower of the two “same business” counts. That number is reported at the gate.
- **The same business** is the same brand, or the same normalized name, at the same address. No hashed owner key: no owner field enters the pipeline.
- **D40.** The 102 crosswalk-only blocks have 0 residents in 2020, not unknown, confirmed with the N02 block file and tested. This is done before task 1.
- **D41.** An outlet or candidate outside S08 but within 100 m of it (piers, wharves) is flagged for your review, never excluded automatically (task 4).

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
- Spell out directional prefixes (E/East, N/North, S/South, W/West) unless a street type follows; drop the venue, store or unit words after the first street type, keeping a directional suffix (Charles St S). [D50]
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
- An outlet outside the polygon but within 100 m of it gets the state `shore_review` and goes to you; it is never excluded automatically [D41]. One inside another MassGIS town (S16) is a cross-border store in the context set instead; only points inside no town (piers, water) go to shore review [D44].
- Outlets farther outside stay in a separate context set.
- Tests: address-point match cases, a point on the boundary, a pier point 60 m outside (shore review) and one 150 m outside (context), and a check that no record multiplies its weight.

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
- Operator is its own field (Sodexo, Hudson): the host comes from the address and locator evidence, never from the operator [D43].
- A café that only serves a brand’s coffee (Cafe 73, row 2704) is a brand outlet only if the brand’s locator lists it (review 3) [D43].
- CityPlace (row 992, the food-court atrium in the State Transportation Building at Park Plaza) gets its access tier checked here.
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
  - The rows are DUNKIN DONUTS/[franchisee] and Dunkin Donuts North Station. “North Station” is a location label (review 2); this case settles whether that counter is on the public station concourse or inside the arena.
  - Question: two counters, such as a public concourse and an arena-only one, or one outlet listed twice.
  - Evidence: concourse access, entrances, arena-only restrictions and event hours.
- **300 Longwood (Boston Children’s Hospital): two Starbucks rows, both active, sharing one point (42.33702, −71.10561) and property 87170.**
  - The rows are Starbucks@Boston Children’s Hospital and Starbucks Bike.
  - Questions: is the hospital counter open to a passerby at 6:30 a.m. (host access policy, building entry, posted hours)? Is the “Bike” a mobile or seasonal format?
- **340 Longwood (Longwood Galleria): one Dunkin’ row, DUNKIN DONUTS/GALLERIA.** Added at review 2. The Galleria is a mall and food court; the question is whether its Dunkin’ is reachable from the street at 6:30 a.m.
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

- **Store lives [D34, D39]:**
  - the same business (same brand, or same normalized name, at the same address), reissued within 12 months, is one life, with “within 12 months” measured from the previous license’s last inspection;
  - opening = the earlier of the issue date and the first inspection, so licenses with no issue date use their first inspection;
  - first seen before 2008-01-01: opening unknown, kept only for descriptive closure counts by calendar year, excluded from both survival models;
  - the relocation rule: the same brand within 400 m and 12 months (proposed in the plan).
- **Closure dates are bounds, never a guessed day.** `closed_after` is the last inspection. `closed_by` is the earlier of the next business’s first evidence at that address and the license expiry.
- **A real closure** is a life that:
  - ends without a same-business reissue;
  - is not a relocation;
  - has its last evidence more than 12 months before the snapshot (otherwise it is censored);
  - is not contradicted by an active S01 license or a current Overture listing.
- **Cross-check** closures against the older Overture releases that are still hosted. The task first lists them; if only recent releases remain, the cross-check covers only recent closures, and the report says so.
- **Go or no-go:** go needs at least 50 real closures among stores with an observed opening (first seen 2008 or later), using the lower of the two “same business” counts; otherwise survival is descriptive only [D34, D39]. The two readings are name changes at one address joined into one life, or split into two. I report that number, plus the counts by brand, format and calendar year. You make the call.
- Tests:
  - the D34 and D39 cases: a reissue within 12 months, a 13-month gap, a 2012 re-licensing pair, a missing issue date (opening from the first inspection) and an inspection before the issue date;
  - left truncation: a store first seen in 2007 enters neither survival model but stays in the calendar-year counts;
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

[D51] From 24 Dec 2026 the automated process makes every call in this table itself, marked “decided by the automated process, not human-reviewed”; QGIS review 8 becomes a desk check from the data and MassGIS imagery.

| # | When | What I hand you | What you decide | Size |
| --- | --- | --- | --- | --- |
| 1 | Done (23 Dec 2026) | This plan | Approved, with D39–D41 | — |
| 2 | After task 2 | Parse table for the 153 rows; brand alias file | Host, franchisee and gate parses look right | ~153 rows to skim |
| 3 | Deferred until after task 6 [D45] | Short locator checklist: what automated evidence can't settle | Dated manual checks | Count stated before it is built; the full 286-line checklist stays optional |
| 4 | After task 5 builds pairs | The 60-pair test set | Match, non-match or unsure: labeled first, then frozen | 60 pairs |
| 5 | Task 5 training | Active-learning batches of ~40 | Labels until 150–300 in all | 2–6 batches |
| 6 | After task 6 | The uncertain band only [D45]; high-confidence links that agree on house number and street are accepted automatically | Links in the uncertain band; every outlet decision [D18] | Count stated before it is built |
| 7 | With task 7 | Logan, 100 Legends and 300 Longwood worksheets | Massport map check (S06); host access; counter counts | 22 rows |
| 8 | After task 7, once you send your QGIS version | phase2\_outlets.gpkg in QGIS | Confirm or move each entrance; decide each shore-review outlet [D41] | One per included outlet |
| 9 | Task 9 | Coffee-first category mapping; 40-business audit | Approve the mapping; audit verdicts | 1 mapping + 40 |
| 10 | Task 10 | Store-life join sample, every proposed relocation, closure list | Join and relocation calls; the survival go or no-go | Sample + call |
| 11 | Task 11 | Blind audit [D45] | Verdicts on 20 accepted and 20 rejected links, stratified by brand and venue | 40 links |
| 12 | Gate | reports/02\_gate\_report.md | Tick the gate; tag `phase-2` | — |

Review 7 can start as soon as its worksheet exists. Review 4 must come before review 5, so the test set never sees the training labels. Every review states its line count before it is built [D45].

## 7. Open decisions

Settled at approval: D39, the “same business” rule, D40, D41, and the 60-pair test set (as proposed).

Still open:

1. **QGIS version.** You will send it before the first QGIS review (review 8).
2. **S23** (from Phase 1): GTFS pinned at reference date 2025-10-01. It is not needed until Phase 3.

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

## 10. Review log

Every review answer becomes a dated row in `config/overrides/license_parse.csv` (row overrides) or a rule change with a test; the plan logs decisions.

| Review | Date | Outcome |
| --- | --- | --- |
| 1 | 23 Dec 2026 | Plan approved with D39–D41. |
| 2 | 23 Dec 2026 | Unplaced labels: 992 and 996 hosts (CityPlace; Longwood Galleria, added to the Longwood case), 1001 location label, 1004 franchisee unless task 3 shows a place. Operator field (D43): Sodexo 2613, Hudson 1015. 985 American Airlines is a Logan terminal area. 2704 Cafe 73 is a café name, an outlet only if on the locator. The other 12 hosts and all franchisee labels accepted. Logan: security side only from explicit words (pre-security, ticketing, baggage claim, landside; airside for post-security), never from a gate code. Franchisee names masked in everything committed (D42). Address keys keep the street type and the ZIP. |
| 3 | 24 Dec 2026 | Answers: rows 983 and 1018 stay post-security (“Airside” is explicit; dated confirmations LP036–LP037); S16 town boundaries decide cross-border points (D44); no review 2 corrections. The filled checklist did not reach `field/review3_locator_checklist.csv` (still the blank version written 23 Dec 23:54), so no locator observation is imported yet. |
| 4 | 24 Dec 2026 | D45: review 3 deferred to a short post-matching checklist; auto-accept high-confidence links that agree on house number and street (threshold from the test set, precision ≥ 0.95); you review the uncertain band plus a 20+20 blind audit; line counts stated before each review is built. The labeled test-pair file did not reach `field/review4_test_pairs.csv` (still the blank version written 24 Dec 00:38), so the rule baseline is not scored yet. |
| 5 | 24 Dec 2026 | Batches 1 and 2 (90 training labels; drafted by the automated process, confirmed by you). Review rules for every review: **Logan**, match only when both records name the same gate or counter, non_match when they name different gates or terminals, unsure otherwise (license points at Logan are shared, so distance proves nothing); **far-apart**, a pair more than 75 m apart, same address or not, stays match only if both points sit on one S12 parcel with no third same-brand record on it, otherwise unsure. Batch 2: 15 drafts changed (13 matches and 2 non-matches became unsure). The frozen test labels were not changed. Results: the logistic regression ties the rule (F1 0.952), so it is dropped under D17; the D45 threshold cannot be set from this test set (all 12 agreeing test pairs are matches). |
| 5 (cont.) | 24 Dec 2026 | D46: rule-based auto-accept and auto-reject, Logan gate and terminal rules, review 6 drafted, the 40-link blind audit undrafted. D47: the far-apart rule corrected (nearest parcel within 30 m; a second counter only when two or more same-brand licenses share the parcel). Batch 2 relabeled under D47; test labels frozen; one retrain. |
| 6 | 24 Dec 2026 | D48 (campus and venue parcels; non_match within 75 m needs evidence of two stores) and D49 (D47 clarified: different parcels make only same-address pairs unsure). Batch 2's seven far-apart non_match pairs stay non_match. Model card: the kept model is statistically indistinguishable from the rule. Review 6 written with your exceptions; the blind audit (40 lines) built next. |
| 6 (written) | 24 Dec 2026 | `field/review6_uncertain_band.csv`: 194 lines written (70 match, 93 non_match, 31 unsure; drafts were 79, 110, 5), drafted by the automated process and confirmed by you. D48 campus and venue parcels: 12 far-apart matches became unsure and are queued in `field/short_locator_queue.csv` (Prudential 800 Boylston, Copley Place 100 Huntington, Northeastern 360-402 Huntington, UMass Boston). R6-096 (CityPlace, 1.04 ha) and R6-103 (1 Harbor St, 1.91 ha) do not qualify and stay match. D48 recheck of the 20 non_match drafts within 75 m: 5 stay non_match (two same-brand licenses), 3 become match, 12 unsure. D49: 2 far-apart lines (R6-129, R6-139) whose addresses agree once spelling is evened out became unsure; changed by the automated process after the confirmation, not yet checked by you. Batch 2 lines D48 would change (B2-13, 31, 35, 40) are flagged, not changed. Details: `reports/02_review6.md`. |
| 11 (built) | 24 Dec 2026 | Blind audit built early, at your request: `field/review11_blind_audit.csv`, 40 lines (20 auto-accepted, 20 auto-rejected, 10 per brand on each side, by venue), no decision or draft shown; answer key gitignored, SHA-256 884f1b0d…fdd787. |
| 6, 11 (answers) | 24 Dec 2026 | R6-129 and R6-139 accepted as unsure (consistent with B2-11 and B2-39). Batch 2 under D48: B2-13, B2-31, B2-35 and B2-40 relabeled unsure, **not retrained** (the model's only job, ordering review 6, is done; another evaluation on the same 40 test pairs would be fishing); both recorded in the model card. D50 address parser: 75 records and 47 pairs changed street (different to same), 27 pairs would now be auto-accepted by the rule, all of them already labeled (3 labeled unsure: R6-008, R6-059, R6-082; labels kept, D46); the auto-accept (195) and auto-reject (417) sets are unchanged, so the blind audit keeps its draw (key SHA-256 unchanged). The audit's distance column is removed at your request. Details: `reports/02_d50_address_parser.md`. |
| 11 (labels) | 24 Dec 2026 | D51 logged: the automated process makes every review and adjudication call from here on. Blind audit labels decided by the automated process in a separate chat without the answer key (not human-reviewed), entered via chat: 20 match, 20 non_match. Key opened afterwards: 40/40 agree with the rule (95% interval 91–100%); agreement with automated labels, not human ground truth. `reports/02_blind_audit.md`. |
| 7 (Logan pairs) | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). Each Logan record gets a terminal from its own words, else (Overture or OSM points only) the OSM terminal outline it falls in, else (licenses) its Terminal Road number where the named rows agree (200 = B). 108 pairs: 12 non_match (different terminals), 96 unsure (74 share a terminal that holds several counters of the brand; 22 lack a terminal on one side). `field/review7_logan_pairs.csv`. |
| 3, 7 (desk checks) | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). Store locators were not checked: the Starbucks terms bar automated access, and the Dunkin' terms could not be read. Public host and venue pages were used instead (Massport map feed, TD Garden, Boston Children's, Longwood Galleria, BIDMC, Northeastern, UMass Boston, Wentworth, Prudential Center, Marriott Copley Place, BU, MassArt, CityPlace listings). The short checklist (`field/short_locator_checklist.csv`, 12 lines): 7 match (Prudential, 110 Huntington, UMass Boston), 2 non_match (Northeastern's two Starbucks), 3 unsure (Northeastern's two Dunkin'). 22 per-outlet calls are in `config/overrides/outlet_calls.csv`. Case notes: `reports/02_case_logan.md`, `02_case_north_station.md`, `02_case_longwood.md`. |
| 9 (competitors) | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). The first coffee-first mapping (any Overture cafe) agreed with only 10 of 17 audited inclusions (17 of 18 exclusions). It was revised (D53), and a fresh 20+20 sample then gave 16 of 18 and 14 of 16 (6 unsure); no further tuning. Active coffee-first places: 283 in Boston, 211 within 4 km outside. `reports/02_competitors.md`. |
| 10 (store history) | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). 563 coffee-first licenses by name → 487 lives (split reading) and 464 (joined). D54: the 2022 bulk 'HE_NotReq' stamps are not evidence of operation. Real closures among lives with an observed opening: split 100, joined 87; the lower count, 87, is at least 50, so **go**. Brand closures are few (Dunkin' 13, Starbucks 10); the survival model rests mostly on other coffee-first stores. `reports/02_store_history.md`. |
| 12 (gate) | 24 Dec 2026 | Gate checked and tagged `phase-2` by the automated process under D51 (not human-reviewed): every included outlet (118) has a decision and a plausible entrance; matching P/R/F1 reported against the rule; survival go (87 real closures, lower reading); 884 of 884 records have a disposition. Open items for the user are listed in `reports/02_gate_report.md`. |
