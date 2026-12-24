# Phase 1 ML label feasibility

Run `r20261224T035121Z`. Counts are **observed**. Each section ends with a recommendation; the go or no-go is your call at the Phase 1 gate.

| Model | Label source | Threshold | Measured | Recommendation |
| --- | --- | --- | --- | --- |
| Survival | N01 inspection history | at least 50 closures | 199 closure candidates (267 inactive licenses) | **conditional go** |
| Foot traffic | S27 MPO pedestrian counts | at least 40 Boston locations | 16 locations (all years) | **no-go** |
| Population | N03 assessments FY21 and FY26 | the five fields in both years | all present | **go** |

## Survival (N01 food establishment inspections)

History bounds: first inspection 2006-04-04, last 2026-12-22; first license issue date 2007-01-01 [D21].

| Group (provisional lead list) | Licenses | Active | Inactive | Closure candidates* |
| --- | ---: | ---: | ---: | ---: |
| Dunkin | 205 | 111 | 94 | 61 |
| Starbucks | 97 | 45 | 52 | 44 |
| Other coffee-first lead | 257 | 136 | 121 | 94 |
| All leads | 559 | 292 | 267 | 199 |

\* An inactive license with no active license of the same group at the same address string. Inactive licenses are an upper bound on closures until Phase 2 joins renewals, name changes and relocations into store lives.

Inactive licenses by year of last inspection:

- Dunkin: 2008: 1, 2009: 1, 2012: 12, 2013: 3, 2015: 1, 2017: 2, 2022: 47, 2023: 3, 2024: 17, 2025: 7
- Other coffee-first lead: 2008: 2, 2009: 1, 2011: 1, 2012: 18, 2013: 3, 2014: 1, 2022: 63, 2023: 3, 2024: 23, 2025: 3, 2026: 3
- Starbucks: 2012: 3, 2013: 1, 2022: 26, 2023: 1, 2024: 7, 2025: 12, 2026: 2

Largest first-issue dates across all licenses: 2012-02-15 (176), 2012-02-14 (137), 2012-02-09 (121), 2012-02-13 (120), 2012-01-05 (118). 46 coffee-first lead licenses were first issued on one of those dates. 118 licenses have no issue date.

Reading: inactivations cluster in 2012 and 2022, and first-issue dates cluster in February 2012. Both look like administrative re-licensing waves rather than store openings and closures. For left truncation [D21], a store first seen in a wave was probably open earlier: its opening date is unobserved and it enters at the history start (Cox delayed entry) or is excluded; the random survival forest uses only stores with an observed opening.

**Recommendation: conditional go.** The closure-candidate count clears the threshold of 50, but the go should be confirmed after Phase 2 builds store lives; if real closures fall below the threshold, survival becomes descriptive Kaplan–Meier curves only.

## Foot traffic (S27 Boston Region MPO counts) [D23, D24]

Rule: Boston location, weekday, every 15-minute slot from 07:00 to 08:45 present, count type P. The count-type codes are undocumented; P = pedestrians is inferred from session notes (see the desk checks below).

| Year | Boston P locations | Boston locations, any code | P sessions |
| ---: | ---: | ---: | ---: |
| 1978 | 0 | 1 | 0 |
| 1981 | 0 | 1 | 0 |
| 1985 | 0 | 1 | 0 |
| 1986 | 0 | 1 | 0 |
| 1987 | 0 | 4 | 0 |
| 1992 | 0 | 1 | 0 |
| 2001 | 1 | 1 | 1 |
| 2005 | 10 | 10 | 10 |
| 2009 | 1 | 1 | 1 |
| 2010 | 3 | 3 | 3 |
| 2012 | 3 | 3 | 6 |
| 2013 | 0 | 1 | 0 |
| 2016 | 1 | 67 | 2 |
| 2017 | 1 | 1 | 3 |
| 2019 | 1 | 1 | 1 |

- Distinct Boston locations, all years: **16** (with coordinates: 16); latest year 2019.
- Excluding 2020–2021: 16; since 2015: 3.
- Boston plus neighboring municipalities: 41. Any count code in Boston: 88 (mostly 2016 bicycle-only counts).

**Recommendation: no-go.** Fewer than 40 Boston locations exist under any year rule, and most are from 2005–2012. The plan’s fallback applies: a composite activity index validated against these counts and the 18 Phase 5 field sessions. The D24 year choice then only affects that validation.

## Population (N03 property assessments) [D19]

| Field | FY21 | FY26 | FY11 (backtest) |
| --- | --- | --- | --- |
| residential units | RES_UNITS | RES_UNITS | S_UNIT_RES |
| building type | BLDG_TYPE | BLDG_TYPE | R_BLDG_STYL, PTYPE |
| living area | LIVING_AREA | LIVING_AREA | LIVING_AREA |
| bedrooms | BED_RMS | BED_RMS | R_BDRMS, U_BDRMS |
| year built | YR_BUILT | YR_BUILT | YR_BUILT |

Rows: FY21 177,091 / FY26 184,552 / FY11 161,261. Owner columns present in every year (OWNER, MAIL_ADDRESSEE, MAIL_STREET_ADDRESS) stay in restricted staging. Several other columns were renamed between FY21 and FY26 (for example ZIPCODE → ZIP_CODE); Phase 4 harmonizes them.

**Recommendation: go.** FY11 supports the 2010→2020 backtest with a harmonized unit and building-type definition (S_UNIT_RES and R_BLDG_STYL cover small residential parcels only), and N09 is available.

## Feature history for survival [D20]

- LODES WAC (Massachusetts): 2002–2024 (23 years).
- ACS 5-year B08301 (Census API metadata, keyless): 2009–2024 (16 years).
- MBTA GTFS archive: versions from 2009 to 2026 (1043 versions), so opening-year entrances exist for stores opened from 2009.

## Benchmarks for the sales projection [D09, D33]

- **N06 Starbucks FY2026 10-K** (fiscal year ended Sep 27, 2026): North America company-operated coffeehouse revenue $26,363.9 million; North America company-operated coffeehouses 11,018 at the start of the year and 10,902 at the end (230 opened, 346 closed).
- Derived benchmark (not disclosed directly): $2.41 million per North America company-operated coffeehouse (revenue ÷ average count); $2.42 million on the year-end count. Labeled **derived**; it covers the U.S. and Canada, not Boston.
- Line check [D38]: the revenue figure is the segment table's “Company-operated coffeehouses” line, 91.2% of the $28,897.8 million North America total net revenues (licensed coffeehouses $2,529.1 million), not the segment total.
- North America comparable coffeehouse sales +6.6% (transactions +3.6%, average ticket +3.0%).
- **N07** (2026-12-23, secondary): Third-party summaries of Dunkin's 2026 FDD (issued 26 Mar 2026) say Item 19 is published and report a fiscal 2025 average unit volume (gross sales) of $1,372,069 across 7,010 reporting restaurants, with traditional drive-thru and non-drive-thru restaurants reported separately. Status: unverified [D38]: not used until the franchise disclosure document itself is obtained; primary FDD not yet retrieved. Next: Download the current Dunkin' FDD from a public state franchise registry (Wisconsin DFI, California DFPI, Minnesota CARDS) and record Item 19 directly. Until then, no Dunkin' dollar benchmark is used.
- **N08** (2026-12-23, primary (NCA newsroom) for Spring 2026; secondary for Fall 2026): Spring 2026 National Coffee Data Trends (NCA newsroom, 14 Apr 2026): 66% of American adults drank coffee in the past day and 73% in the past week; 82% of past-day coffee drinkers had coffee prepared at home and 28% had coffee prepared away from home. Fieldwork 5-20 Jan 2026, nationally representative sample of 1,850 adults 18+. The page is marked out of date in favor of newer NCDT data; trade press reports a Fall 2026 edition (past-day coffee 66%, 38% of past-day drinkers consuming outside the home) that has not been confirmed from an NCA page. Status: published summaries available. Next: In Phase 5, set the occasion purchase-probability ranges [D33] around the recorded prior, and replace it if a newer edition is confirmed on an NCA page.
- **N06** (2026-12-23, primary (SEC filing, data/raw/N06); checked by coffee.feasibility.tenk_benchmark): Yes. The FY2026 10-K segment table (fiscal year ended 27 Sep 2026) lists North America net revenues: company-operated coffeehouses $26,363.9M (91.2%), licensed coffeehouses $2,529.1M (8.8%), other $4.8M, total net revenues $28,897.8M. Company-operated coffeehouses in North America: 11,018 at 28 Sep 2025 and 10,902 at 27 Sep 2026 (U.S. 9,974, Canada 925, Siren Retail 3). Status: confirmed. Next: Phase 5 calibrates the Starbucks projection to $2.41M per North America company-operated coffeehouse, labeled derived. It covers the U.S. and Canada and every format, not Boston street stores.
- **S27** (2026-12-23, inferred from session notes in the file): Neither the file, the counts app scripts nor a web search documents the codes. Session notes in the file indicate P = pedestrians ('Pedestrian count includes joggers', 'sidewalk'), J = joggers ('Total Joggers'), S = skaters ('Total Skaters'), O = other ('other is dog walkers'), B = bicycles. C, W and A are not identified. Status: inferred, not documented. Next: Confirm the codebook with the Boston Region MPO ((the data contact listed at www.ctps.org)) before Phase 4.

## Reconciliation checks (sql/01_sources_labels.sql)

- inspections_have_rows: passed
- no_personal_columns_in_inspection_staging: passed
- survival_rollup_adds_up: passed
