# Boston's Morning Coffee Run: Dunkin' vs Starbucks

By **Advait Kulkarni**. An independent AI/ML portfolio case study of walk-up morning coffee access
in Boston. Neither chain commissioned it. The method is in
[`docs/technical_appendix.md`](docs/technical_appendix.md).

**Interactive dashboard:** [Tableau Public](https://public.tableau.com/app/profile/advait.kulkarni1696/viz/BostonsMorningCoffeeRunDunkinvsStarbucks/BostonsMorningCoffeeRun) · **Project page:** [advkulkarni7.github.io/starbucks-vs-dunkin-boston](https://advkulkarni7.github.io/starbucks-vs-dunkin-boston/) · **Video:** [one-minute tour](https://advkulkarni7.github.io/starbucks-vs-dunkin-boston/#tour)

## Dashboard (Tableau)

The dashboard is a Tableau workbook: [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx).
Open it in a browser [on Tableau Public](https://public.tableau.com/app/profile/advait.kulkarni1696/viz/BostonsMorningCoffeeRunDunkinvsStarbucks/BostonsMorningCoffeeRun), or download it and open it in Tableau
Desktop or the free Tableau Public app. Its data are packed inside as Tableau extracts. It is a story in six chapters, with controls for brand, walk time, which stores and residents
count, and how jobs are counted. Every number comes from [`public_data/`](public_data/), and every view
says whether it is observed, modeled or projected. The screenshots below are captured from Tableau.

![The story: Decide](tableau/screens/0_story.png)

| Chapter | What it shows |
| --- | --- |
| [Decide](tableau/screens/1_decide.png) | No corridor ranks consistently: two sites to test |
| [Compare](tableau/screens/2_compare.png) | More than twice as many residents live near a Dunkin' |
| [Commute](tableau/screens/3_commute.png) | Dunkin' is on the way to the T far more often |
| [Predict](tableau/screens/4_predict.png) | Model checks and projected sales by site |
| [Expand](tableau/screens/5_expand.png) | Where a new store reaches the most new people |
| [Verify](tableau/screens/6_verify.png) | What changes the picks |

<!-- case-study:start -->
## Findings

- **Shorter walk:** 52% of 2020 residents live within a 10-minute walk of a Dunkin', 22% of a Starbucks (modeled).
- **Coffee on the way to the T:** of residents who walk to the T, 29% could stop at a Dunkin' for 2 extra minutes or less, against 4% for Starbucks (modeled).
- **Where to scout next:** no corridor makes the top three often enough to recommend. The best managed 15 (Dunkin') and 24 (Starbucks) of 90 runs, against 63 needed. Each brand gets one site to test: Warren Avenue for Dunkin' and Camden Street for Starbucks, both pending a zoning check.
- **Job data check:** census job data sometimes place an employer's jobs at its payroll address. 7 of the 23 blocks that hold most of some site's nearby jobs look like that, and leaving them out changed the Starbucks pick.
- **Store records:** 884 source records became 153 licensed stores, plus 106 listings with no license on file (observed).
- **Models:** four were kept, two tied (context only) and the survival forest was dropped. A model was kept only if it beat its baseline in at least 80% of 4,000 resamples.

Read [the decision memo](reports/06_memo.md) first.

<details><summary>Number sources</summary>

Each number above and the metric it comes from, checked by `python -m coffee export --steps trace`.

| Shown | Metric ID | Format | Label | Run |
| --- | --- | --- | --- | --- |
| 52% | `q1_reach_dunkin_primary_set_pop_600` | pct0 | modeled | `r20261225T021324Z` |
| 22% | `q1_reach_starbucks_primary_set_pop_600` | pct0 | modeled | `r20261225T021324Z` |
| 29% | `sig_detour_dunkin_primary_set_pop_120` | pct0 | modeled | `r20261225T021324Z` |
| 4% | `sig_detour_starbucks_primary_set_pop_120` | pct0 | modeled | `r20261225T021324Z` |
| 15 | `d73_d27_best_2020_dunkin` | int | modeled | `r20261225T041628Z` |
| 24 | `d73_d27_best_2020_starbucks` | int | modeled | `r20261225T041628Z` |
| 7 | `d73_blocks_admin` | int | observed | `r20261225T041628Z` |
| 23 | `job_blocks_flagged` | int | observed | `r20261225T041628Z` |
| 884 | `inv_records_dispositioned` | int | observed | `r20261225T041628Z` |
| 153 | `out_licensed_total` | int | observed | `r20261225T041628Z` |
| 106 | `out_evidence_only_total` | int | observed | `r20261225T041628Z` |

</details>

<!-- case-study:end -->

## Status

Complete. Each phase's checks (commands, row counts, tests, exceptions, lineage) are in
`reports/0N_gate_report.md`.

## What is here

| Read | For |
| --- | --- |
| [`reports/06_memo.md`](reports/06_memo.md) | the decision memo |
| [`reports/05_decision.md`](reports/05_decision.md) | each brand's decision in full, and what would change it |
| [`docs/technical_appendix.md`](docs/technical_appendix.md) | data model, routing assumptions, model checks, a corrected mistake, sensitivity, limitations |
| [`docs/data_dictionary.md`](docs/data_dictionary.md), [`public_data/`](public_data/) | the public extracts and their columns; credits in `public_data/ATTRIBUTION.md` |
| [`models/`](models/) | model cards (matching, population, foot traffic, survival, suitability) |
| [`reports/`](reports/) | working records: gate reports, step reports and run logs ([index](reports/README.md)) |
| [`docs/plan.md`](docs/plan.md) | the plan and every decision, numbered D01 onward |

The workbook is generated in Python from `public_data/` (`python -m coffee export --steps tableau`) and
checked in Tableau Desktop.

## How the calls were made (methodology disclosure)

- **Author:** Advait Kulkarni is the sole author of this project.
- **Early store-matching labels** (the matching test set, training labels and uncertain-pair labels)
  were AI-drafted and confirmed by the author.
- **Every later review, label and call** was made by an automated, AI-assisted process and was **not
  human-reviewed**. Each one is marked **"decided by the automated process, not human-reviewed"** in the
  files and reports that record it. Accuracy figures based on these labels are **agreement with
  automated labels**, not accuracy against human ground truth. Where the labeler and the rule's author
  are the same automated process, the reports say so.
- **No fieldwork was done.** Field counts, in-store price checks and site visits were replaced by public
  records where those could answer the question, labeled **"desk check"**, or dropped and reported.
  Nothing is invented.

## Honesty rules (short form)

- Every number is labeled observed, modeled or projected.
- Projections are ranges, never single numbers.
- Unknowns are bounds, never zeros.
- Franchisee names are masked as `[franchisee]`.
- No bulk copies of store locators, ratings or menus.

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
