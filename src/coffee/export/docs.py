"""Phase 6E: the memo, the README case study, resume bullets, the walkthrough script and the
technical appendix, with every result number rendered from `report_metric` [D51, D68].

Each document ends with a "Number sources" table: the text shown, its metric ID, the format, the
label and the run. `coffee.export.trace` re-reads the documents and checks every result number
against that table and the table against `report_metric`. Settings (walk limits, speeds, seeds)
and dated history are fenced in `<!-- settings -->` blocks, which the trace check skips. Written by
The automated process, not human-reviewed (D51).
"""

from __future__ import annotations

from coffee import ROOT
from coffee.export.wording import DISCLOSURE

FMT = {
    "pct1": lambda v: f"{v:.1%}",
    "int": lambda v: f"{v:,.0f}",
    "f3": lambda v: f"{v:.3f}",
    "f2": lambda v: f"{v:.2f}",
    "f1": lambda v: f"{v:.1f}",
    "usd_m": lambda v: f"${v / 1e6:.1f}M",
    "idx": lambda v: f"{v:,.1f}",
    "pct0": lambda v: f"{v:.0%}",
}


class Render:
    def __init__(self, vals: dict):
        self.vals = vals
        self.used: list[tuple[str, str, str, str, str]] = []

    def __call__(self, mid: str, fmt: str) -> str:
        row = self.vals[mid]
        s = FMT[fmt](float(row["value"]))
        if not any(u[0] == s and u[1] == mid for u in self.used):
            self.used.append((s, mid, fmt, row["label"], row["run_id"]))
        return s

    def sources(self) -> list[str]:
        return ["## Number sources", "",
                "Every result number above, with the metric it comes from (`report_metric`; checked by "
                "`python -m coffee export --steps trace`).", "",
                "| Shown | Metric ID | Format | Label | Run |", "| --- | --- | --- | --- | --- |",
                *[f"| {s} | `{m}` | {f} | {lab} | `{r}` |" for s, m, f, lab, r in self.used], ""]  # fmt: skip


def _status(vals: dict, mid: str) -> str:
    """[D70] kept at an 80% margin, else tied (the point rule is met for every model shown so)."""
    return "kept" if float(vals[mid]["value"]) >= 0.80 else "tied, context only"


def memo(vals: dict) -> str:
    r = Render(vals)
    L = ["# Memo: where should each brand scout its next Boston store?", "",
         f"*By Advait Kulkarni. Independent case study; neither chain commissioned it. {DISCLOSURE} Walk times and gains are modeled, sales are projected, counts are observed.*", "",
         "## The decision", "",
         f"**Neither brand has a corridor that holds up across the tested settings, under any reading of the job data.** "
         f"Robust corridors under the main reading (D73): Dunkin' {r('d73_d27_robust_dunkin', 'int')}, Starbucks "
         f"{r('d73_d27_robust_starbucks', 'int')}; the best are in the top three in {r('d73_d27_best_2020_dunkin', 'int')} "
         f"and {r('d73_d27_best_2020_starbucks', 'int')} of the 90 runs (with every job block counted: "
         f"{r('opt_best_runs_2020_dunkin', 'int')} and {r('opt_best_runs_2020_starbucks', 'int')}); robust needs 63 under "
         "each resident baseline.", "",
         "**Choosing a strategy first does not rescue the ranking** (post hoc, D69). Within one residents/jobs weighting "
         f"(13 of its 18 runs), only Braves Field Way at BU West ever holds, for Dunkin' under the mostly-jobs weighting "
         f"({r('strat_best_2020_dunkin_025_all', 'int')} and {r('strat_best_modeled_dunkin_025_all', 'int')} of 18 runs), "
         f"and only while BU West's job block ({r('strategy_one_block_jobs', 'int')} jobs) is counted; set that block aside "
         f"and it is in the top three in {r('strategy_one_block_runs_2020', 'int')} runs. Under the main reading the robust "
         f"corridor-strategy pairs are {r('strategy_robust_pairs_d73_total', 'int')}. The weighting still decides the "
         "site, so whom to serve (residents or office workers) stays each brand's call, but no choice of it makes a corridor "
         "robust: **treat each pick as one site to test, starting with a zoning check** (D77). Picks are ranked by people "
         "newly within a 10-minute walk, not by projected sales; the dashboard shows each brand's best projected-sales "
         "site beside its pick.", "",
         "**Which job blocks to believe (D73).** LODES places an employer's jobs at its reported address. Of the "
         f"{r('job_blocks_flagged', 'int')} blocks that hold most of some site's 10-minute jobs, "
         f"{r('d73_blocks_admin', 'int')} have more than 10 jobs per 1,000 sq ft of non-residential floor area (FY26 "
         f"assessment), the mark of a payroll recorded at one place: BU West at {r('d73_density_allston', 'f1')}, a Roxbury "
         f"block at {r('d73_density_roxbury', 'f1')}. {r('d73_blocks_plausible', 'int')} are plausibly that dense, such as "
         f"the hospital block in the West End ({r('d73_jobs_west_end', 'int')} jobs, {r('d73_density_west_end', 'f1')} per "
         f"1,000 sq ft), and {r('d73_blocks_unknown', 'int')} cannot be told. The main reading sets aside only the "
         f"{r('d73_blocks_admin', 'int')}; every block counted, and every flagged block set aside, are sensitivity readings.", "",
         f"- **Dunkin':** Warren Avenue, South End (site K-0500828000), first under every job reading. "
         f"+{r('main_new_residents_dunkin', 'int')} residents and +{r('main_new_jobs_dunkin', 'int')} jobs newly within a "
         f"10-minute walk, {r('main_neither_residents_dunkin', 'int')} of those residents near neither chain. Top site in "
         f"only {r('main_top_runs_dunkin', 'int')} of 180 runs. On hold: the parcel is zoned multifamily residential.",
         f"- **Starbucks: Camden Street (site K-0901063000) leads under D73, not Newmarket.** Newmarket's Washington Street "
         f"site (K-0801948000) led only because {r('d73_jobs_roxbury', 'int')} of its {r('pick_new_jobs_starbucks', 'int')} "
         f"10-minute jobs sit on that one Roxbury block, whose {r('d73_sqft_roxbury', 'int')} sq ft of non-residential "
         f"floor area would give each worker about {r('d73_sqft_per_job_roxbury', 'int')} sq ft. Set that block aside and "
         f"Newmarket falls to rank {r('pick_rank_d73_starbucks', 'int')}. Camden Street, on the South End and Lower Roxbury "
         f"edge, ranks {r('main_pick_rank_all_starbucks', 'int')} with every block counted and first under every other "
         f"reading: +{r('main_new_residents_starbucks', 'int')} residents and +{r('main_new_jobs_starbucks', 'int')} jobs, "
         f"projected net new sales {r('main_sales_p10_starbucks', 'usd_m')} to {r('main_sales_p90_starbucks', 'usd_m')} a "
         f"year (P10 to P90), top site in {r('main_top_runs_starbucks', 'int')} of 180 runs. On hold too: the parcel is zoned "
         "multifamily residential.", "",
         "![Corridors closest to the robust bar](figures/06_robustness.png)", "",
         "## Three reasons", "",
         f"1. **Dunkin' already owns the short walk.** {r('q1_reach_dunkin_primary_set_pop_600', 'pct1')} of residents "
         f"live within 10 minutes of a Dunkin' street entrance, {r('q1_reach_starbucks_primary_set_pop_600', 'pct1')} "
         f"for Starbucks; {r('q2_extra_stores_primary_set_pop_none', 'int')} of the "
         f"{r('q2_lead_primary_set_pop_none', 'int')}-resident lead comes from Dunkin' having more stores.",
         "2. **The weighting decides the site.** The residents-only and jobs-only top-three corridors do not "
         "overlap for either brand, so a single ranked list would hide a strategy choice.",
         f"3. **For Dunkin', an hour earlier beats a new store.** Opening its best outlet an hour earlier reaches "
         f"{r('early_people_dunkin', 'int')} residents against {r('early_new_store_people_dunkin', 'int')} for the Warren "
         f"Avenue site over the same hour. For Starbucks the new site wins under the main reading: an hour earlier reaches "
         f"{r('early_people_starbucks', 'int')}, Camden Street {r('main_new_residents_starbucks', 'int')} (Newmarket's "
         f"figure was {r('early_new_store_people_starbucks', 'int')}).", "",
         "## Rejected alternative", "",
         f"The site that looks best on projected sales, Massachusetts Avenue #2 ({r('sales_top_p10_starbucks', 'usd_m')} "
         f"to {r('sales_top_p90_starbucks', 'usd_m')} a year for Starbucks with every job block counted), is not a pick: "
         f"picks are ranked by people newly within a 10-minute walk, and {r('sales_top_site_one_block_share', 'pct0')} of "
         f"its {r('sales_top_jobs_10min_starbucks', 'int')} jobs within 10 minutes sit on one census block whose floor area "
         "cannot be checked (D73). Its projection also sits well above the $2.41M average store, where the model is least "
         "reliable: it gives every resident and worker the same chance of choosing either brand and sets no store capacity "
         "limit (D76). The site that led before the sales correction, Harry Agganis Way at BU West, rests on one block of "
         f"{r('jobs_top_block_allston', 'int')} jobs that its floor area cannot hold and ranks "
         f"{r('bu_west_sales_rank_d73_starbucks', 'int')} of the 200 sites projected for Starbucks under the main reading. "
         "These sales figures compare sites with one another; they are not revenue forecasts.", "",
         "**Why the sales correction raised Dunkin' and lowered Starbucks (D76):** a new Dunkin' now draws part of its "
         "customers from coffee bought outside the modeled shops instead of from existing Dunkin' stores (the median share "
         "taken from its own stores fell from about a fifth to about a tenth), and the average Dunkin' street store it is "
         "measured against lost more visits to that outside option than the new sites did; Starbucks has few stores of its "
         "own to take customers from, so its stricter street-store average lowered its figures.", "",
         "## What the models can carry", "",
         f"Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples (D70). Kept: population "
         f"({r('margin_pop', 'pct1')}), foot traffic ({r('margin_ft', 'pct1')}), Dunkin' suitability "
         f"({r('margin_suit_dunkin', 'pct1')}) and Cox survival, only just ({r('margin_cox_km', 'pct1')} against "
         f"Kaplan-Meier). **Tied, context only:** store matching ({r('margin_match', 'pct1')}; the address rule decides "
         f"links anyway) and Starbucks suitability ({r('margin_suit_starbucks', 'pct1')}). No pick depended on either.", "",
         "## Main uncertainty and next field action", "",
         f"- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where LODES "
         f"places them: with every block counted, Newmarket would lead for Starbucks. Under the main reading the Dunkin' "
         f"pick moves under {r('main_reversal_changes_dunkin', 'int')} single setting changes, the Starbucks pick under "
         f"{r('main_reversal_changes_starbucks', 'int')}.",
         "- **Next action:** a zoning check at both base-setting sites, then a storefront visit (entrance, "
         "availability signs), which no desk check can replace.", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def readme_case(vals: dict) -> str:
    r = Render(vals)
    L = ["## The case in one minute", "",
         f"- **Who has the shorter walk?** Dunkin': {r('q1_reach_dunkin_primary_set_pop_600', 'pct1')} of 2020 residents "
         f"within 10 minutes of a street entrance; Starbucks: {r('q1_reach_starbucks_primary_set_pop_600', 'pct1')} "
         "(modeled walk times).",
         f"- **Coffee on the way to the T:** with at most 2 extra minutes, {r('sig_detour_dunkin_primary_set_pop_120', 'pct1')} "
         f"of eligible residents can pass a Dunkin', {r('sig_detour_starbucks_primary_set_pop_120', 'pct1')} a Starbucks.",
         f"- **Where to scout next:** no corridor is robust for either brand under any job reading (robust needs the "
         f"top three in 63 of 90 runs; best under the main reading: {r('d73_d27_best_2020_dunkin', 'int')} for Dunkin', "
         f"{r('d73_d27_best_2020_starbucks', 'int')} for Starbucks; with every job block counted: "
         f"{r('opt_best_runs_2020_dunkin', 'int')} and {r('opt_best_runs_2020_starbucks', 'int')}). Within a single weighting (post hoc), {r('strategy_robust_pairs_dunkin', 'int')} corridor holds "
         f"for Dunkin' and {r('strategy_robust_pairs_starbucks', 'int')} for Starbucks, and none once job blocks that are "
         f"likely payroll addresses are set aside ({r('d73_blocks_admin', 'int')} of {r('job_blocks_flagged', 'int')} by "
         "floor area, D73). Main picks: Warren Avenue for Dunkin', Camden Street for Starbucks; both are on zoning hold.",
         f"- **Inventory:** {r('inv_records_dispositioned', 'int')} source records resolved to "
         f"{r('out_licensed_total', 'int')} license-backed outlets and {r('out_evidence_only_total', 'int')} "
         "evidence-only listings.",
         f"- **Models, each needing to beat its baseline in 80% of bootstrap resamples (D70):** kept: foot traffic "
         f"(leave-town-out Spearman {r('ft_spearman_ltwo', 'f2')} against {r('ft_spearman_ltwo_baseline', 'f2')}), survival "
         f"(Cox C-index {r('surv_cindex_cox', 'f3')} against Kaplan-Meier {r('surv_cindex_km', 'f3')}, ahead in "
         f"{r('margin_cox_km', 'pct1')}), population and Dunkin' suitability; tied, context only: store matching "
         f"({r('margin_match', 'pct1')}) and Starbucks suitability ({r('margin_suit_starbucks', 'pct1')}); the random "
         "survival forest was dropped.",
         "- **Dashboard:** a Tableau workbook, [`tableau/boston_coffee_run.twbx`](tableau/boston_coffee_run.twbx), "
         "a story in six chapters over the plan's ten views, built from `public_data/` (D75).",
         "", "Read [`reports/06_memo.md`](reports/06_memo.md) first.", ""]  # fmt: skip
    return "\n".join(L + r.sources()[:2] + ["Numbers in this section and their metrics:", "",
                                             *r.sources()[4:]])  # fmt: skip


def resume(vals: dict) -> str:
    r = Render(vals)
    L = ["# Resume bullets (reproduced numbers only)", "",
         "Filled from `report_metric` (D68). The plan's templates said \"integer programming\" and \"published a "
         "Tableau Public dashboard\": every pair was enumerated instead, and the Tableau workbook is in the public "
         "repository rather than on Tableau Public, so the wording below says what was done. Decided by the automated "
         "process, not human-reviewed (D51).", "",
         "- Built a Tableau story in six chapters over ten views on where Dunkin' and Starbucks should open next in "
         "Boston: parameters for brand, resident baseline, venue set, walk time and job reading; dual-axis P10–P90 range "
         "charts, a numbered site map, reference lines and highlight tables; every view labeled observed, modeled or "
         "projected, and every number traced to a metric ID.",
         f"- Built an ML location-intelligence pipeline (Python, DuckDB Spatial, LightGBM, survival analysis) over "
         f"{r('out_licensed_total', 'int')} license-backed Dunkin' and Starbucks outlets in Boston, predicting "
         f"street-level foot traffic (leave-town-out Spearman {r('ft_spearman_ltwo', 'f2')} against "
         f"{r('ft_spearman_ltwo_baseline', 'f2')} for a log-linear baseline, {r('ft_locations', 'int')} count "
         f"locations) and 5-year store survival (Cox C-index {r('surv_cindex_cox', 'f3')} against "
         f"{r('surv_cindex_km', 'f3')}); each model was kept only if it beat its baseline in at least 80% of 4,000 "
         "paired bootstrap resamples, and the two that did not were reported as tied.",
         f"- Enumerated all {r('pairs_enumerated', 'int')} two-site combinations per brand over "
         f"{r('cand_total', 'int')} frontage candidates in {r('cand_corridors', 'int')} corridors, unioning covered "
         f"blocks before summing; for Starbucks the best pair reached {r('pair_gain_residents_starbucks', 'int')} more "
         f"residents than the two top individual sites, and for Dunkin' it tied ({r('pair_gain_residents_dunkin', 'int')} "
         "more). Projected net sales are P10–P90 ranges after cannibalization that compare sites rather than forecast "
         f"revenue. Checking jobs against floor area flagged {r('d73_blocks_admin', 'int')} of the "
         f"{r('job_blocks_flagged', 'int')} job blocks that dominate a site's catchment as likely payroll addresses, "
         "which changed the Starbucks pick.",
         f"- Reconciled {r('inv_records_dispositioned', 'int')} source records to {r('out_licensed_total', 'int')} "
         "license-backed outlets and wrote a decision memo, a technical appendix and public extracts, with every "
         "number checked against its metric by an automated trace.", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def walkthrough(vals: dict) -> str:
    r = Render(vals)
    L = ["# Walkthrough video script (150 seconds)", "",
         "Rendered as a captioned video (D71): `site/media/walkthrough.mp4`, with captions burned in and in "
         "`site/media/walkthrough.vtt`. No narration is recorded, so the video is silent; each row's text is its "
         "caption, shown over the dashboard view named in the Screen column. Written by the automated process, not human-reviewed (D51).", "",
         "| Time | Screen | Narration |", "| --- | --- | --- |",
         "| 0–15 s | Decision | Neither brand has a corridor that holds up across the tested settings. Choosing a "
         "strategy first does not change that, and both base-setting sites are on zoning hold. |",
         f"| 15–35 s | Outlet waterfall | {r('inv_records_dispositioned', 'int')} records become "
         f"{r('out_licensed_total', 'int')} license-backed outlets; only {r('out_primary_dunkin', 'int')} Dunkin' and "
         f"{r('out_primary_starbucks', 'int')} Starbucks street entrances count for the walk. Record counts mislead. |",
         f"| 35–60 s | Showcase route | With 2 extra minutes, {r('sig_detour_dunkin_primary_set_pop_120', 'pct1')} of "
         f"eligible residents can pass a Dunkin' on the way to the T, {r('sig_detour_starbucks_primary_set_pop_120', 'pct1')} "
         "a Starbucks. |",
         f"| 60–90 s | Models and projections | Each model must beat its baseline in 80% of bootstrap resamples. Foot "
         f"traffic ({r('margin_ft', 'pct1')}) and survival ({r('margin_cox_km', 'pct1')}) pass; the matching model "
         f"({r('margin_match', 'pct1')}) and Starbucks suitability ({r('margin_suit_starbucks', 'pct1')}) tie and are "
         f"context only. Sales are projected ranges, not predictions: Starbucks' main pick, Camden Street, projects "
         f"{r('main_sales_p10_starbucks', 'usd_m')} to {r('main_sales_p90_starbucks', 'usd_m')} a year (P10 to P90). |",
         f"| 90–115 s | Pair view | For Starbucks the best pair beats the naive top two by "
         f"{r('pair_gain_residents_starbucks', 'int')} residents; for Dunkin' they tie. |",
         "| 115–135 s | Rank heatmap | Change the weighting from residents to jobs and the leader flips. Within one "
         "weighting only Braves Field Way holds, for Dunkin', and only while BU's job block counts. Set aside the "
         f"{r('d73_blocks_admin', 'int')} blocks whose floor area cannot hold their jobs and nothing holds. |",
         "| 135–145 s | Desk review | No site was visited: zoning flags put both picks on hold; the next step is a "
         "zoning check and a storefront visit. |",
         "| 145–150 s | End card | Boston's Morning Coffee Run, by Advait Kulkarni. |", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def appendix(vals: dict) -> str:
    from coffee.export.metrics import TABLES

    r = Render(vals)
    L = ["# Technical appendix", "",
         f"By Advait Kulkarni. {DISCLOSURE} Labels: observed, modeled, projected (honesty rules).", "",
         "## Data model", "",
         "DuckDB warehouse, EPSG:26986 for analysis and EPSG:4326 for exchange; one stated grain per table "
         "(docs/plan.md, Data model). Tables built in this project, with exact row counts at the Phase 6 export:", "",
         "| Table | Rows |", "| --- | ---: |",
         *[f"| `{t}` | {r(f'rows_{t}', 'int')} |" for t in TABLES], "",
         "## Routing assumptions", "",
         "<!-- settings -->",
         "- Walkable OpenStreetMap classes (D55); trunk roads only with foot access or a sidewalk; barriers removed; "
         "connections only at shared nodes; a crossing penalty at major-road crossings.",
         "- Points snap to the nearest street-level segment (D56, D58); fragments within 100 m re-snap to the main "
         "graph (D60); quarantined origins move within their block or are excluded with a reason (D57).",
         "- 80 m/min base walking speed; 60 and 96 m/min in the grid; walk limits 5, 10 and 15 minutes.",
         "- A rapid-transit entrance counts only if the GTFS pathways lead from it to a platform (D67).",
         "<!-- /settings -->", "",
         "## ML validation", "",
         "Every keep rule carries a margin (D70): the model must beat its baseline in at least 80% of 4,000 paired "
         "bootstrap resamples of its test set; otherwise it is tied and used only as context.", "",
         "| Model | Test | Model | Baseline | Ahead in resamples | Outcome |", "| --- | --- | ---: | ---: | ---: | --- |",
         f"| Store matching (D45, D46) | F1, frozen test pairs | {r('match_test_f1_logistic_d70', 'f3')} | "
         f"{r('match_test_f1_rule_d70', 'f3')} | {r('margin_match', 'pct1')} | {_status(vals, 'margin_match')} |",
         f"| Population (D19, D61) | held-out MAE by neighborhood | {r('pop_mae_model', 'f2')} | "
         f"{r('pop_mae_baseline_a', 'f2')} | {r('margin_pop', 'pct1')} | {_status(vals, 'margin_pop')} |",
         f"| Foot traffic (D35, D62) | leave-town-out Spearman | {r('ft_spearman_ltwo', 'f3')} | "
         f"{r('ft_spearman_ltwo_baseline', 'f3')} | {r('margin_ft', 'pct1')} | {_status(vals, 'margin_ft')} |",
         f"| Survival, Cox (D34, D39) | C-index | {r('surv_cindex_cox', 'f3')} | {r('surv_cindex_km', 'f3')} | "
         f"{r('margin_cox_km', 'pct1')} | {_status(vals, 'margin_cox_km')} |",
         f"| Survival, random survival forest | C-index | {r('surv_cindex_rsf', 'f3')} | {r('surv_cindex_cox', 'f3')} | "
         f"{r('margin_rsf_cox', 'pct1')} | dropped (below Cox) |",
         f"| Suitability, Dunkin' (D25, D32) | temporal AUC | {r('suit_auc_dunkin', 'f3')} | "
         f"{r('suit_auc_base_dunkin', 'f3')} | {r('margin_suit_dunkin', 'pct1')} | {_status(vals, 'margin_suit_dunkin')} |",
         f"| Suitability, Starbucks | temporal AUC | {r('suit_auc_starbucks', 'f3')} | {r('suit_auc_base_starbucks', 'f3')} | "
         f"{r('margin_suit_starbucks', 'pct1')} | {_status(vals, 'margin_suit_starbucks')} |",
         f"| Corridor types | bootstrap ARI (median) | {r('corr_ari', 'f2')} | — | {r('corr_stable_share', 'pct1')} of refits "
         f"stable | {_status(vals, 'corr_stable_share')} |", "",
         "## One wrong calculation and its correction", "",
         "<!-- settings -->",
         "Dated history, quoted from the archived report (`reports/04_gate_report.md`, erratum), not a live metric: "
         "the first transit build let 43 of 3,346 eligible origins walk to an exit-only door. The feed's own pathways "
         "settle which doors can be entered, so 18 of 270 rapid-transit entrances were excluded (D67) and everything "
         "downstream was rerun. The 2-minute detour share for Dunkin' moved from 28.0% to 29.2%; picks, pairs and "
         "sales did not change.",
         "<!-- /settings -->", "",
         f"Current value: {r('sig_detour_dunkin_primary_set_pop_120', 'pct1')} (Dunkin', 2 minutes).", "",
         "## Sensitivity", "",
         "| Assumption changed | Effect on the base-setting picks |", "| --- | --- |",
         "| Walk limit 5 or 15 minutes; speed 60 or 96 m/min; residents-only or jobs-only weighting | each moves the "
         "top site for both brands (reversal lists in `reports/05_decision.md`) |",
         "| Modeled current residents instead of 2020 counts | moves the Starbucks top site, not the Dunkin' one |",
         f"| Each of the three largest job blocks set aside | moves the Dunkin' pick for "
         f"{r('jobs_set_aside_pick_changes_dunkin', 'int')} of the 3 blocks, the Starbucks pick for "
         f"{r('jobs_set_aside_pick_changes_starbucks', 'int')} |",
         f"| Main reading (D73): the {r('d73_blocks_admin', 'int')} likely-administrative job blocks set aside | Dunkin' "
         f"pick unchanged; Starbucks pick Camden Street (Newmarket ranks {r('pick_rank_d73_starbucks', 'int')}); no robust "
         f"corridor (best {r('d73_d27_best_2020_dunkin', 'int')} and {r('d73_d27_best_2020_starbucks', 'int')} of 90) |",
         f"| The {r('job_blocks_flagged', 'int')} job blocks that dominate a catchment set aside (D69) | Dunkin' pick "
         f"stays first (rank {r('pick_rank_set_aside_dunkin', 'int')}); the Starbucks pick falls to rank "
         f"{r('pick_rank_set_aside_starbucks', 'int')}; the D27 grid still finds no robust corridor (best "
         f"{r('d27_set_aside_best_2020_dunkin', 'int')} and {r('d27_set_aside_best_2020_starbucks', 'int')} of 90) |",
         f"| The same 70% bar within one weighting (post hoc, D69) | {r('strategy_robust_pairs_dunkin', 'int')} "
         f"corridor-strategy pair for Dunkin', {r('strategy_robust_pairs_starbucks', 'int')} for Starbucks; "
         f"{r('strategy_robust_pairs_set_aside_total', 'int')} with the flagged blocks set aside |",
         "| Exit-only doors excluded (D67) | no change |",
         "| Plausible unresolved outlets counted as real (uncertain inventory) | no near-miss corridor fails the "
         "\"missed store\" stop check |", "",
         "## Limitations", "",
         "- No site visit, pedestrian count or price check (D63); hours are OSM tags (desk check).",
         f"- {DISCLOSURE}",
         "- LODES job placement, the sales model's equal brand appeal everywhere and its lack of a store capacity limit "
         "(D76), and the derived Starbucks benchmark (D38) shape the sales scenario; Dunkin' sales are an index.", "",
         "## Runtime", "",
         "<!-- settings -->",
         "On the build machine: the Phase 4 matrices about 1 minute; the full Phase 5 chain about 70 minutes "
         "(the sales Monte Carlo about 8 minutes per brand at 10,000 draws with the D76 choice set; its three job-reading "
         "reruns about 50 minutes); "
         "the Phase 6 export under 2 minutes, plus about 2 minutes for the video.",
         "<!-- /settings -->", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def _check_memo_facts(con) -> None:
    """[D76] The memo names the top projected-sales site and its block's status in words; fail loudly
    if the data no longer say so."""
    import glob
    import json

    top = con.execute("""SELECT r.corridor_id FROM proj_sales p JOIN cand_rank r
                         ON r.candidate_id = p.candidate_id AND r.brand = p.brand
                         WHERE p.brand = 'Starbucks' ORDER BY p.net_p50 DESC LIMIT 1""").fetchall()[0][0]  # fmt: skip
    if top != "Massachusetts Avenue #2":
        raise ValueError(f"the memo names Massachusetts Avenue #2 as the top sales site; the data say {top}")
    from pathlib import Path

    log = json.loads(Path(sorted(glob.glob(str(ROOT / "reports/runs/*_scenarios_assemble.json")))[-1]).read_text(encoding="utf-8"))
    blk = log["Starbucks"]["jobs_concentration"]["top_sales_site"]["largest_block"].removeprefix("O-")
    lab = con.execute("SELECT label FROM diag_job_place WHERE geoid20 = ?", [blk]).fetchall()
    if not lab or lab[0][0] != "floor area unknown":
        raise ValueError(f"the memo says block {blk}'s floor area cannot be checked; the data say {lab}")


def write_all(con, vals: dict) -> dict:
    _check_memo_facts(con)
    out = {"reports/06_memo.md": memo(vals), "reports/06_resume_bullets.md": resume(vals),
           "docs/walkthrough_script.md": walkthrough(vals), "docs/technical_appendix.md": appendix(vals)}  # fmt: skip
    for path, text in out.items():
        (ROOT / path).write_text(text, encoding="utf-8", newline="\n")
    # README: replace the case-study block between markers
    p = ROOT / "README.md"
    s = p.read_text(encoding="utf-8")
    block = "<!-- case-study:start -->\n" + readme_case(vals) + "\n<!-- case-study:end -->"
    if "<!-- case-study:start -->" in s:
        a, b = (
            s.index("<!-- case-study:start -->"),
            s.index("<!-- case-study:end -->") + len("<!-- case-study:end -->"),
        )
        s = s[:a] + block + s[b:]
    else:
        s = s.replace("## Status", block + "\n\n## Status", 1)
    p.write_text(s, encoding="utf-8", newline="\n")
    return {"documents": [*out, "README.md"]}
