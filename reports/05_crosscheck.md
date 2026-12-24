# Phase 5 gate: Excel pair audit and independent cross-checks

Run `r20261224T205518Z`. Run by the automated process, not human-reviewed (D51). Walk times are **modeled**.

## Pair audit (base setting: 10 minutes, 80 m/min, alpha 0.5, primary set, 2020 residents)

Union weight of each pair computed three ways: Excel formulas recalculated by Excel itself (`reports/05_pair_audit.xlsx`), a DuckDB SQL query, and the pandas union matrix used by the optimizer.

| Brand | Pair | A | B | Origins | Excel | SQL | pandas | Match |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Dunkin | best (unconstrained) | K-0500828000 | K-2100480000 | 87 | 3.402615 | 3.402615 | 3.402615 | yes |
| Dunkin | best (distinct_corridors) | K-0500828000 | K-2100480000 | 87 | 3.402615 | 3.402615 | 3.402615 | yes |
| Dunkin | naive top two | K-0500828000 | K-2100407000 | 91 | 3.402615 | 3.402615 | 3.402615 | yes |
| Starbucks | best (unconstrained) | K-0801948000 | K-2101595000 | 147 | 4.352865 | 4.352865 | 4.352865 | yes |
| Starbucks | best (distinct_corridors) | K-0801948000 | K-2101595000 | 147 | 4.352865 | 4.352865 | 4.352865 | yes |
| Starbucks | naive top two | K-0801948000 | K-0901710000 | 130 | 2.499754 | 2.499754 | 2.499754 | yes |

## Cross-checks (SQL from the OD table and outlets, against the recorded metric or the pandas path)

| Check | Independent | Recorded | Independent people | Recorded people | Match |
| --- | ---: | ---: | ---: | ---: | --- |
| city total: Dunkin' 10-minute reach, primary set, 2020 residents | 0.522765 | 0.522765 | 353,204.5 | 353,204.5 | yes |
| neighborhood: Dorchester, Dunkin' 10-minute reach of 2020 residents | 0.318065 | 0.318065 | 38,852.0 | 38,852.0 | yes |
| outlet removal: Dunkin' outlet O-bc4c9910a5c4c50b (serves the most residents alone) | 12,998.000000 | 12,998.000000 | 12,998.0 | 12,998.0 | yes |

For the outlet removal, the values are residents lost (city reach with the outlet minus without it); "independent people" is a third count: residents whose only door within 10 minutes is that outlet's.

Pair audit: **pass**. Cross-checks: **pass**. Best pair checked: Dunkin: K-0500828000 + K-2100480000; Starbucks: K-0801948000 + K-2101595000.
