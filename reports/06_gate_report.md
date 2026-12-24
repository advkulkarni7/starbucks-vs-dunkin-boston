# Phase 6 gate report: dashboard, memo and portfolio package

Prepared 24 Dec 2026. Final export run: see `reports/06_export.md` (its run ID heads the file).

**Provenance [D51]:** the task plan, every call, this gate's ticks and the `phase-6` tag were **decided by the automated process, not human-reviewed**. Nothing has been pushed or published.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| Every public number traces to a metric ID and a SQL or Python output | **Met** | `python -m coffee export --steps trace`: 138 numbers in 6 public documents (memo, README case study, resume bullets, walkthrough script, technical appendix, dashboard spec), 0 problems; every number sits in its document's "Number sources" table and matches the newest `report_metric` row, format and run. All 15 public extracts carry a `metric_id` that resolves to a metric family or a warehouse table. All 246 metric IDs have a query (SQL, or the run log and key of the Python step) and a run log (`untraced_metrics` is empty). |
| The public-data scrub passes: no personal fields, secrets or unlicensed content; attribution present | **Met** for `public_data/` and the working tree | `public_data/` (16 files): no restricted name, email or phone, no owner, mailing, business or address column, attribution present for all ten source families. Working tree (476 files): no restricted name, personal email, secret pattern, or raw or restricted data file. The Git history does **not** pass in this repository (below); its rewrite is tested and waits for a first push. |
| SQL, Python and Excel agree on the cross-check numbers | **Met** | `reports/06_crosscheck.xlsx`, recalculated by Excel through COM: the six pair audits, the city share (52.2765%), city residents reached (353,204.5), the Dorchester share (31.8065%) and the 12,998 residents lost when one outlet is removed agree across Excel, SQL and Python within 1e-9. |
| Resume bullets filled only with reproduced numbers | **Met** | `reports/06_resume_bullets.md`: every number traced. Template wording that would claim work not done was corrected (D68): pairs were enumerated, not solved by integer programming, and no dashboard is published. |

## What was built

| Output | Where |
| --- | --- |
| One-page memo (decision, a short answer per brand, the robustness chart, three reasons, a rejected alternative, the main uncertainty and the next field action) | `reports/06_memo.md` |
| README as a case study (decision first; setup; what is here; provenance) | `README.md` |
| Technical appendix (data model with row counts, routing assumptions, ML validation, one wrong calculation and its correction, sensitivity, limitations, runtime) | `docs/technical_appendix.md` |
| Public extracts, data dictionary, attribution | `public_data/`, `docs/data_dictionary.md`, `public_data/ATTRIBUTION.md` |
| Dashboard build spec and four static previews | `tableau/dashboard_spec.md`, `reports/figures/06_*.png` |
| Walkthrough video script (150 s, seven segments) | `docs/walkthrough_script.md` |
| History rewrite for a first push (fresh clone only) | `scripts/scrub_history.py` |

## Not made, and why (D68)

- **The Tableau Public workbook and its publication.** Tableau is not installed, building a workbook needs its GUI, and nothing is published until the user says so. The spec names every view's extract, marks, filters and tooltip, so a builder needs no new analysis.
- **The 150-second video.** It needs a screen recording and narration; dropped under its stop rule. The script is written.
- **The history rewrite on this repository.** It is destructive and only needed before a first push. `scripts/scrub_history.py` clones the repository to a folder outside it, runs `git filter-repo` with the replacement list in the gitignored `data/interim/scrub/replace_text.txt` (10 entries: restricted names → `[franchisee]`, one staff email, presigned download queries), and re-scans the clone. Tested on a throwaway clone on 24 Dec 2026: 63 commits, **0** with a restricted name, **0** with a secret pattern, **0** with a personal email, **0** commit messages with a name; the clone was deleted.

## Commands run

```powershell
conda activate coffee
conda install -n coffee -c conda-forge --override-channels git-filter-repo
python -m coffee baseline --config config/boston.json --steps metrics
python -m coffee export --steps all
python scripts/scrub_history.py --target <throwaway folder outside the repository>
python -m pytest
ruff check .
```

The lock was re-exported after the install.

## Exact row counts (public extracts)

| File | Rows |
| --- | ---: |
| decision_corridors.csv | 9 |
| candidates.csv | 3,468 |
| outlet_waterfall.csv | 8 |
| access_by_neighborhood.csv | 243 |
| coverage_curves.csv | 240 |
| signature_detour.csv | 32 |
| equal_footprint.csv | 24 |
| survival_curves.csv | 66 |
| sales_finalists.csv | 400 |
| growth_corridors.csv | 20 |
| pair_partners.csv | 100 |
| rank_heatmap.csv | 1,080 |
| model_validation.csv | 16 |
| field_desk_review.csv | 14 |
| source_dates.csv | 53 |

`report_metric`: 246 distinct metric IDs (858 rows over all runs). Tests: **265 passed**, 1 skipped (the "built in a later phase" check now has no commands left to check), 5 network tests deselected; `ruff check .` clean.

## Exceptions and fixes during the phase

- **A staff email and presigned download links in committed files.** The scrub found a CTPS staff member's email in Phase 1 notes (`config/benchmark_checks.json` and two Phase 1 reports) and presigned S3 query strings (the data host's short-lived `X-Amz-*` links, not this project's credentials) in `reports/source_manifest.csv` and `reports/01_license_audit.md`. The email was replaced with a pointer to the organization's contact page; `governance.public_url` now strips presigned queries wherever those files are written. Both remain in old commits until the history rewrite.
- **Outlet-removal cross-check read the wrong ID.** The Excel sheet first removed no outlet (a string split picked up the word "removal:"), so Excel showed 0 against 12,998; the ID is now matched by pattern and all checks agree.
- **Words for numbers.** "Eight single setting changes" and "two of three cases" were results written as words, invisible to the trace check; both are now metrics.
- **The shell mask grep** matches one public street name in `public_data/candidates.csv` (4 rows) that shares a word with a restricted label. The scrub, which matches the full restricted labels, finds no franchisee name; the street name is public geography and stays. It is not named here.
- **36 Q1 metrics had no query text**; the baseline step now records it and was rerun (same values).

## Data lineage

`report_metric` (queries and run logs) → the documents (rendered by `coffee.export.docs`) and their "Number sources" tables; the warehouse tables named in each extract's `metric_id` → `public_data/*.csv`; `od_access`, `dim_outlet`, `net_point` and `cand_catchment` → `reports/06_crosscheck.xlsx`; the restricted table `rst_license_franchisee` → the scrub (names never printed) and the gitignored replacement list.

## Open items for the user

1. **Publishing** (Tableau Public, a first push) is your call. Before a push, run `scripts/scrub_history.py --keep` and push from the scrubbed clone, not from this repository.
2. **Commit author metadata** carries one email address (the committer's). It is not printed anywhere; whether to keep it in a public history is your call.
3. **No corridor is robust** for either brand (Phase 5, D66). The memo leads with that; choosing a strategy (residents or office workers) first would be a new decision.
4. **Same-system checks.** Every label and call is the automated process's; the numbers are reproducible from the code and seed 20261223, but no person has reviewed them.
