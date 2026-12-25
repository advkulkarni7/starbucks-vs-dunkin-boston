# Phase 6 task plan: dashboard, memo and portfolio package

Written and approved 24 Dec 2026 by the automated process under D51 (not human-reviewed). Source of truth: `docs/plan.md` (Phase 6). Seed 20261223. Command: `python -m coffee export --steps all`.

## 1. Gate (docs/plan.md, Phase 6)

- [x] Every public number traces to a metric ID and a SQL or Python output.
- [x] The public-data scrub passes: no personal fields, secrets or unlicensed content; attribution present.
- [x] SQL, Python and Excel agree on the cross-check numbers.
- [x] Resume bullets filled only with reproduced numbers.

## 2. Scope under D51 (D68)

| Plan item | Here | Why |
| --- | --- | --- |
| Metric registry | every headline Phase 5 number enters `report_metric` with its run, label, numerator, denominator and query | the Phase 4 metrics are there already; Phase 5 numbers were only in run logs |
| Public extracts (`public_data/`) | built: aggregated tables for the 10 views, each row with metric ID, label (observed, modeled, projected), scenario and source date; a data dictionary | Tableau reads only these |
| Tableau Public dashboard | **spec and static previews only** (`tableau/dashboard_spec.md`, `reports/figures/06_*.png`); the workbook and the publish are **not done** | Tableau is not installed, building it needs its GUI, and nothing is published until the user says so (D51) |
| One-page memo | built: `reports/06_memo.md`, its numbers rendered from `report_metric` | — |
| README as a case study, technical appendix, data dictionary, QA report, attribution | built | — |
| Public-release scrub | **check built and run** over the working tree, `public_data/` and the whole Git history; the history rewrite is **prepared, not run** | rewriting history is destructive and only needed before the first push, which the user has not asked for |
| SQL, Python and Excel agreement | the Phase 5 workbook gains city-total, neighborhood and outlet-removal sheets, recalculated by Excel | gate item 3 |
| Walkthrough video (150 s) | **script with timings only**; the recording is dropped under its stop rule | needs a screen recording and narration |
| Resume bullets | filled only with reproduced numbers; wording that claims work not done (integer programming, a published dashboard) is corrected, not kept | honesty rules |

## 3. Tasks

1. 6A metrics: register the Phase 5 headline numbers (`coffee.export.metrics`).
2. 6B extracts and data dictionary (`public_data/`, `docs/data_dictionary.md`).
3. 6C cross-checks in Excel (extend `reports/05_pair_audit.xlsx` → `reports/06_crosscheck.xlsx`).
4. 6D charts and dashboard spec (`reports/figures/06_*.png`, `tableau/dashboard_spec.md`).
5. 6E memo, README, technical appendix, walkthrough script, resume bullets.
6. 6F trace check: every number in the memo, README case study and resume bullets carries a metric ID whose value matches `report_metric`.
7. 6G scrub: franchisee names (from the restricted table, never printed), personal fields, secrets, raw-data files and licensed bulk content, over the tree, `public_data/` and history; attribution present.
8. Gate report, tag `phase-6`.

## 4. Review log

| Item | Date | Outcome |
| --- | --- | --- |
| Plan approval | 24 Dec 2026 | Approved by the automated process under D51 (not human-reviewed), with D68 (scope). |
| 6A–6G | 24 Dec 2026 | Decided by the automated process, not human-reviewed (D51). 246 metric IDs with queries; 15 public extracts; 138 numbers in 6 documents traced; Excel = SQL = Python on 10 checks; public data and working tree pass the scrub; the history rewrite is tested on a throwaway clone (0 findings) and not run here. A staff email and presigned download queries were removed from committed files. Tableau workbook, publication and video not made (D68). |
| Gate | 24 Dec 2026 | Checked and tagged `phase-6` by the automated process under D51 (not human-reviewed). `reports/06_gate_report.md`. Nothing pushed or published. |
