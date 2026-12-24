# Phase 5 task plan: Expansion, ML scoring, projections and field validation

Written and approved 24 Dec 2026 by the automated process under D51 (not human-reviewed). Source of truth: `docs/plan.md` (Phase 5). Seed 20261223. Command: `python -m coffee scenarios --steps candidates,gains,survival,suitability,sales,corridors,optimize,hours,field,assemble`.

## 1. Gate (docs/plan.md, Phase 5)

- [x] Candidate identities hold for every candidate.
- [x] Fixture pair math passes, and the Excel pair audit matches SQL.
- [x] Independent cross-check of one city total, one neighborhood, one outlet removal and the best pair.
- [x] Each pick has a documented challenge and a field review.
- [x] Each model kept or dropped by its register keep rule [D26]; every projection labeled with its assumptions.

## 2. Scope under D51 (D63)

| Plan item | Here | Why |
| --- | --- | --- |
| 5A candidates and gains | built | data in hand (S12 parcels, Phase 3 graph) |
| 5B survival | built: Kaplan–Meier, Cox, random survival forest | go from Phase 2 (87 closures). Features are limited to what has history; anything static is labeled |
| 5C suitability | built: PU learning with a temporal holdout | — |
| 5D sales | built for Starbucks in dollars (derived benchmark); Dunkin' as a relative index [D64] | D38 |
| 5E growth | built: S31 acquired 24 Dec 2026; 2030 horizon, delivery shares as scenario inputs [D65] | completed Article 80 housing is the D31 housing-change desk check [D65] |
| 5F corridors | built | — |
| 5G optimization | built: every pair enumerated (sparse union matrix), three objectives (access, projected sales, commuter detour), Pareto frontier, H2, the 180-run grid | at most 2 sites, so no solver is needed for 3 |
| 5H hours | desk check from OSM `opening_hours` tags, dated, labeled "desk check" | brand locators cannot be checked (D52) |
| 5I field counts and price checks | **dropped under their stop rule**, reported | they need a person in Boston; menu prices sit on brand sites that bar automated access or are unverified |
| 5I site review | desk check from parcels, OSM, zoning (S13), the entrance rules and the case notes | — |
| 5J assembly | built: `mart_candidate_card` and `reports/05_decision.md` | — |

## 3. Review log

| Item | Date | Outcome |
| --- | --- | --- |
| Plan approval | 24 Dec 2026 | Approved by the automated process under D51 (not human-reviewed), with D63 (scope). |
| 5A–5C | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). 1,737 candidates, identities hold (10,404 rows); Cox kept (C-index 0.645 vs KM 0.618), RSF dropped (0.609); suitability kept for both brands (Dunkin' 0.670 vs 0.498; Starbucks 0.731 vs 0.730, margin +0.001, read as adding nothing). D64 logged. |
| 5D–5J | 24 Dec 2026 | Decided by the automated process (D51). Sales projected for the top 200 per brand (10,000 draws); S31 acquired and growth projected to 2030 (D65); corridor types k = 3, ARI 0.94; no corridor meets D27 for either brand, so zero shortlisted and the bar is not lowered (D66); exit-only GTFS doors excluded and everything downstream rerun (D67); field counts and price checks dropped (D63), site review a desk check; both base-setting picks on zoning hold. |
| Gate | 24 Dec 2026 | Checked and tagged `phase-5` by the automated process under D51 (not human-reviewed). `reports/05_gate_report.md`. |
