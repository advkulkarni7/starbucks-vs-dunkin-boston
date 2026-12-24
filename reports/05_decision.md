# Phase 5J: the decision, per brand

Run `r20261224T214612Z`. **Every call here is decided by the automated process, not human-reviewed (D51).** Walk times, gains, scores and model outputs are **modeled**; sales are **projected** from stated assumptions (Starbucks in USD a year against a derived benchmark; Dunkin' as an index, D38); store counts are **observed**. No site was visited: the field review is a desk check (D63).

Population model kept: yes (it decides whether corridors robust only under modeled current residents can be eligible, D31). Model status under the D70 margin: Dunkin survival kept, suitability kept; Starbucks survival kept, suitability tied (context only).

## Dunkin' 

### Shortlisted corridors (D27, D31)

No corridor is robust under both resident baselines, so none is shortlisted.

Only 0 corridor(s) qualify, so 0 are recommended (the plan's limit: fewer corridors qualify → recommend fewer). The bar is not lowered after seeing the result (D66).

Closest to the robust bar, **not robust** (shown for scouting context only; none is recommended):

| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (modeled current) |
| --- | --- | --- | --- | ---: | ---: |
| Braves Field Way #1 | K-2100470000 | Braves Field Way | commuter hub | 38 of 90 | 39 of 90 |
| Harry Agganis Way #1 | K-2100404000 | Harry Agganis Way | mixed or quiet | 38 of 90 | 39 of 90 |
| Commonwealth Avenue Frontage Road Eastbound #4 | K-2101595000 | Commonwealth Avenue Frontage Road Eastbound | commuter hub | 14 of 90 | 10 of 90 |

Leader under each residents/jobs weighting (10 minutes, 80 m/min, primary set, 2020 residents; modeled): a brand that fixes its strategy first can read its site here.

| α (residents share) | Top site | Score | Top-3 corridors |
| ---: | --- | ---: | --- |
| 1.00 | K-1202530000 | 1.79 | Blue Hill Avenue #1; Stanwood Street #1; Waltham Street #1 |
| 0.75 | K-0500828000 | 1.62 | Warren Avenue #1; Milford Street #1; Waltham Street #1 |
| 0.50 | K-0500828000 | 1.70 | Warren Avenue #1; Alcorn Street #1; Commonwealth Avenue Frontage Road Eastbound #4 |
| 0.25 | K-2101595000 | 2.28 | Commonwealth Avenue Frontage Road Eastbound #4; Braves Field Way #1; Alcorn Street #1 |
| 0.00 | K-2100480000 | 2.87 | Alcorn Street #1; Braves Field Way #1; Commonwealth Avenue Frontage Road Eastbound #4 |

Jobs-concentration diagnostic (LODES places an employer's jobs at its reported block; observed data are not changed). Each of the three largest job blocks set aside in turn:

| Block origin | Neighborhood | Jobs | Share of city jobs | Base pick without it | Pick changes |
| --- | --- | ---: | ---: | --- | --- |
| O-250250203011008 | West End | 26,982 | 4.1% | K-2100407000 | yes |
| O-250250008071004 | Allston | 17,908 | 2.7% | K-0500828000 | no |
| O-250250810015012 | Longwood | 17,004 | 2.6% | K-2100407000 | yes |

The top projected-sales site K-2100404000 has 19,147 jobs within 10 minutes; 94% of them sit in one block (O-250250008071004), so its projection rests on where LODES placed one employer's jobs.

### Reserve

No reserve corridor qualifies.

### Rejection

K-0302600000: attractive as the crow flies (186,370 residents and jobs within 800 m) but fails a check: zoning question (Urban Plaza Open Space (OS-UP, Government Center/Markets)) (130,790 within a 10-minute walk, modeled).

### Baseline-sensitive corridors

None.

A housing change counts as confirmed when completed Article 80 housing approved since 2018 lies in the corridor's new reach (desk check from BPDA records, D65; see 05_growth.md).

### Best single site and best pair (base setting: 10 minutes, 80 m/min, alpha 0.5, primary set, 2020)

- Best single: K-0500828000 on Warren Avenue #1 (score 1.702, modeled).
- Best pair, access objective: K-0500828000, K-2100480000 (score 3.403); with distinct corridors: K-0500828000, K-2100480000 (3.403).
- Against the naive top two 3.403, greedy 3.403, random pairs mean 0.611 (P90 1.289). H4: the best pair ties the naive top two.
- Best pair, projected-net-sales objective: K-2100404000, K-0401850000 (P50 383.7 (index), projected; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo). The objectives disagree on the pair.
- Plausibility: the sales projection is a Huff scenario with no outside option, so a site that becomes an origin's only coffee option within 20 minutes takes all of its occasions, and LODES places some employers' jobs in one block (diagnostic above). The top projected sites therefore run far above the average existing store; read them as a ranking under stated assumptions, not as revenue.

### Earlier opening against a new store (D28; desk-check hours)

Earlier opening reaches 20,062 people (1,203,720 person-minutes, best outlet O-b24d4248ff0d39ef); the new store reaches 10,385 people (623,100 person-minutes) over the same hour. Earlier hours close a time gap, never a distance gap.

### Challenge: why the base-setting pick might be wrong

- Site K-0500828000 (Warren Avenue, Warren Avenue #1): top site in only 4 of 180 runs; 8 single setting changes each move the top site (below).
- Zoning (S13, desk check): Multifamily Residential (MFR, South End Neighborhood) (zoning question) → **hold** until the use is confirmed as allowed.
- Suitability percentile 15.256 (modeled, model kept; low means the site looks little like where the brand has opened) and 5-year survival 0.895 (modeled, Cox kept).
- Desk field review: 5 major-road crossings within 100 m; 2 coffee-first, 0 Dunkin', 0 Starbucks within 400 m; storefront availability not observable at a desk.
- Decision change from the desk review: hold (zoning question); both rankings are kept.

### Reversal (the one assumption that flips the pick)

Base-setting pick K-0500828000: top site in 4 of 180 runs; worst regret 5.329 (score points).

- limit_min = 5 (new top site K-0401115000)
- speed = 60 (new top site K-0500706000)
- alpha = 1.0 (new top site K-1202530000)
- venue_set = secondary_set (new top site K-2100470000)
- alpha = 0.25 (new top site K-2101595000)
- alpha = 0.0 (new top site K-2100480000)
- speed = 96 (new top site K-2100404000)
- limit_min = 15 (new top site K-1401063000)

### Field checklist (desk check now; a site visit would confirm)

- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).
- Crossings: major-road crossings within 100 m counted from the graph.
- Posted hours: OSM opening_hours tags (desk check), not the brands' locators (D52).
- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.
- Storefront availability signs: not observable at a desk; this stays unverified.

### Stop condition

Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers it, or its robust label fails after corrections.

| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Braves Field Way #1 | K-2100470000 | not robust | no | no | no | yes | yes |
| Harry Agganis Way #1 | K-2100404000 | not robust | no | no | no | yes | yes |
| Commonwealth Avenue Frontage Road Eastbound #4 | K-2101595000 | not robust | no | no | no | yes | yes |

"Missed store covers it" uses the uncertain-inventory check: the new reach left if every plausible unresolved outlet of the brand were real. Under half the new reach left → drop.

## Starbucks

### Shortlisted corridors (D27, D31)

No corridor is robust under both resident baselines, so none is shortlisted.

Only 0 corridor(s) qualify, so 0 are recommended (the plan's limit: fewer corridors qualify → recommend fewer). The bar is not lowered after seeing the result (D66).

Closest to the robust bar, **not robust** (shown for scouting context only; none is recommended):

| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (modeled current) |
| --- | --- | --- | --- | ---: | ---: |
| Northampton Street #2 | K-0800900020 | Northampton Street | medical | 20 of 90 | 20 of 90 |
| Washington Street #2 | K-0801948000 | Washington Street | medical | 18 of 90 | 19 of 90 |
| Ball Street #1 | K-0901710000 | Ball Street | commuter hub | 14 of 90 | 14 of 90 |

Leader under each residents/jobs weighting (10 minutes, 80 m/min, primary set, 2020 residents; modeled): a brand that fixes its strategy first can read its site here.

| α (residents share) | Top site | Score | Top-3 corridors |
| ---: | --- | ---: | --- |
| 1.00 | K-0901063000 | 3.51 | Camden Street #1; Tremont Street #5; Northampton Street #1 |
| 0.75 | K-0901063000 | 2.74 | Camden Street #1; Columbus Avenue #3; Gainsborough Street #1 |
| 0.50 | K-0801948000 | 2.35 | Washington Street #2; Ball Street #1; Newcomb Street #1 |
| 0.25 | K-0801948000 | 2.54 | Washington Street #2; Commonwealth Avenue Frontage Road Eastbound #4; Alcorn Street #1 |
| 0.00 | K-2101595000 | 3.00 | Commonwealth Avenue Frontage Road Eastbound #4; Alcorn Street #1; Braves Field Way #1 |

Jobs-concentration diagnostic (LODES places an employer's jobs at its reported block; observed data are not changed). Each of the three largest job blocks set aside in turn:

| Block origin | Neighborhood | Jobs | Share of city jobs | Base pick without it | Pick changes |
| --- | --- | ---: | ---: | --- | --- |
| O-250250203011008 | West End | 26,982 | 4.1% | K-0801948000 | no |
| O-250250008071004 | Allston | 17,908 | 2.7% | K-0801948000 | no |
| O-250250810015012 | Longwood | 17,004 | 2.6% | K-0801948000 | no |

The top projected-sales site K-2100404000 has 19,147 jobs within 10 minutes; 94% of them sit in one block (O-250250008071004), so its projection rests on where LODES placed one employer's jobs.

### Reserve

No reserve corridor qualifies.

### Rejection

K-0302600000: attractive as the crow flies (186,370 residents and jobs within 800 m) but fails a check: zoning question (Urban Plaza Open Space (OS-UP, Government Center/Markets)) (130,790 within a 10-minute walk, modeled).

### Baseline-sensitive corridors

None.

A housing change counts as confirmed when completed Article 80 housing approved since 2018 lies in the corridor's new reach (desk check from BPDA records, D65; see 05_growth.md).

### Best single site and best pair (base setting: 10 minutes, 80 m/min, alpha 0.5, primary set, 2020)

- Best single: K-0801948000 on Washington Street #2 (score 2.347, modeled).
- Best pair, access objective: K-0801948000, K-2101595000 (score 4.353); with distinct corridors: K-0801948000, K-2101595000 (4.353).
- Against the naive top two 2.500, greedy 4.353, random pairs mean 1.099 (P90 1.960). H4: the best pair beats the naive top two by 1.853 points.
- Best pair, projected-net-sales objective: K-2100404000, K-0800990000 (P50 $13,365,781, projected; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo). The objectives disagree on the pair.
- Plausibility: the sales projection is a Huff scenario with no outside option, so a site that becomes an origin's only coffee option within 20 minutes takes all of its occasions, and LODES places some employers' jobs in one block (diagnostic above). The top projected sites therefore run far above the average existing store; read them as a ranking under stated assumptions, not as revenue.

### Earlier opening against a new store (D28; desk-check hours)

Earlier opening reaches 14,773 people (886,380 person-minutes, best outlet O-8f4ec3adb8bfc1b9); the new store reaches 13,297 people (797,820 person-minutes) over the same hour. Earlier hours close a time gap, never a distance gap.

### Challenge: why the base-setting pick might be wrong

- Site K-0801948000 (Washington Street, Washington Street #2): top site in only 6 of 180 runs; 8 single setting changes each move the top site (below).
- Zoning (S13, desk check): Industrial (NEWMARKET IDA, Roxbury Neighborhood) (zoning question) → **hold** until the use is confirmed as allowed.
- Suitability percentile 30.340 (modeled, model tied, context only; low means the site looks little like where the brand has opened) and 5-year survival 0.869 (modeled, Cox kept).
- Desk field review: 2 major-road crossings within 100 m; 0 coffee-first, 0 Dunkin', 0 Starbucks within 400 m; storefront availability not observable at a desk.
- Decision change from the desk review: hold (zoning question); both rankings are kept.

### Reversal (the one assumption that flips the pick)

Base-setting pick K-0801948000: top site in 6 of 180 runs; worst regret 6.000 (score points).

- limit_min = 5 (new top site K-0304599000)
- speed = 60 (new top site K-0402246000)
- alpha = 1.0 (new top site K-0901063000)
- alpha = 0.75 (new top site K-0901063000)
- alpha = 0.0 (new top site K-2101595000)
- speed = 96 (new top site K-0901150000)
- limit_min = 15 (new top site K-0901710000)
- resident_baseline = pop_now (new top site K-0901710000)

### Field checklist (desk check now; a site visit would confirm)

- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).
- Crossings: major-road crossings within 100 m counted from the graph.
- Posted hours: OSM opening_hours tags (desk check), not the brands' locators (D52).
- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.
- Storefront availability signs: not observable at a desk; this stays unverified.

### Stop condition

Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers it, or its robust label fails after corrections.

| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Northampton Street #2 | K-0800900020 | not robust | no | no | no | yes | yes |
| Washington Street #2 | K-0801948000 | not robust | no | no | no | yes | yes |
| Ball Street #1 | K-0901710000 | not robust | no | no | no | yes | yes |

"Missed store covers it" uses the uncertain-inventory check: the new reach left if every plausible unresolved outlet of the brand were real. Under half the new reach left → drop.

## Main reading (D73) and post hoc readings (D69)

**Main reading (D73):** only the flagged job blocks whose non-residential floor area makes the density implausible ("likely administrative geocoding") are set aside; all blocks, and all flagged blocks set aside, are sensitivity readings. The per-strategy rerun is labeled **post hoc** and fills no shortlist slot. Full tables in `05_strategy.md`.

| Brand | Main pick (D73) | All-blocks pick's rank under D73 | Robust within one weighting: all blocks | Main (D73) | All flagged set aside | All-blocks pick's rank, all flagged set aside |
| --- | --- | ---: | --- | --- | --- | ---: |
| Dunkin | K-0500828000 (Warren Avenue #1) | 1 | Braves Field Way #1 (mostly jobs, alpha 0.25) | none | none | 1 |
| Starbucks | K-0901063000 (Camden Street #1) | 69 | none | none | none | 64 |

Flagged job blocks: 23 (142,433 jobs, observed).

## H3: wrong side of the tracks

Candidates within 400 m (straight line) of a rapid-transit entrance: 492 (0 with no stored walk to it). Walking to that same entrance (modeled, 80 m/min) is at least twice the straight line and 400 m longer for 7; promising sites (top 50 of a brand) among them: none → H3 **not supported**.

| Candidate | Street | Entrance | Straight line (m) | Walk (m, modeled) | Extra (m) | Promising |
| --- | --- | --- | ---: | ---: | ---: | --- |
| K-1605018010 | Patterson Street | S-door-cedgr-hillsdale | 333 | 1,538 | 1,206 | no |
| K-0702737000 | Von Hillern Street | S-door-jfk-columbia | 181 | 1,321 | 1,140 | no |
| K-0702849000 | Von Hillern Street | S-door-jfk-columbia | 363 | 1,234 | 871 | no |
| K-1604909000 | Dorchester Avenue | S-door-cedgr-hillsdale | 393 | 1,087 | 693 | no |
| K-0103711006 | Chelsea Street | S-door-wimnl-benning | 356 | 1,007 | 651 | no |
| K-0703431004 | Washburn Street | S-door-andrw-exitonly | 254 | 825 | 571 | no |
| K-0504200010 | Ipswich Street | S-door-kencl-commonwealth | 252 | 761 | 509 | no |
| K-0400153000 | Dartmouth Street | S-door-bbsta-busways | 324 | 721 | 397 | no |

## Evidence cards

`mart_candidate_card` holds 10 cards; every field names its metric (columns starting `m_`).
