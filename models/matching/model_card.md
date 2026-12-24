# Model card: store matching (Phase 2 task 5)

Last updated by run `r20261224T070918Z`. Status: **tied, context only** under the D70 margin (the model beats the rule in 53.3% of 4,000 paired resamples; 80% needed). Under D46 the rule decides links; the model orders nothing.

## Purpose

Rank candidate record pairs (license rows, Overture and OSM places) by how likely they are the same physical outlet. The model orders review and, under D45, auto-accepts only high-confidence links that also agree on house number and street. It never merges records by itself; outlet decisions stay with the user [D05, D18, D45].

## Data

S01 licenses (snapshot 24 Dec 2026), Overture places release 2026-12-16.0, OpenStreetMap Massachusetts extract of 23 Dec 2026, FY26 parcels (S12) for the far-apart rule. Candidate pairs: same brand within 300 m, or on the same street when one side has no coordinates.

## Labels and their provenance

- Test set (review 4): 60 pairs frozen before any label; {'match': 22, 'non_match': 30, 'unsure': 8}. **These labels were drafted by AI and confirmed by the user**, entered via chat on 24 Dec 2026. Test metrics measure agreement with AI-drafted, user-confirmed labels, not independent hand labels.
- Training (review 5, batches 1-2): {'unsure': 18, 'match': 33, 'non_match': 39}. Drafted by the automated process and confirmed by the user; every change from the draft is noted on its line.
- Unsure labels are counted but enter no metric.
- Logan rule (all reviews): match only when both records name the same gate or counter; non_match when they name different gates or terminals; unsure otherwise. License points at Logan are shared terminal points, so distance proves nothing there; Logan pairs are left out of training, model scoring and auto-accept (review 7 decides).
- Far-apart rule, corrected (D47): a point on no parcel takes the nearest parcel within 30 m; a second counter is signaled only by two or more same-brand licenses on the parcel. Same brand on the same parcel with no such signal: match, even far apart or with different house numbers; with the signal, or on different parcels: unsure. Applied to batch 2 (12 labels changed); the frozen test labels are not changed.

<!-- d70:start -->
## Keep rule with a margin (D70)

Decided by the automated process, not human-reviewed (D51). On the 40 sure, non-Logan test pairs the logistic model's F1 is 0.955 against the rule's 0.952: one test pair apart. In 4,000 paired bootstrap resamples of those pairs it is higher in 53.3%, tied in 12.6% and lower in 34.1%. D70 keeps a model only at 80% or more, so the model is **tied**: it is reported and used only as context. Accuracy figures are agreement with labels drafted by AI and confirmed by the user (the test set) or decided by the automated process (D51). No outlet decision changes: under D46 the rule decides links, and review 6 was decided line by line.
<!-- d70:end -->

## Validation on the frozen test set

Test pairs scored: 40 (sure labels, Logan pairs left out: the Logan rule decides those in review 7); 22 matches. Cut at probability 0.5 for the models, never tuned on the test set.

| Model | Precision | Recall | F1 (95% bootstrap) | F1 weighted to all pairs |
| --- | ---: | ---: | ---: | ---: |
| Rule: same brand within 75 m (baseline) | 1.000 | 0.909 | 0.952 (0.865–1.000) | 0.960 |
| Splink Fellegi–Sunter, unsupervised | 0.633 | 0.864 | 0.731 (0.578–0.852) | 0.683 |
| Logistic regression, 69 training labels | 0.955 | 0.955 | 0.955 (0.875–1.000) | 0.961 |

**Keep or drop:** the better model is the logistic model; it scores a higher F1 than the rule, which meets the keep rule, so it is **kept**; the result is **statistically indistinguishable from the rule** (in 4,000 paired resamples the model is higher 53%, tied 12%, lower 35%). Under D46 it only orders the uncertain band.

Sensitivity: if T39 and T47 (the two far-apart test matches, which D47 reads as unsure: different parcels) were left out, 38 pairs: rule F1 1.000, Splink F1 0.708, logistic F1 0.976. The test labels are unchanged: they are yours, and changing them after scoring would bias the comparison.

## Evaluation history (every evaluation is kept)

| Run | Labeling rule | Training labels | Test pairs | Rule F1 | Splink F1 | Logistic F1 | Result |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| r20261224T065645Z | review 5 parcel rule (later corrected by D47) | 57 | 40 | 0.952 | 0.731 | 0.952 | dropped (logistic) |
| r20261224T070918Z | D47 (corrected far-apart rule) | 69 | 40 | 0.952 | 0.731 | 0.955 | kept (logistic) |

The second evaluation followed a correction to the labeling rule (D47): batch 2 was relabeled and the model retrained once; the frozen test labels did not change. The first result stays above for comparison.

Margin: the kept model and the rule differ on two test pairs. The model catches T39 (a real match 145 m apart) and wrongly matches T48 (283 vs 300 Longwood, two counters). In 4,000 paired resamples (seed 20261223) the model's F1 is higher in 53% of them, tied in 12% and lower in 35%: statistically indistinguishable from the rule, not a win. Under D46 the kept model only orders the uncertain band; links are accepted and rejected by rule.


## Changes after the last evaluation

- 2026-12-24: B2-13, B2-31, B2-35, B2-40 relabeled match to unsure under D48 (campus and venue parcels). Each pair is more than 75 m apart on a campus or venue parcel (440 McClellan Hwy; Northeastern; Wentworth, twice). They were relabeled so the labeled set follows one rule. The kept model was trained on these four lines as matches; the evaluation above reflects the labels as they stood when it ran.
  - **Not retrained.** The model's only job, ordering review 6, is done, and another evaluation on the same 40 test pairs would just be fishing for a result.
- 2026-12-24: D50 address parser (directional prefixes spelled out; venue or store words after the street type dropped). The street feature changed from different to same on 47 candidate pairs and address overlap on 60; the stored model scores (idn_pair_score) and the evaluation above were computed on the features as they stood before D50.
  - **Not retrained.** Same reason: the model only ordered review 6, which is labeled. A later retrain would use the D50 features and count as a new evaluation.
- 2026-12-24: D51: from this date every review, label and adjudication call is decided by the automated process, not human-reviewed. Labels before D51 (reviews 4-6) were drafted by the automated process and confirmed by the user and keep that provenance. Later calls are review 7 (108 Logan pairs), the short locator checklist (12 pairs) and the blind audit of 20 accepted and 20 rejected links, which agrees with the D46 rule on 40 of 40 (95% interval 91-100%). That figure is agreement with automated labels, not accuracy against human ground truth, and the labeler and the rule's author are the same system.
  - **Not retrained.** These labels decide links directly (D46); none is a training label, so the evaluation above is unchanged.

## D45 auto-accept threshold (chosen on the test set, precision at least 0.95)

- logistic: 12 test pairs agree on house number and street (12 matches). Threshold 0.9007: 12 pairs above it, 12 true matches, precision 1.0.
- splink: 12 test pairs agree on house number and street (12 matches). Threshold 0.9996: 12 pairs above it, 12 true matches, precision 1.0.

The threshold is chosen and checked on the same 60 test pairs, so its precision is optimistic; the blind audit (20 accepted, 20 rejected links) checks it independently.

## Limits

- Few labels (60 test, 90 training; many unsure); intervals are wide.
- Logan, 100 Legends, UMass Boston, Fenway Park and South Station need the case studies or the locator checklist.

## Intended and prohibited uses

Intended: ordering review and auto-accepting only clear links (D45). Prohibited: claims about sales, customer counts, market share or a chain’s intent.
