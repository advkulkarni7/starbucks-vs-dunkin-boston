# Starbucks vs Dunkin’: Boston AI/ML location intelligence plan

Dec 23, 2026 · @Advait Kulkarni

## Project charter

The project recommends where Dunkin’ and Starbucks should each open up to two new Boston locations, and whether opening an existing store an hour earlier would do the same job.

- Working title: Boston’s Morning Coffee Run.
- Type: independent AI/ML portfolio case study with data-analytics projections. Neither chain commissioned it.
- Readers: a retail real-estate director (the case) and hiring managers (the portfolio).

### The decision

- For each brand: where would a new location reach the most people who currently lack a convenient walk?
- Would opening an existing store an hour earlier close the same gap?
- Limits: each brand investigates 3 corridors and opens at most 2 new locations.

### What the director receives per brand

- 3 corridors to visit, 1 conditional reserve and 1 documented rejection. Fewer corridors if the evidence supports fewer.
- A best single site and a best pair, under an access objective and a projected-sales objective.
- An earlier-opening verdict for the top gap.
- For every pick: predicted foot traffic, 5-year survival probability, suitability, projected sales range and the finding most likely to reverse it.

### v1 is done when

- Every question in the Questions section has an answer backed by a reproducible output.
- A reviewer can see what was counted, compare both brands on one basis and inspect a real route.
- A reviewer can choose sites, see the overlap cost and see what could overturn each pick.
- Every model meets its keep rule in the model register (ML standards), or is reported as dropped. [D26]
- Every public number traces to a metric ID, a SQL or Python output and a dated source.

### Honesty rules

- Observed, modeled and projected numbers carry those labels everywhere.
- Projections are ranges (P10, P50, P90), never single numbers.
- Sales are projected from stated assumptions, never presented as predicted from sales data.
- Unknowns become bounds, never zeros. A missing observation is never drawn as zero.
- Both brands get the same rules, walking graph, origins and candidate set.
- No personal data, owner names or bulk copies of proprietary locators, ratings or menus.

## Decisions log

82 decisions are fixed: D01–D43 on 23 Dec 2026 (D01–D18 during planning, D19–D33 after the plan review, D34–D38 at the Phase 1 gate, D39–D41 at the Phase 2 plan approval, D42–D43 at Phase 2 review 2), D44–D79 on 24 Dec 2026 (reviews 3 to 6, D51 to D68; the v1 review, D69 to D74; the Tableau dashboard and its review, D75 to D78; the public writing pass, D79) and D80–D82 on 25 Dec 2026 (live links and the video). To change one, add a new row with the reason; never edit an old row. Text changed by D19–D82 carries its decision ID in square brackets, for example [D19].

| ID | Decision | Reason |
| --- | --- | --- |
| D01 | Progress is phase-gated: a phase starts only when the previous gate passes. No calendar. | Quality over dates |
| D02 | Phases 1–6 are the core (v1). Phase 7 holds extensions. | Ship a complete v1 first |
| D03 | 2020 Census counts stay the primary resident baseline; modeled current residents run alongside. | Official counts are reproducible; modeled counts fix their age |
| D04 | An ML population model estimates current residents. The simple dasymetric method is its baseline and fallback. | Learns people per unit by building type |
| D05 | A store-matching model ranks candidate record links; every link is still reviewed by hand. | Faster, measurable inventory with no silent merges |
| D06 | A foot-traffic model is trained on real pedestrian counts and station entries. | Foot traffic must rest on observed counts |
| D07 | Store success means survival, measured from license and inspection history. | The only public outcome label for store performance |
| D08 | A suitability model uses positive-unlabeled learning, survival weights and a temporal holdout. It never uses own-brand distance or density as a feature. | Stops it from recommending copies of existing clusters |
| D09 | Sales are a Huff-model projection with Monte Carlo ranges, sanity-checked against public brand benchmarks. | No sales data exists |
| D10 | A growth projection uses Article 80 housing in the pipeline. | Shows which corridors strengthen over time |
| D11 | Corridors are clustered into named types. | Lets a director compare like with like |
| D12 | Tableau Public is the v1 dashboard. A React/MapLibre route explorer moves to Phase 7. | Standard analyst tool with a free public link |
| D13 | Opening hours are collected by hand only for outlets that can change a result. | Hours are manual; most outlets cannot change the answer |
| D14 | Field counts and price checks are core work in Phase 5. | They validate the foot-traffic model and feed the sales projection |
| D15 | The companion JSON is rebuilt in Phase 1, using the fixture in the Appendix. | The original was not supplied |
| D16 | Back Bay/Newbury and LLM features move to Phase 7. | Neither changes the core decision |
| D17 | A model that cannot beat its baseline is dropped and reported as dropped. | Keeps ML claims honest |
| D18 | The automated pipeline implements; you make every adjudication, field and final call. | Interviewers will probe those judgments |
| D19 | Population keep rule: the model must beat baseline A on 2020 data held out by neighborhood. Baseline B (2020 block shares) is not a keep rule. It is compared only on blocks whose housing changed, through a 2010→2020 backtest if older assessment files exist; otherwise it is reported side by side. | Baseline B uses the 2020 target, so it nearly reproduces the answer on 2020 validation |
| D20 | Survival features come from the opening year only: that year’s LODES, the nearest Census or ACS, and competitor density from fact\_store\_history. No 2025 model output is a survival feature. Features with no history, such as network centrality, are treated as static, and the plan says so. | 2025 outputs would leak later conditions into older store lives |
| D21 | Left truncation: stores already open when the inspection history begins get delayed entry in the Cox model, or are excluded. The random survival forest uses only stores whose opening date is observed. A left-truncation test is added. | Stores seen only after surviving to the history start would bias survival upward |
| D22 | Huff demand uses non-overlapping occasions, one per person per occasion: morning pass-by (the ACS B08301 transit-commuting share of residents within 15 min of a rapid-transit entrance, routed by the detour model), morning home-based (all other residents) and work-based (jobs). Foot traffic and station entries shape attractiveness, never head counts. Occasion shares are Monte Carlo inputs, and rank stability across them is checked. | The four demand pools counted one person up to four times and skewed site ranks |
| D23 | MPO street counts are the only foot-traffic label. Station entries are a feature only, measured 7–9 a.m. in four half-hour slots. The station target is dropped. | Station entries and street counts measure different things over different windows |
| D24 | Foot-traffic labels use recent count years only, excluding 2020–2021, or add count year as a feature. | Pandemic-era and older counts are not comparable with 2025 features |
| D25 | Features for the suitability temporal holdout are built as of the cutoff year. | Current features would leak post-cutoff information into the test |
| D26 | The model register is the single source for baselines and keep rules. Survival: Kaplan–Meier is the baseline, Cox is the interpretable model, and the random survival forest is kept only if it beats Cox. Suitability: the 5C stop rule equals the register keep rule. “v1 is done” reads: every model meets its register keep rule or is reported as dropped. | The charter, 5B and 5C disagreed with the register |
| D27 | A corridor is robust if it finishes top three in at least 63 of 90 runs under each resident baseline. A corridor robust under only one baseline is labeled “baseline-sensitive” and gets a field check. | The rule did not say which 90 runs count when both baselines run |
| D28 | The earlier-opening test covers the hour before each store’s verified opening time, in 15-minute steps, not a fixed 06:00–07:00. | Stores open at different times; a fixed window can test the wrong hour |
| D29 | Labels and housekeeping: 107 / 42 / 18 is Dunkin’ / Starbucks / missing coordinates (the earlier check was 109 / 44 / 20); the Logan reference is 18 rows (11 Dunkin’, 7 Starbucks), 7 of them missing coordinates; the walk-cache key includes the crossing penalty; the walkthrough is trimmed to 150 s. | Unlabeled controls, an incomplete cache key and a 165 s script |
| D30 | Environment: Python 3.12 in a separate conda-forge environment named “coffee” under the existing Anaconda install; base stays untouched. QGIS is needed from Phase 2 and Tableau Public from Phase 6. | Fits the existing machine without disturbing other environments |
| D31 | Shortlist rule (clarifies D27). Robust under both resident baselines: shortlisted. Robust only under modeled residents: eligible if the population model met its keep rule, recommended only after its field check confirms the housing change, and labeled “baseline-sensitive”. Robust only under 2020 counts: reserve at most, unless the population model was dropped. If the population model is dropped, the 2020 baseline decides alone. | Restores “modeled leads” when the model is validated, with the 2020 counts as the guard when it is not |
| D32 | Suitability features exclude predicted foot traffic, in both the temporal holdout and the final model, so the validated model is the one used. Its time-varying inputs (jobs, residents, transit distance) stay. Foot traffic still appears on each evidence card as its own number. | Predicted foot traffic is a 2025 output with no cutoff-year version |
| D33 | Huff occasion rates: pass-by, home-based and work-based each have their own daily purchase probability, each a Monte Carlo range, not a split of one rate. Calibration scales all three by one common factor to the benchmark, so their ratios carry the uncertainty that the rank-stability check tests. Pass-by choice uses detour time as its cost. | Clarifies D22’s “occasion shares” |
| D34 | Survival: conditional go, confirmed in Phase 2. Renewals and re-licensing join into store lives: the same business at the same address, reissued within 12 months, is one life. An issue date of 2007-01-01 marks the history start (a migration artifact); those stores get delayed entry from 2007-01-01 [D21]. Licenses with no issue date (118 in the Phase 1 snapshot) are excluded and counted in the report. Go needs at least 50 real closures after these rules; otherwise survival is descriptive only. | Phase 1 found 199 closure candidates, but a February 2012 re-licensing wave and inactivation clusters in 2012 and 2022 look administrative |
| D35 | Foot traffic: Boston-only labels fail (16 locations with weekday 7–9 a.m. pedestrian counts, below 40). At the start of Phase 4 the regional route is checked first. Labels: weekday 7–9 a.m. pedestrian (P) counts from every MPO town, with count year as a feature [D24]. Validation: whole towns are left out; the final test is the 16 Boston locations and the 18 field sessions. If the region also has fewer than 40 locations, the activity-index fallback is built, labeled “index”, and the model is reported as dropped [D17]. Updates D06 and D23. | Boston alone has too few count locations; the MPO counts cover the whole region |
| D36 | Population: go. The FY11 backtest needs harmonized residential-unit and building-type definitions; if harmonization is not credible, baseline B is reported side by side [D19]. | FY11 exists, but its unit and building-type fields (S\_UNIT\_RES, R\_BLDG\_STYL, PTYPE) differ from FY21’s (RES\_UNITS, BLDG\_TYPE) |
| D37 | Source substitutions. S08: the Boston\_Outline FeatureServer, the boundary Analyze Boston lists as water-included, decides city membership; the water-excluded boundary is for map display. S19: the keyless ACS summary files. MassGIS: the public download bucket. The Data sources table lists the live endpoints. | The playbook’s COBBoundary service is gone, the Census API now requires a key, and mass.gov pages refuse automated requests |
| D38 | Benchmarks. Starbucks: $2.41M per North America company-operated coffeehouse, derived from the FY2026 10-K and labeled “derived”: company-operated coffeehouse net revenue of $26,363.9M (confirmed as that line, not the $28,897.8M segment total) over the average of 11,018 and 10,902 company-operated coffeehouses. Dunkin’: the third-party $1,372,069 figure is not used until the franchise disclosure document itself is obtained; it stays in the desk-check file, marked “unverified”. NCA Spring 2026 is the prior for the D33 purchase probabilities: 66% of adults drank coffee in the past day × 28% of them had coffee prepared away from home ≈ 18% of adults per day. | Only primary or clearly derived figures calibrate the projection |
| D39 | Store openings and history start. Supersedes D34’s history-start and no-issue-date rules; D34’s 12-month store-life rule and 50-closure threshold stand. Opening = the earlier of the issue date and the first inspection; the 3 coffee licenses with no issue date use their first inspection, so none is excluded for that reason. The history starts 2007-01-01 because inspection records begin then. Stores first seen before 2008-01-01 (141 coffee-lead licenses) have unknown opening dates, so delayed entry on the store-age time scale is not possible: they are excluded from the Cox and random survival forest models and kept only in descriptive closure counts by calendar year. The 12-month window’s stated reason is the 304-day 90th-percentile gap between inspections. The go or no-go counts closures only among stores with an observed opening (first seen 2008 or later), using the lower of the two “same business” counts, and that number is reported at the Phase 2 gate. “The same business” is the same brand, or the same normalized name, at the same address; no owner field or hashed owner key is used. | Only 3 of 11,459 licenses carry a 2007-01-01 issue date (none a coffee store), and 542 of 559 coffee-lead licenses were inspected before their issue date, so issue dates are often reissues, not openings |
| D40 | The 102 crosswalk-only Boston blocks (in the LODES crosswalk, absent from the MassGIS layer) have 0 residents in 2020, not unknown. The 5,975 MassGIS blocks already sum to the 675,647 control; the 2020 P.L. 94-171 block file (N02) confirms it, and a test checks it. | Unknown would wrongly feed the “unknown” access group |
| D41 | City membership near the shore: S08 excludes the harbor, so any outlet or candidate outside the polygon but within 100 m of it (piers, wharves) is flagged for your review instead of being excluded automatically. | Piers and wharves can sit just outside the land polygon and still be in the city |
| D42 | Franchisee names are owner information: they stay restricted in everything committed (code, tests, config, reports and docs) and appear masked as [franchisee]. The Phase 6 public-release scrub covers Git history too, so the first public push comes from a clean history. | The playbook treats franchisee corporate names as owner information |
| D43 | Hosts and operators are separate fields. An operator, a food-service or concession company such as Sodexo or Hudson, is never a host; the host comes from the address and locator evidence. An airline label at Logan is a terminal area. A café that only serves a brand’s coffee is a brand outlet only if the brand’s locator lists it. | An operator name says who runs a counter, not where the public reaches it |
| D44 | City membership near the line (refines D41). A point outside S08 that falls inside another MassGIS town (S16) goes to the context set as a cross-border store. Only a point inside no town (piers, water) and within 100 m of S08 goes to shore review. If S16 is missing, D41 applies as written. | The 100 m band also caught stores across land borders in Brookline, Revere and Chelsea |
| D45 | Review order and scope; changes D05. Review 3 is deferred until after matching: once the model has linked records, a short locator checklist covers only what automated evidence cannot settle (license rows with no linked same-brand Overture or OSM place; evidence-only places inside Boston that Overture marks open and that link to no license row; the case-study venues: Logan, 100 Legends, 300 Longwood, the Galleria, CityPlace, Cafe 73; the six ZIP-mismatch recoveries and 1 Financial). The full checklist stays as an optional file. Links the model scores as high-confidence that also agree on house number and street are accepted automatically; the threshold is chosen on the frozen test set for precision of at least 0.95 and reported. You review only the uncertain band, plus a blind audit of 20 accepted and 20 rejected links stratified by brand and venue (playbook 4.3). Every remaining review states its line count before it is built. | Review time goes to the links and records that automated evidence cannot settle |
| D46 | Rule-based link decisions; refines D45 whether or not a model is kept. Outside Logan: a pair is auto-accepted when the rule matches (same brand within 75 m) and the records agree on house number and street; auto-rejected when the points are more than 150 m apart and the house numbers differ; everything else is the uncertain band (review 6). At Logan: records that name different gates or terminals are auto-rejected, the same named gate is auto-accepted, and only the rest go to review 7. A kept model only orders the uncertain band. Review 6 labels are drafted by the automated process with a one-line reason and confirmed by you; the blind audit of 20 accepted and 20 rejected links stays yours, without drafts, as the one independent check on the rule. | The matching model tied the rule on the frozen test set, and the test set cannot set a model threshold (all 12 agreeing pairs are matches) |
| D47 | Far-apart rule, corrected (replaces the review 5 parcel rule). A point on no parcel takes the nearest parcel within 30 m. A second counter is signaled only by two or more same-brand licenses on the parcel, since every counter needs its own food license. Same brand on the same parcel with no such signal: match, even if more than 75 m apart or the house numbers differ. With the signal, or on different parcels: unsure. Frozen test labels are not changed; T39 and T47 appear under D47 only as a sensitivity reading. | The first rule read a third same-brand record on a parcel as a second counter, when the usual case is one store listed by the license, Overture and OSM, and it failed sidewalk points; it removed exactly the same-address, far-apart matches the 75 m rule misses |
| D48 | Campus and venue parcels. On a parcel that is a college or hospital (a S32 or S34 point lies on it) or that is larger than 2 ha, counters are often licensed under the operator's or institution's name, so the D47 license signal cannot see a second counter. A pair more than 75 m apart on such a parcel is unsure, not match, and goes to the short locator checklist (D45). Within 75 m, a non_match draft needs explicit evidence of two stores (two same-brand licenses, or differently named counters); without it, the pair is match when no other same-brand record is nearby, otherwise unsure. | The 14 far-apart draft matches on the Northeastern, UMass Boston, Prudential and Copley Place parcels; and the test set found no false match within 75 m |
| D49 | Clarifies D47: "different parcels: unsure" applies only to same-address pairs. A far-apart pair on different parcels whose addresses differ stays non_match. D47's other terms stand. | D47's wording was looser than intended; the seven far-apart batch 2 pairs with different addresses stay non_match |
| D50 | Address parser, street spelling. A directional prefix is spelled out (E/East, N/North, S/South, W/West) unless a street type follows it, where it is the street's own name (North St, E St). The first street type after the name ends the street: the venue, store or unit words after it are dropped from the street field (63-65 Court St Steaming Kettle = 63-65 Court St); a directional suffix stays part of the name (Charles St S). A missing direction is never guessed (749 Broadway stays apart from 749 E Broadway). Pairs labeled in reviews 4-6 keep their labels (D46); the blind audit is redrawn only if an auto-accept or auto-reject decision changes. | Review 6 found same-address pairs read as different streets (749 E Broadway vs 749 East Broadway); fixed before the blind audit is labeled |
| D51 | The automated process decides reviews and adjudication; supersedes D18 for reviews and adjudication, and every rule that leaves a call to the user (D05, D45, D46, the review steps of each task plan). The automated process makes every review, label and adjudication call from the evidence available (the database, the sources, parcels, imagery and public web pages), writes the reason into the record, logs any new rule as a decision row, and keeps going. Provenance: every label or call the automated process makes is marked "decided by the automated process, not human-reviewed"; model cards, gate reports and the README say so, and accuracy figures are agreement with automated labels. Labels made before D51 keep their provenance (drafted by the automated process, confirmed by the user). Phase gates: the automated process writes the gate report, tags the phase and continues; it stops only when a gate check fails and cannot be fixed. Locator checks: individual stores only, where the site's terms allow, never bulk-copied, each dated with what was seen; where a check is not possible, other public evidence, with what stayed unverified recorded. Work that needs a person in Boston (field counts, in-store price checks, site visits) is replaced by desk evidence where that is honest (MassGIS imagery, published prices, public records), labeled "desk check"; otherwise it is dropped under its stop rule and reported. Observations are never invented; every other rule stands (D17, the masking rules, nothing pushed or published until the user says so). | The user hands reviews and adjudication to the automated process so the project runs end to end; honesty is kept by labeling every call with its provenance |
| D52 | Outlet resolution rules (decided by the automated process under D51). Every active brand license is one counter outlet; licenses joined by match links are split one outlet per license until a case study says otherwise. An Overture or OSM record joins the license it links to (directly, else the nearest license in its link group). A link group with no license is an evidence-only candidate: never in an access set, carried to the sensitivity check with its plausibility (listed closed; another food license at the address; corroborated by Overture and OSM; single source). A group at the same street address as a same-brand license but not linked to it attaches to that outlet as an unconfirmed duplicate unless evidence shows a second store. Logan records that name no counter are terminal-level evidence. Default tiers: Logan travel view; college parcel controlled campus; hospital parcel unresolved until checked; counter in a public host secondary; mobile formats unresolved; licensed street café primary once an entrance is placed. Case studies and desk checks override per outlet (config/overrides/outlet_calls.csv). Store locators are not checked: the Starbucks terms bar automated access and the Dunkin' terms could not be read (24 Dec 2026). | Turns matched records into outlets reproducibly and keeps what licenses prove apart from what listings suggest |
| D53 | Coffee-first mapping for the competitor layer (decided by the automated process under D51). Overture coffee_shop and coffee_roastery are coffee-first unless the name is tea-first; Overture cafe is coffee-first only when coffee is shown to lead (a coffee_shop alternate, a coffee word in the name, or an OSM coffee_shop cafe at the place), else comparison; bakery, donut, bagel, tea-room and patisserie places are comparison unless a coffee_shop alternate is listed; sandwich-led cafe chains (Au Bon Pain, Panera, Rebecca's) are comparison; bubble tea, juice, dessert, cafeteria and internet cafes are excluded; a name alone is a lead, never included. OSM amenity=cafe is coffee-first with a coffee_shop cuisine or a coffee-led name, else comparison. Dunkin' and Starbucks are left out; missing brand metadata never means independent. | The first mapping (any Overture cafe) agreed with only 10 of 17 audited inclusions; the revision was then tested on a fresh 40-place sample (16 of 18 and 14 of 16) and not tuned further |
| D54 | Store history evidence (decided by the automated process under D51). Only inspection results that show an operating store count as a license's first or last evidence; the administrative 'HE_NotReq' (inspection not required) stamps, data errors and closed-file notes do not. An out-of-business finding (HE_OutBus) is an upper bound on the closure date, with the next business's first evidence and the license expiry. A relocation and a standing business are matched by business name, never by category alone. | 3,217 inactive licenses carry a bulk HE_NotReq stamp on 15 Mar, 13 Jun or 14 Sep 2022 as their last record; counted as evidence, they placed most closures in 2022 |
| D55 | Walking graph rules for Phase 3 (decided by the automated process under D51). Walkable OSM ways: footway, path, pedestrian, steps, living_street, residential, unclassified, service, track, tertiary, secondary, primary and links; trunk only with foot=yes/designated or a tagged sidewalk; never motorways, foot=no, private access without foot permission, construction or proposed ways. Ways connect only at shared OSM nodes, so bridges, tunnels, levels, rail and water never join; turnstile, fence, wall and private-gate nodes are removed; escalators and conveying or oneway:foot steps are directed. Disconnected components are numbered, never patched; a step-free variant drops steps and raised kerbs without claiming accessibility. Points snap to the nearest walkable segment of the main graph with a straight-line connector at walking speed; large blocks get one extra point per 0.25 km² of land sharing the block's weight. The crossing penalty applies at crossing nodes on primary, secondary or trunk ways. | Makes the plan's edge rules concrete and testable before any routing |
| D56 | Changes D55's snapping (decided by the automated process under D51): a point snaps to the nearest walkable segment of any component, not only the main graph; a pair whose ends lie in different components is a real disconnection, reported as such and never patched. | Snapping everything to the main graph would hide the real disconnections the plan asks to keep and report |
| D57 | Quarantined snaps (decided by the automated process under D51). A weighted origin whose snap needs over 100 m moves to the point of its own block nearest the walkable graph and snaps again; it is resolved when that connector is at most 100 m and excluded otherwise. Points outside Boston plus 4 km, origins with no residents or jobs, and stores with no walkable way within 100 m are excluded with their reason. The D29 cache key hashes each point's snap, not only its id. | The Phase 3 gate needs every quarantined snap resolved or excluded; block internal points can sit deep in parks, yards or the airfield |
| D58 | Snap targets (decided by the automated process under D51; refines D55 and D56). Points snap only to street-level walkable ways: indoor corridors, steps and tunnels are walked through but never snapped to. | A desk-check door at North Station landed exactly on an indoor corridor one level down, sealed off by a one-way escalator, so a 10-minute walk read as unreachable |
| D59 | Phase 4A analysis choices (decided by the automated process under D51). The Q1 leader is the brand with the higher 10-minute resident reach under the primary set; reach shares within 1 percentage point are a tie, and the same band applies by neighborhood (Q3). An origin's state is reached, beyond, disconnected or unknown; unknown weight stays in every denominator (lower bound: not reached; upper bound: reached). The café gap is no Dunkin', Starbucks or narrow coffee-first competitor within reach. Rapid transit is GTFS route types 0 and 1. | The plan names the metrics but not these thresholds and definitions |
| D60 | Refines D56 (decided by the automated process under D51). A point whose nearest street-level segment lies on a minor component is re-snapped to the main graph when the main graph is within 100 m: an OSM fragment such as a driveway or parking aisle is a mapping gap, not a real disconnection. A point with no main-graph segment within 100 m keeps its minor-component snap and is a real disconnection. | 113 of 133 'disconnected' origins (10,397 of 10,551 residents) sat on fragments of median 8 nodes with the main graph a median 35 m away |
| D61 | Population model specifics (decided by the automated process under D51). The FY21 and FY26 assessments carry no residential units for apartment land uses (A, R4, RC), so assessor units are incomplete, never zero: units are calibrated to Census HOUSING20 for 2020 and moved to the present by each block's change in residential living area (FY21 to FY26, ratio clipped to 0.5-3). Condo main and condo parking rows carry no units; each condo unit row is one. Baseline A = calibrated units × ACS household size × ACS occupancy by block group; the keep metric is held-out MAE per block (RMSE and block-group error reported beside it). Negative ACS summary-file codes are missing values. | An assessor-unit baseline counted 188,876 units against 301,702 Census units and was a straw man; calibration makes baseline A fair |
| D62 | Foot-traffic bands (decided by the automated process under D51). The P50 prediction comes from the LightGBM model with monotone constraints on the density features; P10 and P90 add the 10th and 90th percentiles of that model's leave-town-out residuals (log scale). Features are straight-line buffers with statewide coverage, because the walking graph covers only Boston plus 4 km. | LightGBM cannot combine monotone constraints with its quantile objective; residual bands keep the constraints and are calibrated on held-out towns |
| D63 | Phase 5 scope under D51 (decided by the automated process). Built: candidates and gains, survival, suitability, the sales projection (Starbucks in derived dollars, Dunkin' as a relative index, D38), corridors, optimization and decision assembly. Growth (5E) runs only if the Article 80 data (S31) can be acquired, else it is dropped under its stop rule. Posted hours are a desk check from OSM opening_hours tags, dated and labeled. Field pedestrian counts and in-store price checks are dropped under their stop rules and reported: they need a person in Boston, and the brands' menu prices sit on sites that bar automated access or whose terms could not be read. The finalist site review is a desk check from parcels, OSM, zoning (S13), the entrance rules and the case notes. | D51 replaces field work with desk evidence only where that is honest; never-invent rules forbid filling these gaps |
| D64 | Phase 5 candidate and sales methods (decided by the automated process under D51). Candidates: FY26 parcels (S12) with land use C, CC or RC that no brand outlet occupies; one frontage point per parcel (the outline point nearest the walkable street it faces, snapped to that street; no street within 60 m excludes it); at most one point per 100 m, kept greedily by residents and jobs within 400 m; a corridor is the points on one named street spine chained while consecutive points are within 400 m. Sales (D09, D22, D33, D38): the pass-by pool is residents with a rapid-transit entrance within 15 minutes times their block group's transit-commuting share (ACS B08301); the Monte Carlo (10,000 draws) covers the top 200 candidates per brand by the alpha-0.5 access score; Starbucks dollars = the derived benchmark times the candidate's net new visits over the average modeled existing store's visits, so the common purchase factor and the ticket range cancel; Dunkin' stays a relative index (average existing store = 100). | The plan fixes the method but not these settings; logging them keeps the projection reproducible and stops the benchmark from being read as a per-store prediction |
| D65 | Growth (5E) and the housing-change check (decided by the automated process under D51). S31 is acquired; the growth projection runs at a 2030 horizon. Pipeline groups: Permitted / Under Construction, Board Approved, and filed (Under Review, Letter of Intent). Delivery shares by 2030 are scenario inputs, uniform ranges 80–100%, 30–70% and 5–30%, 10,000 draws. People per unit = ACS household size times occupancy by block group (baseline A's factor), else the city median. A project with no unit count is unknown, left out and counted. Completed projects are assumed to be in the modeled current residents and are not added. The D31 field check of a housing change becomes a desk check: completed Article 80 housing approved on or after 1 Jan 2018 inside the corridor's new reach confirms it; a confirmed baseline-sensitive corridor may take a shortlist slot left after the corridors robust under both baselines, and keeps its label. | BPDA records are public and independent of the assessor data the population model uses, so they are an honest desk substitute for the field check |
| D66 | When no corridor meets D27 (decided by the automated process under D51, after the 24 Dec 2026 grid found none for either brand: the best Dunkin' corridors reach the top three in 38 and 39 of 90 runs, the best Starbucks one in 20 and 20). D27 and D31 are not loosened: zero corridors are shortlisted and the reserve is empty, per the plan's "fewer qualify, recommend fewer". The decision report shows, labeled "not robust", the three corridors closest to the bar, the leader under each residents/jobs weighting, and the best single site and pairs at the base setting with their regret and reversal. Growth runs on the ten corridors per brand closest to the bar. A jobs-concentration diagnostic sets each of the three largest LODES job blocks aside in turn (placement unknown, out of numerator and denominator) and reports whether the base pick moves; the observed data are not changed. | Lowering the bar after seeing the result would be fishing; the near-misses and the per-weighting leaders keep the result useful without overstating it |
| D67 | Exit-only doors are not station entrances (decided by the automated process under D51; found during the Phase 5 H3 check, 24 Dec 2026). A GTFS entrance (location_type 2) counts for walking to the T only if MBTA's pathways let a rider walk from it to a boarding location following pathway directions; one-way pathways (exit gates, exit escalators) are walked only from their from_stop. An entrance with no pathway at all is kept for lack of evidence. 18 of 299 rapid-transit entrances fail (among them the Park Street exit escalators and the North Station Causeway and Valenti Way exits). Phase 4's transit matrices and signature metrics are rebuilt and every Phase 5 step reruns; Phase 4's tagged report is superseded where its numbers change, and the Phase 5 gate report states the before and after. | The first build sent 43 of 3,346 eligible origins to a door they cannot enter; the feed's own pathways settle it, so no field visit is needed |
| D68 | Phase 6 scope under D51 (decided by the automated process). Built: the Phase 5 metric registry, aggregated public extracts with metric IDs and labels, a data dictionary, the one-page memo, the README as a case study, the technical appendix, the SQL/Python/Excel cross-check and the trace and scrub checks. Not done, and reported: the Tableau workbook and its publication (Tableau is not installed, the build needs its GUI, and nothing is published until the user says so), so the dashboard ships as a per-view spec with static previews; the 150-second video (dropped under its stop rule: it needs a screen recording; a timed script is written). The history rewrite of the public-release scrub is prepared but not run: it is destructive and only needed before a first push. Resume bullets are filled only with reproduced numbers, and template wording that would claim work not done (integer programming, a published dashboard) is corrected. | Keeps v1 honest about what exists; publishing and history rewriting stay the user's calls |
| D69 | Robustness per strategy, post hoc and labeled, and a job-block concentration test (asked for by the user in the v1 review as their "D68"; numbered D69 because D68 was taken; settings decided by the automated process under D51, 24 Dec 2026). D27's result stands exactly as reported: no corridor reaches 63 of 90 runs, and D31's shortlist stays empty. A second analysis, labeled "post hoc, per strategy", treats the residents/jobs weighting (alpha) as a strategy the director chooses: for each alpha, the robust label is rerun on that alpha's own 18 runs (3 walk limits × 3 speeds × 2 venue definitions) with the same 70% bar, so robust = top three in at least 13 of 18 runs under each resident baseline; under one baseline only, "baseline-sensitive". It informs the memo and never fills a D31 slot. Concentration test on every candidate: a LODES block is flagged when it holds at least half of the jobs in some candidate's 10-minute catchment (80 m/min, all of the catchment) and at least 1,000 jobs, the pattern of one employer's payroll reported at one place rather than a small catchment's only shop. Rankings are shown with all blocks and with the flagged blocks set aside (placement unknown: out of numerator and denominator, as in D66): the base-setting access ranking, the per-strategy robust labels and the projected sales P50 of the same 200 candidates per brand. Observed data are not changed. | Alpha is a choice, not noise, so robustness within a strategy answers a real question; labeling it post hoc and keeping D27 stops it from replacing the test fixed before the result. The BU West block (17,908 jobs, 94% of the top sales site's 10-minute jobs) showed that one block can carry a ranking |
| D70 | Keep rules need a margin (asked for by the user in the v1 review as their "D69"; details decided by the automated process under D51; changes the register's keep rules [D17, D26]). A model is kept only if it meets its register rule on the point estimate and beats its baseline in at least 80% of 4,000 paired bootstrap resamples of its test set (seed 20261223; strictly better; a tie does not beat). Otherwise it is reported as "tied" and used only as context: its outputs stay on evidence cards labeled "tied, context only" and decide nothing. A model that fails the point rule stays "dropped". Resampled units: test pairs (matching, F1 against the name-plus-75 m rule), blocks (population, MAE against baseline A; whole neighborhoods as a sensitivity), count locations (foot traffic, leave-town-out Spearman against the log-linear model), stores with observed openings (survival: Cox against Kaplan–Meier, the forest against Cox, C-index), and test openings and unlabeled frontage points resampled separately (suitability, temporal AUC against jobs plus residents). Corridor types have no baseline: they are kept only if stable (adjusted Rand index at least 0.6) in at least 80% of bootstrap refits. Set before the margins were computed: a tied population model leaves modeled current residents as context (D31 "modeled only" cannot shortlist), and a tied foot-traffic model sends sales attractiveness and corridor features to the index fallback. | A point estimate a hair above the baseline (matching: one test pair, higher in 53% of resamples; Starbucks suitability: +0.001 AUC) is not evidence that a model is better |
| D71 | Ship v1 without GUI tools (asked for by the user in the v1 review as their "D70"; changes D12 and D68 for v1; built by the automated process under D51). The dashboard deliverable is a static web dashboard generated in code from `public_data/` only (`python -m coffee export --steps site`), with the Tableau spec's 10 views in 6 chapters, its design rules, and a metric ID, label, scenario and source dates in every tooltip; plain HTML, CSS, SVG and JavaScript with no external scripts, fonts or map tiles, served from `site/` by a GitHub Pages workflow. The Tableau spec stays as an optional build. The 150-second walkthrough is rendered as a captioned video from the timed script and the dashboard's own screens (burned-in captions plus a WebVTT file; no narration is recorded, so it is silent). React/MapLibre stays Phase 7. | Tableau's GUI and a screen recording were the only blockers; a dashboard built in code is reproducible, traceable to metric IDs and needs no account |
| D72 | Publishing prep (asked for by the user in the v1 review as their "D71"; built by the automated process under D51). The publishable copy is a separate folder outside the working repository, built from a fresh clone by `scripts/scrub_history.py`: restricted names, presigned query strings and the staff email are replaced in every commit and message, and author and committer emails are rewritten to the user's GitHub noreply address with a mailmap. The full scrub (working tree, every commit, `public_data/`, `site/`, and the identities in the history) must pass on the copy. Nothing is pushed: on the user's "publish", the clean copy is pushed and GitHub Pages enabled with the gh CLI. This repository's own history is never rewritten. | Keeps the working history intact while giving the user a copy that is safe to push |
| D73 | Job-block plausibility (asked for by the author in the v1 review; settings decided by the automated process under D51). D69's flag catches two different things: an employer's whole payroll recorded at one address (an artifact) and a block that really is that dense (a tower, a hospital). For each flagged block, the FY26 assessment (N03) gives the non-residential gross floor area of the parcels that overlap the block, each in proportion to the share of its area inside the block (a parcel point would leave blocks under large campus parcels with no parcel at all): land use C, CC, I, E and EA, leaving out exempt residential buildings (apartments, dormitories, rectories and Boston Housing Authority property, by land-use description and building type), plus the non-living part of RC parcels. Only land use, land-use description, building type and floor area are read; no owner field. Jobs per 1,000 sq ft above 10 (about 100 sq ft per worker), or under 5,000 sq ft of non-residential floor area with none missing, labels the block "likely administrative geocoding"; at or below 10, "plausible density". A built parcel with no recorded gross area makes the floor area a lower bound: if the density is still above 10 the block is "floor area unknown", never treated as zero. Sensitivity: the same rule at 6 jobs per 1,000 sq ft. The main ranking sets aside only the likely-administrative blocks (placement unknown: out of numerator and denominator); all blocks, and all flagged blocks set aside, stay as sensitivity readings. D27's bar and D31's shortlist rule are applied the same way under every reading. Observed data are not changed. | Setting every dense block aside is as wrong as keeping every payroll artifact; floor area separates the two with public data |
| D74 | Authorship and wording (the author's call, 24 Dec 2026). Advait Kulkarni is the sole author: public documents, the dashboard footer and the video's end card name him, and no tool or vendor is credited. In the public copy every commit's author and committer is Advait Kulkarni with his GitHub noreply address; co-author trailers and generator lines are removed from every message, the local tooling instruction file and its settings folder are left out (their rules live in this plan), and older text names no vendor: product names read "the automated process". The methodology disclosure stays, worded without a vendor: reviews, labels and adjudications from D51 on were made by an automated, AI-assisted process and were not human-reviewed, so accuracy figures are agreement with automated labels; calls before D51 (setup choices and the Phase 2 test and training labels) were drafted by that process and confirmed by the author, and say so. Nothing implies human review of the later calls. The identity check fails on any other author or committer, any co-author trailer and any generator line. In the working repository, commits carry the author's name and noreply address and tool attribution is off. | The author directed the project and answers for it; the disclosure keeps every reader from mistaking automated labels for human review |
| D75 | Tableau is the dashboard (the author's call, 24 Dec 2026: the project exists to show Tableau or Power BI skills for data-analyst roles, so leaving the workbook unbuilt under D68 and D71 undercut its purpose; the author was not told that plainly when it was dropped). Changes D71 and restores D12: the v1 dashboard is the Tableau workbook `tableau/boston_coffee_run.twbx`, a story in 6 chapters over the plan's 10 views (17 sheets, 6 dashboards), built from `public_data/` by `python -m coffee export --steps tableau` in the format Tableau Desktop 2026.3 writes and opened in Tableau to check every view; the screenshots in `tableau/screens/` are captured from Tableau. It opens in Tableau Desktop and the free Tableau Public app. Brand, resident baseline, venue set, walk time and job reading are workbook parameters; the main job reading (D73) is the default. The extracts gain what the views need: the frontage point on each decision card, D27 counts under each job reading (`robust_readings.csv`) and corridor names beside the pair sites. The web build in `site/` stays as a secondary view; GitHub Pages is switched off at the author's request and its workflow disabled. Built by the automated process, not human-reviewed (D51); nothing goes to Tableau Public without the author. |
| D76 | Sales choice set and calibration corrected (asked for by the author on 24 Dec 2026 after the top Starbucks sites projected about $4M–$5M a year net new, up to twice the $2.41M benchmark; settings decided by the automated process under D51; changes D64's sales settings). A diagnosis at mid assumptions found four artifacts, each corrected: (1) calibration: the "average existing store" included counters inside hosts, which are licensed stores, while the benchmark averages company-operated coffeehouses, so the average is now each brand's street stores (24 Starbucks, 65 Dunkin'); (2) cross-border stores: the D44 context set of Dunkin' and Starbucks stores just outside the city was routed but left out of the choice set; it now joins every choice set (own-brand ones count toward cannibalization, not the average); (3) missing competitors: the D53 comparison set (bakeries, donut, bagel and tea shops that also sell coffee; 1,102 routed places) joins as weaker competitors, attractiveness 0.1–0.4; (4) no outside option: every occasion had to land on a modeled outlet within 20 minutes however far away it was; each choice set now has an outside option (coffee bought anywhere not modeled) as attractive as 0.4–1.0 of an outlet at 3–8 minutes' walk. New ranges are drawn after the old ones, so earlier draws are unchanged. Together they lower the top Starbucks sites by about a tenth; the rest is a model limit, not a bug: every resident and worker has the same chance of choosing either brand, and a store has no capacity limit, so sites where neither the brand nor many coffee shops operate are credited with a large share of local purchases. Projections above the average store are reported with the benchmark line and that caveat, as a ranking under stated assumptions, not revenue. Every downstream step reruns. |
| D77 | Every dashboard view follows one job reading (asked for by the author in the Tableau review, 24 Dec 2026; built by the automated process under D51). The decision cards follow the main reading (D73): near misses are the three corridors closest to the robust bar under it, new jobs exclude the likely payroll-address blocks, and each brand's best projected-sales site under it is shown beside its pick, because picks are chosen by people newly within a 10-minute walk, not by sales; the every-block pick keeps its card, labeled as such. Candidates, pairs and the growth corridors are computed under every job reading, so the Expand view follows the job-reading control. Public views use plain words: no decision or source codes and no site IDs (sites on one corridor are numbered west to east); the methodology disclosure keeps its meaning, dated instead of coded. |
| D78 | Disclosure and sales wording (the author's call, 24 Dec 2026; changes D74's dating and D77's "dated instead of coded"). A date cannot split the two kinds of call: the early store-matching labels the author confirmed and the later automated calls fall on the same day. Every public disclosure therefore reads, with no date: "The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels." Sales text states both walk limits the model uses (a new site wins people within 15 minutes; rivals compete for people up to 20 minutes away), says plainly that sales figures compare sites and are not revenue forecasts, and the memo explains why the D76 correction raised Dunkin' indexes and lowered Starbucks figures. |
| D79 | Public writing pass (the author's audit, 24 Dec 2026; changes D71 and D75's "site/ secondary", D77's plain-words scope). Reader-facing text in the README, memo, technical appendix, decision report, model cards, data dictionary, attribution and every workbook view uses plain words: no decision or source codes, site IDs, project jargon (job reading, robust bar, near miss, evidence cards, base-setting pick) or change history; titles state findings, not questions; Tableau color legends replace color keys written as sentences; Low, middle and high replace P10, P50 and P90 and are defined once as the 10th, 50th and 90th percentiles of 10,000 simulations; number-source tables are collapsed, not removed (the trace check reads them). Wording follows what the data show: the 23 flagged job blocks are the blocks that hold most of some site's nearby jobs (not the largest); census job data count all jobs and only sometimes place an employer's jobs at one payroll address; the Article 80 pipeline includes projects under review; the pair score is a share of city residents and jobs, not a head count; the neighborhood chart shows "near neither" and "unknown" as separate colors. The retired web dashboard, its video, walkthrough script and Pages workflow are removed. The playbook, phase task plans and dashboard spec move to archive/; reports/README.md indexes the working records. The resume bullets are written to private/ (not published). Field review files stay: the pipeline reads them as inputs. |
| D80 | Live links (the author's call, 25 Dec 2026; changes D79's "GitHub Pages stays off"). A project page, docs/index.html, is written by `python -m coffee export --steps page` from the workbook's own chapter titles and screenshots and served by GitHub Pages from the docs/ folder of main (branch source, no workflow file in the repository; docs/.nojekyll, so the Markdown in docs/ is served as is). It loads nothing from outside and carries no result numbers of its own, so every number stays in the traced documents and the dashboard. The interactive dashboard is published to Tableau Public by the author, because saving there needs the author's own Tableau Public sign-in; its address is recorded in config/links.json, and the page and README link to it once it exists. |
| D81 | Tableau Public needs extracts (25 Dec 2026; changes D75's packed CSV files). Tableau Public refused the workbook ("Workbooks saved to Tableau Public must use extracts ... The data source, Access by neighborhood, is not an extract"), and the Desktop Free Edition installed here cannot save to Tableau Public at all. The workbook therefore packs each of its data sources as a Hyper extract (Data/Extracts/<file>.hyper, table Extract.Extract) built from the matching public_data/ file with the Hyper API (tableauhyperapi, conda-forge); missing values stay NULL, never zero, and a test checks it. The author signed in to Tableau Public in the free Tableau Public app and the workbook was saved there from the generated file unchanged; its address is in config/links.json, and the project page and README link to it. |
| D82 | A short video (the author's request, 25 Dec 2026; changes D79's removal of the video). A one-minute silent tour, docs/media/tour.mp4 (1280 x 720, H.264, about 56 seconds), is written by `python -m coffee export --steps video`: a title card, the six dashboard screenshots, each held and then slowly pushed in at full width so no label is cut, and an end card with the Tableau Public, project page and repository links, the observed, modeled and projected labels, the not-revenue-forecasts caveat and the methodology disclosure. Its captions are the workbook's own chapter headlines and carry no other numbers. It is rebuilt only when something it shows changes (a fingerprint in docs/media/tour.json), so the history does not fill with copies. The project page plays it; the README links to it. |

## Questions and how each is answered

Each question has a method, an answer format and a phase. The actual numbers exist only after that phase runs.

### Core decision

1. Where would a new location reach the most people who currently lack a convenient walk?
   - “Lack” means no store of that brand within a 10-minute walk (600 s at 80 m/min).
   - Method: score every candidate frontage, one shared set for both brands, by residents and jobs newly within 10 minutes. Split the gain into people near neither chain and people near only the rival.
   - Each candidate card adds foot traffic, survival, suitability and projected sales.
   - Answer: per brand, the corridor with the most robust new reach, for example “+N residents, +M jobs within 10 minutes”. Phase 5.
2. Would opening an existing store an hour earlier close the same gap?
   - Logic: earlier hours only help people already within 10 minutes of that store. They close a time gap, never a distance gap.
   - Method: for each brand’s top gap, move the nearby store’s verified opening one hour earlier. Count people covered in 15-minute steps across the hour before that store’s verified opening time, not a fixed 06:00–07:00 window [D28], against the new site open over the same hour. Report person-minutes separately.
   - Answer: “earlier opening reaches N people; the new store reaches M”. Phase 5.
3. Limits: the shortlist holds 3 distinct corridors and the optimizer picks at most 2 sites. If fewer corridors qualify, recommend fewer.

### The seven questions

1. Which chain is more convenient?
   - Method: walking time along real streets from every Boston block to each brand’s nearest public entrance. Shares within 5, 10 and 15 minutes for 2020 residents, modeled current residents and jobs.
   - Rule: a chain leads only if its low-end estimate beats the rival’s high-end estimate. Otherwise it is “too close to call”.
   - Answer: the four-group map (Dunkin’ only, Starbucks only, both, neither, plus unknown), coverage curves and neighborhood comparisons. Phase 4.
2. How much does network size explain?
   - Method: 1,000 random sets of the larger chain’s in-city outlets, each the size of the smaller chain, seed 20261223.
   - Answer: the lead split into “extra stores” (full network minus the median sample) and “placement” (median sample minus the smaller chain). Descriptive, not causal. Phase 4.
3. Where does the leader change?
   - Method: name the leader in each neighborhood under residents, jobs and 2-minute commute detours, with a tie band.
   - Answer: a neighborhood-by-lens grid and the list of flips. Phase 4.
4. Where should each brand scout?
   - Method: candidates, gains, Pareto frontier, five resident/job weightings and the 90-scenario grid, on both resident baselines.
   - Corridors: up to 3 with no access dispute, chosen by the shortlist rule from corridors that finish top three in at least 63 of 90 runs. [D27, D31]
   - Shortlist rule [D31]:
     - Robust under both resident baselines: shortlisted.
     - Robust only under modeled residents: eligible if the population model met its keep rule; recommended only after its field check confirms the housing change; labeled “baseline-sensitive”.
     - Robust only under 2020 counts: reserve at most, unless the population model was dropped.
     - If the population model is dropped, the 2020 baseline decides alone.
   - Reserve: the next robust corridor, with the condition that would promote it.
   - Rejection: an attractive-looking candidate that fails a check, such as a barrier, an invalid route or an inaccessible frontage.
   - Answer: one evidence card per corridor. Phase 5.
5. Can earlier hours close a gap? Same method as core decision question 2. Phase 5.
6. Which two sites work best together?
   - Method: for every feasible pair, combine the newly covered blocks first, then add up people. Compare with the naive top two, a greedy pick and random pairs, with and without the distinct-corridor rule.
   - Run it under the access objective and the projected-net-sales objective.
   - Answer: the best pair, its margin over the naive pair (a tie is reported as a tie) and where the two objectives agree. Phase 5.
7. What should be checked next?
   - Reversal: the one assumption that flips each pick, or “no tested change flips it”.
   - Field checklist: public entrance, usable frontage, crossings, posted hours, missed cafés and storefront availability signs.
   - Stop condition: drop the corridor if its frontage is inaccessible, its route is invalid, a missed store already covers it, or its robust label fails after corrections. Phase 5.

### Hypotheses

- H1, more licenses but less real access: Dunkin’ is 71.81% of license name matches. Track its share through records, verified outlets, street-only outlets and people reached. Supported if the lead shrinks along that chain. Phase 4.
- H2, residents and jobs rankings flip: compare neighborhood leaders and corridor rankings at α = 1 and α = 0. Supported if they reverse beyond the tie band. Phases 4–5.
- H3, wrong side of the tracks: compare straight-line and walking distance for candidates near station entrances, then inspect the largest gaps by hand. Supported if a promising site fails on its detour. Phase 5.
- H4, top two versus best pair: the question 6 comparison. Supported if the best pair beats the naive pair; a tie is a valid result. Phase 5.

### Signature question

Can someone grab coffee on the way to the T with 2 extra minutes of walking?

- Eligible: residents within 15 minutes of a rapid-transit entrance.
- Method: extra walk = home to coffee door to the same station entrance, minus the direct walk. Best outlet per brand. Service time is shown separately (0, 2 or 5 minutes).
- Answer: the share of eligible residents with 2 or fewer extra minutes, per brand, also at 1, 3 and 5 minutes. Plus one showcase route where the nearest café is not the best detour.
- Opening hours are ignored by default; timed results run only where hours are verified. Phase 4.

### Case studies

- Logan: 18 license rows mention Terminal or Logan Airport. Match them to outlets by terminal and security side, then compare East Boston coverage on a naive map with the street-only map. Answer: the counter count and the residents falsely shown as covered. Phases 2 and 4.
- North Station/West End: check the near-identical records against locator store IDs, entrances and event-only arena access. Answer: one or two public options, and the effect on local options within reach. Phase 2.
- Longwood: check host access policies and posted hours for institutional counters, then compare 6:30 a.m. coverage with and without them. Answer: people added at 6:30 a.m., possibly zero. Phases 2 and 5.
- Allston/Brookline: keep the same origins and compare Boston-only stores with stores up to 2.5 km and 4 km past the city line. Answer: the residents whose gap disappears and the cross-border stores responsible. Phase 4.
- Back Bay/Newbury: compare the weekday corridor rank with Sunday evidence. That means Sunday 8:30 a.m. hours, and station entries on 2025 Open Newbury Sundays against matched regular Sundays and reference stations, with weather matched. Answer: whether the ranking holds, labeled as observed mobility. Phase 7.

### AI/ML questions

- How many people live here now? Population model: current residents per block. Phase 4.
- How many people walk past? Foot-traffic model: predicted weekday 7–9 a.m. pedestrians per hour per street segment, with a P10–P90 interval. Phase 4. If the regional labels also fall short, an activity index labeled “index” answers instead. [D35]
- Would a store here last? Survival model: 3- and 5-year survival probability per candidate and brand. Phase 5.
- Does this place look like where each brand lasts? Suitability model: a percentile and its top drivers. Phase 5.
- What could a store here sell? Huff projection: P10, P50 and P90 net new annual sales after cannibalization, plus break-even orders per day where costs are sourced. Phase 5.
- Which corridors will grow? Growth projection: projected residents and new reach at a stated horizon. Phase 5.
- What kind of corridor is this? Clustering: a named corridor type. Phase 5.

### Added by our decision

- Does the shortlist change between the 2020 counts and the modeled current residents? Run every ranking on both.
- Same shortlist: the age of the data does not change the decision.
- Different shortlist: the modeled version leads if the population model met its keep rule. A corridor robust only under modeled residents is labeled “baseline-sensitive” and is recommended only after its field check confirms the housing change. A corridor robust only under the 2020 counts is a reserve at most, unless the population model was dropped; then the 2020 baseline decides alone. [D31] Phases 4–5.

## Scope

Phases 1–6 deliver v1: the complete decision with its AI/ML layer. Phase 7 adds extensions only after v1 ships.

### Phases

![Roadmap: seven phases, each opened only by the gate before it](img/roadmap.png)

*Diagram: Seven phases, each opened only by the gate before it (roadmap · 7 phases, 6 gates)*

+ 1\. Setup and source proof · Manifest, license audit, controls
+ Gate: license counts explained, 675,647 matched, ML label go/no-go
+ 2\. Store inventory · Outlets, matching model, store history
+ Gate: every outlet decided with a public door; matching F1 reported
+ 3\. Walking network pilot · Graph, routing tests, showcase route
+ Gate: fixtures pass; 12 hand-checked routes valid
+ 4\. Baseline and two models · Access, population, foot traffic
+ Gate: groups add up; 98% of weight routed; models kept or dropped
+ 5\. Expansion and projections · Shortlist, best pair, sales, field checks
+ Gate: Excel pair audit matches; every pick challenged and field-checked
+ 6\. Story · Tableau, memo, repo, walkthrough
+ Gate: every public number traced; v1 ships
+ 7\. Extensions · Back Bay, route explorer, LLM features

Each phase starts only when the gate above it passes. v1 ships at gate 6, and the Phase 7 extensions follow.

### In scope for v1

- Store inventory: license rows to outlets, venues and entrances for both brands, plus a narrow coffee-first competitor layer.
- Store history: openings and closures of coffee-first stores, for the survival model.
- Walking network: Boston plus a 2.5 km buffer (4 km check), directed and barrier-aware.
- Access baseline: 5, 10 and 15 minutes; 2020 residents, modeled current residents and jobs; four groups plus unknown; lower and upper bounds.
- Commute detour citywide, plus one showcase route.
- Diagnostics: equal footprint, remove-one-outlet, border effect, straight-line error, head-to-head and backup access.
- Expansion: candidate frontages, gains, Pareto frontier, five weightings, the 90-scenario grid, and the best single site and pair under two objectives.
- ML models: store matching, population, foot traffic, survival, suitability and corridor clustering.
- Projections: sales (Huff model with Monte Carlo) and growth (Article 80 pipeline).
- Targeted posted hours and the earlier-opening test.
- Field work: finalist site reviews, 18 pedestrian count sessions and 6–10 price-check pairs.
- Outputs: Tableau Public dashboard, one-page memo, GitHub repo, model cards, technical appendix, Excel audits and a walkthrough video.

### Phase 7 extensions, in order

1. Back Bay/Newbury Sunday comparison.
2. React/MapLibre route explorer.
3. LLM features: venue-text pre-labeling and an “ask the analysis” chat.
4. Data refreshes: ACS 2021–2025, a newer Overture release and a new license snapshot.
5. Greater Boston: Cambridge, Somerville and Brookline.
6. Other playbook studies, such as the drive-through screen, only with enough evidence.

### Out of scope

- Real sales, transactions, customer counts or market share. No data exists for them.
- Rent, vacancy or availability of a specific storefront beyond observed signs.
- Profit or return on investment beyond the optional break-even worksheet with sourced inputs.
- Paid mobility or demographic feeds.
- Any claim that a chain chose its locations deliberately, or any causal claim about strategy.

## Data sources

38 source entries feed v1 and 2 more serve Phase 7. N09 was added for the population backtest and survival features. [D19, D20] “S” IDs follow the playbook register; “N” IDs were added during planning.

| ID | Source | Vintage | Used for | Phase | Endpoint [D37] |
| --- | --- | --- | --- | --- | --- |
| S01 | Boston active food licenses (Analyze Boston) | Live; snapshot in Phase 1 | Brand lists, license audit, competitor leads | 1–2 | CKAN resource `f1e13724-284d-478c-b8bc-ef042aa5b70b` |
| N01 | Boston food establishment inspections, including inactive licenses | History to date; coverage confirmed in Phase 1 | Store openings and closures for the survival model; the history start date for left truncation [D21] | 1–2, 5 | CKAN resource `4582bec6-2b4f-4f9e-bc55-cbaa73117f4c` |
| S02 | Overture Maps Places | Release 2026-12-16.0; older releases if still hosted | Missed outlets, competitors, closure cross-check | 2 | `s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*` |
| S03 | Dunkin’ store locator | Manual, dated checks | Outlet verification, posted hours | 2, 5 | Manual: `www.dunkindonuts.com/locations/us/ma/boston/` |
| S04 | Starbucks store locator | Manual, dated checks | Outlet verification, posted hours | 2, 5 | Manual: `www.starbucks.com/store-locator` |
| S05 | MassGIS address points | Current release | Recover missing coordinates | 2 | MassGIS bucket `gdbs/MassGIS_AddressPoints.zip` |
| S06 | Massport Logan terminal maps | Manual, dated checks | Terminal, gate and security side | 2 | Manual: `maps.massport.com` |
| S07 | Boston street address management (SAM) | Manual lookups | Address exceptions | 2 | Manual: `sam.boston.gov` (later) |
| S08 | Boston city boundary: the water-included polygon for membership, the water-excluded polygon for map display [D37] | Snapshot | City membership of outlets and candidates; map display [D37] | 1 | Membership: `services.arcgis.com/sFnw0xNflSi8J0uh/arcgis/rest/services/Boston_Outline/FeatureServer/0`; display: `gisportal.boston.gov/arcgis/rest/services/Planning/OpenData/MapServer/9` |
| S09 | Boston planning neighborhoods | Snapshot | Summaries, cross-validation folds | 1 | `gis.bostonplans.org/hosting/rest/services/Hosted/Boston_Neighborhood_Boundaries/FeatureServer/5` |
| S10 | MassGIS 2020 Census blocks (POP20, HOUSING20) | 2020 | Resident baseline, origins, population-model target | 1, 4 | MassGIS bucket `shapefiles/census2020/CENSUS2020_BLK_BG_TRCT.zip` |
| N02 | 2020 Census P.L. 94-171 table P5 (group quarters) | 2020 | Separate group quarters from household population; confirms 0 residents in the 102 crosswalk-only blocks [D40] | 2, 4 | `www2.census.gov/programs-surveys/decennial/2020/data/01-Redistricting_File--PL_94-171/Massachusetts/ma2020.pl.zip` |
| N09 | 2010 Census blocks and the Census 2010–2020 block relationship file | 2010 | Population backtest [D19]; nearest-Census residents for survival features [D20] | 1, 4–5 | MassGIS bucket `shapefiles/census2010/CENSUS2010_BLK_BG_TRCT_SHP.zip`; `www2.census.gov/geo/docs/maps-data/data/rel2020/t10t20/TAB2010_TAB2020_ST25.zip` |
| S11 | OpenStreetMap Massachusetts extract (Geofabrik) | Frozen at download | Walking graph, entrances, café tags | 3 | `download.geofabrik.de/north-america/us/massachusetts-latest.osm.pbf` |
| S12 | Boston FY26 parcels | Assessed 1 Jan 2025 | Candidate frontages | 5 | `gis.bostonplans.org/hosting/rest/services/FY26_Parcels_Detailed/FeatureServer/0` |
| N03 | Boston property assessment, FY21 and FY26; FY11 or the nearest earlier year if one exists [D19] | Assessed 1 Jan 2020 and 1 Jan 2025 (1 Jan 2010 for FY11) | Population-model features; 2010→2020 backtest if the older file exists [D19] | 4 | CKAN resources FY21 `c4b7331e-e213-45a5-adda-052e4dd31d41`, FY26 `ee73430d-96c0-423e-ad21-c4cfb54c8961`, FY11 `110e8ded-d7cd-40d2-a72c-e4f3c7e9c541` |
| S13 | Boston zoning subdistricts | Snapshot | Candidate flags | 5 | `gis.bostonplans.org/hosting/rest/services/Zoning_Subdistricts_Data/FeatureServer/0` |
| S14 | Boston Main Street districts | Snapshot | Corridor labels | 5 | `gisportal.boston.gov/arcgis/rest/services/Planning/OpenData/MapServer/0` (later) |
| S15 | Boston sidewalk inventory | Update date checked | Route checks, foot-traffic feature | 3–4 | `gisportal.boston.gov/arcgis/rest/services/Infrastructure/OpenData/MapServer/0` (later) |
| S16 | MassGIS municipalities | Latest | Naming cross-border stores; city membership near the line [D44] | 2, 4 | MassGIS bucket `shapefiles/state/townssurvey_shp.zip` |
| N04 | MassGIS statewide orthoimagery | Latest release | Entrance and frontage review in QGIS | 2, 5 | Manual: MassGIS orthoimagery services (later) |
| S35 | Boston coastal flood resilience overlay | Effective vintage | Candidate due-diligence flag | 5 | `gis.bostonplans.org/hosting/rest/services/Coastal_Flood_Resilience_Overlay_District/FeatureServer/0` (later) |
| S17 | LODES workplace jobs (WAC, primary jobs) | 2024, version 8.5; earlier LODES8 years as published [D20] | Jobs weight, ML features; jobs in each store’s opening year for survival [D20] | 1, 4–5 | `lehd.ces.census.gov/data/lodes/LODES8/ma/wac/ma_wac_S000_JT01_{year}.csv.gz` |
| S18 | LODES geographic crosswalk | Matches the LODES release | Job reconciliation | 1 | `lehd.ces.census.gov/data/lodes/LODES8/ma/ma_xwalk.csv.gz` |
| S19 | ACS 5-year detailed tables, from the keyless summary files [D37] | 2020–2024; 2021–2025 due 21 Jan 2027; earlier 5-year releases for survival features [D20] | Household size, occupancy, renters, cars, clustering features; B08301 transit-commuting share for the Huff pass-by occasion [D22] | 4–5 | `www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b08301.dat`, with `…/documentation/Geos20245YR.txt` |
| N05 | Census Bureau city population estimate | Latest vintage | Check on the population model | 4 | `www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv` |
| S20 | LODES employed residents (RAC) | 2024 | Comparison of where workers live | 4 | `lehd.ces.census.gov/data/lodes/LODES8/ma/rac/` (later) |
| S23 | MBTA GTFS schedules (LAMP archive) | Version matched to the 2025 data; archived versions for opening-year entrances [D20] | Station entrances; opening-year entrances for survival where archived [D20] | 3–5 | `cdn.mbta.com/archive/archived_feeds.txt`, the version in effect on 2025-10-01 |
| S24 | MBTA historic faregate entries | Calendar 2025 | Weekday 7–9 a.m. station entries (four half-hour slots): foot-traffic feature only [D23]; Huff attractiveness input [D22] | 4–5 | `www.arcgis.com/sharing/rest/content/items/7859894afb5641ce91a2bb03599fdf5b/data` |
| S26 | MBTA bus ridership | Fall 2025 | Bus boardings feature | 4 | `www.arcgis.com/sharing/rest/content/items/8daf4a33925a4df59183f860826d29ee/data` (later) |
| S27 | Boston Region MPO pedestrian counts | Varies by location and year; count year is a feature [D24, D35] | The only foot-traffic label [D23]: weekday 7–9 a.m. P counts from every MPO town, with Boston’s 16 locations held out as the final test [D35] | 1, 4 | `www.ctps.org/geoserver/www/apps/bp-counts-app-01262024/data/csv/bp_counts.csv`, with `…/data/json/ctps_bp_count_locations_pt.geo.json` |
| S31 | Boston Article 80 development projects | Snapshot | Completed-housing check; pipeline for the growth projection | 4–5 | `gis.bostonplans.org/hosting/rest/services/Hosted/A80_project_points_display/FeatureServer/0` (later) |
| S32 | MassGIS colleges and universities | Metadata date | Features, campus checks; campus parcels for matching [D48] | 2, 4–5 | MassGIS bucket `shapefiles/state/colleges.zip` (later) |
| S34 | MassGIS hospitals | Metadata date | Features, Longwood case; hospital parcels for matching [D48] | 2, 4–5 | MassGIS bucket `shapefiles/state/hospitals.zip` (later) |
| S39–S40 | Dunkin’ and Starbucks iced coffee menu pages, plus your price checks | Dated observations | Average ticket, price study | 5 | Manual: Dunkin’ and Starbucks iced coffee menu pages |
| N06 | Starbucks annual report (Form 10-K) | Latest fiscal year | Average store revenue benchmark: $2.41M per North America company-operated coffeehouse, labeled “derived” [D38] | 5 | `www.sec.gov/Archives/edgar/data/829224/000082922426000162/sbux-20260927.htm` |
| N07 | Dunkin’ franchise disclosure document, Item 19 | Latest, if publicly obtainable | Sales benchmark, used only once the document itself is obtained; the third-party figure stays “unverified” [D38] | 5 | Manual: a state franchise registry, such as Wisconsin DFI |
| N08 | National Coffee Association published data summaries | Latest | Purchase-rate assumption range; Spring 2026 is the prior for the occasion purchase probabilities [D33, D38] | 5 | Manual: `www.ncausa.org` newsroom |
| S37 | Open Streets and Open Newbury dates | 2025 | Back Bay/Newbury comparison | 7 | Manual: `content.boston.gov` announcement (later) |
| S38 | NOAA Boston Logan daily weather | Daily | Weather matching | 7 | Manual: NOAA NCEI station USW00014739 (later) |

- Optional sources: S07, S14, S15, S16, N04, S35, S20, S32, S34, N07, N08 and N09 [D19]. A missing one switches off only its module.
- Every download gets a manifest row: URL, resource ID, retrieval time, source date, SHA-256, bytes, rows, schema signature and license note.
- Confirm in Phase 1: closed licenses in N01 and the date its history begins [D21], field names in both N03 years and whether an earlier year exists [D19], which earlier LODES and ACS years exist [D20], whether N07 is obtainable, and Boston coverage in S27 by count year [D24].
- Attribution is kept for OpenStreetMap, Overture source credits and MassGIS. Locator checks stay manual and dated; no bulk copies of locators, ratings or menus.
- Endpoints [D37]: each was live on 23 Dec 2026, except those marked “later”, which are probed in the phase that loads them; config/boston.json holds the full access parameters. “MassGIS bucket” is https://s3.us-east-1.amazonaws.com/download.massgis.digital.mass.gov/, used because mass.gov pages refuse automated requests. CKAN resources on data.boston.gov are resolved at run time.
- S08 [D37]: “water included” is the publisher’s name for the Boston\_Outline polygon. It covers 126.7 km², taking in inland water and islands but not the harbor; the water-excluded polygon covers 125.1 km². Outlets and candidates sit on land, so it suits membership. Origins are assigned to Boston by block, not by this polygon.

## Architecture, tooling and repository

One pipeline runs locally on Windows: Python and DuckDB build every table, models train on those tables, and Tableau reads only the public extracts.

![Pipeline: every output traces back through one pipeline to a dated source](img/pipeline.png)

*Diagram: Every output traces back through one pipeline to a dated source (pipeline · 6 layers from sources to outputs)*

+ Sources, snapshotted and hashed
  + Stores · Licenses, inspections · Overture, locators
  + People and places · Census, LODES, ACS · Parcels, assessments
  + Movement · OpenStreetMap, MBTA · Pedestrian counts
  + Prices · Price checks · 10-K, franchise data
+ Acquire and stage · Python adapters, manifest with SHA-256 and row counts, typed DuckDB staging tables
+ Core tables
  + Store identity · Outlets, venues, entrances · Store history: opens, closes
  + Walking graph · OSM network, snapped doors · Walk-time matrices, cached
  + Features · Block, segment and site tables · Point-in-time as-of dates
+ Analysis
  + Access baseline · Reach, four groups, bounds · Detour, equal footprint
  + ML models · Population, foot traffic · Survival, suitability, types
  + Projections · Sales: Huff + Monte Carlo · Growth: Article 80 pipeline
+ Decision (highlighted) · Gains, Pareto frontier, best single site and pair, 90-run robustness, an evidence card per finalist
+ Outputs
  + Tableau Public · 10 views in 6 chapters
  + Memo and Excel · One page; pair audit
  + GitHub repo · SQL, Python, model cards
+ Sources, snapshotted and hashed → Acquire and stage
+ Acquire and stage → Core tables
+ Core tables → Analysis
+ Analysis → Decision
+ Decision → Outputs

Sources flow down through staging, core tables and analysis into one decision layer; Tableau, the memo and the repo read only from it.

### Data flow

1. Raw files land in data/raw, each with a manifest row.
2. Typed staging tables are built in DuckDB (stg\_\*).
3. Identity and geography tables follow (dim\_*, bridge\_*).
4. The walking graph produces walk matrices (fact\_walk), cached by graph hash.
5. Feature tables (feat\_*) feed predictions (pred\_*) and projections (proj\_\*).
6. Decision marts (mart\_\*), report\_metric and audit\_exceptions are built last.
7. Public extracts go to public\_data for Tableau, the memo and the repo.

### Environment

- Windows 11 and Python 3.12 in a separate conda-forge environment named “coffee”, created under the existing Anaconda install with `--override-channels`. The base environment stays untouched. Export a lockfile once the environment passes its tests. [D30]
- QGIS is needed from Phase 2 and Tableau Public from Phase 6; neither is installed in Phase 1. [D30]
- WSL2 is the fallback if a geospatial package fails on Windows.
- Git and GitHub. data/raw, mlruns and large files stay out of Git.
- The automated pipeline runs in the repo root, with the local working notes holding the rules and the current phase.

### Tools by layer

| Layer | Tools | Work shown |
| --- | --- | --- |
| Acquire and validate | Python, requests, PyArrow, pydantic for config | Manifests, hashes, schema checks, manual-file fallback |
| Storage and SQL | DuckDB with spatial and httpfs extensions; Parquet and GeoParquet | Joins, anti-joins, windows, spatial joins, reconciliation |
| Geometry and routing | GeoPandas, Shapely, pyproj, pyrosm or osmium, NetworkX (igraph if speed demands) | Walking graph, snapping, multi-source shortest paths, caching |
| Record matching | rapidfuzz, Splink with the DuckDB backend | Store-matching model and review queue |
| Machine learning | scikit-learn, LightGBM, lifelines, scikit-survival, SHAP | Population, foot traffic, survival, suitability, clustering |
| Optimization and simulation | NumPy, SciPy, OR-Tools CP-SAT or PuLP | Set unions, best pairs, resampling, Monte Carlo |
| Quality and tracking | pytest, ruff, MLflow (local) | Tests, linting, experiment tracking |
| GIS review | QGIS, installed before Phase 2 [D30] | Entrances, frontages, routes, border cases |
| Presentation | Tableau Public, installed before Phase 6 [D30]; Excel | Dashboard, pair audit, sales scenarios, break-even |
| Phase 7 | React, TypeScript, MapLibre GL JS, the automated process API | Route explorer, LLM features |

### Repository layout

| Folder | Contents |
| --- | --- |
| config/ | boston.json (sources, settings, forms, fixture), brand aliases, land-use codes, overrides |
| data/raw/ | Immutable inputs, outside Git |
| data/interim/ | Staging tables, graph files, walk matrices, rejects |
| data/marts/ | The DuckDB database and mart exports |
| sql/ | 01\_sources.sql to 12\_public.sql |
| src/coffee/ | acquire, identity, network, access, features, models, projections, optimize, export |
| models/ | Saved models and model cards |
| field/ | Completed field forms, anonymized |
| tests/ | Unit tests and fixtures |
| reports/ | Manifest, QA log, reconciliation, model validation, memo |
| public\_data/ | Permitted, aggregated layers for Tableau |
| tableau/ | The workbook and its extract recipe |
| docs/ | Playbook, this plan as Markdown, data dictionary, methodology, attribution |

### SQL files

01\_sources, 02\_identity, 03\_geography, 04\_origins, 05\_mobility, 06\_access, 07\_candidates, 08\_portfolios, 09\_stability, 10\_features, 11\_projections and 12\_public. Each ends with its own reconciliation checks.

### Commands

```powershell
conda activate coffee
python -m coffee audit --config config/boston.json
python -m coffee inventory
python -m coffee network --scope pilot
python -m coffee network --scope city
python -m coffee baseline
python -m coffee models --train population foot survival suitability cluster
python -m coffee scenarios
python -m coffee project --sales --growth
python -m coffee export --scope public
python -m pytest
```

Each command reuses verified inputs, fails clearly on a schema change and writes a run manifest. Changing strategy weights never rebuilds the graph; changing speed or a crossing penalty invalidates the walk cache.

## Data model

The pipeline builds 39 tables in seven layers. Each table has one stated grain and a key that the tests check for duplicates.

### Sources and staging

| Table | One row is | Key fields |
| --- | --- | --- |
| source\_manifest | One source extract | run\_id, source\_id, release, source\_date, fetched\_utc, resource, sha256, bytes, schema, row\_count, license\_note |
| stg\_license | One raw license row in a snapshot | snapshot\_id + row\_number; raw and standardized name and address; status; property ID; coordinates; error flags |
| stg\_place | One provider place per release | provider + release + place\_id; taxonomy; name; brand; point; confidence; status |
| stg\_inspection | One inspection-history record | license number; business name; status; issue and status dates; address; coordinates |
| stg\_assessment | One parcel or unit per fiscal year | fiscal year + PID; land use; building type; residential units; living area; bedrooms; year built |

### Identity

| Table | One row is | Key fields |
| --- | --- | --- |
| bridge\_outlet\_evidence | One link between evidence and an outlet | observation\_id + outlet\_id; decision; method; match probability; date; conflict |
| dim\_venue | One host site or building | venue\_id; host; type; access constraints |
| dim\_outlet | One counter or store per effective period | outlet\_id; venue\_id; brand; format; operator [D43]; access tier; operating state; valid dates; eligibility and city flags |
| dim\_entrance | One public or restricted door | entrance\_id; outlet or host link; point; graph node; restriction; snap result |
| fact\_hours | One dated schedule interval | outlet + channel + weekday + interval + validity start; open; close; next-day flag; host limits |
| fact\_store\_history | One store life | store\_life\_id; brand; category; venue type; opened; opening evidence, the earlier of issue date and first inspection [D39]; opening-observed flag and entry date for left truncation [D21]; closed; event (closed, relocated or censored); evidence; review status |

### Geography, people and mobility

| Table | One row is | Key fields |
| --- | --- | --- |
| dim\_origin | One weighted point in a 2020 block | origin\_id; GEOID20; 2020 residents; modeled residents; jobs; group quarters; Boston flag; snap status |
| dim\_station\_access | One entrance of a station complex | station\_id + entrance\_id + vintage; type; coordinates; verification |
| fact\_gate | One station split and half-hour on a service date | raw label + service date + period; entries; valid flag |
| fact\_bus | One published bus average at its full grain | season; day type; route; variant; direction; trip time; stop sequence; boardings |
| fact\_ped\_count | One count session at one location | location\_id + date + start; end; direction; count; normalized morning rate; source (MPO or field) |
| dim\_segment | One walkable street segment in a graph | graph\_id + segment\_id; geometry; length; sidewalk width; centrality |

### Network and access

| Table | One row is | Key fields |
| --- | --- | --- |
| fact\_walk | One origin-to-target walk under one graph configuration | graph\_id + origin\_id + target type + target\_id; seconds; length; connector costs; flags |
| dim\_scenario | One immutable scenario | scenario\_id; method version; threshold; speed; time; venue definition; resident baseline; weights; seed |
| mart\_origin\_access | One origin in one scenario | scenario\_id + origin\_id; nearest and alternate outlets and times per brand; access state; weights |

### Candidates and decisions

| Table | One row is | Key fields |
| --- | --- | --- |
| dim\_candidate | One candidate frontage point | candidate\_id; corridor\_id; location; source; land use; exclusion reason; street-side confidence |
| bridge\_candidate\_parcel | One candidate-to-parcel link | candidate\_id + parcel ID; evidence type; review status |
| dim\_corridor | One corridor in a clustering version | corridor\_id + version; cluster label; features |
| mart\_candidate\_gain | One origin newly covered by one candidate | scenario + brand + candidate + origin; existing flag; new flag |
| mart\_site\_summary | One candidate, brand and scenario | gross, new, overlap, rival-only and neither gains; ranks; exposure; constraints |
| mart\_portfolio | One candidate set, brand, scenario and objective | set\_id; members; union gain; projected net sales; rank; solver status |
| mart\_candidate\_card | One finalist evidence card | every card field, each with its metric ID |

### Features, predictions and projections

| Table | One row is | Key fields |
| --- | --- | --- |
| feat\_block | One block per feature version | FY21 and FY26 assessment features; housing units; group quarters |
| feat\_segment | One segment per feature version | densities; transit; land-use mix; centrality |
| feat\_site | One frontage point, brand and as-of date | environment features for survival, suitability and sales |
| pred\_population | One block per model version | household and total residents; interval |
| pred\_foot\_traffic | One segment per model version | weekday morning pedestrians per hour at P10, P50 and P90 |
| pred\_survival | One site, brand and model version | 3- and 5-year survival probability |
| pred\_suitability | One site, brand and model version | score; percentile; top drivers |
| proj\_sales | One site or set, brand and assumption set | P10, P50 and P90 sales; visits by occasion [D22]; cannibalized sales; net new sales |
| proj\_growth | One block, horizon and scenario | projected residents |

### Governance

| Table | One row is | Key fields |
| --- | --- | --- |
| model\_registry | One model version | data hashes; parameters; validation and baseline metrics; keep or drop; card path |
| audit\_exceptions | One anomaly | issue\_id; entity; severity; source; resolution; timestamp |
| report\_metric | One displayed number | metric\_id + scenario + geography + universe; numerator; denominator; unit; query; run; limitation |

### Rules

- Every output carries a run\_id or sits in a run partition.
- Every spatial table declares its CRS: EPSG:26986 (meters) for analysis, EPSG:4326 for exchange.
- IDs are strings; GEOIDs keep all 15 digits.
- Features are point-in-time: each feature row has an as-of date, and training joins only features dated before the label event.
- A block with several points carries explicit weights that sum to the block total.
- Raw gate rows, jobs and licenses never meet in one wide join.
- Personal and owner fields stay in restricted staging and never reach public\_data. Franchisee names count as owner information and stay out of everything committed. [D42]

## Phase 1: Setup and source proof

Phase 1 proves that every core source loads, reconciles to its control and is versioned. It also decides go or no-go for each ML label source.

### Tasks

1. Set up the environment and repo.
   - Create the “coffee” conda-forge environment (Python 3.12) under the existing Anaconda install, leaving base untouched, and the folders in the Architecture section. [D30]
   - Add the local working notes, ruff, pytest and a local MLflow store.
2. Rebuild config/boston.json.
   - Add the source register, settings, five form templates and the eight-origin fixture from the Appendix.
3. Write the acquisition adapters.
   - CKAN resource lookup for licenses and inspections, resolved at run time, never a hard-coded file name.
   - ArcGIS REST pager: count, object IDs, then batches. The FY26 parcel service caps at 2,000 features per request.
   - MassGIS downloads, LODES gzip files with the year as a parameter [D20] and ACS summary files.
   - Overture through DuckDB httpfs: bounding box first, then the exact buffered clip.
   - Geofabrik extract; MBTA GTFS, gate entries and bus ridership; MPO counts; assessment FY21 and FY26, plus an earlier year if one exists [D19].
   - Every adapter accepts a manually downloaded official file as an explicit fallback.
4. Write the manifest.
   - One row per file: URL, resource ID, retrieval time, source date, SHA-256, bytes, rows, schema signature and license note.
   - Reject web challenge pages by checking content type, bytes and headers.
5. Run the license audit (01\_sources.sql).
   - Reproduce the businessname searches for “dunkin” and “starbucks”.
   - Count missing coordinates and Terminal or Logan Airport rows.
   - Compare with 107 / 42 / 18 = Dunkin’ / Starbucks / missing coordinates (23 Dec 2026) and 109 / 44 / 20 (the earlier check). [D29]
   - Logan reference: 18 Terminal or Logan Airport rows (11 Dunkin’, 7 Starbucks), 7 of them missing coordinates. [D29]
   - Classify every difference as scope, spelling, address, status, coordinates or unresolved.
6. Check the resident control: Boston’s 2020 blocks must sum to 675,647. Document any revision.
7. Check the job control.
   - LODES 2024 totals reconcile across Massachusetts, Boston blocks, excluded and unresolved records.
   - Keep zero-resident job blocks and keep IDs as 15-digit strings.
8. Build the vintage matrix: every source, release, source date and refresh plan, including the ACS refresh after 21 Jan 2027.
9. Check each ML label source, using the proposed thresholds.
   - Inspection history: closed stores present, counts by status and year. Go with at least 50 closures. Record the date the history begins and how many stores were already open then. [D21]
   - MPO counts: Boston locations with weekday morning counts. Go with at least 40 locations. Report locations by count year, with and without 2020–2021. [D24]
   - Assessment: residential units, building type, living area, bedrooms and year built in both FY21 and FY26. Check whether an earlier year exists for the 2010→2020 backtest. [D19]
   - Feature history: which LODES and ACS years exist for opening-year survival features. [D20]
   - Benchmarks: Starbucks 10-K store revenue figures, and whether a Dunkin’ Item 19 is obtainable.
10. Write the fixture tests: set unions on the eight-origin fixture must match the Appendix exactly.

### Outputs

- source\_manifest, reports/01\_license\_audit.md, the vintage matrix, a controls report, an ML feasibility note, config/boston.json and passing fixture tests.

### Gate

- [x] License counts reproduced, or every difference explained.
- [x] 675,647 residents reproduced, or the revision documented.
- [x] Job totals reconcile.
- [x] Every core source loaded, or flagged with what it disables.
- [x] Go or no-go recorded for the survival, foot-traffic and population models.
- [x] Fixture tests pass.

Passed on 23 Dec 2026 and tagged phase-1. Survival: conditional go [D34]. Foot traffic: no-go on Boston labels, regional route next [D35]. Population: go [D36].

### Questions it starts

- H1 (record shares) and Logan (row counts).

## Phase 2: Store inventory, matching model and store history

Phase 2 turns license rows into verified outlets with public entrances, builds the competitor layer and the store-history table, and measures matching accuracy.

### Tasks

1. Standardize names and addresses.
   - Normalize Unicode, punctuation, apostrophes, abbreviations and case; keep every raw string. Spell out directional prefixes and drop venue or store words after the street type. [D50]
   - Parse unit, gate, floor and host into their own fields. Check both businessname and dbaname.
   - An operator (such as Sodexo or Hudson) gets its own field and is never a host; the host comes from the address and locator evidence. An airline label at Logan is a terminal area. [D43]
2. Gather evidence for every possible outlet.
   - Licenses, Overture (all categories, brand and name aliases), both locators (manual, dated), MassGIS address points and OpenStreetMap.
3. Build the store-matching model.
   - Candidate pairs: same brand alias within 300 m or on the same street.
   - Pair features: name similarity (Jaro-Winkler), address token overlap, house-number match, unit or gate match, distance in meters, source pair.
   - Labels: hand-label 150–300 pairs, the most doubtful first (active learning).
   - Models: Splink (Fellegi–Sunter) and a logistic regression; keep the one with the better held-out F1.
   - Baseline: a rule match on name plus 75 m.
   - Output: a match probability per pair and a review queue sorted by doubt.
   - Rule: you review every link. The model sets the order, never the decision.
   - Links the model scores as high-confidence that also agree on house number and street are accepted automatically; the threshold is chosen on the frozen test set for precision of at least 0.95 and reported. You review the uncertain band and a blind audit of 20 accepted and 20 rejected links, stratified by brand and venue. [D45] Links are auto-accepted and auto-rejected by rule (same brand within 75 m with the same house number and street; more than 150 m apart with different house numbers; named Logan gates and terminals), whether or not a model is kept; a kept model only orders the uncertain band. [D46]
4. Resolve records into physical outlets with the playbook’s rules. [D52: one outlet per active license; evidence-only candidates kept out of access sets]
   - Same trusted store ID with consistent unit and dates: one outlet.
   - Same brand within 75 m: a candidate pair only, merged only with independent confirmation.
   - Same building, different gate or counter: separate outlets under one venue.
   - Two brands in one host: keep both. One store with several doors: one outlet, several entrances.
   - A café that only serves a brand’s coffee is a brand outlet only if the brand’s locator lists it. [D43]
   - Disputed status: keep both dated observations until adjudicated.
   - No coordinates: match address points, check the unit and door, cross-check a second source.
   - City membership: inside S08’s water-included polygon is Boston. Outside it but within 100 m (piers, wharves) is flagged for your review, never excluded automatically. [D37, D41] A point inside another town (S16) is a cross-border store in the context set; only a point inside no town goes to shore review. [D44]
5. Assign access tiers, separately from format and operating status.
   - Primary: verified public street entrance of an operating outlet.
   - Secondary: publicly accessible counters inside a host, within the host’s limits.
   - Kept apart: post-security, ticketed, controlled campus, drive-only, temporarily closed and unresolved. Logan outlets get their own travel view.
6. Place entrances.
   - Use OSM entrance tags, locator details and orthoimagery in QGIS. Snapping comes in Phase 3.
7. Work the three venue case studies.
   - Logan: terminal, concourse, gate and security side from Massport maps.
   - North Station/West End: concourse access, arena-only access and event hours.
   - Longwood: host access policy for institutional counters.
8. Build the competitor layer. [D53: coffee-first mapping]
   - Coffee-first businesses from Overture categories, license descriptions and OSM café tags.
   - Alias list: Tatte, Caffè Nero, Blue Bottle, Flour and independents found locally.
   - Audit 20 included and 20 excluded businesses.
9. Build the store history for the survival model.
   - One row per store life from the inspection history: brand, category, address, first license date, closure date or still open.
   - Flag stores already open when the history begins: their opening date is unobserved and their entry date is the history start. [D21]
   - Opening: the earlier of the issue date and the first inspection; licenses with no issue date use their first inspection. The history starts 2007-01-01, where inspection records begin. [D39]
   - Stores first seen before 2008-01-01 have unknown openings: they stay out of the Cox and random survival forest models and appear only in descriptive closure counts by calendar year. [D39]
   - Count only inspection results that show an operating store as evidence; an out-of-business finding bounds the closure date. [D54]
   - Join renewals, re-licensing and name changes into one life: the same business at the same address, reissued within 12 months, is one life. [D34] The same business is the same brand, or the same normalized name, at the same address; the 12-month window covers the 304-day 90th-percentile gap between inspections. [D39]
   - Relocation rule: the same brand reopening within 400 m and 12 months is a move, not a closure (proposed).
   - Cross-check closures against older Overture releases where they are still hosted.
   - Survival go or no-go: go needs at least 50 real closures after these rules; otherwise survival is descriptive only. [D34] Only stores with an observed opening (first seen 2008 or later) count, using the lower of the two “same business” counts. [D39]
10. Run quality checks.
    - Blind recheck of 20 accepted and 20 excluded matches per brand, stratified by venue.
    - Under D45 this is the blind audit of 20 accepted and 20 rejected links, stratified by brand and venue. [D45]
    - Source overlap matrix, unresolved cases by neighborhood, and a waterfall from raw hits to qualified street outlets.

### Outputs

- dim\_outlet, dim\_venue, dim\_entrance and bridge\_outlet\_evidence.
- The competitor layer, fact\_store\_history and completed outlet\_review forms.
- The matching model card with precision, recall and F1.
- Case notes for Logan, North Station/West End and Longwood.

### Gate

- [ ] Every included outlet has a decision and a plausible public entrance.
- [ ] Matching precision, recall and F1 reported on held-out labeled pairs, against the rule baseline.
- [ ] Store-history coverage recorded and the survival go or no-go confirmed: at least 50 real closures after the store-life rules [D34], among stores with an observed opening, using the lower “same business” count. [D39]
- [ ] Every source record has a disposition in the waterfall.

### Questions answered

- Logan (counter count), North Station/West End, Longwood (access status) and H1 (records to outlets).

## Phase 3: Walking network pilot

Phase 3 builds one auditable walking graph and proves the routing on two pilot areas before any citywide run.

### Tasks

1. Build the graph from the dated Geofabrik extract, covering Boston plus 4 km. The 2.5 km and city-only runs are subsets of it.
2. Apply the edge rules. [D55]
   - Respect foot access, crossings, steps, levels, bridges, tunnels and private paths.
   - Never connect nodes across rail, water, turnstiles or limited-access roads.
   - Keep real disconnected components; never patch them over.
   - Keep a step-free variant for mapped barriers, without claiming certified accessibility.
3. Set travel time.
   - Seconds = length ÷ speed: 80 m/min base, 60 and 96 for sensitivity. Never round.
   - Optional penalty: +15 s per major crossing, as a separate scenario.
4. Snap every point to the graph.
   - Origins: 2020 block internal points, plus extra weighted points for large blocks.
   - Outlet doors, station entrances (GTFS entrance records) and candidate points.
   - Flag snaps over 50 m and quarantine snaps over 100 m. Add connector costs at both ends.
5. Build the routing engine.
   - Multi-source shortest paths from doors on the reversed graph, with a 20-minute cutoff plus connectors.
   - Store sparse origin-by-outlet matrices; keep at least two outlet alternatives per brand per origin.
   - Cache by graph hash, entrance set, speed, crossing penalty and origin hash. [D29]
   - Separate failed snaps, real disconnections, walks beyond the cutoff and walks within it.
6. Compute network features for the ML models.
   - Segment length, local betweenness within 800 m (sampled), intersection density and sidewalk width.
7. Run the two pilots.
   - Allston/Brookline border: the border test.
   - North Station/West End: the shared-host test.
8. Build the showcase route: one origin near a station, one direct walk and two via-coffee walks to the same entrance.
9. Run the routing tests.
   - Directed edge, barrier, bridge, public entrance, isolated component and connector cases.
   - 600.0 s qualifies at 10 minutes; 600.1 s does not.
   - Network length is never below straight-line length; extra walk is never negative.
   - Coverage never falls as the threshold grows.
10. Hand-check at least 12 varied routes in QGIS, including barriers and borders.

### Outputs

- Graph files with metadata, the routing module, pilot maps, network features and a test report.

### Gate

- [ ] All routing fixtures and the eight-origin fixture pass.
- [ ] At least 12 hand-checked routes are valid.
- [ ] Snap statistics reviewed; every quarantined snap resolved or excluded.

### Questions started

- H3 groundwork and the signature question’s showcase route.

## Phase 4: Boston baseline, population model and foot-traffic model

Phase 4 answers who has the shorter walk citywide, models how many people live in each block now and predicts street-level morning foot traffic.

### 4A. Access baseline

1. Compute walk times from every Boston origin to each brand’s eligible outlets, for both venue definitions.
2. Calculate the metrics at 5, 10 and 15 minutes, for 2020 residents, modeled current residents and jobs.
   - Reach, with lower and upper bounds. Unknowns stay in the denominator.
   - Four groups (Dunkin’ only, Starbucks only, both, neither) plus unknown.
   - Relative walk advantage: Starbucks seconds minus Dunkin’ seconds, with a ±60 s tie.
   - Median and 90th-percentile walk, shown as “over 20 min” when censored.
   - Options within reach (0, 1, 2+), brand-exclusive access and the café gap under the narrow competitor definition.
3. Answer Q1 with its decision rule: the four-group map, coverage curves and neighborhood comparisons.
4. Run the equal-footprint test (Q2).
   - k = the smaller chain’s in-city outlet count; 1,000 draws without replacement, seed 20261223.
   - First exclude external stores for both brands, then rerun with each brand’s external stores fixed.
   - Split the lead into extra stores and placement; repeat with jobs.
5. Find where the leader changes (Q3): leader by neighborhood under residents, jobs and the 2-minute detour, with the tie band.
6. Answer the signature question.
   - Eligible origins: within 15 minutes of a rapid-transit entrance, with that entrance fixed for both brands.
   - Extra walk per brand at budgets of 1, 2, 3 and 5 minutes.
   - Cases where the nearest café is not the smallest detour.
   - Alternate-entrance and alternate-station scenarios.
7. Run the diagnostics.
   - Head-to-head: share of outlets with a rival within 5 minutes, both ways.
   - Same-brand density, and the straight-line error (800 m radius against 600 s by network).
   - Border effect, the Allston/Brookline answer: Boston-only stores against 2.5 km and 4 km buffers.
   - Remove-one-outlet impact and backup access (origins gaining a second option).
   - Logan: East Boston coverage on the naive map against the street-only map.

### 4B. Population model (current residents)

1. Target: 2020 household population per block, POP20 minus group quarters from table P5.
2. Features from the FY21 assessment (as of 1 Jan 2020).
   - Residential units by building type, condo units, living area, bedrooms, year built and land-use mix.
   - 2020 housing units (HOUSING20), to calibrate assessor units against Census units.
3. Baselines.
   - A: units × ACS household size × occupancy. This is the keep-rule baseline. [D19]
   - B: ACS block-group totals spread by 2020 block shares. B uses the 2020 target, so it is a comparison, never a keep rule. [D19]
4. Model: LightGBM regression on log household population, trained on 2020.
5. Validation: GroupKFold by neighborhood, 5 folds, on 2020 data. Report MAE, RMSE and block-group error. It must beat baseline A on the held-out neighborhoods. [D19]
   - Comparison with B, on blocks whose housing changed: a 2010→2020 backtest if an earlier assessment file exists (fit on 2010 blocks, predict 2020, and build B from 2010 block shares). Otherwise B is reported side by side. [D19]
   - FY11 exists, so the backtest runs, on residential-unit and building-type definitions harmonized across FY11 and FY21: FY11 has S\_UNIT\_RES, R\_BLDG\_STYL and PTYPE where later years have RES\_UNITS and BLDG\_TYPE. If the harmonization is not credible, B is reported side by side. [D36]
6. Prediction: apply the model to FY26 features (as of 1 Jan 2025), then add 2020 group quarters back.
7. Checks.
   - The city total sits within ±3% of the latest Census city estimate (proposed).
   - Block groups compared with the 2021–2025 ACS once it is released on 21 Jan 2027.
   - Blocks with completed Article 80 housing gain residents.
8. Fallback: baseline A if the model fails its checks.

### 4C. Foot-traffic model

1. Label: MPO street counts only, normalized to weekday 7–9 a.m. pedestrians per hour, both directions. The station-entry target is dropped. [D23]
   - Count years: recent years only, excluding 2020–2021, or count year added as a feature. [D24]
   - Boston alone has 16 qualifying locations, below 40, so Phase 4 starts with the regional route: weekday 7–9 a.m. pedestrian (P) counts from every MPO town, with count year as a feature. [D24, D35]
2. Features per segment.
   - Jobs and residents within 400 m and 800 m by network.
   - Station entries within 400 m (distance-decayed), weekday 7–9 a.m. in four half-hour slots from 2025 gate data, using months with at least 10 valid weekdays. A feature only. [D23]
   - Nearby bus boardings.
   - Land-use mix, food and retail density, local betweenness, intersection density and sidewalk width.
   - College and hospital proximity, and distance to downtown.
   - Regional labels can use only features with statewide coverage (OSM, LODES, Census blocks, MBTA and MassGIS layers); Boston-only layers such as the sidewalk inventory drop out of the regional model (proposed). [D35]
3. Baseline: a log-linear direct-demand regression with five features.
4. Model: LightGBM with monotonic constraints on the density features, plus quantile models for P10, P50 and P90.
5. Validation: leave-location-out folds and neighborhood folds. Report RMSE on log volume and Spearman rank correlation; it must beat the baseline on Spearman. With regional labels, folds leave whole towns out, and the final test is the 16 Boston locations and the 18 field sessions. [D35]
6. Interpretation: a SHAP summary and the top drivers per segment.
7. Prediction: every segment within 15 minutes of an outlet or candidate.
8. Independent test: the Phase 5 field counts, with predictions frozen before counting.
9. Fallback: a composite activity index validated against the counts, if the model fails or labels are too few. If the region also has fewer than 40 locations, the index is built, labeled “index”, and the model is reported as dropped. [D35]

### Outputs

- mart\_origin\_access and report\_metric rows for Q1, Q2, Q3, the signature question and the diagnostics.
- pred\_population and pred\_foot\_traffic, each with a model card and a registry row.

### Gate

- [ ] The four groups plus unknown add up to the full base for every weight.
- [ ] At least 98% of each weight sits in a reviewed route state.
- [ ] Bound order and monotonicity tests pass.
- [ ] The population model is kept (beats baseline A on held-out neighborhoods) or dropped with the fallback in place. [D19]
- [ ] The foot-traffic model is kept (beats its baseline) or reported as dropped, with the activity index, labeled “index”, in place. [D35]

### Questions answered

- Q1, Q2, Q3, H1, H2 (neighborhood level), the signature question, Allston/Brookline, Logan (coverage) and the added question at baseline level.

## Phase 5: Expansion, ML scoring, projections and field validation

Phase 5 produces each brand’s shortlist, best single site and best pair, with survival, suitability, projected sales and field evidence on every finalist.

### 5A. Candidates and gains

1. Generate candidates from FY26 parcels with commercial or mixed-use land-use codes.
   - Place a point at a known public door, or on the near-side sidewalk of a plausible frontage. Never at a polygon centroid.
   - Keep at most one point per 100 m of walkable frontage; test 50 m in the top districts.
2. Exclude water, restricted sites, nonpublic paths, places with no plausible frontage and storefronts either brand already occupies. A candidate outside S08 but within 100 m of it is flagged for your review, not excluded. [D41] One inside another town (S16) is context only. [D44]
3. Flag zoning subdistrict questions and the coastal flood overlay for due diligence.
4. Group candidates into corridors along one street spine within a 5-minute walk, with manual barrier checks.
5. Compute gains per brand and candidate, for 2020 residents, modeled residents and jobs.
   - Gross catchment, new reach, own overlap, rival-only gain and neither-chain gain.
   - New reach that already has a third café, shorter-walk gain and reassignment exposure.
   - New reach under an uncertain inventory.
6. Check the identities: gross = new + prior overlap, and new = rival-only + neither + rival-unknown.
7. Rank the candidates.
   - Pareto frontier on residents and jobs; dominated sites stay for the pair search.
   - Weighted score for α = 1, 0.75, 0.5, 0.25 and 0, where R and J are new resident and job shares:

```latex
\text{score}(S) = 100 \times \left[\alpha R(S) + (1 - \alpha) J(S)\right]
```

A separate commuter ranking scores the share of eligible origins newly within a 2-minute detour.

### 5B. Survival model (store success)

1. Data: fact\_store\_history for all coffee-first stores. Time runs from opening; the event is closure; relocations and open stores are censored.
   - Left truncation: stores already open when the inspection history begins enter the Cox model with delayed entry at the history start, or are excluded. The random survival forest uses only stores whose opening date is observed. [D21]
   - Store lives follow the Phase 2 store-life rules; the history start is 2007-01-01. [D34] Stores first seen before 2008-01-01 have unknown openings, so delayed entry on the store-age time scale is not possible: they are excluded from the Cox model and the random survival forest and kept only in descriptive closure counts by calendar year. [D39]
2. Features from the opening year only. No 2025 model output, such as predicted foot traffic or modeled residents, is a survival feature. [D20]
   - Time-varying, as of the opening year: jobs within 10 minutes from that year’s LODES; residents within 10 minutes from the nearest Census or ACS; competitor and same-brand density within 5 minutes from fact\_store\_history. [D20]
   - Static, because no history exists: network centrality and intersection density, treated as unchanged since opening. Walk time to the nearest rapid-transit entrance is static too, except where the GTFS archive covers the opening year; there it uses that year’s entrances. [D20]
   - Store attributes: brand and chain flags, format, venue type and land use from the nearest assessment year.
3. Models. The model register sets the baseline and keep rules. [D26]
   - Kaplan–Meier curves by brand and format: the baseline. [D26]
   - Cox model: the interpretable model, with a proportional-hazards check. [D26]
   - Random survival forest: kept only if it beats Cox on the stores whose opening date is observed. [D21, D26]
4. Validation: concordance index and integrated Brier score with spatial folds, plus calibration of 5-year survival.
5. Output: 3- and 5-year survival probability per candidate and brand.
6. Stop rule: the register keep rule. A C-index under 0.60, failing to beat the baseline, or too few closures leaves descriptive Kaplan–Meier curves only. [D26] Too few means fewer than 50 real closures after the store-life rules [D34], counted among stores with an observed opening using the lower “same business” count. [D39]

### 5C. Suitability model (where to open)

1. Universe: every frontage point, candidates plus existing store frontages.
2. Labels: each brand’s street outlets are positives, weighted by survival. Everything else is unlabeled, not negative.
3. Method: positive-unlabeled learning (Elkan–Noto calibration) with LightGBM, one model per brand.
4. Features: the environment only. Residents, jobs, transit distance, land use, competitor density, income and renter context. Predicted foot traffic is excluded from the temporal holdout and the final model alike, so the validated model is the one used; it still appears on each evidence card as its own number. [D32]
5. Excluded features: distance to or density of the same brand. This stops the model from rewarding existing clusters.
6. Validation.
   - Temporal holdout: train on outlets open before a cutoff year, with every feature built as of that cutoff year, then test whether later openings score high. Report AUC and precision in the top 10%. [D25]
   - Baseline: rank by jobs plus residents within 10 minutes, scored on the same holdout. [D26]
   - Spatial folds as a second check.
7. Output: a suitability percentile and the top SHAP drivers per candidate and brand.
8. Stop rule: the register keep rule. The model is kept only if its temporal AUC is at least 0.60 and it beats the baseline; otherwise the score shows as context only. [D26]

### 5D. Sales projection (a scenario, not a prediction)

1. Demand occasions: non-overlapping, one per person per occasion. [D22]
   - Morning, pass-by: the transit-commuting share (ACS B08301) of residents within 15 minutes of a rapid-transit entrance. Their routes come from the detour model.
   - Morning, home-based: all other residents.
   - Work-based: jobs.
   - Predicted foot traffic and station entries shape attractiveness, never head counts.
2. Huff choice model: each demand point i picks store j with this probability, across every coffee option within 20 minutes:

```latex
P_{ij} = \frac{A_j e^{-\beta t_{ij}}}{\sum_k \left( A_k e^{-\beta t_{ik}} \right)}
```

3. A is attractiveness by brand and format, shaped by foot traffic and station entries [D22]; t is walking time, the extra detour time for the pass-by occasion [D22, D33]; β is distance decay. All three are assumption ranges.
4. Visits = the sum over occasions of occasion pool size × that occasion’s daily purchase probability × choice probability. Pass-by, home-based and work-based each have their own purchase probability, each a Monte Carlo range, not a split of one rate. [D22, D33] Their prior is the NCA Spring 2026 figure of about 18% of adults per day: 66% drank coffee in the past day, and 28% of those had coffee prepared away from home. [D38] Sales = visits × average ticket × operating days.
5. Cannibalization: the drop in the brand’s existing stores’ visits when a candidate is added. Net new sales = candidate sales minus cannibalized sales.
6. Calibration: scale all three occasion purchase probabilities by one common factor so the brand’s modeled average existing store matches its public benchmark range. Their ratios stay uncertain, and the rank-stability check tests them. [D33] Starbucks’ benchmark is the derived $2.41M per North America company-operated coffeehouse from the FY2026 10-K, labeled “derived”. Dunkin’ has none until its franchise disclosure document is obtained, so until then the Dunkin’ projection takes the Risks fallback: a relative index with no dollars. [D38]
7. Monte Carlo: 10,000 draws over β, attractiveness, the three occasion purchase probabilities and ticket [D33]. Report P10, P50 and P90, plus a tornado chart of the drivers, and check that site ranks stay stable across the ratios of the occasion rates. [D22, D33]
8. Break-even orders per day: only in the Excel worksheet with sourced cost inputs; otherwise “insufficient inputs”.
9. Labeling: every number says “projected” and lists its assumptions beside it.

### 5E. Growth projection

1. Article 80 projects by status: under construction, approved and filed. [D65: 2030 horizon; completed projects confirm housing changes for D31]
2. Delivery shares by status are stated scenario inputs, not estimates. People per unit come from the population model.
3. Project residents at a stated horizon and rerun new reach for the finalists.
4. Output: future gain, and the corridors whose case strengthens or weakens.

### 5F. Corridor clustering

1. Features per corridor: residents, jobs, station entries, detour share, predicted foot traffic, competitor density, renter share, households without cars, and student and hospital presence.
2. Standardize, then run k-means and a Gaussian mixture. Choose k by silhouette, BIC and readability.
3. Check stability with bootstrap resampling (adjusted Rand index).
4. Output: a named type per corridor, such as commuter hub, residential, medical or campus, and mixed.

### 5G. Optimization and robustness

1. Pair search: union the new origin IDs first, then sum weights. Enumerate every pair with bit sets; use CP-SAT or PuLP for up to 3 sites.
2. Objectives: (a) access score, (b) projected net new sales at P50, (c) commuter detour gain.
3. Baselines: naive top two, greedy, and random feasible pairs. Run unconstrained and with the distinct-corridor rule.
4. Grid: 3 walk limits × 3 speeds × 5 weights × 2 venue definitions = 90 runs per brand per resident baseline, 180 per brand in all. [D27]
5. Robust label: top three in at least 63 of 90 runs under each resident baseline, with no critical access dispute. A corridor robust under only one baseline is labeled “baseline-sensitive” and gets a field check. [D27] What it can become follows the shortlist rule in Q4. [D31]
6. Regret: the best score minus the selected site’s score, per scenario. Report the worst and median.
7. Reversal: the single setting change that flips each pick, written up as “why this site might be wrong”.

### 5H. Opening hours and earlier opening

1. Collect posted hours (posted\_hours form) for outlets within 15 minutes of each top gap and finalist, all in one dated week.
2. Snapshots: Tuesday 06:30, 07:30, 12:30 and 17:30; Saturday 09:30; Sunday 08:30. For the earlier-opening test, every 15 minutes across the hour before each store’s verified opening time, not a fixed 06:00–07:00. [D28]
3. Earlier opening against a new store over the same hour: unique people and person-minutes.
4. Longwood: 6:30 a.m. coverage with and without institutional counters.

### 5I. Field validation

1. Site review (site\_review form) of every finalist corridor: entrance, frontage, barriers, availability signs, nearby cafés and zoning questions.
2. Pedestrian counts.
   - 3 high-ranked locations and 3 matched comparators, including one attractive location the model ranked low.
   - 2 weekdays and 1 weekend day each, 20-minute sessions, both directions: 18 sessions in all.
   - Freeze the foot-traffic predictions before the first session.
3. Price checks: 6–10 matched Dunkin’ and Starbucks pairs on the same day and channel. Unsweetened iced coffee first, then plain hot coffee or a latte. Record pretax price and listed ounces.
4. Record every decision change (hold or reject) and keep both rankings.

### 5J. Decision assembly

- Per brand: 3 corridors, 1 reserve, 1 rejection, any baseline-sensitive corridors with their field checks and their status under the shortlist rule [D27, D31], best single site, best pair under both objectives, the earlier-opening verdict, the reversal finding, the field checklist and the stop condition.
- mart\_candidate\_card holds every card field, each with its metric ID.

### Gate

- [ ] Candidate identities hold for every candidate.
- [ ] Fixture pair math passes, and the Excel pair audit matches SQL.
- [ ] Independent cross-check of one city total, one neighborhood, one outlet removal and the best pair.
- [ ] Each pick has a documented challenge and a field review.
- [ ] Each model kept or dropped by its register keep rule [D26]; every projection labeled with its assumptions.

### Questions answered

- Core decision questions 1 and 2, Q4, Q5, Q6, Q7, H2 (corridor level), H3, H4, Longwood (timed) and the added question.

## Phase 6: Dashboard, memo and portfolio package

Phase 6 turns the outputs into a Tableau Public story, a one-page memo and a reproducible repo, with every number traceable to its source.

### Tableau Public dashboard: 10 views in 6 chapters

| Chapter | View | Question it answers | Main visuals | Interaction |
| --- | --- | --- | --- | --- |
| Decision | Executive decision | Where should each brand scout first? | Shortlist map, rank against stability, evidence cards | Brand and objective toggles; pick a corridor |
| Compare | From license to door | Which outlets count? | Reconciliation waterfall, completeness bars, exception list | Raw against reviewed layers |
| Compare | Who has the shorter walk? | Where is access unequal? | Four-group map, coverage curves, neighborhood dumbbells | 5, 10 or 15 min; 2020 residents, modeled residents or jobs; border treatment |
| Compare | Does size explain the lead? | How much comes from store count? | Equal-footprint distribution, lead split, remove-one-outlet bars | Store budget; remove one outlet |
| Commute | Coffee on the way | Who can stop on the way to the T? | Direct and via-coffee routes, detour curve, station entries | Origin, station and detour budget |
| Predict | Foot traffic and survival | Where do people walk, and where do stores last? | Predicted foot-traffic map, survival curves by brand and format | Pick a segment or a store type |
| Predict | Projections | What could a site sell, and which corridors grow? | P10–P90 sales per finalist, tornado chart, growth projection | Assumption parameters |
| Expand | Find the next corridor | Which anchor adds the most? | Pareto scatter, stacked gains, corridor types | Pick a candidate |
| Expand | Pick two sites | Which pair works best together? | Best pair against naive pair, access against sales objective | Lock the first site, see its best partner |
| Verify | Can we trust this? | What would change the answer? | Rank heatmap over 90 runs per resident baseline [D27], model validation, source dates, field evidence | Filter failures; reverse the main assumption |

### Design rules

- Cream background and charcoal text. Dunkin’ = orange circles, Starbucks = green squares, both = a purple pattern, neither = gray, unknown = a hatch.
- Text labels and shapes carry meaning, so the dashboard still works in grayscale.
- Every metric tooltip shows its metric ID, numerator, denominator, scenario, source date and an observed, modeled or projected label.
- Missing data shows as missing, never as zero.
- Default view: 10 minutes, street entrances only, 2020 residents.
- Only aggregated, permitted data goes into public\_data.

### One-page memo

- The decision, a short answer per brand and the strongest chart.
- Three reasons, one rejected alternative, the main uncertainty and the next field action.
- The two brands’ decisions stay separate.

### Repo and technical appendix

- README written as a case study, decision first; setup steps and the environment lock.
- Data dictionary, source manifest, SQL, Python, tests, QA report, model cards, attribution and small sample outputs.
- Public-release scrub before the first push: the working tree and the whole Git history are checked for franchisee names, personal fields, restricted data and secrets; history is rewritten if any are found. [D42]
- Technical appendix: the data model, routing assumptions, ML validation tables, one wrong calculation and its correction, limitations, runtime and the sensitivity table.

### Walkthrough video (150 s) [D29]

1. 0–15 s: the decision.
2. 15–35 s: from license to door, and why record counts mislead.
3. 35–60 s: coffee on the way, with the showcase route.
4. 60–90 s: predictions: foot traffic, survival and projected sales.
5. 90–115 s: the two-site choice against the naive pair.
6. 115–135 s: the reversal test.
7. 135–150 s: field evidence and the recommendation.

### Gate

- [ ] Every public number traces to a metric ID and a SQL or Python output.
- [ ] The public-data scrub passes: no personal fields, secrets or unlicensed content; attribution present.
- [ ] SQL, Python and Excel agree on the cross-check numbers.
- [ ] Resume bullets filled only with reproduced numbers.

## Phase 7: Extensions

Phase 7 starts only after v1 ships. Each extension is published only when its own checks pass, and the v1 results stay unchanged beside it.

1. Back Bay/Newbury Sunday comparison.
   - Verify which 2025 Open Newbury dates actually happened, and their hours and route.
   - Choose the outcome first: morning or event-window gate entries at the nearby stations.
   - Reference stations with similar earlier patterns and no spillover; matched regular Sundays by season, weather (NOAA) and service.
   - Difference-in-differences: (event area on event day − event area on comparison day) − (reference area on event day − reference area on comparison day).
   - Add Sunday 08:30 posted hours for Back Bay outlets. Label the answer observed mobility; drop to a descriptive comparison if the controls fail.
2. React/MapLibre route explorer.
   - Pick any origin and station and see the direct and via-coffee routes, all precomputed.
   - A proposed point snaps only to an approved candidate anchor, with the distance moved shown.
3. LLM features with the the automated process API.
   - Pre-label messy venue text (gate, concourse, hospital lobby) for the review queue. Every label is still reviewed.
   - An “ask the analysis” chat that answers only from the published metric tables and shows the metric ID behind each answer.
4. Data refreshes.
   - The 2021–2025 ACS, a newer Overture release and a new license snapshot. Rerun, then publish a diff of what changed.
5. Greater Boston.
   - Cambridge, Somerville and Brookline, only after checking each city’s licensing data.
   - Show coverage completeness before any cross-city ranking.
6. Other playbook studies, such as the drive-through screen, only with enough evidence.

## ML standards

Every model follows the same rules: point-in-time features, spatial validation, a baseline it must beat, tracked runs and a model card. Keep thresholds below are proposed. The register is the single source for baselines and keep rules; phase sections follow it. [D26]

### Model register

| Model | Question | Label | Method | Baseline | Validation | Keep rule |
| --- | --- | --- | --- | --- | --- | --- |
| Store matching | Are two records the same outlet? | Hand-labeled pairs | Splink or logistic regression | Name match within 75 m | Held-out pairs: precision, recall, F1 | Beats the rule on F1, in at least 80% of paired bootstrap resamples of the test pairs; else tied, context only [D70] |
| Population | How many people live here now? | 2020 household population | LightGBM regression | A: units × household size (keep rule). B: 2020 block shares, comparison only [D19] | Neighborhood folds on 2020 data: MAE, block-group error; B compared on housing-changed blocks (2010→2020 backtest on harmonized FY11 and FY21 definitions [D36]) or side by side [D19] | Beats baseline A on held-out neighborhoods [D19], in at least 80% of paired bootstrap resamples of the blocks; else tied [D70] |
| Foot traffic | How many people walk past? | MPO street counts only; station entries are a feature [D23]; P counts from every MPO town, count year as a feature [D35] | LightGBM with quantiles | Log-linear direct-demand model | Leave-town-out [D35]: log RMSE, Spearman; final test on the 16 Boston locations and the field counts [D35] | Beats the baseline on Spearman, in at least 80% of paired bootstrap resamples of the locations; else tied, index fallback [D70]; fewer than 40 regional locations: dropped, index fallback [D35] |
| Survival | Would a store here last? | Store lifetimes and closures; delayed entry for left-truncated stores [D21]; Phase 2 store-life rules, at least 50 real closures among stores with observed openings [D34, D39] | Cox model (interpretable); random survival forest [D26] | Kaplan–Meier by brand and format [D26] | Spatial folds: C-index, integrated Brier score | Cox: C-index of at least 0.60 and beats Kaplan–Meier. Random survival forest: also beats Cox on stores with observed openings [D21, D26]. Each comparison in at least 80% of paired bootstrap resamples of the stores; else tied [D70] |
| Suitability | Does this place fit the brand? | Brand outlets, positive-unlabeled | PU learning with LightGBM; no predicted foot traffic [D32] | Rank by jobs plus residents within 10 min | Temporal holdout with features as of the cutoff year [D25]: AUC, precision in top 10% | AUC of at least 0.60 and beats the baseline, in at least 80% of paired bootstrap resamples (openings and unlabeled points resampled separately); else tied, context only [D70] |
| Corridor types | What kind of corridor is this? | None | k-means; Gaussian mixture | None | Silhouette, BIC, bootstrap stability | Stable and readable clusters; stable (ARI at least 0.6) in at least 80% of bootstrap refits [D70] |

### Rules

- Point-in-time features: every feature row has an as-of date, and training joins only features dated before the label event.
- Leakage checks: a store never contributes to its own features, and suitability never sees same-brand distance or density.
- Survival features come from each store’s opening year; features with no history are static and listed as static in 5B. [D20]
- Foot-traffic labels are MPO street counts only; station entries are features. [D23] Labels come from every MPO town, with count year as a feature, and folds leave whole towns out. [D35]
- Spatial validation: folds split by neighborhood, so nearby blocks never sit in both training and test data.
- Small data first: simple models, regularization and a small parameter grid. No large hyperparameter search.
- Uncertainty: quantile models or conformal intervals for predictions; Monte Carlo for projections.
- Interpretation: a SHAP summary per model and the top drivers on every evidence card.
- Tracking: MLflow logs data hashes, parameters, seed, metrics, baseline metrics and the keep or drop decision.
- Model card per model: purpose, data and vintage, features, validation, baseline comparison, limits, and intended and prohibited uses.
- Reproducibility: seed 20261223 everywhere; the same inputs give the same metrics.
- Wording: predictions say “modeled”, projections say “projected” and counts say “observed”.
- Prohibited uses, written into every card: no claims of actual sales, customer counts, market share or a chain’s intent.

## Tests and acceptance criteria

A phase gate passes only when its tests pass. A failed test holds the affected outputs, never the whole project.

### Data and analysis tests

| Test | Condition | If it fails |
| --- | --- | --- |
| Input integrity | Expected type, schema, checksum and vintage; no challenge page or truncated file | Quarantine the file, keep the last accepted version, mark the module unavailable |
| License control | Both name searches, missing coordinates and venue subset compared with the dated audit | Reconcile; never force new files to match old counts |
| Spatial completeness | Returned ArcGIS feature IDs equal the expected unique count | Fix paging, geometry repair or CRS |
| Keys | No duplicate keys at outlet, origin, scenario, walk, gain or portfolio grain | Recover the full grain; never delete rows arbitrarily |
| Identity | Two gates at one address stay separate; two doors of one café count once | Review entity links and door handling |
| Population control | Boston 2020 blocks sum to 675,647; the 102 crosswalk-only blocks have 0 residents in N02 [D40] | Resolve geography, water, group quarters or version differences |
| Employment | Jobs reconcile through every join; zero-resident job blocks survive | Repair ID padding, crosswalk or join |
| Routing fixtures | Directed edge, barrier, bridge, entrance, isolated component and connector cases pass | Block citywide metrics until fixed |
| Boundary precision | 600.0 s qualifies at 10 minutes; 600.1 s does not | Remove rounding before classification |
| Travel sanity | No negative extra walk; network length at least the straight-line length | Inspect snapping, units and directed costs |
| Time rules | Overnight hours, split intervals, holiday exceptions, unknown host access and exact closing times behave | Hold time-specific outputs; keep structural ones |
| Access partition | Dunkin’ only + Starbucks only + both + neither + unknown = full base, per weight | Check joins and denominators |
| Monotonicity | Coverage never falls as the threshold grows or an outlet is added | Inspect cutoffs, filters and cache keys |
| Coverage bounds | Known-open reach ≤ possible-open reach ≤ structural reach | Fix unknown-hours and venue logic |
| Station controls | Split labels reconcile; parent entries never repeated per door | Limit to audited stations |
| Candidate identities | Gross = new + overlap; new = rival-only + neither + rival-unknown | Inspect origin counts and rival scope |
| Portfolio math | The fixture returns every pair and triple in the Appendix | Rebuild the union logic |
| Optimization | The exact best pair scores at least as well as every baseline | Compare choice sets, ties, exclusions and solver status |
| Stability | All 90 runs per resident baseline have unique IDs per brand; failed runs carry an explicit status [D27] | Withhold stability claims |
| Manual checks | At least 12 varied routes and every shortlisted frontage inspected | Fix errors and rerun the affected areas |
| Independent cross-check | One city total, one neighborhood, one removal and the best pair agree across SQL, Python and Excel | Hold the affected headline |
| Public release | No personal fields, franchisee names, secrets, restricted data, unlicensed tiles or unlabeled synthetic numbers, in the working tree or the Git history [D42] | Remove or aggregate, then review attribution |

### ML and projection tests

| Test | Condition | If it fails |
| --- | --- | --- |
| Feature timing | No feature is dated after its label event | Rebuild features point-in-time |
| Split integrity | No town [D35], neighborhood or count location sits in both training and test folds | Rebuild the folds |
| Baseline | Each kept model meets its model-register keep rule on held-out data [D26] | Drop the model and use the fallback |
| Population comparison | Baseline B is never the keep rule; it is reported on housing-changed blocks (backtest) or side by side [D19] | Fix the validation report |
| Prediction sanity | Predictions are non-negative; population totals reconcile within tolerance | Inspect features and targets |
| Survival censoring | Open stores are censored; relocations never count as closures | Fix store-history logic |
| Store lives | The same business at the same address, reissued within 12 months, is one life [D34]; opening is the earlier of issue date and first inspection, so no license is dropped for a missing issue date; stores first seen before 2008-01-01 enter neither survival model [D39] | Fix store-history logic |
| Left truncation | Stores open before the history start enter at the history start or are excluded; none enters the random survival forest; no entry date precedes the history start [D21] | Fix entry times in fact\_store\_history |
| Huff shares | Choice probabilities sum to 1 for every demand point | Fix the denominator set |
| Huff occasions | Pass-by plus home-based residents equal each origin’s residents with no overlap; foot traffic and station entries enter only through attractiveness [D22] | Fix the occasion build |
| Occasion rank stability | Site ranks are reported across the Monte Carlo ratios of the occasion purchase probabilities [D22, D33] | Withhold the sales ranking |
| Cannibalization bound | Cannibalized visits never exceed the existing stores’ visits | Inspect the before and after runs |
| Projection order | P10 ≤ P50 ≤ P90 for every site and pair | Inspect the Monte Carlo summary |
| Reproducibility | The same seed gives the same metrics and percentiles | Pin seeds and package versions |
| Labels | Every modeled or projected number in public output carries its label | Hold the output |

### Tolerances

- Counts match exactly. Independently rounded rates agree within 0.01 percentage point.
- At least 98% of each weight sits in a reviewed route state; a technically valid disconnected origin counts as resolved.
- A winner is held whenever the uncertainty could reverse it.

### Hand audits

- Logan: two same-address gates, security side checked, both excluded from the street map.
- Boundary: one Boston origin whose nearest outlet is outside the city, rerun with external stores excluded.
- Station: one direct walk and two via-coffee walks recalculated by hand.
- Pair: in Excel, union the unique origin IDs, drop the already-served ones and match the SQL totals.
- Rank reversal: one setting change traced through to the reordered candidates.
- Models: three predictions per model traced from raw features to output.

## Risks and fallbacks

Every risk has a fallback that keeps v1 shippable, and none of them blocks the core access analysis.

| Risk | Early sign | Fallback |
| --- | --- | --- |
| The license portal serves a challenge page | HTML arrives instead of CSV | Use the manually downloaded official CSV as an explicit input |
| The inspection history lacks closures | Fewer than 50 real closures after the Phase 2 store-life rules [D34], among stores with observed openings [D39] | Descriptive survival curves only; older Overture releases as a cross-check |
| Too few pedestrian counts | Fewer than 40 count locations: Boston has 16, so the MPO region is checked next [D35] | An activity index labeled “index”, validated against the counts and field sessions; the model is reported as dropped [D35] |
| Assessment fields differ between FY21 and FY26 | The Phase 1 schema check | The simple dasymetric method |
| Posted hours are sparse | Many outlets with unknown hours | Structural access; the earlier-opening test only where hours are verified |
| A geospatial package fails on Windows | Import or install errors | conda-forge, then WSL2 |
| Citywide routing is slow | A run takes over an hour | Tighter cutoffs, caching, then igraph |
| Models overfit the small samples | Validation scores far below training scores | Simpler models, fewer features, the stop rule |
| No usable public sales benchmark | 10-K or Item 19 figures unusable; Dunkin’s Item 19 counts as unusable until the document itself is obtained [D38] | Show the projection as a relative index, with no dollars |
| The pinned Overture release is gone | Release not listed | Pin the nearest supported release and log the change |
| The best pair ties the naive pair | Zero difference | Report the tie and lead with another validated finding |
| Field sessions are disrupted | Rain, events or construction | Repeat the session and record the conditions |
| Terms-of-use limits | A source forbids bulk copying | Manual, dated checks only, with attribution kept |

## the automated pipeline workflow and manual tasks

The automated pipeline builds one phase per session from the repo’s the local working notes. You make every judgment call the analysis depends on.

### Files the automated pipeline reads

- docs/playbook.md: the uploaded Boston Coffee Playbook.
- docs/plan.md: this doc, exported as Markdown.
- config/boston.json: sources, settings, form templates and the fixture.
- the local working notes: the honesty rules, decisions D01–D33 [D19–D33], the current phase, Windows commands, the never-invent list and the model stop rules.

### Session pattern for every phase

1. The automated pipeline reads the local working notes, the playbook and this plan’s section for the phase.
2. It writes a task plan for the phase; you approve it before any code.
3. It implements task by task with tests, committing after each task.
4. It stops at the gate and reports commands run, exact row counts, test results, exceptions, data lineage and open decisions.
5. You review the gate checklist, tick it off and tag the release (phase-1, phase-2 and so on).

### Phase prompt template

```text
Work on Phase N of the Boston Dunkin’ vs. Starbucks project.
Read the local working notes, docs/playbook.md and the Phase N section of docs/plan.md.
Write a task plan for Phase N first and wait for my approval.
Use Windows-compatible commands. Implement with tests and commit after each task.
Do not invent outlets, foot traffic, sales, closures or available properties.
Label every modeled number "modeled" and every projected number "projected".
Stop at the Phase N gate and report commands, row counts, test results,
exceptions, data lineage and open decisions.
```

### Your manual tasks

| Phase | Task |
| --- | --- |
| 1 | Download any file the portals block; approve the go or no-go for each ML label source |
| 2 | Label 150–300 matching pairs; adjudicate every outlet; check Logan, North Station and Longwood. Under D45: the uncertain band, the 40-link audit and a short locator checklist after matching [D45] |
| 3 | Hand-check at least 12 routes in QGIS |
| 4 | Review model validation and approve keep or drop for the population and foot-traffic models |
| 5 | Collect posted hours; review candidate exclusions; run site reviews, 18 count sessions and the price checks; obtain the Dunkin’ franchise disclosure document from a state registry [D38]; make the final picks |
| 6 | Write the memo, record the walkthrough and fill the resume bullets with reproduced numbers |

## Appendix

These values go into config/boston.json in Phase 1. “Playbook” values come from the uploaded playbook; “proposed” values were set during planning and can change only through the decisions log.

### Settings

| Setting | Value | Origin |
| --- | --- | --- |
| Walking speed | 80 m/min; 60 and 96 for sensitivity | Playbook |
| Walk thresholds | 300, 600 and 900 s; cache to 1,200 s | Playbook |
| Routing buffer | 2.5 km; 4 km check; city-only diagnostic | Playbook |
| Snap limits | Flag over 50 m; quarantine over 100 m | Playbook |
| Merge candidates | Same brand within 75 m, never merged on distance alone | Playbook |
| Candidate spacing | One point per 100 m of frontage; 50 m test | Playbook |
| Strategy weights α | 1, 0.75, 0.5, 0.25, 0 | Playbook |
| Equal-footprint resampling | 1,000 draws, seed 20261223 | Playbook |
| Detour budgets | 1, 2, 3 and 5 min; service time 0, 2 or 5 min shown separately | Playbook |
| Station eligibility | Within 15 min of a rapid-transit entrance | Playbook |
| Tie band | ±60 s | Playbook |
| Robust label | Top three in at least 63 of 90 runs under each resident baseline [D27] | Playbook; D27 |
| Shortlist rule | Both baselines: shortlist. Modeled only: eligible if the population model met its keep rule, after a field check confirms the housing change, labeled “baseline-sensitive”. 2020 only: reserve at most, unless the population model was dropped. Model dropped: the 2020 baseline decides alone [D31] | D31 |
| Transit window | 06:30–09:30 weekdays, America/New\_York; at least 10 valid weekdays per month | Playbook |
| Hour snapshots | Tue 06:30, 07:30, 12:30, 17:30; Sat 09:30; Sun 08:30 | Playbook |
| Earlier-opening window | The hour before each store’s verified opening, in 15-minute steps [D28] | D28 |
| Foot-traffic station feature | Weekday 07:00–09:00, four half-hour slots [D23] | D23 |
| Foot-traffic count years | Count year as a feature [D24, D35] | D24; D35 |
| Foot-traffic labels | Weekday 7–9 a.m. P counts from every MPO town; folds leave whole towns out; final test on the 16 Boston locations and the 18 field sessions; under 40 regional locations: activity index labeled “index”, model dropped [D35] | D35 |
| Crossing penalty | +15 s per major crossing, as a sensitivity | Playbook |
| Routing target | At least 98% of weight in a reviewed route state | Playbook |
| Cross-validation | 5 folds grouped by neighborhood; seed 20261223 | Proposed |
| Survival horizons | 3 and 5 years | Proposed |
| Model keep thresholds | C-index and temporal AUC of at least 0.60; beat the baseline | Proposed |
| Monte Carlo draws | 10,000 | Proposed |
| Relocation rule | Same brand within 400 m and 12 months | Proposed |
| Store-life rules | Same brand, or same normalized name, at the same address, reissued within 12 months: one life (the window covers the 304-day 90th-percentile inspection gap) [D34, D39]. Opening: the earlier of issue date and first inspection. History start 2007-01-01; first seen before 2008-01-01: opening unknown, excluded from the survival models [D39] | D34; D39 |
| Population check | City total within ±3% of the latest Census estimate | Proposed |
| Label feasibility | At least 50 real closures after the store-life rules [D34], among stores with observed openings, lower “same business” count [D39]; at least 40 count locations across MPO towns [D35] | Proposed; D34; D35; D39 |
| City boundary | Membership: S08 water-included polygon; map display: S08 water-excluded polygon [D37]; outside but within 100 m: flagged for review [D41]; inside another S16 town: cross-border context, only points in no town go to review [D44] | D37; D41; D44 |
| Sales benchmarks | Starbucks: $2.41M per North America company-operated coffeehouse, derived from the FY2026 10-K; Dunkin’: none until the franchise disclosure document is obtained [D38] | D38 |
| Purchase-probability prior | About 18% of adults per day: NCA Spring 2026, 66% past-day × 28% of them away from home [D38] | D38 |

### Data collection forms

| Form | One row is | Columns |
| --- | --- | --- |
| outlet\_review | One dated evidence decision | review\_id, date, source\_id, source\_record\_id, outlet\_id, venue\_id, brand, host, format, access\_tier, entrance description, entrance lat and lon, evidence note, decision, reason, review method, confidence |
| posted\_hours | One outlet, channel, weekday and interval | outlet\_id, channel, weekday, open, close, closes next day, valid from, valid to, host limits, source, observed date |
| field\_observation | One timed session at one screenline | session\_id, location\_id, screenline, direction, date, start, end, count, interruptions, weather, events, construction, notes |
| price\_check | One product at one outlet on one date | check\_id, date, outlet\_id, brand, channel, product, size name, listed ounces, recipe, pretax price, promotion, available |
| site\_review | One candidate review | review\_id, candidate\_id, corridor\_id, date, frontage, public entrance, barriers, availability signs, nearby cafés, zoning questions, decision, next test |

Field forms record no faces, plates, names, device identifiers or individual movements.

### Eight-origin test fixture

The fixture has 450 residents and 370 jobs. Existing stores already serve 50 residents and 115 jobs.

| Origin | Reached by | Residents | Jobs | Status |
| --- | --- | --- | --- | --- |
| O1 | X | 70 | 5 | Not yet served |
| O2 | X and Y | 100 | 25 | Not yet served |
| O3 | X and Y | 80 | 15 | Not yet served |
| O4 | Y and Z | 60 | 80 | Not yet served |
| O5 | Z | 90 | 30 | Not yet served |
| O6 | Z | 0 | 100 | Not yet served, jobs only |
| O7 | X | 30 | 35 | Already served |
| O8 | None | 20 | 80 | Already served |

| Selection | New residents | New jobs |
| --- | --- | --- |
| X | 250 | 45 |
| Y | 240 | 120 |
| Z | 150 | 210 |
| X + Y | 310 | 125 |
| X + Z | 400 | 255 |
| Y + Z | 330 | 250 |
| X + Y + Z | 400 | 255 |

- X returning 280 means already-served residents were counted.
- X + Y returning 490 means the overlap was counted twice.
- The fixture stays isolated from Boston results.

### Starter metric dictionary

| Metric ID | Definition | Unit |
| --- | --- | --- |
| reach\_res\_600 | 2020 residents with a brand entrance within 600 s | People |
| share\_res\_600\_low, share\_res\_600\_high | Lower- and upper-bound shares of Boston residents | % |
| group\_share\_d, \_s, \_both, \_neither, \_unknown | Four access groups plus unknown | % |
| walk\_adv\_s | Starbucks walk minus Dunkin’ walk | Seconds |
| detour\_share\_120 | Eligible residents with at most 120 s of extra walk | % |
| ef\_percentile | Smaller chain’s reach within the equal-footprint distribution | Percentile |
| new\_res, new\_jobs | Weight newly covered by a candidate or set | People, jobs |
| score\_alpha | 100 × \[αR + (1 − α)J\] | Weighted points |
| top3\_runs | Runs with a top-three finish, out of 90, per resident baseline [D27] | Count |
| regret\_max | Worst regret across runs | Weighted points |
| ped\_am\_p50 | Modeled weekday 7–9 a.m. pedestrians per hour | People per hour |
| surv\_5y | Modeled 5-year survival probability | Probability |
| suit\_pctl | Suitability percentile | Percentile |
| sales\_net\_p10, \_p50, \_p90 | Projected net new annual sales | USD |
| cannib\_share | Share of projected sales taken from the brand’s own stores | % |

### Resume bullet templates

Fill the brackets only with reproduced numbers. If a result is a tie, say so or use another validated finding.

- Built an ML location-intelligence pipeline (Python, DuckDB Spatial, LightGBM, survival analysis) over \[N\] verified Dunkin’ and Starbucks outlets in Boston, predicting street-level foot traffic and 5-year store survival with spatial cross-validation.
- Optimized two-site expansion across \[N\] candidate corridors with integer programming; the best pair reached \[X\] more residents than the two top individual sites, with projected net sales of \[P10–P90\] after cannibalization.
- Reconciled \[N\] license records to \[M\] physical outlets and published a Tableau Public dashboard and decision memo, with every metric traced to its source.
