# Phase 2 task 5: matching, labeled stage

Run `r20261224T062659Z`. Labels: test {'match': 22, 'non_match': 30, 'unsure': 8}, training {'unsure': 3, 'match': 10, 'non_match': 32}.

## Rule baseline on the frozen test set (same brand within 75 m)

Scored 52 pairs (8 unsure left out). Unweighted precision 1.000, recall 0.909, F1 0.952 (95% bootstrap 0.880–1.000). Weighted to all candidate pairs: precision 1.000, recall 0.923, F1 0.960.

Logan pairs: {'pairs': 12, 'tp': 0, 'fp': 0, 'fn': 0, 'precision': None, 'recall': None, 'f1': None}. Other pairs: {'pairs': 40, 'tp': 20.0, 'fp': 0, 'fn': 2.0, 'precision': 1.0, 'recall': 0.9090909090909091, 'f1': 0.9523809523809523}.

| Band | Pairs | Matches (labels) | Rule matches |
| --- | ---: | ---: | ---: |
| 0-25 m | 12 | 12 | 12 |
| 150-300 m | 9 | 0 | 0 |
| 25-75 m | 8 | 8 | 8 |
| 75-150 m | 11 | 2 | 0 |
| no distance | 12 | 0 | 0 |

## Next batch

Review 5 batch 2: 45 pairs chosen by the logistic regression trained on 39 labels (probability (0.187, 0.834)), bands {'75-150 m': 15, '25-75 m': 15, '150-300 m': 7, '0-25 m': 8}; no test, labeled or Logan pair.
