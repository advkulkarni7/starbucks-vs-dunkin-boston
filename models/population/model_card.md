# Model card: population (current residents)

Run `r20261224T202657Z`. Status: **kept**. Every modeling call is decided by the automated process, not human-reviewed. Predictions are **modeled**.

## Target and data

2020 household population per Boston block (POP20 minus P5 group quarters; 6,077 blocks, 629,073 household residents, 46,574 in group quarters). Features from the FY21 assessment (1 Jan 2020) by parcel point on surface, plus HOUSING20 and land area: units_known, units_1_3, apartment_buildings, apartment_area, units_condo, living_area, bedrooms, yr_built_median, parcels_commercial, parcels_exempt, parcels, units_cal, aland_m2. Owner and mailing fields are never read.

## Validation (GroupKFold by neighborhood, 5 folds, held out)

| Prediction | MAE per block | RMSE per block | Block-group MAE | City total |
| --- | ---: | ---: | ---: | ---: |
| LightGBM (log1p) | 16.84 | 38.53 | 110.6 | 613,689 |
| Baseline A: calibrated units x household size x occupancy (keep rule) | 20.55 | 37.78 | 149.4 | 601,953 |
| Baseline B: ACS block-group totals by 2020 shares (comparison only; uses the target) | 20.95 | 42.36 | 218.7 | 619,135 |
| Target | | | | 629,073 |

Keep rule: the model's held-out MAE must beat baseline A's (16.84 vs 20.55), in at least 80% of 4,000 paired bootstrap resamples of the blocks: it beats it in 100.0% (whole neighborhoods resampled: 100.0%) → **kept**. RMSE is worse than baseline A's (38.53 vs 37.78): the model's errors on a few large blocks are larger than A's.

Per fold (held-out neighborhoods): fold 0: model 17.69, A 23.75; fold 1: model 17.57, A 21.30; fold 2: model 16.36, A 18.98; fold 3: model 16.21, A 18.04; fold 4: model 16.38, A 20.69.

## Prediction

LightGBM on FY26 features (modeled); 2020 group quarters added back. Modeled current residents: 683,246 (2020 observed: 675,647).

## Limits and checks not run

- The FY11 backtest needs 2010 block populations and the 2010-2020 block relationship file, which are not loaded; baseline B is reported side by side instead.
- The city-total check against the Census city estimate (within 3%) is not run: that estimate is not loaded. The 2021-2025 ACS block-group comparison waits for its 21 Jan 2027 release.
- Not run as a model check: whether blocks with completed projects from the city's large-project development pipeline gain modeled residents. The scenarios use that project list only to confirm housing change in candidate corridors (`reports/05_growth.md`).
- Group quarters are held at 2020 values.

## Feature importance (gain, final model)

- units_cal: 246,226
- yr_built_median: 4,742
- living_area: 902
- aland_m2: 856
- units_1_3: 510
- parcels: 271
- bedrooms: 257
- parcels_commercial: 235
- apartment_area: 158
- parcels_exempt: 151
- units_known: 131
- units_condo: 130
- apartment_buildings: 94
