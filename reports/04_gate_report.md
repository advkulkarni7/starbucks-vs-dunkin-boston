# Phase 4 gate report: Boston baseline, population model and foot-traffic model

Prepared 24 Dec 2026.

**Provenance [D51]:** the task plan, every modeling and analysis call, this gate's ticks and the `phase-4` tag were **decided by the automated process, not human-reviewed**. Walk times, modeled current residents and foot traffic are **modeled**. 2020 residents and jobs are **observed**. Model scores are agreement with the observed labels on held-out data.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| The four groups plus unknown add up to the full base for every weight | **Met** | Checked for every set × weight × threshold (2 × 3 × 3) in `reports/04_access.md`; tested in `tests/test_access.py`. |
| At least 98% of each weight sits in a reviewed route state | **Met** | 2020 residents 99.999%, jobs 99.7%, modeled current residents 99.9996%. |
| Bound order and monotonicity tests pass | **Met** | Lower ≤ upper everywhere; reach never falls as the threshold grows. Both are checked in the report and in tests. |
| The population model is kept, or dropped with the fallback in place [D19] | **Met (kept)** | See note 1. |
| The foot-traffic model is kept, or dropped with the index in place [D35] | **Met (kept)** | See note 2. |

1. **Population model:** held-out MAE per block **16.84** against baseline A's **20.55** (GroupKFold by neighborhood). It is ahead in all five folds.
   - Block-group MAE: 111 against 149.
   - RMSE is slightly worse than A's (38.5 against 37.8), so errors on a few large blocks are larger. The model card says so.
   - `models/population/model_card.md`
2. **Foot-traffic model:**

   | Test | Model | Baseline |
   | --- | ---: | ---: |
   | Leave-town-out Spearman | **0.790** | 0.637 |
   | Leave-town-out RMSE (log) | 1.04 | 1.34 |
   | 16 Boston locations, Spearman | 0.745 | 0.365 |

   - Labels: 74 regional locations in 25 towns (D35).
   - The Boston figures come from a model trained on the other towns.
   - `models/foot_traffic/model_card.md`

## Answers (modeled walk times; residents and jobs observed)

- **Q1: who has the shorter walk citywide.** The leader is **Dunkin'** (D59 rule).

  | Weight (10 minutes, primary set) | Dunkin' | Starbucks |
  | --- | ---: | ---: |
  | 2020 residents | 52.3% | 22.4% |
  | Jobs | 76.7% | 65.2% |
  | Modeled current residents | 52.6% | 23.0% |

  - 78.0% of residents are closer to a Dunkin' door (±60 s tie band).
- **Q2: the equal footprint.** With Starbucks' 24 in-city street outlets as k, Dunkin's lead for residents is mostly extra stores: 26.9 of the 29.9 percentage points; placement adds 3.0.
  - For jobs, placement is negative (−15.7 points). Starbucks' 24 outlets reach more jobs than a random 24 of Dunkin's would.
- **Q3: where the leader changes.**
  - Starbucks leads for residents in Back Bay, the North End, Beacon Hill, Longwood and Bay Village.
  - Downtown and the Leather District are ties; Dunkin' leads elsewhere.
  - The 2-minute-detour leader differs in several neighborhoods; see `reports/04_access.md`.
- **Signature question:** 407,575 residents live within 15 minutes of a rapid-transit entrance.

  | Passing the brand's door adds at most | Dunkin' | Starbucks |
  | --- | ---: | ---: |
  | 2 minutes | 28.0% | 4.4% |
  | 5 minutes | 49.1% | 12.7% |

- **Allston/Brookline:** in Allston, 10-minute resident reach rises from 16,110 to 20,214 for Dunkin' and from 10,687 to 14,426 for Starbucks when stores across the border are counted.
- **Logan:** a naive map that treats Logan counters as walk-up adds 596 East Boston residents within 10 minutes of Dunkin' and 1,902 for Starbucks, none of them real.

## Commands run

```powershell
conda activate coffee
python -m coffee audit --config config/boston.json --steps acquire --sources S19
python -m coffee baseline --steps matrix,metrics
python -m coffee models --steps population,foot_traffic
python -m pytest
ruff check .
```

The environment gained `lightgbm` 4.7.0 and `shap` 0.54.1 from conda-forge. The lock was re-exported (278 packages), and BLAS is still OpenBLAS.

## Exact row counts

| Table | Rows |
| --- | ---: |
| od_access | 49,009 |
| od_transit + door_transit | 45,001 |
| mart_origin_access | 6,156 |
| pred_population | 6,077 blocks |
| pred_foot_traffic | 268,394 segments |
| report_metric (Q1 reach) | 2 sets × 3 weights × 3 thresholds × 2 brands = 36 rows |

## Exceptions and fixes during the phase

- **D60:** 113 of 133 "disconnected" origins (10,397 residents) were on OSM fragments near the main graph. They were re-snapped, leaving 154 residents genuinely disconnected.
- **D61:** assessor units are missing for apartment land uses. An assessor-unit baseline counted 188,876 units against 301,702 Census units and would have been a straw man, so units are calibrated to HOUSING20.
- **ACS sentinels:** the summary files' negative codes were first read as numbers and are now missing values.
- **D62:** LightGBM cannot combine monotone constraints with quantile loss, so P10 and P90 come from the model's leave-town-out residuals.
- **Foot-traffic labels:** sessions without the full 7–9 a.m. window were first zero-filled. That was fixed before the final run; the first run's weaker scores are superseded.
- **Acquisition bug:** a grown file list was reused. Fixed and tested.

## Checks not run, and why

- **FY11 backtest (D36):** needs 2010 block counts and the relationship file (N09), which are not loaded. Baseline B is reported side by side instead.
- **City-total check against the Census city estimate (N05):** N05 is not loaded.
- **ACS 2021–2025 block-group comparison:** waits for the release on 21 Jan 2027.
- **Article 80 check:** S31 is not loaded.
- **Bus boardings (S26):** not loaded and not used.

## Decisions taken in this phase

- D59: analysis definitions.
- D60: fragment re-snap.
- D61: population units.
- D62: foot-traffic bands.

## Data lineage

1. Phase 3 graph and points → `od_access`, `od_transit`, `door_transit` → `mart_origin_access` and `report_metric`.
2. FY21 and FY26 assessments (N03; owner and mailing fields never read), S12 parcels, S10 blocks, N02 P5 and S19 ACS (B25010, B25002) → `pred_population`.
3. S27 counts, S10 blocks, S17 LODES, S24 entries, S23 stations, S11 OSM, S32 and S34 → `pred_foot_traffic`.

## Open items for the user (none blocks the gate)

1. **Count timing.** The foot-traffic labels span count years 2005–2022 (count year is a feature). Predictions are set to 2019, the last pre-pandemic count year in the data.
2. **Station entries add nothing** (SHAP ≈ 0). Most count locations are far from MBTA stations.
3. **Same-system checks.** Every call here was made by the automated process. The numbers are reproducible from the code and the seed, but no person has reviewed them.

## Erratum (D67, 24 Dec 2026, after the `phase-4` tag)

Found during the Phase 5 H3 check, decided by the automated process, not human-reviewed (D51). Eighteen of the 270 rapid-transit
entrances used here are exit-only by MBTA's own GTFS pathways (no pathway leads from them to a platform; among
them the Park Street exit escalators and the North Station Causeway Street and Valenti Way exits). They are now
excluded (D67), and `od_transit`, `door_transit`, `transit_entrance` and `reports/04_access.md` were rebuilt in
run `r20261224T111533Z` (252 entrances). Q1, Q2 and Q3 do not use entrances and are unchanged. The signature
question changes slightly; the eligible base stays 3,346 origins and 407,575 residents:

| Passing the brand's door adds at most (primary set, 2020 residents) | Dunkin' before → after | Starbucks before → after |
| --- | ---: | ---: |
| 2 minutes | 28.0% → **29.2%** | 4.4% → **4.4%** |
| 5 minutes | 49.1% → **50.3%** | 12.7% → **13.8%** |

The tag `phase-4` keeps the original report; the figures above supersede the signature table in it.

## Addendum (D70, 24 Dec 2026, after the `phase-4` tag)

Decided by the automated process, not human-reviewed (D51). Both Phase 4 models were rerun with the D70 margin (beat
the baseline in at least 80% of 4,000 paired bootstrap resamples). Population beats baseline A in
**100.0%** of block resamples (99.95% when whole neighborhoods are resampled); foot traffic beats the
log-linear model in **99.6%** of resamples of the 74 count locations. Both stay **kept**. Their
predictions are identical to the tagged run (`pred_population` and `pred_foot_traffic` compared row by
row), so nothing downstream moves. Run `r20261224T202657Z`.
