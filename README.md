# Boston's Morning Coffee Run: Dunkin' vs Starbucks

An independent AI/ML portfolio case study of walk-up morning coffee access in Boston. Neither
chain commissioned it. The plan and every decision (D01 onward) are in [`docs/plan.md`](docs/plan.md);
the working rules for the coding agent are in the local working notes (not published).

## Status

| Phase | State |
| --- | --- |
| 1. Setup and source proof | Passed, tag `phase-1` (23 Dec 2026) |
| 2. Store inventory, matching model and store history | Passed, tag `phase-2` (24 Dec 2026); gate report [`reports/02_gate_report.md`](reports/02_gate_report.md) |
| 3. Walking network pilot | Passed, tag `phase-3` (24 Dec 2026); gate report [`reports/03_gate_report.md`](reports/03_gate_report.md) |
| 4. Boston baseline, population and foot-traffic models | Passed, tag `phase-4` (24 Dec 2026); gate report [`reports/04_gate_report.md`](reports/04_gate_report.md) |
| 5. Expansion, ML scoring, projections and field validation | Passed, tag `phase-5` (24 Dec 2026); gate report [`reports/05_gate_report.md`](reports/05_gate_report.md), decision [`reports/05_decision.md`](reports/05_decision.md). No corridor met the robustness bar for either brand (D66); field counts and price checks were dropped, the site review is a desk check |
| 6. Dashboard, memo and portfolio package | Next |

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
```

The conda environment is `coffee` (Python 3.12, conda-forge only, OpenBLAS); the exact lock is
`conda-win-64.lock.txt`. Raw data are not in the repository; `python -m coffee audit` fetches the
sources into `data/raw/` with a manifest row for each file.

## Data credits

OpenStreetMap contributors (ODbL); Overture Maps Foundation (CDLA Permissive 2.0, with each
source's credits); City of Boston open data; MassGIS; U.S. Census Bureau (LODES, decennial
census); Massport public map data (desk check, see `reports/02_case_logan.md`).
