# Phase 4 task plan: Boston baseline, population model and foot-traffic model

Written and approved 24 Dec 2026 by the automated process under D51 (not human-reviewed). Source of truth: `docs/plan.md` (Phase 4). Seed 20261223. Order: 4A with 2020 residents and jobs first, then 4B (modeled residents join 4A), then 4C.

## 1. Gate (docs/plan.md, Phase 4), ticked 24 Dec 2026 by the automated process under D51 (not human-reviewed)

- [x] The four groups plus unknown add up to the full base for every weight.
- [x] At least 98% of each weight sits in a reviewed route state.
- [x] Bound order and monotonicity tests pass.
- [x] The population model is kept (beats baseline A on held-out neighborhoods) or dropped with the fallback in place. [D19]
- [x] The foot-traffic model is kept (beats its baseline) or reported as dropped, with the activity index, labeled "index", in place. [D35]

## 2. 4A: access baseline (`python -m coffee baseline`)

1. **Citywide matrix** (Phase 3 engine, D29 cache):
   - **Origins:** every Boston origin point.
   - **Doors:**
     - primary and secondary outlet entrances;
     - context stores across the border, inside Boston plus 4 km;
     - Logan counters at their outlet points, for the naive-map diagnostic only.
   - Per-door Dijkstra (1200 s cutoff); every origin keeps two doors per brand.
2. **Route states for every origin:** `reached` (a door within the cutoff), `beyond`, `disconnected` or `failed_snap`.
   - A reviewed state is any snap status reviewed in Phase 3: ok, flagged, or moved within its block.
   - Unknown (failed or excluded) weight stays in the denominator. Its lower bound counts it as not reached and its upper bound counts it as reached.
3. **Metrics at 5, 10 and 15 min** for 2020 residents, jobs and (after 4B) modeled current residents, under both venue definitions (primary; primary + secondary):
   - reach with bounds;
   - the four groups plus unknown;
   - relative advantage (Starbucks seconds − Dunkin' seconds, ±60 s tie);
   - median and 90th-percentile walk ("over 20 min" when censored);
   - options within reach (0, 1, 2+);
   - brand-exclusive access;
   - the café gap (no coffee-first competitor within reach, D53 narrow layer).
4. **Q1:** the four-group map, coverage curves and neighborhood comparisons. Decision rule: the leader is the brand with the higher 10-minute resident reach under the primary set; a difference within 1 percentage point is a tie (proposed in D59).
5. **Q2, equal footprint:**
   - k = the smaller chain's in-city outlet count.
   - 1,000 seeded draws of k from the larger chain.
   - Run once with external stores excluded for both brands, then with each brand's external stores fixed.
   - The lead is split into extra stores and placement, for residents and for jobs.
6. **Q3:** the leader by neighborhood under residents, jobs and the 2-minute detour, with the tie band.
7. **Signature question:**
   - Eligible origins are within 15 min of a rapid-transit entrance: GTFS entrances whose parent station is served by route type 0 or 1. The nearest such entrance is fixed for both brands.
   - Extra walk at budgets of 1, 2, 3 and 5 min.
   - Cases where the nearest café is not the smallest detour.
   - Alternate-entrance and alternate-station scenarios.
8. **Diagnostics:**
   - head-to-head (a rival within 5 min, both ways);
   - same-brand density;
   - straight-line error (800 m radius against 600 s by network);
   - border effect (Boston-only against 2.5 km and 4 km buffers);
   - remove-one-outlet impact and backup access;
   - Logan: the naive map against the street-only map, for East Boston.
9. **Outputs:** `mart_origin_access`, `report_metric` rows, and `reports/04_access.md` with figures.

## 3. 4B: population model (`python -m coffee models --steps population`)

1. **Target:** 2020 household population per block = POP20 − group quarters (N02 P5).
2. **Features:** FY21 assessment, as of 1 Jan 2020, aggregated to blocks by parcel location:
   - residential units by building type, condo units, living area, bedrooms, year built and land-use mix;
   - plus HOUSING20.
3. **Baselines:**
   - A = units × ACS household size × occupancy, by block group (ACS B25010 and B25002). A is the keep rule.
   - B = block-group totals spread by 2020 shares (comparison only) [D19].
4. **Model:** LightGBM on log household population, GroupKFold by neighborhood (5 folds).
   - Report MAE, RMSE and block-group error.
   - Keep the model only if it beats A on held-out neighborhoods [D17, D19].
5. **FY11 backtest** when the unit and building-type harmonization is credible; otherwise B is shown side by side [D36].
6. **Prediction:** on FY26 features, with 2020 group quarters added back. City-total check: within ±3% of the latest city estimate, when one is loaded.
7. **Fallback:** baseline A.

## 4. 4C: foot-traffic model (`python -m coffee models --steps foot_traffic`)

1. **Labels:** MPO weekday P counts, 7–9 a.m., normalized to pedestrians per hour, from every MPO town [D23, D35].
   - Years 2020–2021 excluded; count year is a feature.
   - At least 40 qualifying locations are needed, else the index fallback.
2. **Features** with statewide coverage only:
   - jobs and residents within 400 m and 800 m by network;
   - station entries within 400 m (S24, 7–9 a.m.);
   - OSM food and retail density, betweenness and intersection density;
   - college and hospital proximity;
   - distance to downtown.
3. **Baseline:** a log-linear direct-demand regression on five features.
4. **Model:** LightGBM with monotone constraints, plus P10, P50 and P90 quantile models.
   - Leave-town-out folds.
   - Spearman correlation must beat the baseline.
   - Final test: the 16 Boston locations. The 18 field sessions are Phase 5 desk-replaced or dropped [D51].
5. **Fallback:** a composite activity index labeled "index".

## 5. Review log

| Item | Date | Outcome |
| --- | --- | --- |
| Plan approval | 24 Dec 2026 | Approved by the automated process under D51 (not human-reviewed). |
| 4A | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). D59 (analysis definitions) and D60 (fragment re-snap: 113 of 133 'disconnected' origins were OSM fragments near the main graph) logged. Q1 leader Dunkin' (10-minute resident reach 52.3% against 22.4%, primary set; modeled). Q2: the lead is mostly extra stores. Gate checks for groups, bounds, monotonicity and the 98% reviewed share pass. `reports/04_access.md`. |
| 4B, 4C | 24 Dec 2026 | Decided by the automated process (D51). Population kept: held-out MAE 16.84 against 20.55 (D61 calibrated units). Foot traffic kept: leave-town-out Spearman 0.790 against 0.637; Boston test 0.745 (D62 residual bands). |
| Gate | 24 Dec 2026 | Checked and tagged `phase-4` by the automated process under D51 (not human-reviewed). `reports/04_gate_report.md`. |
