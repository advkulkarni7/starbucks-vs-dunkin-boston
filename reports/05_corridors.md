# Phase 5F: corridor types

Run `r20261224T202811Z`. Decided by the automated process, not human-reviewed (D51). 1,164 corridors; k = 3 by silhouette (k-means), Gaussian-mixture BIC beside it. Bootstrap stability (50 resamples, adjusted Rand index against the full fit): median 0.94, at least 0.6 in 90% of refits (D70 asks 80%) → **stable** (keep rule: stable and readable clusters).

| k | Silhouette | BIC |
| ---: | ---: | ---: |
| 3 | 0.395 | -6,004 |
| 4 | 0.376 | -14,385 |
| 5 | 0.303 | -18,788 |
| 6 | 0.296 | -18,569 |
| 7 | 0.310 | -18,611 |

| Type | Corridors |
| --- | ---: |
| mixed or quiet | 766 |
| commuter hub | 311 |
| medical | 87 |

Centroids (standardized log features):

| Type | residents_10min | jobs_10min | station_entries_400m | commuter_share | foot_traffic_p50 | competitors_400m | college_400m | hospital_400m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| commuter hub | 0.61 | 1.00 | 0.84 | 0.66 | 1.04 | 1.07 | 0.79 | -0.28 |
| mixed or quiet | -0.32 | -0.51 | -0.39 | -0.31 | -0.51 | -0.51 | -0.40 | -0.28 |
| medical | 0.60 | 0.92 | 0.44 | 0.38 | 0.78 | 0.69 | 0.72 | 3.52 |

Renter share and households without cars are not loaded and are left out.
