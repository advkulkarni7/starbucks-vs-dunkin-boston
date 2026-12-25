"""Phase 6E: the memo, the README findings, resume bullets and the technical appendix, with every
result number rendered from `report_metric` [D51, D68, D79].

Each document ends with a collapsed "Number sources" table: the text shown, its metric ID, the
format, the label and the run. `coffee.export.trace` re-reads the documents and checks every result
number against that table and the table against `report_metric`. Settings (walk limits, speeds,
seeds) and dated history are fenced in `<!-- settings -->` blocks, which the trace check skips.
[D79] Reader-facing text uses plain words: no decision or source codes, site IDs or project jargon.
The resume bullets are written outside the public tree (`private/`). Written by the automated
process, not human-reviewed (D51).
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
    "mil1": lambda v: f"{v / 1e6:.1f}",  # "1.5" in "1.5 million"
}
RANGE_NOTE = "Low, middle and high are the 10th, 50th and 90th percentiles of 10,000 simulations."
RESUME = ROOT / "private" / "resume_bullets.md"  # [D79] kept out of the public repository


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
        """[D79] Collapsed, so readers see the text and checkers can open the table."""
        return ["<details><summary>Number sources</summary>", "",
                "Each number above and the metric it comes from, checked by `python -m coffee export --steps trace`.", "",
                "| Shown | Metric ID | Format | Label | Run |", "| --- | --- | --- | --- | --- |",
                *[f"| {s} | `{m}` | {f} | {lab} | `{r}` |" for s, m, f, lab, r in self.used], "", "</details>", ""]  # fmt: skip


def _status(vals: dict, mid: str) -> str:
    """[D70] kept at an 80% margin, else tied (the point rule is met for every model shown so)."""
    return "kept" if float(vals[mid]["value"]) >= 0.80 else "tied, context only"


def memo(vals: dict) -> str:
    r = Render(vals)
    L = ["# Decision memo: no corridor ranks consistently, so test two sites", "",
         f"*By Advait Kulkarni, an independent case study that neither chain commissioned. {DISCLOSURE} Counts are "
         "observed, walk times modeled and sales projected.*", "",
         "## The decision", "",
         "**Neither brand has a corridor that ranks consistently, whatever the job data.** A corridor needs a top-three "
         f"finish in 63 of 90 runs under both resident counts. With the default job data the best managed "
         f"{r('d73_d27_best_2020_dunkin', 'int')} for Dunkin' and {r('d73_d27_best_2020_starbucks', 'int')} for Starbucks "
         f"({r('opt_best_runs_2020_dunkin', 'int')} and {r('opt_best_runs_2020_starbucks', 'int')} with all jobs counted).", "",
         "**Targeting residents or workers first does not change this.** Within a single weighting of residents against "
         "jobs, a corridor needs 13 of its 18 runs. Only Braves Field Way at BU West gets there, for Dunkin' when jobs "
         f"weigh most ({r('strat_best_2020_dunkin_025_all', 'int')} and {r('strat_best_modeled_dunkin_025_all', 'int')} of "
         f"18 runs). It depends on one block of {r('strategy_one_block_jobs', 'int')} jobs: without that block it makes the "
         f"top three in {r('strategy_one_block_runs_2020', 'int')} runs. Each brand still has to choose whom to serve, "
         "because the weighting decides the site. Either way, **treat each pick as one site to test, starting with a "
         "zoning check.** Picks are ranked by people newly within a 10-minute walk, not by projected sales. The dashboard "
         "shows each brand's top projected-sales site beside its pick.", "",
         "**Which job counts to believe.** Census job data (LODES) sometimes place all of an employer's jobs at its "
         f"payroll address. {r('job_blocks_flagged', 'int')} census blocks each hold most of some site's nearby jobs. "
         f"{r('d73_blocks_admin', 'int')} of them have more than 10 jobs per 1,000 sq ft of non-residential floor space "
         f"(FY26 assessment), which points to a payroll address: BU West at {r('d73_density_allston', 'f1')}, a Roxbury "
         f"block at {r('d73_density_roxbury', 'f1')}. {r('d73_blocks_plausible', 'int')} are plausibly that dense, such "
         f"as the West End hospital block ({r('d73_jobs_west_end', 'int')} jobs, {r('d73_density_west_end', 'f1')} per "
         f"1,000 sq ft), and {r('d73_blocks_unknown', 'int')} cannot be checked. The default job data leave out only "
         f"those {r('d73_blocks_admin', 'int')}. Results with all jobs counted, and with all {r('job_blocks_flagged', 'int')} "
         "blocks left out, are shown as checks.", "",
         f"- **Dunkin': Warren Avenue, South End**, first with every job data option. It brings "
         f"{r('main_new_residents_dunkin', 'int')} residents and {r('main_new_jobs_dunkin', 'int')} jobs newly within a "
         f"10-minute walk, {r('main_neither_residents_dunkin', 'int')} of those residents near neither chain. It is the "
         f"top site in only {r('main_top_runs_dunkin', 'int')} of 180 runs. On hold: the parcel is zoned multifamily "
         "residential.",
         f"- **Starbucks: Camden Street, not Newmarket.** Newmarket's Washington Street site led only because "
         f"{r('d73_jobs_roxbury', 'int')} of its {r('pick_new_jobs_starbucks', 'int')} nearby jobs sit on one Roxbury "
         f"block, with about {r('d73_sqft_per_job_roxbury', 'int')} sq ft of floor space per worker. Without that block "
         f"Newmarket falls to rank {r('pick_rank_d73_starbucks', 'int')}. Camden Street, on the edge of the South End and "
         f"Lower Roxbury, ranks {r('main_pick_rank_all_starbucks', 'int')} with all jobs counted and first with every other "
         f"option. It brings {r('main_new_residents_starbucks', 'int')} residents and {r('main_new_jobs_starbucks', 'int')} "
         f"jobs newly within 10 minutes and projects net new sales of {r('main_sales_p10_starbucks', 'usd_m')} to "
         f"{r('main_sales_p90_starbucks', 'usd_m')} a year, low to high. It is the top site in "
         f"{r('main_top_runs_starbucks', 'int')} of 180 runs. On hold too: the parcel is zoned multifamily residential.", "",
         RANGE_NOTE, "",
         "![Top-three finishes of the leading corridors](figures/06_robustness.png)", "",
         "## Three reasons", "",
         f"1. **More residents live near a Dunkin'.** {r('q1_reach_dunkin_primary_set_pop_600', 'pct1')} of residents live "
         f"within 10 minutes of a Dunkin' street entrance, against {r('q1_reach_starbucks_primary_set_pop_600', 'pct1')} "
         f"for Starbucks. Of Dunkin's {r('q2_lead_primary_set_pop_none', 'int')}-resident lead, "
         f"{r('q2_extra_stores_primary_set_pop_none', 'int')} comes from having more stores.",
         "2. **The weighting decides the site.** The top three corridors for residents only and for jobs only do not "
         "overlap for either brand, so a single ranked list would hide a choice of strategy.",
         f"3. **For Dunkin', opening an hour earlier reaches more people than a new store.** Opening its best existing "
         f"store an hour earlier reaches {r('early_people_dunkin', 'int')} residents, against "
         f"{r('early_new_store_people_dunkin', 'int')} for the Warren Avenue site over the same hour. For Starbucks the "
         f"new site wins: an hour earlier reaches {r('early_people_starbucks', 'int')}, Camden Street "
         f"{r('main_new_residents_starbucks', 'int')}.", "",
         "## Rejected alternative", "",
         f"Massachusetts Avenue #2 has the highest projected Starbucks sales ({r('sales_top_p10_starbucks', 'usd_m')} to "
         f"{r('sales_top_p90_starbucks', 'usd_m')} a year with all jobs counted) but is not a pick. Picks are ranked by "
         f"people newly within a 10-minute walk, and {r('sales_top_site_one_block_share', 'pct0')} of its "
         f"{r('sales_top_jobs_10min_starbucks', 'int')} nearby jobs sit on one census block whose floor space cannot be "
         "checked. Its projection is also well above the $2.41M average store, where the model is least reliable: it "
         "assumes both brands are equally liked and stores have no size limit. BU West's Harry Agganis Way site rests on "
         f"the block of {r('jobs_top_block_allston', 'int')} jobs that its floor space cannot hold. It ranks "
         f"{r('bu_west_sales_rank_d73_starbucks', 'int')} of the 200 sites projected for Starbucks with the default job "
         "data. These sales figures compare sites with one another; they are not revenue forecasts.", "",
         "**Why Dunkin' figures rose and Starbucks figures fell when the sales model was corrected.** New Dunkin' stores "
         "now take about a tenth of their sales from existing Dunkin' stores, not a fifth, because buyers can also come "
         "from shops outside the model. The average Dunkin' store they are measured against also lost visits to those "
         "shops. Starbucks has few stores to take from, and its average-store yardstick got stricter, so its figures fell.", "",
         "## Which models were kept", "",
         "Each model had to beat a simple baseline in at least 80% of 4,000 resamples of its test data. Four were kept: "
         f"population ({r('margin_pop', 'pct1')}), foot traffic ({r('margin_ft', 'pct1')}), Dunkin' site suitability "
         f"({r('margin_suit_dunkin', 'pct1')}) and store survival, only just ({r('margin_cox_km', 'pct1')} against "
         f"Kaplan-Meier). Two tied and are context only: store matching ({r('margin_match', 'pct1')}), where an address "
         f"rule decides links anyway, and Starbucks site suitability ({r('margin_suit_starbucks', 'pct1')}). The survival "
         "forest was dropped. No pick depended on a tied model.", "",
         "## Main uncertainty and next step", "",
         "- **Uncertainty:** how much weight office workers get, and whether large employers' jobs sit where the census "
         "job data place them. With all jobs counted, Newmarket would lead for Starbucks. "
         f"{r('main_reversal_changes_dunkin', 'int')} single setting changes would each change the Dunkin' pick "
         f"({r('main_reversal_changes_starbucks', 'int')} for Starbucks).",
         "- **Next step:** check zoning at Warren Avenue and Camden Street, then visit the storefronts (entrance, signs of "
         "availability). No desk check can replace that visit.", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def readme_case(vals: dict) -> str:
    r = Render(vals)
    L = ["## Findings", "",
         f"- **Shorter walk:** {r('q1_reach_dunkin_primary_set_pop_600', 'pct0')} of 2020 residents live within a "
         f"10-minute walk of a Dunkin', {r('q1_reach_starbucks_primary_set_pop_600', 'pct0')} of a Starbucks (modeled).",
         f"- **Coffee on the way to the T:** of residents who walk to the T, "
         f"{r('sig_detour_dunkin_primary_set_pop_120', 'pct0')} could stop at a Dunkin' for 2 extra minutes or less, "
         f"against {r('sig_detour_starbucks_primary_set_pop_120', 'pct0')} for Starbucks (modeled).",
         f"- **Where to scout next:** no corridor makes the top three often enough to recommend. The best managed "
         f"{r('d73_d27_best_2020_dunkin', 'int')} (Dunkin') and {r('d73_d27_best_2020_starbucks', 'int')} (Starbucks) of "
         "90 runs, against 63 needed. Each brand gets one site to test: Warren Avenue for Dunkin' and Camden Street for "
         "Starbucks, both pending a zoning check.",
         "- **Job data check:** census job data sometimes place an employer's jobs at its payroll address. "
         f"{r('d73_blocks_admin', 'int')} of the {r('job_blocks_flagged', 'int')} blocks that hold most of some site's "
         "nearby jobs look like that, and leaving them out changed the Starbucks pick.",
         f"- **Store records:** {r('inv_records_dispositioned', 'int')} source records became "
         f"{r('out_licensed_total', 'int')} licensed stores, plus {r('out_evidence_only_total', 'int')} listings with no "
         "license on file (observed).",
         "- **Models:** four were kept, two tied (context only) and the survival forest was dropped. A model was kept only "
         "if it beat its baseline in at least 80% of 4,000 resamples.",
         "", "Read [the decision memo](reports/06_memo.md) first.", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def resume(vals: dict) -> str:
    r = Render(vals)
    L = ["# Resume bullets", "",
         "Decided by the automated process, not human-reviewed. Every number is checked against its metric.", "",
         "- Built a six-chapter Tableau story comparing walk-up access to Dunkin' and Starbucks across Boston, with "
         "parameter controls, range charts, a numbered site map and reference lines, and every view labeled observed, "
         "modeled or projected.",
         f"- Built a Python and DuckDB Spatial pipeline with LightGBM and survival models for "
         f"{r('out_licensed_total', 'int')} licensed Boston coffee stores, keeping a model only if it beat its baseline "
         f"in 80% of 4,000 resamples (foot traffic: rank correlation {r('ft_spearman_ltwo', 'f2')} against "
         f"{r('ft_spearman_ltwo_baseline', 'f2')}).",
         f"- Scored about {r('pairs_enumerated', 'mil1')} million two-site combinations per brand across "
         f"{r('cand_total', 'int')} candidate sites, counting shared customers once. For Starbucks the best pair reached "
         f"{r('pair_gain_residents_starbucks', 'int')} more residents than the two top single sites.",
         "- Projected each site's yearly sales as low-to-high ranges, net of sales taken from the brand's own stores, to "
         "compare sites rather than forecast revenue.",
         f"- Checked jobs against floor space and found that {r('d73_blocks_admin', 'int')} of the "
         f"{r('job_blocks_flagged', 'int')} census blocks holding most of some site's nearby jobs were likely payroll "
         "addresses, which changed the Starbucks pick.",
         f"- Reconciled {r('inv_records_dispositioned', 'int')} source records into {r('out_licensed_total', 'int')} "
         "licensed stores and wrote a decision memo and a technical appendix, with every number checked automatically "
         "against its source metric.", ""]  # fmt: skip
    return "\n".join(L + r.sources())


def appendix(vals: dict) -> str:
    from coffee.export.metrics import TABLES

    r = Render(vals)
    L = ["# Technical appendix", "",
         f"By Advait Kulkarni. {DISCLOSURE} Every number is labeled observed, modeled or projected. The plan and every "
         "decision, numbered D01 onward, are in [`docs/plan.md`](plan.md).", "",
         "## Data model", "",
         "A DuckDB warehouse, in EPSG:26986 (meters) for analysis and EPSG:4326 for exchange, with one stated grain per "
         "table. The tables and their row counts:", "",
         "| Table | Rows |", "| --- | ---: |",
         *[f"| `{t}` | {r(f'rows_{t}', 'int')} |" for t in TABLES], "",
         "## Routing assumptions", "",
         "<!-- settings -->",
         "- The walking network uses walkable OpenStreetMap ways. Trunk roads count only where foot access or a sidewalk "
         "is tagged. Barriers are removed, ways connect only at shared nodes, and crossing a major road adds a penalty.",
         "- Each home or job point joins the nearest street-level segment. Points on a small fragment within 100 m of the "
         "main network join the main network. Points that cannot be placed move within their block or are dropped, with "
         "a reason logged.",
         "- Walking speed is 80 m/min, with 60 and 96 m/min tested. Reach uses walk limits of 5, 10 and 15 minutes. In "
         "the sales model a new site wins people within 15 minutes, and rival stores compete up to 20 minutes away.",
         "- A rapid-transit entrance counts only if the transit feed's own pathways lead from it to a platform.",
         "<!-- /settings -->", "",
         "## Model checks", "",
         "Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples of its test set. "
         "Otherwise it is tied and used only as context.", "",
         "| Model | Test | Model | Baseline | Ahead in resamples | Outcome |", "| --- | --- | ---: | ---: | ---: | --- |",
         f"| Store matching | F1, frozen test pairs | {r('match_test_f1_logistic_d70', 'f3')} | "
         f"{r('match_test_f1_rule_d70', 'f3')} | {r('margin_match', 'pct1')} | {_status(vals, 'margin_match')} |",
         f"| Population | held-out error by neighborhood (MAE) | {r('pop_mae_model', 'f2')} | "
         f"{r('pop_mae_baseline_a', 'f2')} | {r('margin_pop', 'pct1')} | {_status(vals, 'margin_pop')} |",
         f"| Foot traffic | rank correlation, towns held out (Spearman) | {r('ft_spearman_ltwo', 'f3')} | "
         f"{r('ft_spearman_ltwo_baseline', 'f3')} | {r('margin_ft', 'pct1')} | {_status(vals, 'margin_ft')} |",
         f"| Survival, Cox | C-index | {r('surv_cindex_cox', 'f3')} | {r('surv_cindex_km', 'f3')} | "
         f"{r('margin_cox_km', 'pct1')} | {_status(vals, 'margin_cox_km')} |",
         f"| Survival, random survival forest | C-index | {r('surv_cindex_rsf', 'f3')} | {r('surv_cindex_cox', 'f3')} | "
         f"{r('margin_rsf_cox', 'pct1')} | dropped (below Cox) |",
         f"| Site suitability, Dunkin' | AUC on later openings | {r('suit_auc_dunkin', 'f3')} | "
         f"{r('suit_auc_base_dunkin', 'f3')} | {r('margin_suit_dunkin', 'pct1')} | {_status(vals, 'margin_suit_dunkin')} |",
         f"| Site suitability, Starbucks | AUC on later openings | {r('suit_auc_starbucks', 'f3')} | "
         f"{r('suit_auc_base_starbucks', 'f3')} | {r('margin_suit_starbucks', 'pct1')} | {_status(vals, 'margin_suit_starbucks')} |",
         f"| Corridor types | bootstrap ARI (median) | {r('corr_ari', 'f2')} | — | {r('corr_stable_share', 'pct1')} of refits "
         f"stable | {_status(vals, 'corr_stable_share')} |", "",
         f"Sales and growth are projected ranges. {RANGE_NOTE}", "",
         "## One wrong calculation and its correction", "",
         "<!-- settings -->",
         "An early transit build let 43 of 3,346 eligible starting points walk in through an exit-only door. The transit "
         "feed's own pathways show which doors can be entered, so 18 of 270 rapid-transit entrances were excluded and "
         "everything downstream was rerun. The Dunkin' 2-minute detour share moved from 28.0% to 29.2%, and picks, pairs "
         "and sales did not change. Source: the erratum in `reports/04_gate_report.md`.",
         "<!-- /settings -->", "",
         "## Sensitivity", "",
         "| Assumption changed | Effect on the picks |", "| --- | --- |",
         "| Walk limit 5 or 15 minutes, speed 60 or 96 m/min, or a residents-only or jobs-only weighting | each moves the "
         "top site for both brands (lists in `reports/05_decision.md`) |",
         "| Current residents (modeled) instead of 2020 counts | moves the Starbucks top site, not the Dunkin' one |",
         f"| Each of the three largest job blocks left out | moves the Dunkin' pick for "
         f"{r('jobs_set_aside_pick_changes_dunkin', 'int')} of the 3 blocks, the Starbucks pick for "
         f"{r('jobs_set_aside_pick_changes_starbucks', 'int')} |",
         f"| Default job data: the {r('d73_blocks_admin', 'int')} likely payroll-address blocks left out | Dunkin' pick "
         f"unchanged, Starbucks pick Camden Street (Newmarket ranks {r('pick_rank_d73_starbucks', 'int')}), no consistent "
         f"corridor (best {r('d73_d27_best_2020_dunkin', 'int')} and {r('d73_d27_best_2020_starbucks', 'int')} of 90) |",
         f"| All {r('job_blocks_flagged', 'int')} blocks that hold most of some site's nearby jobs left out | Dunkin' pick "
         f"stays first (rank {r('pick_rank_set_aside_dunkin', 'int')}), the Starbucks pick falls to rank "
         f"{r('pick_rank_set_aside_starbucks', 'int')}, still no consistent corridor (best "
         f"{r('d27_set_aside_best_2020_dunkin', 'int')} and {r('d27_set_aside_best_2020_starbucks', 'int')} of 90) |",
         f"| The same 70% bar within one weighting | {r('strategy_robust_pairs_dunkin', 'int')} corridor and weighting "
         f"pair for Dunkin', {r('strategy_robust_pairs_starbucks', 'int')} for Starbucks, "
         f"{r('strategy_robust_pairs_set_aside_total', 'int')} with the flagged blocks left out |",
         "| Exit-only doors excluded | no change |",
         "| Uncertain unlicensed listings counted as real stores | no runner-up corridor is undone by a missed store |", "",
         "## Limitations", "",
         "- No site visit, pedestrian count or price check. Store hours come from OpenStreetMap tags (desk check).",
         "- Sales depend on where census job data place jobs, assume both brands are equally liked and stores have no "
         "size limit, and use a Starbucks average store derived from its annual report. Dunkin' sales are an index.", "",
         "## Runtime", "",
         "<!-- settings -->",
         "On the build machine a full rebuild of the scenarios takes about 70 minutes, mostly the sales simulation "
         "(10,000 draws per brand, rerun for each job data option). The walking matrices take about 1 minute and the "
         "export under 2 minutes.",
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
    out = {"reports/06_memo.md": memo(vals), "docs/technical_appendix.md": appendix(vals)}
    for path, text in out.items():
        (ROOT / path).write_text(text, encoding="utf-8", newline="\n")
    RESUME.parent.mkdir(parents=True, exist_ok=True)
    RESUME.write_text(resume(vals), encoding="utf-8", newline="\n")
    # README: replace the findings block between markers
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
    return {"documents": [*out, "README.md", str(RESUME.relative_to(ROOT))]}
