# Phase 5F: corridor types

Run `r20261224T105919Z`. Decided by the automated process, not human-reviewed (D51). 1,164 corridors; k = 3 by silhouette (k-means), Gaussian-mixture BIC beside it. Bootstrap stability (50 resamples, adjusted Rand index against the full fit): median 0.95 → **stable** (keep rule: stable and readable clusters).

| k | Silhouette | BIC |
| ---: | ---: | ---: |
| 3 | 0.395 | -8,254 |
| 4 | 0.373 | -18,752 |
| 5 | 0.345 | -18,695 |
| 6 | 0.312 | -20,776 |
| 7 | 0.311 | -26,752 |

| Type | Corridors |
| --- | ---: |
| mixed or quiet | 763 |
| commuter hub | 314 |
| medical | 87 |

Centroids (standardized log features):

| Type | residents_10min | jobs_10min | station_entries_400m | commuter_share | foot_traffic_p50 | competitors_400m | college_400m | hospital_400m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| mixed or quiet | -0.32 | -0.51 | -0.40 | -0.33 | -0.51 | -0.51 | -0.39 | -0.28 |
| commuter hub | 0.61 | 0.98 | 0.85 | 0.70 | 1.03 | 1.05 | 0.76 | -0.28 |
| medical | 0.60 | 0.92 | 0.44 | 0.36 | 0.78 | 0.69 | 0.72 | 3.52 |

Renter share and households without cars are not loaded and are left out.
