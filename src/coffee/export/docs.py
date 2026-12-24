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

FMT = {
    "pct1": lambda v: f"{v:.1%}",
    "int": lambda v: f"{v:,.0f}",
    "f3": lambda v: f"{v:.3f}",
    "f2": lambda v: f"{v:.2f}",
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
         "*Independent case study; neither chain commissioned it. Every call was decided by the automated process, not "
         "human-reviewed (D51). Walk times and gains are modeled, sales are projected, counts are observed.*", "",
         "## The decision", "",
         f"**Neither brand has a corridor that holds up across the tested settings** (robust corridors: Dunkin' "
         f"{r('opt_robust_dunkin', 'int')}, Starbucks {r('opt_robust_starbucks', 'int')}). The best Dunkin' corridor "
         f"is in the top three in {r('opt_best_runs_2020_dunkin', 'int')} of the 90 runs, the best Starbucks one in "
         f"{r('opt_best_runs_2020_starbucks', 'int')}; robust needs 63 under each resident baseline.", "",
         "**Choosing a strategy first does not rescue the ranking** (post hoc, D69). Rerun within each of the five "
         "residents/jobs weightings with the same 70% bar (13 of that weighting's 18 runs), only Braves Field Way at BU "
         f"West holds, for Dunkin' under the mostly-jobs weighting ({r('strat_best_2020_dunkin_025_all', 'int')} and "
         f"{r('strat_best_modeled_dunkin_025_all', 'int')} of 18 runs); robust corridor-strategy pairs: Dunkin' "
         f"{r('strategy_robust_pairs_dunkin', 'int')}, Starbucks {r('strategy_robust_pairs_starbucks', 'int')}. That one "
         f"rests on one job block: set aside only BU West's ({r('strategy_one_block_jobs', 'int')} jobs) and Braves Field "
         f"Way drops out of every top three (top-three runs: {r('strategy_one_block_runs_2020', 'int')}; pairs left: "
         f"{r('strategy_one_block_pairs_left', 'int')}). With all {r('job_blocks_flagged', 'int')} job blocks that dominate "
         f"a catchment set aside ({r('job_blocks_flagged_jobs', 'int')} jobs, {r('job_blocks_flagged_share', 'pct1')} of "
         f"Boston's; placement unknown), the pairs left are {r('strategy_robust_pairs_set_aside_total', 'int')}. So each "
         "brand should **fix its strategy (residents or office workers), then check zoning at one site**, not expect a "
         "stable corridor.", "",
         f"- **Dunkin':** Warren Avenue, South End (site K-0500828000). +{r('pick_new_residents_dunkin', 'int')} "
         f"residents and +{r('pick_new_jobs_dunkin', 'int')} jobs newly within a 10-minute walk, "
         f"{r('pick_neither_residents_dunkin', 'int')} of those residents near neither chain. Top site in only "
         f"{r('pick_top_runs_dunkin', 'int')} of 180 runs, but it stays first with the flagged job blocks set aside "
         f"(rank {r('pick_rank_set_aside_dunkin', 'int')}). On hold: the parcel is zoned multifamily residential.",
         f"- **Starbucks:** Washington Street, Newmarket (site K-0801948000). +{r('pick_new_residents_starbucks', 'int')} "
         f"residents and +{r('pick_new_jobs_starbucks', 'int')} jobs; projected net new sales "
         f"{r('pick_sales_p10_starbucks', 'usd_m')} to {r('pick_sales_p90_starbucks', 'usd_m')} a year (P10 to P90). "
         f"Top site in {r('pick_top_runs_starbucks', 'int')} of 180 runs. With the flagged job blocks set aside it "
         f"falls to rank {r('pick_rank_set_aside_starbucks', 'int')} and Camden Street (site K-0901063000) leads, so "
         "its case leans on where LODES places a few large employers. On hold: an industrial district.", "",
         "![Corridors closest to the robust bar](figures/06_robustness.png)", "",
         "## Three reasons", "",
         f"1. **Dunkin' already owns the short walk.** {r('q1_reach_dunkin_primary_set_pop_600', 'pct1')} of residents "
         f"live within 10 minutes of a Dunkin' street entrance, {r('q1_reach_starbucks_primary_set_pop_600', 'pct1')} "
         f"for Starbucks; {r('q2_extra_stores_primary_set_pop_none', 'int')} of the "
         f"{r('q2_lead_primary_set_pop_none', 'int')}-resident lead comes from Dunkin' having more stores.",
         "2. **The weighting decides the site.** The residents-only and jobs-only top-three corridors do not "
         "overlap for either brand, so a single ranked list would hide a strategy choice.",
         f"3. **An hour earlier can beat a new store.** Opening Dunkin's best outlet an hour earlier reaches "
         f"{r('early_people_dunkin', 'int')} residents against {r('early_new_store_people_dunkin', 'int')} for the best "
         f"new site over the same hour; for Starbucks, {r('early_people_starbucks', 'int')} against "
         f"{r('early_new_store_people_starbucks', 'int')}.", "",
         "## Rejected alternative", "",
         f"The site that looks best on projected sales, Harry Agganis Way at BU West ({r('sales_top_p10_starbucks', 'usd_m')} "
         f"to {r('sales_top_p90_starbucks', 'usd_m')} a year for Starbucks), rests on one census block that holds "
         f"{r('jobs_top_block_allston', 'int')} jobs, {r('sales_top_site_one_block_share', 'pct0')} of the jobs within its "
         "10-minute walk. LODES places an employer's jobs at one reported address. With the flagged job blocks set "
         f"aside it falls to rank {r('sales_set_aside_top_rank_starbucks', 'int')} of the 200 sites projected for "
         "Starbucks, so the projection is a ranking under stated assumptions, not revenue.", "",
         "## What the models can carry", "",
         f"Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples (D70). Kept: population "
         f"({r('margin_pop', 'pct1')}), foot traffic ({r('margin_ft', 'pct1')}), Dunkin' suitability "
         f"({r('margin_suit_dunkin', 'pct1')}) and Cox survival, only just ({r('margin_cox_km', 'pct1')} against "
         f"Kaplan-Meier). **Tied, context only:** store matching ({r('margin_match', 'pct1')}; the address rule decides "
         f"links anyway) and Starbucks suitability ({r('margin_suit_starbucks', 'pct1')}). No pick depended on either.", "",
         "## Main uncertainty and next field action", "",
         f"- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where LODES "
         f"places them. The Dunkin' pick moves under {r('reversal_changes_dunkin', 'int')} single setting changes, the "
         f"Starbucks pick under {r('reversal_changes_starbucks', 'int')}.",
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
         f"- **Where to scout next:** no corridor is robust for either brand (robust needs the top three in 63 of 90 "
         f"runs; best: {r('opt_best_runs_2020_dunkin', 'int')} for Dunkin', {r('opt_best_runs_2020_starbucks', 'int')} "
         f"for Starbucks). Within a single weighting (post hoc), {r('strategy_robust_pairs_dunkin', 'int')} corridor holds "
         f"for Dunkin' and {r('strategy_robust_pairs_starbucks', 'int')} for Starbucks; with the "
         f"{r('job_blocks_flagged', 'int')} job blocks that dominate a catchment set aside, "
         f"{r('strategy_robust_pairs_set_aside_total', 'int')}. The memo gives each brand's base-setting site and why "
         "both are on hold.",
         f"- **Inventory:** {r('inv_records_dispositioned', 'int')} source records resolved to "
         f"{r('out_licensed_total', 'int')} license-backed outlets and {r('out_evidence_only_total', 'int')} "
         "evidence-only listings.",
         f"- **Models, each needing to beat its baseline in 80% of bootstrap resamples (D70):** kept: foot traffic "
         f"(leave-town-out Spearman {r('ft_spearman_ltwo', 'f2')} against {r('ft_spearman_ltwo_baseline', 'f2')}), survival "
         f"(Cox C-index {r('surv_cindex_cox', 'f3')} against Kaplan-Meier {r('surv_cindex_km', 'f3')}, ahead in "
         f"{r('margin_cox_km', 'pct1')}), population and Dunkin' suitability; tied, context only: store matching "
         f"({r('margin_match', 'pct1')}) and Starbucks suitability ({r('margin_suit_starbucks', 'pct1')}); the random "
         "survival forest was dropped.",
         "- **Dashboard and video:** a static web dashboard built from `public_data/` (`site/index.html`, ready for "
         "GitHub Pages) and a captioned walkthrough (`site/media/walkthrough.mp4`).",
         "", "Read [`reports/06_memo.md`](reports/06_memo.md) first.", ""]  # fmt: skip
    return "\n".join(L + r.sources()[:2] + ["Numbers in this section and their metrics:", "",
                                             *r.sources()[4:]])  # fmt: skip


def resume(vals: dict) -> str:
    r = Render(vals)
    L = ["# Resume bullets (reproduced numbers only)", "",
         "Filled from `report_metric` (D68). The plan's templates said \"integer programming\" and \"published a "
         "Tableau Public dashboard\"; neither happened (every pair was enumerated; nothing is published yet), so the "
         "wording below says what was done. Decided by the automated process, not human-reviewed (D51).", "",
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
         "more). Projected net "
         f"sales are P10–P90 ranges after cannibalization (top Starbucks site {r('sales_top_p10_starbucks', 'usd_m')}–"
         f"{r('sales_top_p90_starbucks', 'usd_m')} a year, which falls to rank {r('sales_set_aside_top_rank_starbucks', 'int')} "
         f"once the {r('job_blocks_flagged', 'int')} job blocks that dominate a catchment are set aside).",
         f"- Reconciled {r('inv_records_dispositioned', 'int')} source records to {r('out_licensed_total', 'int')} "
         "license-backed outlets and wrote a decision memo, public extracts and a static web dashboard (10 views, "
         "every number traced to a metric ID) with a captioned walkthrough video.", ""]  # fmt: skip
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
         f"context only. Sales are projected ranges, not predictions: Starbucks' Washington Street site projects "
         f"{r('pick_sales_p10_starbucks', 'usd_m')} to {r('pick_sales_p90_starbucks', 'usd_m')} a year (P10 to P90). |",
         f"| 90–115 s | Pair view | For Starbucks the best pair beats the naive top two by "
         f"{r('pair_gain_residents_starbucks', 'int')} residents; for Dunkin' they tie. |",
         "| 115–135 s | Rank heatmap | Change the weighting from residents to jobs and the leader flips. Within one "
         f"weighting only Braves Field Way holds, for Dunkin', and only while one BU job block counts; set the "
         f"{r('job_blocks_flagged', 'int')} dominant job blocks aside and nothing holds. |",
         "| 135–150 s | Desk review | No site was visited: zoning flags put both picks on hold; the next step is a "
         "zoning check and a storefront visit. |", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def appendix(vals: dict) -> str:
    from coffee.export.metrics import TABLES

    r = Render(vals)
    L = ["# Technical appendix", "",
         "Written by the automated process, not human-reviewed (D51). Labels: observed, modeled, projected (honesty rules).", "",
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
         "- Every label and call is the automated process's (D51); agreement figures are agreement with automated labels.",
         "- LODES job placement, the Huff model's lack of an outside option and the derived Starbucks benchmark "
         "(D38) shape the sales scenario; Dunkin' sales are an index.", "",
         "## Runtime", "",
         "<!-- settings -->",
         "On the build machine: the Phase 4 matrices about 1 minute; the full Phase 5 chain about 9 minutes "
         "(the sales Monte Carlo about 6 minutes per brand at 10,000 draws; the D69 set-aside rerun the same again); "
         "the Phase 6 export under 2 minutes, plus about 2 minutes for the video.",
         "<!-- /settings -->", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def write_all(con, vals: dict) -> dict:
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
