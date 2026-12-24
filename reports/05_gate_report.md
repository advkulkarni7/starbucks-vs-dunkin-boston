# Phase 5 gate report: expansion, ML scoring, projections and field validation

Prepared 24 Dec 2026. Final run `r20261224T111623Z` (Phase 4 matrices rebuilt in `r20261224T111533Z`).

**Provenance [D51]:** the task plan, every modeling, labeling and analysis call, this gate's ticks and the `phase-5` tag were **decided by the automated process, not human-reviewed**. Walk times, gains, scores and model outputs are **modeled**; sales and growth are **projected** from stated assumptions; residents, jobs and store counts are **observed**. No site in Boston was visited: the field work is a **desk check** or was **dropped under its stop rule** (D63).

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| Candidate identities hold for every candidate | **Met** | gross = new + overlap and new = rival-only + neither + rival-unknown for all 10,404 brand × candidate × weight rows (`cand_gain`); the step stops if either fails. |
| Fixture pair math passes, and the Excel pair audit matches SQL | **Met** | `tests/test_pairs_fixture.py` (the Appendix eight-origin fixture: X+Y 310/125, X+Z 400/255, Y+Z 330/250) passes. Six audited pairs: Excel formulas recalculated by Excel itself (`reports/05_pair_audit.xlsx`) = DuckDB SQL = the optimizer's pandas union, to 1e-12 (`reports/05_crosscheck.md`). |
| Independent cross-check of one city total, one neighborhood, one outlet removal and the best pair | **Met** | SQL straight from `od_access`, outlets and weights: Dunkin' 10-minute reach 52.2765% (353,204.5 residents) = recorded metric; Dorchester 31.8065% = pandas path; removing the Dunkin' outlet that serves the most residents alone loses 12,998 residents by SQL difference, by the pandas path and by a third count of solo-served residents; both brands' best pairs are in the pair audit. |
| Each pick has a documented challenge and a field review | **Met (desk check)** | `reports/05_decision.md` (challenge, reversal, regret, jobs-concentration diagnostic, stop condition per brand) and `reports/05_field.md` (desk site review of 11 finalists plus 3 added at assembly). Both base-setting picks are put **on hold** by the desk review: each has a zoning question. |
| Each model kept or dropped by its register keep rule [D26]; every projection labeled with its assumptions | **Met** | Model register below; `reports/05_sales.md` and `reports/05_growth.md` list every assumption range beside the numbers. |

## Model register outcomes (D17, D26)

| Model | Keep rule | Result | Outcome |
| --- | --- | --- | --- |
| Survival, Cox | C-index ≥ 0.60 and beats Kaplan–Meier | C-index **0.645** vs KM 0.618; integrated Brier 0.0960 vs 0.0946 (slightly worse); PH test smallest p 0.237; 310 observed openings, 74 events | **Kept** (`models/survival/model_card.md`) |
| Survival, random survival forest | Must also beat Cox | C-index 0.609 | **Dropped** |
| Suitability, Dunkin' | Temporal AUC ≥ 0.60 and above jobs + residents | **0.670** vs 0.498 (28 test openings) | **Kept** |
| Suitability, Starbucks | same | **0.731** vs 0.730 (23 test openings), margin +0.001 | **Kept by the letter of the rule**; the card says its score adds nothing beyond jobs plus residents |
| Corridor types | Stable and readable clusters | k = 3 by silhouette (0.395); bootstrap ARI median **0.94**; types: mixed or quiet 766, commuter hub 311, medical 87 | **Kept** (`reports/05_corridors.md`) |
| Population, foot traffic | (Phase 4) | unchanged | Kept in Phase 4 |
| Sales (Huff), growth (Article 80) | Projections, no keep rule | labeled "projected", P10/P50/P90, assumptions listed | — |

## Answers

- **Core question 1 and Q4: where should each brand scout?** **No corridor is robust for either brand** (D27: top three in at least 63 of 90 runs under each resident baseline). The best Dunkin' corridors (Braves Field Way #1 and Harry Agganis Way #1, both at BU West) reach 38 and 39 of 90; the best Starbucks corridor (Northampton Street #2) 20 and 20. Under D31 and the plan's "fewer qualify, recommend fewer", **zero corridors are shortlisted and the reserve is empty**; the bar was not lowered after seeing the result (D66). What the grid does show:
  - the residents-only and jobs-only leaders do not overlap at all (H2), so a brand has to fix its strategy first;
  - at the base setting (10 minutes, 80 m/min, α 0.5, primary set, 2020 residents) the best single site is **Dunkin' K-0500828000 (Warren Avenue, South End)**: +10,385 residents and +12,209 jobs newly within 10 minutes (modeled), 6,108 of those residents near neither chain; and **Starbucks K-0801948000 (Washington Street, Newmarket)**: +13,297 residents and +17,832 jobs, nearly all near only Dunkin'.
  - Each is the top site in only 4 (Dunkin') and 6 (Starbucks) of 180 runs; worst regret 5.33 and 6.00 score points; eight single setting changes each move the top site.
- **Core question 2 and Q5: would opening an hour earlier close the same gap?** For Dunkin', opening its best outlet an hour earlier reaches **20,062** people (1,203,720 person-minutes) against **10,385** for the best new site over the same hour; for Starbucks, 14,773 (886,380) against 13,297 (797,820). Hours are a desk check from OSM tags (68 of 130 outlets parsed); unknown hours count as open, so the earlier-opening gain is a lower bound. Earlier hours close a time gap, never a distance gap.
- **Q6 and H4: which two sites work best together?** All 1,502,511 pairs per brand were enumerated (union of new origins first). Dunkin': best pair K-0500828000 + K-2100480000, **a tie with the naive top two** (3.403); greedy also 3.403; random pairs mean 0.611. Starbucks: best pair K-0801948000 + K-2101595000 at **4.353 against the naive pair's 2.500** (H4 supported); greedy 4.353. The projected-sales objective picks different pairs for both brands (see the sales caveat below); the commuter-detour objective picks a third (Dunkin' 23,286 residents, Starbucks 24,810).
- **Q7: what should be checked next?** Per pick: the zoning question (both picks **on hold**), the reversal list, and the field checklist (public entrance, frontage, crossings, posted hours, missed cafés, storefront availability, the last not observable at a desk). The stop condition is tabulated for the near-miss corridors; each fails only on "robust label".
- **H2 (corridor level): supported.** Corridor-score Spearman between α = 1 and α = 0 is 0.66 (Dunkin') and 0.48 (Starbucks), and the leading corridor flips for both.
- **H3 (wrong side of the tracks): not supported.** Of 492 candidates within 400 m of a rapid-transit entrance, 7 walk at least twice the straight line and 400 m more (e.g. Von Hillern Street across the Red Line and I-93 from JFK/UMass; Ipswich Street across the Mass Pike from Kenmore), but none is among a brand's top 50.
- **Longwood (timed):** of 4,356 residents, 4,356 are within 10 minutes of a door open (or of unknown hours) at 06:30 Tuesday with institutional counters, 4,337 without: institutional counters add **19** residents at 6:30 a.m. (upper bound).
- **Added question (2020 counts vs modeled current residents):** the shortlist is the same, empty, under both, and the near-miss run counts barely differ (38 vs 39). The Starbucks base-setting top site does change under modeled current residents (to K-0901710000, Ball Street), which is in its reversal list.
- **AI/ML questions:** survival (3- and 5-year, Cox), suitability (percentile and drivers), sales (P10/P50/P90), growth (2030) and corridor type are on every finalist card (`mart_candidate_card`, 9 cards, each field with its metric ID).

### Two caveats a reader must see

1. **Jobs concentration.** LODES places an employer's jobs at its reported block. One Allston block (BU West, `O-250250008071004`) holds 17,908 jobs, 2.7% of the city's, and 94% of the jobs within 10 minutes of the top projected-sales site (K-2100404000). Setting each of the three largest job blocks aside in turn moves the Dunkin' base pick in two of three cases and the Starbucks pick in none. Observed data are not changed; the diagnostic is in `05_decision.md`.
2. **Sales plausibility.** The Huff scenario has no outside option, so a site that becomes an origin's only coffee option within 20 minutes takes all of its occasions. Together with caveat 1, this puts the top projected Starbucks site at P50 $7.4M net new a year (P10 $5.2M, P90 $9.7M), about three times the derived $2.41M average it is calibrated to. Read the sales column as a ranking under stated assumptions, not as revenue. Break-even orders: insufficient inputs.

## Commands run

```powershell
conda activate coffee
python -m coffee audit --config config/boston.json --steps acquire --sources S31
python -m coffee baseline --config config/boston.json --steps matrix,metrics
python -m coffee scenarios --steps all
python -m pytest
ruff check .
```

`scenarios --steps all` runs candidates, survival, suitability, sales, corridors, optimize, growth, hours, field, assemble and checks. The environment gained `lifelines`, `scikit-survival`, `matplotlib` and `openpyxl` from conda-forge; the lock was re-exported. The pair audit opens the workbook in Excel through COM (`scripts/excel_recalc.ps1`, hidden, no window).

## Exact row counts

| Table | Rows |
| --- | ---: |
| cand_point (1,719 candidate, 17 shore review, 1 context) | 1,737 |
| cand_catchment (candidate × origin within 15 min) | 258,369 |
| cand_entrance | 32,077 |
| cand_gain (brand × candidate × weight) | 10,404 |
| cand_rank | 3,468 |
| pred_survival, pred_suitability (each) | 3,474 |
| proj_sales (top 200 per brand) | 400 |
| corridor_type | 1,164 |
| opt_runs (180 per brand) | 360 |
| opt_robust (corridors ever in a top three) | 107 |
| opt_pareto | 3,468 |
| proj_growth (origins with pipeline housing) | 319 |
| proj_growth_corridor | 20 |
| desk_hours / desk_earlier_opening | 130 / 50 |
| desk_site_review | 14 |
| mart_candidate_card | 9 |
| od_competitor / competitor_transit | 104,978 / 14,330 |
| transit_entrance (after D67) | 252 |

Tests: **260 passed**, 5 network tests deselected (`python -m pytest`); `ruff check .` clean; the franchisee mask grep finds nothing.

## Exceptions and fixes during the phase

- **D67, exit-only doors.** The H3 check showed a walk to `door-andrw-exitonly`. Following MBTA's pathways, 18 of 270 rapid-transit entrances cannot reach a platform. They are excluded; Phase 4's transit matrices and every Phase 5 step were rerun. The Phase 4 signature figure moves from 28.0% to 29.2% (Dunkin', 2 minutes); an erratum is in `reports/04_gate_report.md`. Picks, pairs and sales did not change.
- **Sales speed.** The first sales run took 0.11 s per draw (per-draw string comparisons) and was stopped about 30 minutes in. The loop was vectorized (0.035 s per draw); `project_reference` keeps the readable version and `tests/test_sales.py` pins them together (real data: largest relative difference 2e-15).
- **Growth on an empty robust set.** Growth first required robust corridors and failed when there were none; it now runs on the ten corridors per brand closest to the bar (D66).
- **Corridor features.** A segment with no foot-traffic prediction was zero-filled for clustering; it now takes the median and is flagged (never stored as zero).
- **Optimizer scope.** The first draft searched pairs among the top 60 only and lacked the Pareto frontier, the commuter objective and H2; all four were added before the run (5G).
- **D64** was cited in code before it was logged; it is now logged.
- No open entries in `audit_exceptions` (16 rows, all resolved).

## Checks not run, and why

- **Pedestrian counts (18 sessions)** and **price checks**: dropped under their stop rules (D63): they need a person in Boston, and the brands' menu prices sit on sites that bar automated access or whose terms could not be read. The foot-traffic predictions are frozen for any later count (SHA-256 `aa2041c4…`, in `05_field.md`).
- **Storefront availability**: not observable at a desk.
- **Coastal flood overlay (S35)**: not loaded; every card says "not checked".
- **Three-site optimization**: not needed; the plan allows at most two sites.
- **Break-even orders per day**: no sourced cost inputs.
- **Dunkin' dollars**: no franchise disclosure document (D38); Dunkin' sales are an index.

## Decisions taken in this phase

- D63: scope. D64: candidate and sales settings. D65: growth, and completed Article 80 housing as the housing-change desk check. D66: zero shortlist when nothing is robust; near-misses labeled; jobs-concentration diagnostic. D67: exit-only doors.

## Data lineage

1. S12 parcels, S13 zoning and the Phase 3 graph → `cand_point`, `cand_catchment`, `cand_entrance` → `cand_gain`, `cand_rank` (with `mart_origin_access` from Phase 4).
2. `fact_store_history` (Phase 2), S17 LODES by year, S11 OSM, S32/S34 and `transit_entrance` → `pred_survival`; the same environment features → `pred_suitability`.
3. `od_access`, `od_competitor`, `od_transit`, `door_transit`, ACS B08301 (S19), `pred_foot_traffic` and N06 (benchmark) → `proj_sales`.
4. `cand_*`, `pred_foot_traffic`, S24 entries, the competitor layer → `corridor_type`.
5. `cand_catchment`, `mart_origin_access`, `proj_sales`, `od_transit` → `opt_runs`, `opt_robust`, `opt_summary`, `opt_pareto`.
6. S31 Article 80 (acquired 24 Dec 2026, source date 4 Dec 2026, 1,000 projects), ACS B25010/B25002 → `proj_growth`, `proj_growth_corridor`.
7. OSM `opening_hours` tags via `bridge_outlet_evidence` → `desk_hours`, `desk_earlier_opening`.
8. All of the above → `desk_site_review`, `mart_candidate_card`, `reports/05_decision.md`; `reports/05_crosscheck.md` and `05_pair_audit.xlsx` check them.

## Open items for the user (none blocks the gate)

1. **No corridor is robust.** This is a finding, not a failure: the residents-versus-jobs weighting decides the site. If you would rather fix the strategy first (for example α = 1, residents only), the per-weighting leaders are in `05_decision.md`; choosing one is a new decision, not a re-reading of D27.
2. **Both base-setting picks have zoning questions** (Dunkin': multifamily residential, South End; Starbucks: Newmarket industrial). A zoning check is the next real-world step.
3. **The BU West jobs block** drives the jobs-weighted and sales leaders. A finer job placement (for example, campus buildings) would be a modeled redistribution and needs a decision.
4. **Same-system checks.** Every call was made by the automated process. The numbers are reproducible from the code and seed 20261223, but no person has reviewed them.
5. **Massport feed and locators**: unchanged from Phase 2 (see `02_gate_report.md`).

## Erratum (D69, D70, 24 Dec 2026, after the `phase-5` tag)

Decided by the automated process, not human-reviewed (D51). Asked for in the user's v1 review; full tables in
`reports/05_strategy.md`, the model cards and `reports/05_decision.md`.

**D70, keep rules with a margin** (beat the baseline in at least 80% of 4,000 paired bootstrap
resamples):

| Model | Point result | Ahead in resamples | Was | Now |
| --- | --- | ---: | --- | --- |
| Survival, Cox vs Kaplan–Meier | 0.645 vs 0.618 | 81.2% | kept | **kept** (only just) |
| Survival, forest vs Cox | 0.609 vs 0.645 | 16.8% | dropped | dropped |
| Suitability, Dunkin' | 0.670 vs 0.498 | 98.7% | kept | **kept** |
| Suitability, Starbucks | 0.731 vs 0.730 | 48.8% | kept by the letter of the rule | **tied, context only** |
| Corridor types (no baseline) | median ARI 0.94 | 90% of 50 refits stable | kept | **kept** |

Starbucks suitability scores stay on the evidence cards, labeled "tied, context only". No ranking,
pick, pair or projection used them, so nothing else moves.

**D69, post hoc per-strategy robustness.** D27's result is unchanged: no corridor reaches 63 of 90.
Rerun within each residents/jobs weighting (13 of that weighting's 18 runs under each resident
baseline), one corridor-strategy pair holds: Dunkin' at Braves Field Way under the mostly-jobs
weighting (13 and 13 of 18). Starbucks has none. With only the BU West job block (17,908 jobs) set
aside, Braves Field Way leaves every top three and no pair holds.

**D69, job-block concentration on every candidate.** 23 blocks hold at least half of some candidate's
10-minute jobs and at least 1,000 jobs (142,433 jobs, 21.8% of Boston's; 181 of 1,734 candidates).
With them set aside (placement unknown):
- the Dunkin' base pick stays first;
- the Starbucks base pick (K-0801948000) falls to rank 64, and Camden Street (K-0901063000) leads;
- the top projected-sales site (K-2100404000, BU West) falls to rank 173 of 200 for Dunkin' and 190
  for Starbucks (Spearman of the P50s 0.57 and 0.56);
- the full D27 grid still finds no robust corridor (best 21 and 14 of 90).

The tagged Phase 5 tables are unchanged: `opt_runs`, `opt_robust`, `proj_sales` and the prediction
tables were compared row by row after the optimizer was refactored. The new tables are
`opt_strategy_robust`, `opt_runs_set_aside`, `opt_robust_set_aside`, `diag_job_block`,
`diag_candidate_jobs`, `diag_rank_set_aside` and `proj_sales_set_aside`. Runs: `r20261224T202811Z`,
then a rerun of `strategy` that adds the single-block check.

## Erratum (D73, 24 Dec 2026): job-block plausibility becomes the main reading

Decided by the automated process, not human-reviewed (D51); asked for by the author. Each of the 23
flagged job blocks was tested against the non-residential floor area of its parcels (FY26
assessment, area-weighted): 7 have more than 10 jobs per 1,000 sq ft and are "likely administrative
geocoding", 14 are plausibly that dense, and 2 cannot be told (a built parcel without a recorded area).
The main ranking now sets aside only the 7; all blocks, and all 23 set aside, are sensitivity readings.

| | All blocks | **Main (D73)** | D73 at 6 per 1,000 sq ft | All 23 set aside |
| --- | --- | --- | --- | --- |
| Blocks set aside | 0 | 7 (44,142 jobs) | 9 | 23 |
| D27 best runs of 90, 2020 (Dunkin', Starbucks) | 38, 20 | 15, 24 | 15, 24 | 21, 14 |
| Robust corridors | 0, 0 | 0, 0 | 0, 0 | 0, 0 |
| Robust corridor-strategy pairs (post hoc) | 1 | 0 | 0 | 0 |
| Dunkin' pick | Warren Avenue | Warren Avenue | Warren Avenue | Warren Avenue |
| Starbucks pick | Washington Street, Newmarket | **Camden Street** | Camden Street | Camden Street |

**What changes:** the Starbucks main pick is Camden Street (K-0901063000), not Newmarket
(K-0801948000). 12,944 of Newmarket's 17,832 ten-minute jobs sit on one Roxbury block whose only
building has 184,032 sq ft of office floor area (70.3 jobs per 1,000 sq ft, about 14 sq ft per worker).
Without that block Newmarket ranks 69th.

Camden Street:
- ranks 12th with all blocks and first under every other reading;
- reaches +23,700 residents and +2,959 jobs;
- projected net new sales $1.3M–$2.3M a year (P10–P90);
- is top site in 22 of 180 runs;
- is on zoning hold: the parcel is multifamily residential.

Two consequences:
- The memo's "an hour earlier beats a new store" now holds for Dunkin' only. For Starbucks, Camden
  Street's 23,700 new residents exceed the 14,773 an hour-earlier opening reaches.
- The top projected-sales site (BU West) falls to rank 192 of 200 for Starbucks under the main
  reading.

D27's result is unchanged under every reading. New tables: `diag_job_place`, `opt_robust_readings`,
`opt_runs_readings`, `proj_sales_d73`, `proj_sales_d73_6` and `proj_sales_variants` (a cache keyed on
the blocks set aside and the all-blocks projection). Run `r20261224T214612Z`.
