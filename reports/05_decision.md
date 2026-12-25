# Decision, by brand

Run `r20261225T041616Z`. **Every call here is decided by the automated process, not human-reviewed.** Walk times, scores and model outputs are **modeled**. Sales are **projected**: Starbucks in dollars a year against an average store derived from its annual report, Dunkin' as an index. Store counts are **observed**. No site was visited: the site review is a desk check.

The population model was kept, so current residents (modeled) count alongside the 2020 census when deciding which corridors are eligible. Model status: Dunkin' survival kept, suitability kept. Starbucks survival kept, suitability tied (context only).

## Dunkin' 

### Shortlisted corridors

No corridor makes the top three in 63 of 90 runs under both resident counts, so none is shortlisted.

No corridor qualifies, so none is recommended. The bar was not lowered after seeing the result.

The closest corridors, **not consistent enough to recommend** (context only):

| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (current residents, modeled) |
| --- | --- | --- | --- | ---: | ---: |
| Braves Field Way #1 | Braves Field Way #1, site 1 of 2 | Braves Field Way | commuter hub | 38 of 90 | 39 of 90 |
| Harry Agganis Way #1 | Harry Agganis Way #1 | Harry Agganis Way | mixed or quiet | 38 of 90 | 39 of 90 |
| Commonwealth Avenue Frontage Road Eastbound #4 | Commonwealth Avenue Frontage Road Eastbound #4 | Commonwealth Avenue Frontage Road Eastbound | commuter hub | 14 of 90 | 10 of 90 |

The leader under each weighting of residents against jobs (10 minutes, 80 m/min, street stores, 2020 residents, modeled). A brand that chooses its strategy first can read its site here.

| Residents' share of the weight | Top site | Score | Top-3 corridors |
| ---: | --- | ---: | --- |
| 1.00 | Blue Hill Avenue #1, site 3 of 3 | 1.79 | Blue Hill Avenue #1; Stanwood Street #1; Waltham Street #1 |
| 0.75 | Warren Avenue #1, site 2 of 2 | 1.62 | Warren Avenue #1; Milford Street #1; Waltham Street #1 |
| 0.50 | Warren Avenue #1, site 2 of 2 | 1.70 | Warren Avenue #1; Alcorn Street #1; Commonwealth Avenue Frontage Road Eastbound #4 |
| 0.25 | Commonwealth Avenue Frontage Road Eastbound #4 | 2.28 | Commonwealth Avenue Frontage Road Eastbound #4; Braves Field Way #1; Alcorn Street #1 |
| 0.00 | Alcorn Street #1 | 2.87 | Alcorn Street #1; Braves Field Way #1; Commonwealth Avenue Frontage Road Eastbound #4 |

Job concentration check. Census job data (LODES) sometimes place an employer's jobs at one address, so each of the three largest job blocks is left out in turn (the data themselves are not changed):

| Block | Neighborhood | Jobs | Share of city jobs | Pick without it | Pick changes |
| --- | --- | ---: | ---: | --- | --- |
| O-250250203011008 | West End | 26,982 | 4.1% | Braves Field Way #1, site 2 of 2 | yes |
| O-250250008071004 | Allston | 17,908 | 2.7% | Warren Avenue #1, site 2 of 2 | no |
| O-250250810015012 | Longwood | 17,004 | 2.6% | Braves Field Way #1, site 2 of 2 | yes |

The top projected-sales site, Massachusetts Avenue #2, site 1 of 6, has 16,415 jobs within 10 minutes; 50% of them sit in one block (O-250250801001023), so its projection rests on where the census job data placed one employer's jobs.

### Reserve

No reserve corridor qualifies.

### Rejection

Cambridge Street #1, site 2 of 2: attractive as the crow flies (186,370 residents and jobs within 800 m) but fails a check: zoning question (Urban Plaza Open Space (OS-UP, Government Center/Markets)) (130,790 within a 10-minute walk, modeled).

### Baseline-sensitive corridors

None.

A housing change counts as confirmed when completed housing from the city's large-project development pipeline, approved since 2018, lies in the corridor's new reach (a desk check of city records; see 05_growth.md).

### Best single site and best pair (10 minutes, 80 m/min, residents and jobs weighted equally, street stores, 2020 residents)

- Best single: Warren Avenue #1, site 2 of 2 on Warren Avenue #1 (score 1.702, modeled).
- Best pair, access objective: Warren Avenue #1, site 2 of 2, Alcorn Street #1 (score 3.403); with distinct corridors: Warren Avenue #1, site 2 of 2, Alcorn Street #1 (3.403).
- Against the two top single sites 3.403, greedy 3.403, random pairs mean 0.611 (90th percentile 1.289). H4: the best pair ties the naive top two.
- Best pair, projected-net-sales objective: Harry Agganis Way #1, Massachusetts Avenue #2, site 1 of 6 (middle projection 409.2 (index), projected; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo). The objectives disagree on the pair.
- Plausibility: the sales projection assumes both brands are equally liked and stores have no size limit, and the census job data place some employers' jobs in one block (diagnostic above). The top projected sites therefore run above the average existing store. These figures compare sites with one another; they are not revenue forecasts.

### Opening earlier against a new store (store hours from a desk check)

Earlier opening reaches 20,062 people (1,203,720 person-minutes, best outlet O-b24d4248ff0d39ef); the new store reaches 10,385 people (623,100 person-minutes) over the same hour. Earlier hours close a time gap, never a distance gap.

### Challenge: why the pick with all jobs counted might be wrong

- Warren Avenue #1, site 2 of 2 (Warren Avenue): top site in only 4 of 180 runs; 8 single setting changes each move the top site (below).
- Zoning (city zoning map, desk check): Multifamily Residential (MFR, South End Neighborhood) (zoning question) → **hold** until the use is confirmed as allowed.
- Suitability percentile 15.256 (modeled, model kept; low means the site looks little like where the brand has opened) and 5-year survival 0.895 (modeled, Cox kept).
- Desk field review: 5 major-road crossings within 100 m; 2 coffee-first, 0 Dunkin', 0 Starbucks within 400 m; storefront availability not observable at a desk.
- Decision change from the desk review: hold (zoning question); both rankings are kept.

### Reversal (the one assumption that flips the pick)

The pick with all jobs counted, Warren Avenue #1, site 2 of 2: top site in 4 of 180 runs; worst regret 5.329 (score points).

- limit_min = 5 (new top site Stuart Street #1)
- speed = 60 (new top site Chandler Street #1)
- alpha = 1.0 (new top site Blue Hill Avenue #1, site 3 of 3)
- venue_set = secondary_set (new top site Braves Field Way #1, site 1 of 2)
- alpha = 0.25 (new top site Commonwealth Avenue Frontage Road Eastbound #4)
- alpha = 0.0 (new top site Alcorn Street #1)
- speed = 96 (new top site Harry Agganis Way #1)
- limit_min = 15 (new top site Washington Street #5, site 4 of 10)

### Field checklist (desk check now; a site visit would confirm)

- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).
- Crossings: major-road crossings within 100 m counted from the graph.
- Posted hours: OpenStreetMap opening_hours tags (desk check), not the brands' store locators.
- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.
- Storefront availability signs: not observable at a desk; this stays unverified.

### Stop condition

Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers it, or its robust label fails after corrections.

| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Braves Field Way #1 | Braves Field Way #1, site 1 of 2 | not robust | no | no | no | yes | yes |
| Harry Agganis Way #1 | Harry Agganis Way #1 | not robust | no | no | no | yes | yes |
| Commonwealth Avenue Frontage Road Eastbound #4 | Commonwealth Avenue Frontage Road Eastbound #4 | not robust | no | no | no | yes | yes |

"Missed store covers it" uses the uncertain-inventory check: the new reach left if every plausible unresolved outlet of the brand were real. Under half the new reach left → drop.

## Starbucks

### Shortlisted corridors

No corridor makes the top three in 63 of 90 runs under both resident counts, so none is shortlisted.

No corridor qualifies, so none is recommended. The bar was not lowered after seeing the result.

The closest corridors, **not consistent enough to recommend** (context only):

| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (current residents, modeled) |
| --- | --- | --- | --- | ---: | ---: |
| Northampton Street #2 | Northampton Street #2, site 4 of 4 | Northampton Street | medical | 20 of 90 | 20 of 90 |
| Washington Street #2 | Washington Street #2, site 4 of 8 | Washington Street | medical | 18 of 90 | 19 of 90 |
| Ball Street #1 | Ball Street #1 | Ball Street | commuter hub | 14 of 90 | 14 of 90 |

The leader under each weighting of residents against jobs (10 minutes, 80 m/min, street stores, 2020 residents, modeled). A brand that chooses its strategy first can read its site here.

| Residents' share of the weight | Top site | Score | Top-3 corridors |
| ---: | --- | ---: | --- |
| 1.00 | Camden Street #1, site 1 of 2 | 3.51 | Camden Street #1; Tremont Street #5; Northampton Street #1 |
| 0.75 | Camden Street #1, site 1 of 2 | 2.74 | Camden Street #1; Columbus Avenue #3; Gainsborough Street #1 |
| 0.50 | Washington Street #2, site 4 of 8 | 2.35 | Washington Street #2; Ball Street #1; Newcomb Street #1 |
| 0.25 | Washington Street #2, site 4 of 8 | 2.54 | Washington Street #2; Commonwealth Avenue Frontage Road Eastbound #4; Alcorn Street #1 |
| 0.00 | Commonwealth Avenue Frontage Road Eastbound #4 | 3.00 | Commonwealth Avenue Frontage Road Eastbound #4; Alcorn Street #1; Braves Field Way #1 |

Job concentration check. Census job data (LODES) sometimes place an employer's jobs at one address, so each of the three largest job blocks is left out in turn (the data themselves are not changed):

| Block | Neighborhood | Jobs | Share of city jobs | Pick without it | Pick changes |
| --- | --- | ---: | ---: | --- | --- |
| O-250250203011008 | West End | 26,982 | 4.1% | Washington Street #2, site 4 of 8 | no |
| O-250250008071004 | Allston | 17,908 | 2.7% | Washington Street #2, site 4 of 8 | no |
| O-250250810015012 | Longwood | 17,004 | 2.6% | Washington Street #2, site 4 of 8 | no |

The top projected-sales site, Massachusetts Avenue #2, site 1 of 6, has 16,415 jobs within 10 minutes; 50% of them sit in one block (O-250250801001023), so its projection rests on where the census job data placed one employer's jobs.

### Reserve

No reserve corridor qualifies.

### Rejection

Cambridge Street #1, site 2 of 2: attractive as the crow flies (186,370 residents and jobs within 800 m) but fails a check: zoning question (Urban Plaza Open Space (OS-UP, Government Center/Markets)) (130,790 within a 10-minute walk, modeled).

### Baseline-sensitive corridors

None.

A housing change counts as confirmed when completed housing from the city's large-project development pipeline, approved since 2018, lies in the corridor's new reach (a desk check of city records; see 05_growth.md).

### Best single site and best pair (10 minutes, 80 m/min, residents and jobs weighted equally, street stores, 2020 residents)

- Best single: Washington Street #2, site 4 of 8 on Washington Street #2 (score 2.347, modeled).
- Best pair, access objective: Washington Street #2, site 4 of 8, Commonwealth Avenue Frontage Road Eastbound #4 (score 4.353); with distinct corridors: Washington Street #2, site 4 of 8, Commonwealth Avenue Frontage Road Eastbound #4 (4.353).
- Against the two top single sites 2.500, greedy 4.353, random pairs mean 1.099 (90th percentile 1.960). H4: the best pair beats the naive top two by 1.853 points.
- Best pair, projected-net-sales objective: Harry Agganis Way #1, Massachusetts Avenue #2, site 1 of 6 (middle projection $10,623,620, projected; second site discounted by its catchment overlap (approximation); only the 200 candidates carried into the sales Monte Carlo). The objectives disagree on the pair.
- Plausibility: the sales projection assumes both brands are equally liked and stores have no size limit, and the census job data place some employers' jobs in one block (diagnostic above). The top projected sites therefore run above the average existing store. These figures compare sites with one another; they are not revenue forecasts.

### Opening earlier against a new store (store hours from a desk check)

Earlier opening reaches 14,773 people (886,380 person-minutes, best outlet O-8f4ec3adb8bfc1b9); the new store reaches 13,297 people (797,820 person-minutes) over the same hour. Earlier hours close a time gap, never a distance gap.

### Challenge: why the pick with all jobs counted might be wrong

- Washington Street #2, site 4 of 8 (Washington Street): top site in only 6 of 180 runs; 8 single setting changes each move the top site (below).
- Zoning (city zoning map, desk check): Industrial (NEWMARKET IDA, Roxbury Neighborhood) (zoning question) → **hold** until the use is confirmed as allowed.
- Suitability percentile 30.340 (modeled, model tied, context only; low means the site looks little like where the brand has opened) and 5-year survival 0.869 (modeled, Cox kept).
- Desk field review: 2 major-road crossings within 100 m; 0 coffee-first, 0 Dunkin', 0 Starbucks within 400 m; storefront availability not observable at a desk.
- Decision change from the desk review: hold (zoning question); both rankings are kept.

### Reversal (the one assumption that flips the pick)

The pick with all jobs counted, Washington Street #2, site 4 of 8: top site in 6 of 180 runs; worst regret 6.000 (score points).

- limit_min = 5 (new top site Arch Street #1, site 1 of 2)
- speed = 60 (new top site Gainsborough Street #1, site 2 of 2)
- alpha = 1.0 (new top site Camden Street #1, site 1 of 2)
- alpha = 0.75 (new top site Camden Street #1, site 1 of 2)
- alpha = 0.0 (new top site Commonwealth Avenue Frontage Road Eastbound #4)
- speed = 96 (new top site Shawmut Avenue #3, site 2 of 2)
- limit_min = 15 (new top site Ball Street #1)
- resident_baseline = pop_now (new top site Ball Street #1)

### Field checklist (desk check now; a site visit would confirm)

- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).
- Crossings: major-road crossings within 100 m counted from the graph.
- Posted hours: OpenStreetMap opening_hours tags (desk check), not the brands' store locators.
- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.
- Storefront availability signs: not observable at a desk; this stays unverified.

### Stop condition

Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers it, or its robust label fails after corrections.

| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Northampton Street #2 | Northampton Street #2, site 4 of 4 | not robust | no | no | no | yes | yes |
| Washington Street #2 | Washington Street #2, site 4 of 8 | not robust | no | no | no | yes | yes |
| Ball Street #1 | Ball Street #1 | not robust | no | no | no | yes | yes |

"Missed store covers it" uses the uncertain-inventory check: the new reach left if every plausible unresolved outlet of the brand were real. Under half the new reach left → drop.

## Default job data, and checks within one weighting

**Default job data:** only the flagged job blocks whose non-residential floor space makes the density implausible (likely payroll addresses) are left out. All jobs counted, and every flagged block left out, are shown as checks. The rerun within one weighting was added after the main analysis and fills no shortlist slot. Full tables in `05_strategy.md`.

| Brand | Default pick | Rank of the all-jobs pick, default data | Consistent within one weighting: all jobs | Default data | Every flagged block left out | Rank of the all-jobs pick, every flagged block left out |
| --- | --- | ---: | --- | --- | --- | ---: |
| Dunkin | Warren Avenue #1, site 2 of 2 | 1 | Braves Field Way #1 (mostly jobs, alpha 0.25) | none | none | 1 |
| Starbucks | Camden Street #1, site 1 of 2 | 69 | none | none | none | 64 |

Flagged job blocks: 23 (142,433 jobs, observed).

## Wrong side of the tracks (hypothesis H3)

Candidates within 400 m (straight line) of a rapid-transit entrance: 492 (0 with no stored walk to it). Walking to that same entrance (modeled, 80 m/min) is at least twice the straight line and 400 m longer for 7; promising sites (top 50 of a brand) among them: none → H3 **not supported**.

| Candidate | Street | Entrance | Straight line (m) | Walk (m, modeled) | Extra (m) | Promising |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Patterson Street #1 | Patterson Street | S-door-cedgr-hillsdale | 333 | 1,538 | 1,206 | no |
| Von Hillern Street #1, site 2 of 2 | Von Hillern Street | S-door-jfk-columbia | 181 | 1,321 | 1,140 | no |
| Von Hillern Street #1, site 1 of 2 | Von Hillern Street | S-door-jfk-columbia | 363 | 1,234 | 871 | no |
| Dorchester Avenue #8, site 1 of 4 | Dorchester Avenue | S-door-cedgr-hillsdale | 393 | 1,087 | 693 | no |
| Chelsea Street #5, site 2 of 3 | Chelsea Street | S-door-wimnl-benning | 356 | 1,007 | 651 | no |
| Washburn Street #1, site 1 of 2 | Washburn Street | S-door-andrw-exitonly | 254 | 825 | 571 | no |
| Ipswich Street #1, site 1 of 4 | Ipswich Street | S-door-kencl-commonwealth | 252 | 761 | 509 | no |
| Dartmouth Street #1, site 2 of 2 | Dartmouth Street | S-door-bbsta-busways | 324 | 721 | 397 | no |

## Site summaries

The warehouse table `mart_candidate_card` holds 12 site summaries, and every field names its metric (columns starting `m_`).
