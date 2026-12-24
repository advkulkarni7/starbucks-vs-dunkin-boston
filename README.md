# Boston's Morning Coffee Run: Dunkin' vs Starbucks

By **Advait Kulkarni**. An independent AI/ML portfolio case study of walk-up morning coffee access
in Boston. Neither chain commissioned it. The plan and every decision (D01 onward) are in
[`docs/plan.md`](docs/plan.md).

## Dashboard (Tableau)

The dashboard is a Tableau workbook: [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx).
Download it and open it in Tableau Desktop or the free Tableau Public app; the data it reads are packed
inside. It is a story in six chapters (Decide, Compare, Commute, Predict, Expand, Verify) over the plan's
ten views, with brand, resident baseline, venue set, walk time and job reading as parameters. Every
number comes from [`public_data/`](public_data/), and every view says whether it is observed, modeled or
projected. The screenshots below are captured from Tableau.

![The story: Decide](tableau/screens/0_story.png)

| Chapter | Question |
| --- | --- |
| [Decide](tableau/screens/1_decide.png) | Where should each brand scout first? |
| [Compare](tableau/screens/2_compare.png) | Who has the shorter walk, and does size explain the lead? |
| [Commute](tableau/screens/3_commute.png) | Who can stop for coffee on the walk to the T? |
| [Predict](tableau/screens/4_predict.png) | What do the models carry, and what could a site sell? |
| [Expand](tableau/screens/5_expand.png) | Which sites add the most, and which corridors grow? |
| [Verify](tableau/screens/6_verify.png) | What would change the answer? |

<!-- case-study:start -->
## The case in one minute

- **Who has the shorter walk?** Dunkin': 52.3% of 2020 residents within 10 minutes of a street entrance; Starbucks: 22.4% (modeled walk times).
- **Coffee on the way to the T:** with at most 2 extra minutes, 29.2% of eligible residents can pass a Dunkin', 4.4% a Starbucks.
- **Where to scout next:** no corridor is robust for either brand (robust needs the top three in 63 of 90 runs; best: 38 for Dunkin', 20 for Starbucks). Within a single weighting (post hoc), 1 corridor holds for Dunkin' and 0 for Starbucks, and none once job blocks that are likely payroll addresses are set aside (7 of 23 by floor area, D73). Main picks: Warren Avenue for Dunkin', Camden Street for Starbucks; both are on zoning hold.
- **Inventory:** 884 source records resolved to 153 license-backed outlets and 106 evidence-only listings.
- **Models, each needing to beat its baseline in 80% of bootstrap resamples (D70):** kept: foot traffic (leave-town-out Spearman 0.79 against 0.64), survival (Cox C-index 0.645 against Kaplan-Meier 0.618, ahead in 81.2%), population and Dunkin' suitability; tied, context only: store matching (53.3%) and Starbucks suitability (48.8%); the random survival forest was dropped.
- **Dashboard:** a Tableau workbook, [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx), a story in six chapters over the plan's ten views, built from `public_data/` (D75). An earlier web build of the same views is in `site/`, with a captioned walkthrough (`site/media/walkthrough.mp4`).

Read [`reports/06_memo.md`](reports/06_memo.md) first.

## Number sources

Numbers in this section and their metrics:

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 52.3% | `q1_reach_dunkin_primary_set_pop_600` | pct1 | modeled | `r20261224T115837Z` |
| 22.4% | `q1_reach_starbucks_primary_set_pop_600` | pct1 | modeled | `r20261224T115837Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261224T115837Z` |
| 4.4% | `sig_detour_starbucks_primary_set_pop_120` | pct1 | modeled | `r20261224T115837Z` |
| 38 | `opt_best_runs_2020_dunkin` | int | modeled | `r20261224T220259Z` |
| 20 | `opt_best_runs_2020_starbucks` | int | modeled | `r20261224T220259Z` |
| 1 | `strategy_robust_pairs_dunkin` | int | modeled | `r20261224T220259Z` |
| 0 | `strategy_robust_pairs_starbucks` | int | modeled | `r20261224T220259Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261224T220259Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261224T220259Z` |
| 884 | `inv_records_dispositioned` | int | observed | `r20261224T220259Z` |
| 153 | `out_licensed_total` | int | observed | `r20261224T220259Z` |
| 106 | `out_evidence_only_total` | int | observed | `r20261224T220259Z` |
| 0.79 | `ft_spearman_ltwo` | f2 | modeled | `r20261224T220259Z` |
| 0.64 | `ft_spearman_ltwo_baseline` | f2 | modeled | `r20261224T220259Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261224T220259Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261224T220259Z` |
| 81.2% | `margin_cox_km` | pct1 | modeled | `r20261224T220259Z` |
| 53.3% | `margin_match` | pct1 | modeled | `r20261224T220259Z` |
| 48.8% | `margin_suit_starbucks` | pct1 | modeled | `r20261224T220259Z` |

<!-- case-study:end -->

## Status

| Phase | State |
| --- | --- |
| 1. Setup and source proof | Passed, tag `phase-1` (23 Dec 2026) |
| 2. Store inventory, matching model and store history | Passed, tag `phase-2` (24 Dec 2026); gate report [`reports/02_gate_report.md`](reports/02_gate_report.md) |
| 3. Walking network pilot | Passed, tag `phase-3` (24 Dec 2026); gate report [`reports/03_gate_report.md`](reports/03_gate_report.md) |
| 4. Boston baseline, population and foot-traffic models | Passed, tag `phase-4` (24 Dec 2026); gate report [`reports/04_gate_report.md`](reports/04_gate_report.md) |
| 5. Expansion, ML scoring, projections and field validation | Passed, tag `phase-5` (24 Dec 2026); gate report [`reports/05_gate_report.md`](reports/05_gate_report.md), decision [`reports/05_decision.md`](reports/05_decision.md). No corridor met the robustness bar for either brand (D66); field counts and price checks were dropped, the site review is a desk check |
| 6. Dashboard, memo and portfolio package | Passed, tag `phase-6` (24 Dec 2026); gate report [`reports/06_gate_report.md`](reports/06_gate_report.md). The Tableau workbook and the video were not made (D68); the v1 review replaced them (D71) |
| Tableau dashboard (D75) | The plan's Tableau story is built: [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx), six chapters over the ten views, screenshots in [`tableau/screens/`](tableau/screens/) |
| v1 review (D69–D74) | Post hoc per-strategy robustness and the job-block test (D69), keep-rule margins (D70), the static web dashboard in `site/` and the captioned video (D71), the publishable copy (D72), job-block floor-area plausibility as the main job reading (D73), authorship and vendor-neutral wording (D74); errata in the Phase 2, 4, 5 and 6 gate reports |

## What is here

| Read | For |
| --- | --- |
| [`reports/06_memo.md`](reports/06_memo.md) | the one-page decision memo |
| [`reports/05_decision.md`](reports/05_decision.md) | the full per-brand decision, challenges and stop conditions |
| [`docs/technical_appendix.md`](docs/technical_appendix.md) | data model, routing assumptions, ML validation, a corrected mistake, sensitivity, limitations |
| [`docs/data_dictionary.md`](docs/data_dictionary.md), [`public_data/`](public_data/) | the aggregated public extracts and their columns; credits in `public_data/ATTRIBUTION.md` |
| [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx) | the Tableau dashboard; its spec is [`tableau/dashboard_spec.md`](tableau/dashboard_spec.md) |
| [`models/`](models/) | model cards (matching, population, foot traffic, survival, suitability) |
| `reports/0N_gate_report.md` | each phase's gate: commands, row counts, tests, exceptions, lineage |

**Dashboard (D75):** the Tableau workbook is written from `public_data/` by
`python -m coffee export --steps tableau` in the format Tableau Desktop writes, then opened in Tableau to
check every view. An earlier static web build of the same views is in [`site/`](site/), with a captioned
walkthrough (`site/media/walkthrough.mp4`). The public repository is a scrubbed copy of this one (D72, D74).

## How the calls were made (methodology disclosure)

- **Author:** Advait Kulkarni is the sole author of this project.
- **Until 24 Dec 2026 (decision D18)** the author made every adjudication. The review labels of that
  period (Phase 2 reviews 4 to 6, including the frozen matching test set) were drafted by an
  automated, AI-assisted process and confirmed by the author.
- **From 24 Dec 2026 (decision D51)** every review, label and adjudication was made by an automated,
  AI-assisted process and was **not human-reviewed**. Each one is marked **"decided by the automated
  process, not human-reviewed"** in the files and reports that record it. Accuracy figures based on
  these labels are **agreement with automated labels**, not accuracy against human ground truth. Where
  the labeler and the rule's author are the same automated process, the reports say so.
- Work that needs a person in Boston (field counts, in-store price checks, site visits) is replaced
  by desk evidence where that is honest, labeled **"desk check"**, or dropped under its stop rule
  and reported. Nothing is invented.

## Honesty rules (short form)

Observed, modeled and projected numbers carry those labels everywhere; projections are ranges;
unknowns are bounds, never zeros; franchisee names are masked (`[franchisee]`, D42); no bulk
copies of store locators, ratings or menus.

## Setup (Windows)

```powershell
conda env create -f environment.yml
conda activate coffee
python -m pytest
python -m coffee inventory --config config/boston.json --steps all
python -m coffee network --config config/boston.json --steps all
python -m coffee baseline --config config/boston.json --steps matrix,metrics
python -m coffee models --steps population,foot_traffic
python -m coffee scenarios --steps all
python -m coffee export --steps all
```

The conda environment is `coffee` (Python 3.12, conda-forge only, OpenBLAS); the exact lock is
`conda-win-64.lock.txt`. Raw data are not in the repository; `python -m coffee audit` fetches the
sources into `data/raw/` with a manifest row for each file.

## Data credits

OpenStreetMap contributors (ODbL); Overture Maps Foundation (CDLA Permissive 2.0, with each
source's credits); City of Boston open data; MassGIS; U.S. Census Bureau (LODES, decennial
census); Massport public map data (desk check, see `reports/02_case_logan.md`).
