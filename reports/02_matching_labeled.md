# Phase 2 task 5: matching, labeled stage

Run `r20261224T070918Z`. Labels: test {'match': 22, 'non_match': 30, 'unsure': 8}, training {'unsure': 18, 'match': 33, 'non_match': 39} (90 training lines; the plan's target is 90, so no new batch is built).

## Keep or drop against the rule baseline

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


## D45 auto-accept threshold

- logistic: 12 test pairs agree on house number and street (12 matches). Threshold 0.9007: 12 pairs above it, 12 true matches, precision 1.0.
- splink: 12 test pairs agree on house number and street (12 matches). Threshold 0.9996: 12 pairs above it, 12 true matches, precision 1.0.
