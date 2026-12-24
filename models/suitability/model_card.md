# Model card: suitability (where to open), Phase 5C

Run `r20261224T202811Z`. Decided by the automated process, not human-reviewed (D51). Positive-unlabeled learning (Elkan-Noto) with LightGBM, one model per brand; the score is a **modeled** percentile among candidates, not a probability that a store would succeed.

Features (environment only): jobs and 2020 residents within a 10-minute walk, distance to rapid transit and downtown, other coffee-first stores within 400 m, commercial parcel. Excluded: same-brand distance and density (D08); predicted foot traffic (D32). Income and renter context are not loaded.

## Temporal holdout (cutoff 1 Jan 2016, features as of 2016, D25)

| Brand | Train positives | Test openings | Unlabeled | AUC model | AUC baseline (jobs + residents) | Precision in top 10% | Beats baseline in resamples | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Dunkin | 99 | 28 | 1,737 | 0.670 | 0.498 | 0.057 | 98.7% | kept |
| Starbucks | 47 | 23 | 1,737 | 0.731 | 0.730 | 0.040 | 48.8% | tied, context only |

Keep rule (D26, D70): temporal AUC at least 0.60 and above the baseline, and above it in at least 80% of 4,000 paired bootstrap resamples (test openings and unlabeled points resampled separately). A model that meets the point rule but not the margin is **tied**: its score is shown as context only and decides nothing. With few test openings the AUC is noisy. Dunkin: +0.172 AUC over the baseline, ahead in 98.7% of resamples (kept). Starbucks: +0.001 AUC over the baseline, ahead in 48.8% of resamples (tied). Unlabeled points include good sites no brand has used, so the AUC understates skill.
