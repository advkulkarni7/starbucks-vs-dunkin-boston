# Phase 2 task 5: matching, labeled stage

Run `r20261224T065645Z`. Labels: test {'match': 22, 'non_match': 30, 'unsure': 8}, training {'unsure': 30, 'match': 21, 'non_match': 39} (90 training lines; the plan's target is 90, so no new batch is built).

## Keep or drop against the rule baseline

Test pairs scored: 40 (sure labels, Logan pairs left out: the Logan rule decides those in review 7); 22 matches. Cut at probability 0.5 for the models, never tuned on the test set.

| Model | Precision | Recall | F1 (95% bootstrap) | F1 weighted to all pairs |
| --- | ---: | ---: | ---: | ---: |
| Rule: same brand within 75 m (baseline) | 1.000 | 0.909 | 0.952 (0.865–1.000) | 0.960 |
| Splink Fellegi–Sunter, unsupervised | 0.633 | 0.864 | 0.731 (0.578–0.852) | 0.683 |
| Logistic regression, 57 training labels | 1.000 | 0.909 | 0.952 (0.865–1.000) | 0.960 |

**Keep or drop:** the better model is the logistic model; it **does not beat** the rule on F1, so under D17 it is **dropped and reported as dropped**; the rule orders the review queue.

Sensitivity: if T39 and T47 (the two far-apart test matches that the parcel rule would make unsure) were left out, 38 pairs: rule F1 1.000, Splink F1 0.708, logistic F1 1.000. The test labels are unchanged: they are yours, and changing them after scoring would bias the comparison.

## D45 auto-accept threshold

- logistic: 12 test pairs agree on house number and street (12 matches). Threshold 0.4312: 12 pairs above it, 12 true matches, precision 1.0.
- splink: 12 test pairs agree on house number and street (12 matches). Threshold 0.9996: 12 pairs above it, 12 true matches, precision 1.0.
