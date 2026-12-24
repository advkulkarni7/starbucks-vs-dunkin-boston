# Phase 2 task 5: candidate pairs and the frozen test set

Run `r20261224T075044Z`. Records: {'S01': 153, 'S02': 428, 'S11': 303} (532 in scope: Boston, under review or unplaced; cross-border records only appear as the other side of a pair). Candidate pairs: **1064**, same brand within 300 m or on the same street when one side has no coordinates. The rule baseline (same brand within 75 m) calls 367 of them matches.

| Distance band | Pairs | In the test set |
| --- | ---: | ---: |
| 0-25 m | 277 | 12 |
| 25-75 m | 90 | 12 |
| 75-150 m | 169 | 12 |
| 150-300 m | 502 | 12 |
| no distance | 26 | 12 |

| Source pair | Pairs | In the test set |
| --- | ---: | ---: |
| S01-S01 | 76 | 13 |
| S01-S02 | 274 | 15 |
| S01-S11 | 217 | 12 |
| S02-S02 | 125 | 4 |
| S02-S11 | 297 | 12 |
| S11-S11 | 75 | 4 |

Test set: 60 pairs, frozen 2026-12-24T05:38:48Z in `models/matching/test_set.json` (seed 20261223, with each pair's sampling weight). It is drawn before any training label and is never redrawn; training labels never include its pairs. The rule calls 24 of the test pairs matches.
