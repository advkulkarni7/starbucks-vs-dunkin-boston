# Model card: suitability (where to open), Phase 5C

Run `r20261224T102505Z`. Decided by the automated process, not human-reviewed (D51). Positive-unlabeled learning (Elkan-Noto) with LightGBM, one model per brand; the score is a **modeled** percentile among candidates, not a probability that a store would succeed.

Features (environment only): jobs and 2020 residents within a 10-minute walk, distance to rapid transit and downtown, other coffee-first stores within 400 m, commercial parcel. Excluded: same-brand distance and density (D08); predicted foot traffic (D32). Income and renter context are not loaded.

## Temporal holdout (cutoff 1 Jan 2016, features as of 2016, D25)

| Brand | Train positives | Test openings | Unlabeled | AUC model | AUC baseline (jobs + residents) | Precision in top 10% | Kept |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Dunkin | 99 | 28 | 1,737 | 0.672 | 0.498 | 0.057 | yes |
| Starbucks | 47 | 23 | 1,737 | 0.741 | 0.730 | 0.045 | yes |

Keep rule (D26): temporal AUC at least 0.60 and above the baseline. A brand whose model is not kept shows its score as context only. With few test openings the AUC is noisy; a margin of a few hundredths over the baseline (Starbucks) means the score adds little beyond jobs plus residents. Unlabeled points include good sites no brand has used, so the AUC understates skill.
