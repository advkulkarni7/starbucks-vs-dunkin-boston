# v1 review: task plan (D69–D72)

Written and approved by the automated process under D51 on 24 Dec 2026, not human-reviewed. The user's v1 review asked
for four changes numbered "D68–D71". D68 was already the Phase 6 scope row, and old rows are never
edited, so they are logged as **D69–D72** in `docs/plan.md`.

## Read first

- `docs/plan.md`: D27, D31, D66, the model register (now carrying [D70]), Phase 6, and D69–D72.
- `tableau/dashboard_spec.md` (the views, design rules and metric IDs the web dashboard keeps).
- `docs/walkthrough_script.md` (the timed script the video renders).

## Tasks

1. **D69 per-strategy robustness and job blocks** (`src/coffee/scenarios/strategy.py`, step
   `strategy` after `optimize`).
   - Per alpha, count top-three runs over its 18 runs per resident baseline from `opt_runs`; robust at
     13 of 18 under both baselines. Table `opt_strategy_robust`.
   - Flag blocks: share of each candidate's 10-minute catchment jobs held by its largest block; flag at
     ≥ 50% and ≥ 1,000 jobs. Tables `diag_job_block` and `diag_candidate_jobs`.
   - Rerun the 90-run grid with flagged blocks set aside; per-strategy labels and base-setting ranks
     with and without. Rerun the sales Monte Carlo (same 200 candidates, same 10,000 draws) with flagged
     blocks' jobs set aside. Table `proj_sales_unflagged`.
   - Report `reports/05_strategy.md`; the decision report and memo gain a per-strategy section.
   - Tests: synthetic runs for the 13-of-18 rule; synthetic catchments for the flag rule.
2. **D70 keep-rule margin** (`src/coffee/margin.py`).
   - A paired bootstrap helper (4,000 resamples, seed 20261223, optional strata).
   - Wired into population, foot traffic, survival, suitability and corridor types; matching from the
     frozen test frame in the database (Phase 2 is not rerun: under D46 the rule decides links).
   - A tied model's outputs are labeled "tied, context only" on cards. Rerun `models` and the Phase 5
     model steps; hash the prediction tables before and after to show what moved.
   - Cards, the register and the gate reports carry the margins.
   - Tests: the helper on synthetic data; tied/kept/dropped classification.
3. **D71 web dashboard and video.**
   - `src/coffee/export/site.py` writes `site/` from `public_data/` only: 10 views in 6 chapters,
     brand shapes and colors, tooltips with metric ID, label, scenario and source dates, missing data
     drawn as missing, a table view, light and selected dark mode, no external assets. A Pages
     workflow uploads `site/`. Public extract of neighborhood outlines (S09, simplified) for the map.
   - `src/coffee/export/video.py` renders the 150-second walkthrough from the script and screenshots of
     the dashboard (headless Edge), with burned-in captions and a WebVTT file (ffmpeg from
     conda-forge). The video sits in `site/media/`.
   - Tests: site data carries metric IDs; no missing value written as 0; every view present.
4. **Rerun and regenerate.** `scenarios --steps survival,suitability,corridors,optimize,strategy,assemble,checks`,
   then `export` (all steps, plus site and video). Errata in the Phase 2, 4, 5 and 6 gate reports where
   results change, and a "what moved" table in `reports/06_gate_report.md`.
5. **D72 publishable copy.** `scripts/scrub_history.py` gains a mailmap rewrite to a GitHub noreply
   address and a final identity check; build the copy outside this repository and run the full scrub
   on it. No push.

## Checks

- [ ] D27 result unchanged; per-strategy result labeled post hoc everywhere it appears.
- [ ] Every model has a margin, a status (kept, tied, dropped) and a card that says so.
- [ ] Trace check: every number in the documents and the dashboard maps to a metric ID.
- [ ] Scrub passes on the working tree, `public_data/`, `site/` and the publishable copy's history.
- [ ] Tests and ruff pass.
- [ ] Nothing pushed or published.
