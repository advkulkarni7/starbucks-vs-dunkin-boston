# Model card: store matching (Phase 2 task 5)

Last updated by run `r20261224T062659Z`. Status: **in training**; no model is kept or dropped yet.

## Purpose

Rank candidate record pairs (license rows, Overture and OSM places) by how likely they are the same physical outlet. The model sets the review order and, under D45, auto-accepts only high-confidence links that also agree on house number and street. It never merges records by itself; outlet decisions stay with the user [D05, D18, D45].

## Data

S01 licenses (snapshot 24 Dec 2026), Overture places release 2026-12-16.0, OpenStreetMap Massachusetts extract of 23 Dec 2026. Candidate pairs: same brand within 300 m, or on the same street when one side has no coordinates.

## Labels and their provenance

- Test set (review 4): 60 pairs frozen before any label; {'match': 22, 'non_match': 30, 'unsure': 8}. **These labels were drafted by AI and confirmed by the user**, and entered via chat on 24 Dec 2026. Test metrics therefore measure agreement with AI-drafted, user-confirmed labels, not with independent hand labels.
- Training (review 5): {'unsure': 3, 'match': 10, 'non_match': 32}. Drafted by the automated process and confirmed by the user; any change from the draft is noted line by line.
- Unsure labels are counted but enter no metric.
- Logan rule (all reviews): match only when both records name the same gate or counter; non_match when they name different gates or terminals; unsure otherwise. License points at Logan are shared terminal points, so distance proves nothing there: the model sees no distance for such pairs, and Logan pairs are never auto-accepted (review 7 decides).

## Baseline on the frozen test set

Rule: same brand within 75 m. 52 labeled pairs scored (8 unsure left out).

| Measure | Unweighted | Weighted to all pairs |
| --- | ---: | ---: |
| Precision | 1.000 | 1.000 |
| Recall | 0.909 | 0.923 |
| F1 | 0.952 (95% bootstrap 0.880–1.000) | 0.960 |

## Models

- Splink 5.0.0 Fellegi–Sunter, unsupervised cold start: ranks pairs for the first batch.
- Logistic regression: trained on 39 training labels (10 matches); used only to choose the next batch so far.
- Keep rule: beats the rule on held-out F1 (model register). Not evaluated yet: the models are scored on the test set once training labels are complete.

## Limits

- Few labels (60 test, 45 training so far); intervals are wide.
- Logan and the shared-address venues (100 Legends, 300 Longwood) need the case studies.

## Intended and prohibited uses

Intended: ordering review and auto-accepting only clear links (D45). Prohibited: claims about sales, customer counts, market share or a chain’s intent.
