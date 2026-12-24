# Boston's Morning Coffee Run: Dunkin' vs Starbucks

An independent AI/ML portfolio case study of walk-up morning coffee access in Boston. Neither
chain commissioned it. The plan and every decision (D01 onward) are in [`docs/plan.md`](docs/plan.md);
the working rules for the coding agent are in the local working notes (not published).

<!-- case-study:start -->
## The case in one minute

- **Who has the shorter walk?** Dunkin': 52.3% of 2020 residents within 10 minutes of a street entrance; Starbucks: 22.4% (modeled walk times).
- **Coffee on the way to the T:** with at most 2 extra minutes, 29.2% of eligible residents can pass a Dunkin', 4.4% a Starbucks.
- **Where to scout next:** no corridor is robust for either brand (robust needs the top three in 63 of 90 runs; best: 38 for Dunkin', 20 for Starbucks). The memo gives each brand's base-setting site and why both are on hold.
- **Inventory:** 884 source records resolved to 153 license-backed outlets and 106 evidence-only listings.
- **Models kept by their keep rules:** foot traffic (leave-town-out Spearman 0.79 against 0.64), survival (Cox C-index 0.645 against Kaplan-Meier 0.618), population and suitability; the random survival forest was dropped.

Read [`reports/06_memo.md`](reports/06_memo.md) first.

## Number sources

Numbers in this section and their metrics:

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 52.3% | `q1_reach_dunkin_primary_set_pop_600` | pct1 | modeled | `r20261224T113307Z` |
| 22.4% | `q1_reach_starbucks_primary_set_pop_600` | pct1 | modeled | `r20261224T113307Z` |
| 29.2% | `sig_detour_dunkin_primary_set_pop_120` | pct1 | modeled | `r20261224T113307Z` |
| 4.4% | `sig_detour_starbucks_primary_set_pop_120` | pct1 | modeled | `r20261224T113307Z` |
| 38 | `opt_best_runs_2020_dunkin` | int | modeled | `r20261224T115638Z` |
| 20 | `opt_best_runs_2020_starbucks` | int | modeled | `r20261224T115638Z` |
| 884 | `inv_records_dispositioned` | int | observed | `r20261224T115638Z` |
| 153 | `out_licensed_total` | int | observed | `r20261224T115638Z` |
| 106 | `out_evidence_only_total` | int | observed | `r20261224T115638Z` |
| 0.79 | `ft_spearman_ltwo` | f2 | modeled | `r20261224T115638Z` |
| 0.64 | `ft_spearman_ltwo_baseline` | f2 | modeled | `r20261224T115638Z` |
| 0.645 | `surv_cindex_cox` | f3 | modeled | `r20261224T115638Z` |
| 0.618 | `surv_cindex_km` | f3 | modeled | `r20261224T115638Z` |

<!-- case-study:end -->

## Status

| Phase | State |
| --- | --- |
| 1. Setup and source proof | Passed, tag `phase-1` (23 Dec 2026) |
| 2. Store inventory, matching model and store history | Passed, tag `phase-2` (24 Dec 2026); gate report [`reports/02_gate_report.md`](reports/02_gate_report.md) |
| 3. Walking network pilot | Passed, tag `phase-3` (24 Dec 2026); gate report [`reports/03_gate_report.md`](reports/03_gate_report.md) |
| 4. Boston baseline, population and foot-traffic models | Passed, tag `phase-4` (24 Dec 2026); gate report [`reports/04_gate_report.md`](reports/04_gate_report.md) |
| 5. Expansion, ML scoring, projections and field validation | Passed, tag `phase-5` (24 Dec 2026); gate report [`reports/05_gate_report.md`](reports/05_gate_report.md), decision [`reports/05_decision.md`](reports/05_decision.md). No corridor met the robustness bar for either brand (D66); field counts and price checks were dropped, the site review is a desk check |
| 6. Dashboard, memo and portfolio package | Passed, tag `phase-6` (24 Dec 2026); gate report [`reports/06_gate_report.md`](reports/06_gate_report.md). The Tableau workbook and the video are not made (D68): see below |

## What is here

| Read | For |
| --- | --- |
| [`reports/06_memo.md`](reports/06_memo.md) | the one-page decision memo |
| [`reports/05_decision.md`](reports/05_decision.md) | the full per-brand decision, challenges and stop conditions |
| [`docs/technical_appendix.md`](docs/technical_appendix.md) | data model, routing assumptions, ML validation, a corrected mistake, sensitivity, limitations |
| [`docs/data_dictionary.md`](docs/data_dictionary.md), [`public_data/`](public_data/) | the aggregated public extracts and their columns; credits in `public_data/ATTRIBUTION.md` |
| [`tableau/dashboard_spec.md`](tableau/dashboard_spec.md) | the 10-view dashboard spec; previews in `reports/figures/06_*.png` |
| [`models/`](models/) | model cards (matching, population, foot traffic, survival, suitability) |
| `reports/0N_gate_report.md` | each phase's gate: commands, row counts, tests, exceptions, lineage |

**Not made (D68):** the Tableau Public workbook and its publication (Tableau is not installed, the build
needs its GUI, and nothing is published until the user says so) and the 150-second video (needs a screen
recording; the script is [`docs/walkthrough_script.md`](docs/walkthrough_script.md)). The public-release
history rewrite is tested on a throwaway clone but not run on this repository; it runs before a first
push, if the user asks for one (`scripts/scrub_history.py`).

## Who made the calls (provenance)

- **Until 24 Dec 2026 (decision D18)** the user made every adjudication. The review labels of that
  period (Phase 2 reviews 4 to 6) were drafted by the automated process and confirmed by the user.
- **From 24 Dec 2026 (decision D51)** the automated pipeline makes every review, label and adjudication call
  itself. Each one is marked **"decided by the automated process, not human-reviewed"** in the files and reports
  that record it. Accuracy figures based on these labels are **agreement with automated labels**,
  not accuracy against human ground truth. Where the labeler and the rule's author are the same
  system, the reports say so.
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
