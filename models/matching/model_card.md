# Model card: store matching (Phase 2 task 5)

Last updated by run `r20261224T065645Z`. Status: **dropped (D17)**: the rule baseline orders the queue.

## Purpose

Rank candidate record pairs (license rows, Overture and OSM places) by how likely they are the same physical outlet. The model orders review and, under D45, auto-accepts only high-confidence links that also agree on house number and street. It never merges records by itself; outlet decisions stay with the user [D05, D18, D45].

## Data

S01 licenses (snapshot 24 Dec 2026), Overture places release 2026-12-16.0, OpenStreetMap Massachusetts extract of 23 Dec 2026, FY26 parcels (S12) for the far-apart rule. Candidate pairs: same brand within 300 m, or on the same street when one side has no coordinates.

## Labels and their provenance

- Test set (review 4): 60 pairs frozen before any label; {'match': 22, 'non_match': 30, 'unsure': 8}. **These labels were drafted by AI and confirmed by the user**, entered via chat on 24 Dec 2026. Test metrics measure agreement with AI-drafted, user-confirmed labels, not independent hand labels.
- Training (review 5, batches 1-2): {'unsure': 30, 'match': 21, 'non_match': 39}. Drafted by the automated process and confirmed by the user; every change from the draft is noted on its line.
- Unsure labels are counted but enter no metric.
- Logan rule (all reviews): match only when both records name the same gate or counter; non_match when they name different gates or terminals; unsure otherwise. License points at Logan are shared terminal points, so distance proves nothing there; Logan pairs are left out of training, model scoring and auto-accept (review 7 decides).
- Far-apart rule (review 5): for a pair more than 75 m apart, including same-address pairs, match only if both points sit on the same parcel (S12) and no third same-brand record is on it; otherwise unsure. Applied to batch 2; the frozen test labels are not changed.

## Validation on the frozen test set

Test pairs scored: 40 (sure labels, Logan pairs left out: the Logan rule decides those in review 7); 22 matches. Cut at probability 0.5 for the models, never tuned on the test set.

| Model | Precision | Recall | F1 (95% bootstrap) | F1 weighted to all pairs |
| --- | ---: | ---: | ---: | ---: |
| Rule: same brand within 75 m (baseline) | 1.000 | 0.909 | 0.952 (0.865–1.000) | 0.960 |
| Splink Fellegi–Sunter, unsupervised | 0.633 | 0.864 | 0.731 (0.578–0.852) | 0.683 |
| Logistic regression, 57 training labels | 1.000 | 0.909 | 0.952 (0.865–1.000) | 0.960 |

**Keep or drop:** the better model is the logistic model; it **does not beat** the rule on F1, so under D17 it is **dropped and reported as dropped**; the rule orders the review queue.

Sensitivity: if T39 and T47 (the two far-apart test matches that the parcel rule would make unsure) were left out, 38 pairs: rule F1 1.000, Splink F1 0.708, logistic F1 1.000. The test labels are unchanged: they are yours, and changing them after scoring would bias the comparison.

## D45 auto-accept threshold (chosen on the test set, precision at least 0.95)

- logistic: 12 test pairs agree on house number and street (12 matches). Threshold 0.4312: 12 pairs above it, 12 true matches, precision 1.0.
- splink: 12 test pairs agree on house number and street (12 matches). Threshold 0.9996: 12 pairs above it, 12 true matches, precision 1.0.

The threshold is chosen and checked on the same 60 test pairs, so its precision is optimistic; the blind audit (20 accepted, 20 rejected links) checks it independently.

## Limits

- Few labels (60 test, 90 training; many unsure); intervals are wide.
- Logan, 100 Legends, UMass Boston, Fenway Park and South Station need the case studies or the locator checklist.

## Intended and prohibited uses

Intended: ordering review and auto-accepting only clear links (D45). Prohibited: claims about sales, customer counts, market share or a chain’s intent.
