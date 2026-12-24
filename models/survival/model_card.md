# Model card: survival (store success), Phase 5B

Run `r20261224T202811Z`. Status: **Cox kept (the random survival forest did not beat it)**. Decided by the automated process, not human-reviewed (D51). Outputs are **modeled** survival probabilities, not predictions of any real store's fate.

Data: 422 store lives (joined reading, D34, D39) with a point; 310 with an observed opening (2008 or later) enter the models; 74 real closures among them.

Features as of the opening year (D20): jobs within 10 minutes from that year's LODES; other coffee-first and same-category stores open within 400 m on the opening date. **Static** (no history): betweenness and intersection density at the nearest edge, distance to the nearest rapid-transit entrance and to downtown. No 2025 model output is a feature (D20).

## Validation (5 spatial folds by neighborhood, out of fold)

| Model | C-index | Integrated Brier (1-5 years) | Mean predicted 5-year survival | Kaplan-Meier 5-year (all) |
| --- | ---: | ---: | ---: | ---: |
| km | 0.618 | 0.095 | 0.810 | 0.816 |
| cox | 0.645 | 0.096 | 0.827 | 0.816 |
| rsf | 0.609 | 0.098 | 0.783 | 0.816 |

Keep rules (D26): Cox needs a C-index of at least 0.60 and must beat Kaplan-Meier by category; the random survival forest must beat Cox. Each must also win in at least 80% of 4,000 paired bootstrap resamples of the stores (D70): Cox beats Kaplan-Meier in 81.2% (kept); the forest beats Cox in 16.8% (dropped). Proportional-hazards test, smallest p-value: 0.23694195692997544.

Cox hazard ratios (standardized features; above 1 means a higher closure hazard):

- is_dunkin: 0.683
- is_starbucks: 0.808
- jobs_10min: 1.054
- competitors_400m: 1.068
- same_category_400m: 0.913
- betweenness_static: 1.021
- intersections_static: 0.877
- rapid_m_static: 0.904
- downtown_m_static: 0.968

## Kaplan-Meier survival by category (observed openings)

| Category | 1 year | 3 years | 5 years |
| --- | ---: | ---: | ---: |
| Dunkin | 0.987 | 0.987 | 0.943 |
| Starbucks | 1.000 | 0.974 | 0.891 |
| other_coffee_first | 0.938 | 0.811 | 0.735 |

Candidates scored (3- and 5-year survival, both brands): 3,474.
