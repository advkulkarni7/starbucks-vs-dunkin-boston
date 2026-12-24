# Phase 2 task 5: matching model, cold start

Run `r20261224T054808Z`. Model `splink_fs_unsupervised_v1`: Splink 5.0.0 Fellegi–Sunter, trained without labels (u by random sampling, m by expectation maximisation blocked on brand + street and brand + ZIP). Comparisons: distance (25, 75, 150, 300 m), name Jaro–Winkler (0.95, 0.85), house number, street and ZIP (gate is too sparse for EM: only a few Logan rows carry one; it stays a feature for the labeled models). Scores are **modeled** match probabilities; they rank pairs and decide nothing [D05, D18, D45].

Scored 1064 of 1064 candidate pairs (0 unscored).

| Modeled match probability | Pairs |
| --- | ---: |
| under 0.05 | 232 |
| 0.05-0.5 | 115 |
| 0.5-0.95 | 336 |
| 0.95 and over | 381 |

Against the rule baseline (same brand within 75 m): rule match, model >= 0.5: 336; rule match, model < 0.5: 31; rule non-match, model >= 0.5: 381.

Review 5, batch 1: 45 pairs, most doubtful first (modeled probability 0.32 to 0.651), at most 15 per distance band ({'150-300 m': 15, '0-25 m': 12, 'no distance': 3, '75-150 m': 15}), no test pair.

Not yet possible: precision, recall and F1 for the rule and the model, the logistic regression, the keep-or-drop call and the D45 auto-accept threshold all need the labeled test set (review 4).
