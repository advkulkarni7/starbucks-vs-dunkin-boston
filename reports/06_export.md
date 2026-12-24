# Phase 6 export: extracts, documents and checks

Run `r20261224T115638Z`. Built and checked by the automated process, not human-reviewed (D51).

- Metrics registered this run: 95.

## Public extracts (`public_data/`)

| File | Rows |
| --- | ---: |
| `decision_corridors.csv` | 9 |
| `candidates.csv` | 3,468 |
| `outlet_waterfall.csv` | 8 |
| `access_by_neighborhood.csv` | 243 |
| `coverage_curves.csv` | 240 |
| `signature_detour.csv` | 32 |
| `equal_footprint.csv` | 24 |
| `survival_curves.csv` | 66 |
| `sales_finalists.csv` | 400 |
| `growth_corridors.csv` | 20 |
| `pair_partners.csv` | 100 |
| `rank_heatmap.csv` | 1,080 |
| `model_validation.csv` | 16 |
| `field_desk_review.csv` | 14 |
| `source_dates.csv` | 53 |

Column meanings: `docs/data_dictionary.md`. Attribution: `public_data/ATTRIBUTION.md`.

## Static previews

- `reports/figures/06_robustness.png`
- `reports/figures/06_coverage.png`
- `reports/figures/06_earlier_vs_new.png`
- `reports/figures/06_sales_ranges.png`

## SQL, Python and Excel agreement

Workbook `reports/06_crosscheck.xlsx`, recalculated by Excel.

| Check | Excel | SQL | Python | Agree |
| --- | ---: | ---: | ---: | --- |
| pair Dunkin best (unconstrained) | 3.402615 | 3.402615 | 3.402615 | yes |
| pair Dunkin best (distinct_corridors) | 3.402615 | 3.402615 | 3.402615 | yes |
| pair Dunkin naive top two | 3.402615 | 3.402615 | 3.402615 | yes |
| pair Starbucks best (unconstrained) | 4.352865 | 4.352865 | 4.352865 | yes |
| pair Starbucks best (distinct_corridors) | 4.352865 | 4.352865 | 4.352865 | yes |
| pair Starbucks naive top two | 2.499754 | 2.499754 | 2.499754 | yes |
| city share | 0.522765 | 0.522765 | 0.522765 | yes |
| city residents reached | 353,204.500000 | 353,204.500000 | 353,204.500000 | yes |
| Dorchester share | 0.318065 | 0.318065 | 0.318065 | yes |
| residents lost without outlet O-bc4c9910a5c4c50b | 12,998.000000 | 12,998.000000 | 12,998.000000 | yes |

All agree: **yes**.

## Trace check

- Documents: 6; numbers checked: 138; problems: 0.
- Extracts: 15 files; problems: 0.
- Result: **pass**.

## Public-release scrub

Restricted names checked: 8 (read from the restricted table; never printed).

| Scope | Finding |
| --- | --- |
| `public_data/` (16 files) | names: 0 files; emails or phones: 0; owner-like columns: 0; attribution missing: none |
| Working tree (467 files) | names: 0 files; emails: 0 files; secret patterns: 0 files; raw or restricted files tracked: 0 |
| Git history (63 commits) | commits whose content holds a restricted name: 6; commit messages: 0; secret patterns: 3; personal emails in content: 4; distinct author emails: 1 |

- Public data: **pass**. Working tree: **pass**. History: **fail**.
- History rewrite (D68): **not run**. The replacement list (10 entries) is in the gitignored `data/interim/scrub/replace_text.txt` for `git filter-repo --replace-text`; it runs on a fresh clone before a first push, when the user asks for one.
- Author emails in commit metadata are the committer's own choice; they are not printed here and stay the user's call before a push.
