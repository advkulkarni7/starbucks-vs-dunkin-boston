# Phase 5 task plan: Expansion, ML scoring, projections and field validation

Written and approved 24 Dec 2026 by the automated process under D51 (not human-reviewed). Source of truth: `docs/plan.md` (Phase 5). Seed 20261223. Command: `python -m coffee scenarios --steps candidates,gains,survival,suitability,sales,corridors,optimize,hours,field,assemble`.

## 1. Gate (docs/plan.md, Phase 5)

- [ ] Candidate identities hold for every candidate.
- [ ] Fixture pair math passes, and the Excel pair audit matches SQL.
- [ ] Independent cross-check of one city total, one neighborhood, one outlet removal and the best pair.
- [ ] Each pick has a documented challenge and a field review.
- [ ] Each model kept or dropped by its register keep rule [D26]; every projection labeled with its assumptions.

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
