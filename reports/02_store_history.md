# Phase 2 task 10: store history and the survival go or no-go

Run `r20261224T084501Z`. Source: N01 inspection history (`stg_inspection`), snapshot 2026-12-22. 563 coffee-first licenses by name: Dunkin 205, Starbucks 98, other_coffee_first 260. Counts are **observed** license records joined into lives by the D34 and D39 rules; closure dates are bounds, never a guessed day.

## Go or no-go

Real closures among lives with an observed opening (first seen 2008 or later): split reading 100, joined reading 87. The lower count is **87** against the threshold of 50: **go** [D34, D39]. The call is decided by the automated process, not human-reviewed (D51).

## Lives by category and reading

| Reading | Category | Lives | Opening observed | Closed | Closed, opening observed | Relocated | Contradicted | Censored | Closed with no upper bound |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| joined | Dunkin | 156 | 87 | 27 | 13 | 9 | 15 | 105 | 1 |
| joined | Starbucks | 80 | 53 | 16 | 10 | 7 | 14 | 43 | 0 |
| joined | other_coffee_first | 228 | 197 | 82 | 64 | 0 | 13 | 133 | 5 |
| split | Dunkin | 156 | 87 | 27 | 13 | 9 | 15 | 105 | 1 |
| split | Starbucks | 80 | 53 | 16 | 10 | 7 | 14 | 43 | 0 |
| split | other_coffee_first | 251 | 220 | 96 | 77 | 1 | 13 | 141 | 5 |

## Closures by calendar year of the last inspection (descriptive)

| Reading | Year | Closed, opening observed | Closed, all |
| --- | --- | ---: | ---: |
| joined | 2007 | 0 | 2 |
| joined | 2008 | 0 | 1 |
| joined | 2009 | 4 | 7 |
| joined | 2010 | 2 | 5 |
| joined | 2011 | 4 | 6 |
| joined | 2012 | 5 | 7 |
| joined | 2013 | 2 | 4 |
| joined | 2014 | 2 | 4 |
| joined | 2015 | 2 | 4 |
| joined | 2016 | 2 | 3 |
| joined | 2017 | 4 | 6 |
| joined | 2018 | 12 | 12 |
| joined | 2019 | 12 | 18 |
| joined | 2020 | 8 | 10 |
| joined | 2021 | 5 | 5 |
| joined | 2022 | 3 | 6 |
| joined | 2023 | 7 | 10 |
| joined | 2024 | 8 | 10 |
| joined | 2025 | 5 | 5 |
| split | 2007 | 0 | 2 |
| split | 2008 | 0 | 1 |
| split | 2009 | 4 | 7 |
| split | 2010 | 2 | 5 |
| split | 2011 | 4 | 7 |
| split | 2012 | 6 | 8 |
| split | 2013 | 3 | 5 |
| split | 2014 | 2 | 4 |
| split | 2015 | 2 | 4 |
| split | 2016 | 2 | 3 |
| split | 2017 | 4 | 6 |
| split | 2018 | 13 | 13 |
| split | 2019 | 13 | 19 |
| split | 2020 | 8 | 10 |
| split | 2021 | 6 | 7 |
| split | 2022 | 3 | 6 |
| split | 2023 | 11 | 14 |
| split | 2024 | 10 | 11 |
| split | 2025 | 7 | 7 |

**Administrative records [D54].** 2022-03-15: 5906 'HE_NotReq' stamps; 2012-12-30: 4770 'HE_NotReq' stamps; 2023-01-18: 2596 'HE_NotReq' stamps. These bulk 'inspection not required' stamps closed out licenses that were already inactive; counted as evidence, they would have placed most closures in 2022. Only results that show an operating store count; an out-of-business finding bounds the closure date.

Cross-check: Overture's current release (2026-12-16.0) is used to contradict closures of businesses still listed open at the address. The older release named in the config (2026-11-18.0) is not downloaded, so the cross-check covers only today's listings, not closures dated by an older release.
