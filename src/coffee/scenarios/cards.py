"""Model cards for the Phase 5 models (decided by the automated process, not human-reviewed, D51)."""

from __future__ import annotations

from coffee import ROOT


def survival_card(res: dict, run_id: str) -> None:
    sc = res.get("scores", {})
    mg = res.get("margin", {})
    status = ("random survival forest kept" if res.get("keep_rsf") else
              "Cox kept (the random survival forest did not beat it)" if res.get("keep_cox") else
              "Cox tied with Kaplan-Meier: its scores are context only" if res.get("status_cox") == "tied" else
              "dropped: descriptive Kaplan-Meier curves only")  # fmt: skip
    L = [
        "# Model card: store survival",
        "",
        f"Run `{run_id}`. Status: **{status}**. Decided by the automated process, not human-reviewed. "
        "Outputs are **modeled** survival probabilities, not predictions of any real store's fate.",
        "",
        f"Data: {res['lives']} store histories with a location (licenses reissued at the same address joined); {res['observed_openings']} "
        f"with an observed opening (2008 or later) enter the models; {res['events']} real closures among them.",
        "",
        "Features as of the opening year: jobs within 10 minutes from that year's LODES; other "
        "coffee-first and same-category stores open within 400 m on the opening date. **Static** "
        "(no history): betweenness and intersection density at the nearest edge, distance to the "
        "nearest rapid-transit entrance and to downtown. No 2025 model output is a feature.",
        "",
    ]
    if sc:
        L += ["## Validation (5 spatial folds by neighborhood, out of fold)", "",
              "| Model | C-index | Integrated Brier (1-5 years) | Mean predicted 5-year survival | Kaplan-Meier 5-year (all) |",
              "| --- | ---: | ---: | ---: | ---: |",
              *[f"| {k} | {v['c_index']:.3f} | {v['ibs'] if v['ibs'] is None else round(v['ibs'], 3)} | "
                f"{v['mean_s5_predicted']:.3f} | {v['km_s5_observed']:.3f} |"
                for k, v in sc.items()],  # fmt: skip
              "",
              "Keep rules: Cox needs a C-index of at least 0.60 and must beat Kaplan-Meier by "
              "category; the random survival forest must beat Cox. Each must also win in at least 80% of "
              "4,000 paired bootstrap resamples of the stores: Cox beats Kaplan-Meier in "
              f"{mg.get('cox_vs_km', {}).get('higher', float('nan')):.1%} ({res.get('status_cox')}); the forest "
              f"beats Cox in {mg.get('rsf_vs_cox', {}).get('higher', float('nan')):.1%} ({res.get('status_rsf')}). "
              f"Proportional-hazards test, smallest p-value: {res.get('ph_test_min_p')}.",
              "",
              "Cox hazard ratios (standardized features; above 1 means a higher closure hazard):", "",
              *[f"- {k}: {v:.3f}" for k, v in res.get("cox_hazard_ratios", {}).items()], ""]  # fmt: skip
    L += ["## Kaplan-Meier survival by category (observed openings)", "",
          "| Category | 1 year | 3 years | 5 years |", "| --- | ---: | ---: | ---: |",
          *[f"| {k} | {v['s1']:.3f} | {v['s3']:.3f} | {v['s5']:.3f} |" for k, v in res["km_by_category"].items()],
          "", f"Candidates scored (3- and 5-year survival, both brands): {res.get('candidates_scored', 0):,}.", ""]  # fmt: skip
    p = ROOT / "models" / "survival" / "model_card.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")


def suitability_card(res: dict, run_id: str) -> None:
    L = [
        "# Model card: site suitability (where to open)",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed. Positive-unlabeled learning "
        "(Elkan-Noto) with LightGBM, one model per brand; the score is a **modeled** percentile among "
        "candidates, not a probability that a store would succeed.",
        "",
        "Features (environment only): jobs and 2020 residents within a 10-minute walk, distance to "
        "rapid transit and downtown, other coffee-first stores within 400 m, commercial parcel. "
        "Excluded: same-brand distance and density, and predicted foot traffic. Income and "
        "renter context are not loaded.",
        "",
        "## Temporal holdout (cutoff 1 Jan 2016, features as of 2016)",
        "",
        "| Brand | Train positives | Test openings | Unlabeled | AUC model | AUC baseline (jobs + residents) "
        "| Precision in top 10% | Beats baseline in resamples | Status |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        *[
            f"| {b} | {v['train_positives']} | {v['test_openings']} | {v['unlabeled']:,} | "
            f"{v['auc_model']:.3f} | {v['auc_baseline']:.3f} | {v['precision_top10pct']:.3f} | "
            f"{v['margin']['higher']:.1%} | {v['status'] + (', context only' if v['status'] == 'tied' else '')} |"
            for b, v in res.items()
        ],  # fmt: skip
        "",
        "Keep rule: temporal AUC at least 0.60 and above the baseline, and above it in at "
        "least 80% of 4,000 paired bootstrap resamples (test openings and unlabeled points resampled "
        "separately). A model that meets the point rule but not the margin is **tied**: its score is "
        "shown as context only and decides nothing. With few test openings the AUC is noisy. "
        + " ".join(
            f"{b}: {res[b]['auc_model'] - res[b]['auc_baseline']:+.3f} AUC over the baseline, ahead in "
            f"{res[b]['margin']['higher']:.1%} of resamples ({res[b]['status']})."
            for b in ("Dunkin", "Starbucks")
            if b in res
        )
        + " Unlabeled points include good sites no brand has used, so the AUC understates skill.",
        "",
    ]
    p = ROOT / "models" / "suitability" / "model_card.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")


def sales_card(res: dict, out, run_id: str) -> None:
    L = [
        "# Sales projection (a scenario, not a prediction), Phase 5D",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). **Every number is projected** "
        "from the assumption ranges below; none is predicted from sales data. These figures compare sites with one "
        "another; they are not revenue forecasts (D78). Starbucks values are "
        "dollars calibrated so the brand's average modeled existing street store matches the derived $2.41M "
        "a year (N06, D38; street stores only, D76); Dunkin' values are an index (its average existing street "
        "store = 100), with no dollars until its franchise disclosure document is obtained (D38).",
        "",
        "Demand occasions (non-overlapping, D22): pass-by (residents within 15 minutes of a rapid-transit "
        "entrance times their block group's transit-commuting share, ACS B08301; cost = the extra "
        "detour), home-based (other 2020 residents; cost = walk), work-based (LODES 2024 jobs; cost = "
        "walk). Huff choice across every coffee option within 20 minutes (candidates: 15 minutes): both "
        "brands' Boston and cross-border stores, coffee-first competitors, the comparison set of bakeries, "
        "donut, bagel and tea shops (weaker), and an outside option for coffee bought anywhere not modeled (D76).",
        "",
        f"Monte Carlo: {res['draws']:,} draws, seed 20261223. Assumption ranges (uniform):",
        "",
        *[f"- {k}: {lo} to {hi}" for k, (lo, hi) in res["ranges"].items()],
        "",
        "The common calibration factor scales the three occasion purchase probabilities together "
        "(D33); because of it the Starbucks ticket cancels out of candidate dollars, which are the "
        "benchmark times the candidate's net visits over the average existing store's visits.",
        "",
    ]
    for b in ("Starbucks", "Dunkin"):
        g = out[out["brand"] == b].sort_values("net_p50", ascending=False).head(10)
        r = res.get(b, {})
        fmt = (lambda x: f"${x:,.0f}") if b == "Starbucks" else (lambda x: f"{x:.1f}")
        L += [f"## {b}: top 10 projected net new (of {r.get('candidates_projected', 0)} projected)", "",
              "| Candidate | Net P10 | Net P50 | Net P90 | Gross P50 | Cannibalized share (P50) |",
              "| --- | ---: | ---: | ---: | ---: | ---: |",
              *[f"| {x.candidate_id} | {fmt(x.net_p10)} | {fmt(x.net_p50)} | {fmt(x.net_p90)} | "
                f"{fmt(x.gross_p50)} | {100 * x.cannibalized_share_p50:.0f}% |" for x in g.itertuples()],
              "",
              f"Rank stability: median Spearman between a draw's ranking and the P50 ranking "
              f"{r.get('rank_stability_median_spearman', float('nan')):.3f}.",
              ""]  # fmt: skip
        tor = r.get("tornado")
        if tor:
            L += [f"Tornado for {tor['candidate']} (midpoint {fmt(tor['midpoint'])}): each driver low → high, "
                  "the others at their midpoints:", "",
                  *[f"- {k}: {fmt(v[0])} → {fmt(v[1])}" for k, v in tor["swing"].items()], ""]  # fmt: skip
    L += [
        "Break-even orders per day: **insufficient inputs** (no sourced cost inputs; plan 5D.8).",
        "",
    ]
    p = ROOT / "reports" / "05_sales.md"
    p.write_text("\n".join(L), encoding="utf-8", newline="\n")


def optimize_report(res: dict, rdf, run_id: str) -> None:
    L = [
        "# Phase 5G: optimization and robustness",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). Scores are **modeled** shares "
        "of new reach (100 × [α R + (1 − α) J]); sales objectives are **projected**. Grid: 3 walk "
        "limits × 3 speeds × 5 weights × 2 venue sets = 90 runs per resident baseline, 180 per brand "
        f"(D27). Runs whose limit exceeds the stored 900 s catchment (15 min at 96 m/min) are "
        f"truncated at 900 s: {int(rdf['truncated'].sum())} of {len(rdf)} runs.",
        "",
    ]
    for b in ("Dunkin", "Starbucks"):
        r = res[b]
        L += [
            f"## {b}",
            "",
            f"- Base-setting pick (10 min, 80 m/min, α 0.5, primary, 2020 residents): "
            f"**{r['best_single']['site']}** on {r['best_single']['corridor']} (score "
            f"{r['best_single']['score']:.2f}); top site in {r['pick_is_top_in_runs']} of {r['runs']} runs.",
            f"- Regret (best score minus the pick's, per run): worst {r['regret_worst']:.2f}, median "
            f"{r['regret_median']:.2f}.",
            "- Reversal (one setting changed from the base flips the pick): "
            + ("; ".join(r["reversal_single_changes"][:6]) or "none: no single change flips it")
            + ".",
            "- Best pair, access (unconstrained): "
            f"{' + '.join(r['best_pair_access']['unconstrained']['pair'])} "
            f"({r['best_pair_access']['unconstrained']['score']:.2f}); distinct corridors: "
            f"{' + '.join(r['best_pair_access']['distinct_corridors']['pair'])} "
            f"({r['best_pair_access']['distinct_corridors']['score']:.2f}).",
            "- Pair baselines: naive top two "
            f"{r['baselines']['naive_top_two']:.2f}; greedy {r['baselines']['greedy']:.2f}; random pairs "
            f"mean {r['baselines']['random_mean']:.2f} (P90 {r['baselines']['random_p90']:.2f}).",
            (
                "- Best pair, projected net new sales (P50): "
                f"{' + '.join(r['best_pair_sales']['pair'])} ({r['best_pair_sales']['net_p50']:,.1f}; "
                f"{r['best_pair_sales']['note']})."
                if r.get("best_pair_sales")
                else "- Best pair, projected sales: not computed."
            ),
            f"- Best pair, commuter detour gain (residents within 15 min of rapid transit newly able to pass "
            f"the brand within 2 extra minutes, modeled): {' + '.join(r['best_pair_commuter']['pair'])} "
            f"({r['best_pair_commuter']['residents']:,.0f} residents); best single "
            f"{r['best_pair_commuter']['best_single']} ({r['best_pair_commuter']['best_single_residents']:,.0f}).",
            f"- Pairs enumerated: {r['pairs_enumerated']:,} (every pair of the brand's candidates). Pareto "
            f"frontier on new residents and new jobs: {r['pareto_count']} candidates; the best single site is "
            f"{'on' if r['best_single']['on_pareto_frontier'] else 'off'} it.",
            f"- H2 (residents against jobs): corridor-score Spearman between α = 1 and α = 0 is "
            f"{r['h2']['spearman_alpha1_alpha0']:.2f}; top three at α = 1: {', '.join(r['h2']['top3_alpha1'])}; "
            f"at α = 0: {', '.join(r['h2']['top3_alpha0'])}; the leading corridor "
            f"{'flips' if r['h2']['leader_flips'] else 'holds'}.",
            "",
            "Robust and baseline-sensitive corridors (top three in at least 63 of 90 runs):",
            "",
            "| Corridor | Runs (2020 residents) | Runs (modeled residents) | Label |",
            "| --- | ---: | ---: | --- |",
            *(
                [
                    f"| {x['corridor_id']} | {x['runs_2020']} | {x['runs_modeled']} | {x['label']} |"
                    for x in r["robust"]
                ]
                or ["| none | | | |"]
            ),  # fmt: skip
            "",
        ]
    from coffee import ROOT

    (ROOT / "reports" / "05_optimize.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def hours_report(res: dict, run_id: str) -> None:
    L = ["# Phase 5H: opening hours and earlier opening (desk check)", "",
         f"Run `{run_id}`. **Desk check (OSM tags), decided by the automated process, not human-reviewed (D51).** "
         "Hours come from OpenStreetMap opening_hours tags on records linked to each outlet; no posted "
         "hours were collected in person and no locator was checked (D52). A missing or unreadable tag "
         "is unknown, never closed.", "",
         f"Outlets in scope (primary, secondary, controlled campus): {res['outlets']}; with an OSM hours "
         f"tag: {res['with_tag']}; parsed: {res['parsed']}.", "",
         "| Snapshot | Open | Closed | Unknown |", "| --- | ---: | ---: | ---: |",
         *[f"| {k} | {v['open']} | {v['closed']} | {v['unknown']} |" for k, v in res["snapshots"].items()],
         "", "## Earlier opening (D28): the hour before each known Tuesday opening, 15-minute steps", "",
         f"Outlets tested (known Tuesday opening): {res['earlier_opening_tested_outlets']}. Other "
         "outlets with unknown hours are treated as open (so the gain is a lower bound).", ""]  # fmt: skip
    for b, v in res["earlier_opening"].items():
        e = v["best_earlier_opening"]
        L.append(f"- {b}: best earlier opening "
                 + (f"{e['outlet_id']} (opens {e['tue_open']}): {e['people']:,.0f} residents gain a door, "
                    f"{e['person_minutes']:,.0f} person-minutes" if e else "none testable")
                 + (f"; the best new site over the same hour reaches {v['new_store_people_same_hour']:,.0f} "
                    f"new residents ({v['new_store_person_minutes']:,.0f} person-minutes)"
                    if v["new_store_people_same_hour"] is not None else "") + ".")  # fmt: skip
    lw = res["longwood_0630"]
    L += ["", f"Longwood at 06:30 Tuesday: of {lw['residents']:,.0f} residents, {lw['with_institutional']:,.0f} "
          f"are within 10 minutes of a door open or of unknown hours with institutional counters, "
          f"{lw['without_institutional']:,.0f} without them ({lw['note']}).", ""]  # fmt: skip
    from coffee import ROOT

    (ROOT / "reports" / "05_hours.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def field_report(out, res: dict, run_id: str) -> None:
    L = ["# Phase 5I: field validation (desk checks; field work dropped)", "",
         f"Run `{run_id}`. **Desk check, decided by the automated process, not human-reviewed (D51).** No site was "
         "visited. Each finalist's site review uses the parcel, the frontage point, the walking graph, "
         "zoning (S13) and the competitor layer.", "",
         "Dropped under their stop rules (D63), and reported as dropped:",
         f"- Pedestrian counts (18 sessions): {res['dropped']['pedestrian_counts']}. The foot-traffic "
         f"predictions are frozen for any later count: SHA-256 `{res['foot_traffic_frozen_sha256']}`.",
         f"- Price checks: {res['dropped']['price_checks']}.", "",
         f"Finalists reviewed: {res['finalists']}.", ""]  # fmt: skip
    for x in out.itertuples():
        L += field_site_lines(x)
    from coffee import ROOT

    (ROOT / "reports" / "05_field.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def _fmt3(v) -> str:
    import math

    return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.3f}"


def field_site_lines(x) -> list[str]:
    """One finalist's desk review, as report lines."""
    L = [f"## {x.brand}: {x.candidate_id} ({x.why_finalist})", "",
         f"- Corridor: {x.corridor_id}; status: {x.status}", f"- Entrance: {x.entrance}",
         f"- Frontage: {x.frontage}", f"- Barriers: {x.barriers}",
         f"- Availability signs: {x.availability_signs}", f"- Nearby cafés: {x.nearby_cafes}",
         f"- Zoning: {x.zoning}; flood overlay: {x.flood}"]  # fmt: skip
    for lab, col in (("5-year survival (modeled)", "survival_5y_modeled"),
                     ("Suitability percentile (modeled)", "suitability_pct_modeled"),
                     ("Net new sales P50 (projected; Starbucks USD a year, Dunkin' index)",
                      "net_sales_p50_projected")):  # fmt: skip
        L.append(f"- {lab}: {_fmt3(getattr(x, col, None))}")
    return L + [""]


def _people(v) -> str:
    return "n/a" if v is None else f"{v:,.0f}"


def decision_report(out: dict, mart, run_id: str, labels: dict | None = None) -> None:
    """[D79] Plain words: sites by name ("Warren Avenue #1, site 2 of 2"), no decision or source codes."""
    import re

    from coffee import ROOT

    labels = labels or {}

    def lab(cid) -> str:
        return labels.get(cid, cid)

    kept = out["population_model_kept"]
    L = ["# Decision, by brand", "",
         f"Run `{run_id}`. **Every call here is decided by the automated process, not human-reviewed.** Walk times, "
         "scores and model outputs are **modeled**. Sales are **projected**: Starbucks in dollars a year against an "
         "average store derived from its annual report, Dunkin' as an index. Store counts are **observed**. No site was "
         "visited: the site review is a desk check.", "",
         ("The population model was kept, so current residents (modeled) count alongside the 2020 census when deciding "
          "which corridors are eligible." if kept else "The population model was not kept, so only 2020 census counts "
          "decide which corridors are eligible.") + " Model status: "
         + ". ".join(f"{'Dunkin' + chr(39) if b == 'Dunkin' else b} survival {v['survival']}, suitability {v['suitability']}"
                     + (" (context only)" if "tied" in (v["survival"], v["suitability"]) else "")
                     for b, v in out.get("model_status", {}).items())
         + ".", ""]  # fmt: skip
    for b in ("Dunkin", "Starbucks"):
        o = out[b]
        L += [f"## {b}' " if b == "Dunkin" else f"## {b}", ""]
        L += ["### Shortlisted corridors", ""]
        if o["shortlisted"]:
            L += ["| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (modeled current) | Label |",
                  "| --- | --- | --- | --- | ---: | ---: | --- |",
                  *[f"| {x['corridor_id']} | {lab(x['candidate_id'])} | {x['street']} | {x.get('corridor_type') or 'n/a'} | "
                    f"{x['runs_2020']} of 90 | {x['runs_modeled']} of 90 | "
                    f"{'baseline-sensitive' if 'baseline-sensitive' in x['role'] else 'robust'} |"
                    for x in o["shortlisted"]], ""]  # fmt: skip
        else:
            L += [
                "No corridor makes the top three in 63 of 90 runs under both resident counts, so none is shortlisted.",
                "",
            ]
        if o["fewer_than_three"]:
            n = o["shortlist_count"]
            L += [("No corridor qualifies, so none is recommended." if n == 0 else
                   f"Only {n} corridor{'' if n == 1 else 's'} qualif{'ies' if n == 1 else 'y'}, so only {n} "
                   f"{'is' if n == 1 else 'are'} recommended.") + " The bar was not lowered after seeing the result.", ""]  # fmt: skip
        if o["closest_not_robust"]:
            L += ["The closest corridors, **not consistent enough to recommend** (context only):", "",
                  "| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (current residents, modeled) |",
                  "| --- | --- | --- | --- | ---: | ---: |",
                  *[f"| {x['corridor_id']} | {lab(x['candidate_id'])} | {x['street']} | {x.get('corridor_type') or 'n/a'} | "
                    f"{x['runs_2020']} of 90 | {x['runs_modeled']} of 90 |" for x in o["closest_not_robust"]], ""]  # fmt: skip
        L += ["The leader under each weighting of residents against jobs (10 minutes, 80 m/min, street stores, 2020 "
              "residents, modeled). A brand that chooses its strategy first can read its site here.", "",
              "| Residents' share of the weight | Top site | Score | Top-3 corridors |", "| ---: | --- | ---: | --- |",
              *[f"| {x['alpha']:.2f} | {lab(x['top_site'])} | {x['top_score']:.2f} | {x['top3_corridors']} |"
                for x in o["leaders_by_weight"]], ""]  # fmt: skip
        jc = o["jobs_concentration"]
        L += ["Job concentration check. Census job data (LODES) sometimes place an employer's jobs at one address, so "
              "each of the three largest job blocks is left out in turn (the data themselves are not changed):", "",
              "| Block | Neighborhood | Jobs | Share of city jobs | Pick without it | Pick changes |",
              "| --- | --- | ---: | ---: | --- | --- |",
              *[f"| {x['block_origin']} | {x['neighborhood']} | {x['jobs']:,.0f} | {x['share_city_jobs']:.1%} | "
                f"{lab(x['pick_without'])} | {_yn(x['pick_changes'])} |" for x in jc["set_aside"]], ""]  # fmt: skip
        if jc.get("top_sales_site"):
            ts = jc["top_sales_site"]
            L += [f"The top projected-sales site, {lab(ts['site'])}, has {ts['jobs_10min']:,.0f} jobs within 10 minutes; "
                  f"{ts['largest_block_share']:.0%} of them sit in one block ({ts['largest_block']}), so its "
                  "projection rests on where the census job data placed one employer's jobs.", ""]  # fmt: skip
        cards = mart[(mart["brand"] == b) & mart["role"].str.startswith("shortlist")]
        for x in cards.itertuples():
            L += [f"**{lab(x.candidate_id)}:** +{_people(x.new_residents_10min_modeled)} residents "
                  f"(2020) and +{_people(x.new_jobs_10min_modeled)} jobs newly within 10 minutes (modeled); "
                  f"{_people(x.neither_residents_modeled)} of those residents are near neither chain and "
                  f"{_people(x.rival_only_residents_modeled)} near only the rival. 5-year survival "
                  f"{_fmt3(x.survival_5y_modeled)} (modeled); suitability percentile {_fmt3(x.suitability_pct_modeled)} "
                  f"(modeled); net new sales low/middle/high {_money(x.net_sales_p10_projected, b)} / "
                  f"{_money(x.net_sales_p50_projected, b)} / {_money(x.net_sales_p90_projected, b)} (projected).", ""]  # fmt: skip
        r = o["reserve"]
        L += ["### Reserve", "",
              (f"{lab(r['candidate_id'])} (top three in {r['runs_2020']} and {r['runs_modeled']} "
               f"of 90 runs). Promote if {r['promote_if']}." if r else "No reserve corridor qualifies."), ""]  # fmt: skip
        j = o["rejection"]
        L += ["### Rejection", "",
              (f"{lab(j['candidate_id'])}: attractive as the crow flies ({_people(j['straight_people'])} residents and "
               f"jobs within 800 m) but fails a check: {j['check_failed']} ({_people(j['walk_people'])} within a "
               "10-minute walk, modeled)." if j else "No candidate failed a check."), ""]  # fmt: skip
        L += ["### Baseline-sensitive corridors", ""]
        L += ([f"- {x['corridor_id']}: top three in {x['runs_2020']} (2020) and {x['runs_modeled']} (current "
               f"residents, modeled) of 90 runs; {x['role']}." for x in o["baseline_sensitive"]] or ["None."]) + [
            "", "A housing change counts as confirmed when completed housing from the city's large-project development "
            "pipeline, approved since 2018, lies in the corridor's new reach (a desk check of city records; see "
            "05_growth.md).", ""]  # fmt: skip
        bs = o["best_single"] or {}
        pa = o["best_pair_access"] or {}
        ps = o["best_pair_sales"]
        pb = o["pair_baselines"] or {}
        u, d = pa.get("unconstrained", {}), pa.get("distinct_corridors", {})
        L += ["### Best single site and best pair (10 minutes, 80 m/min, residents and jobs weighted equally, street "
              "stores, 2020 residents)", "",
              f"- Best single: {lab(bs.get('site'))} on {bs.get('corridor')} (score {bs.get('score', float('nan')):.3f}, modeled).",
              f"- Best pair, access objective: {', '.join(lab(c) for c in u.get('pair', []))} (score {u.get('score', float('nan')):.3f}); "
              f"with distinct corridors: {', '.join(lab(c) for c in d.get('pair', []))} ({d.get('score', float('nan')):.3f}).",
              f"- Against the two top single sites {pb.get('naive_top_two', float('nan')):.3f}, greedy {pb.get('greedy', float('nan')):.3f}, "
              f"random pairs mean {pb.get('random_mean', float('nan')):.3f} (90th percentile {pb.get('random_p90', float('nan')):.3f}). "
              + _h4(u.get("score"), pb.get("naive_top_two")),
              (f"- Best pair, projected-net-sales objective: {', '.join(lab(c) for c in ps['pair'])} (middle projection {_money(ps['net_p50'], b)}, "
               f"projected; {ps['note']}). The objectives "
               f"{'agree' if set(ps['pair']) == set(u.get('pair', [])) else 'disagree'} on the pair."
               if ps else "- Best pair, projected-net-sales objective: not available."),
              "- Plausibility: the sales projection assumes both brands are equally liked and stores have no size "
              "limit, and the census job data place some employers' jobs in one block "
              "(diagnostic above). The top projected sites therefore run above the average existing store. These figures "
              "compare sites with one another; they are not revenue forecasts.", ""]  # fmt: skip
        e = o["earlier_opening"]
        L += ["### Opening earlier against a new store (store hours from a desk check)", ""]
        if e["earlier_outlet"]:
            L += [f"Earlier opening reaches {_people(e['earlier_people'])} people ({_people(e['earlier_person_minutes'])} "
                  f"person-minutes, best outlet {e['earlier_outlet']}); the new store reaches "
                  f"{_people(e['new_store_people'])} people ({_people(e['new_store_person_minutes'])} person-minutes) "
                  "over the same hour. Earlier hours close a time gap, never a distance gap.", ""]  # fmt: skip
        else:
            L += ["No outlet had a parseable posted opening time, so the earlier-opening test could not run; the new "
                  f"store reaches {_people(e['new_store_people'])} people.", ""]  # fmt: skip
        pk = mart[(mart["brand"] == b) & (mart["candidate_id"] == o["pick"])]
        if len(pk):
            x = pk.iloc[0]
            zq = "zoning question" in str(x["field_zoning"])
            ms = out.get("model_status", {}).get(b, {})
            sst = ms.get("suitability", "kept")
            L += ["### Challenge: why the pick with all jobs counted might be wrong", "",
                  f"- {lab(o['pick'])} ({x['street']}): top site in only {o['pick_top_in_runs']} of "
                  f"180 runs; {len(o['reversal'])} single setting changes each move the top site (below).",
                  f"- Zoning (city zoning map, desk check): {x['field_zoning']}"
                  + (" → **hold** until the use is confirmed as allowed." if zq else "."),
                  f"- Suitability percentile {_fmt3(x['suitability_pct_modeled'])} (modeled, model {sst}"
                  + (", context only" if sst == "tied" else "")
                  + "; low means the site looks little like where the brand has opened) and 5-year survival "
                  f"{_fmt3(x['survival_5y_modeled'])} (modeled, Cox {ms.get('survival', 'kept')}).",
                  f"- Desk field review: {x['field_barriers']}; {x['field_nearby_cafes']}; storefront availability "
                  "not observable at a desk.",
                  f"- Decision change from the desk review: {'hold (zoning question)' if zq else 'none'}; both "
                  "rankings are kept.", ""]  # fmt: skip
        L += ["### Reversal (the one assumption that flips the pick)", "",
              f"The pick with all jobs counted, {lab(o['pick'])}: top site in {o['pick_top_in_runs']} of 180 runs; worst regret "
              f"{o['regret_worst']:.3f} (score points).", "",
              *[f"- {x}" for x in o["reversal"]], ""]  # fmt: skip
        L += [
            "### Field checklist (desk check now; a site visit would confirm)",
            "",
            "- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).",
            "- Crossings: major-road crossings within 100 m counted from the graph.",
            "- Posted hours: OpenStreetMap opening_hours tags (desk check), not the brands' store locators.",
            "- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.",
            "- Storefront availability signs: not observable at a desk; this stays unverified.",
            "",
        ]
        L += ["### Stop condition", "",
              "Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers "
              "it, or its robust label fails after corrections.", "",
              "| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |",
              *[f"| {x['corridor_id']} | {lab(x['candidate_id'])} | {x['role']} | {_yn(x['frontage_inaccessible'])} | {_yn(x['route_invalid'])} | "
                f"{_yn(x['missed_store_covers_it'])} | {_yn(x['robust_label_fails'])} | {_yn(x['drop'])} |"
                for x in o["stop_condition"]], "",
              "\"Missed store covers it\" uses the uncertain-inventory check: the new reach left if every plausible "
              "unresolved outlet of the brand were real. Under half the new reach left → drop.", ""]  # fmt: skip
    s = out.get("strategy")
    if s:
        def _pairs(xs):
            return ", ".join(f"{c} ({STRATEGY_NAMES.get(a, a)}, alpha {a:g})" for a, c in xs) or "none"

        L += ["## Default job data, and checks within one weighting", "",
              "**Default job data:** only the flagged job blocks whose non-residential floor space makes the density "
              "implausible (likely payroll addresses) are left out. All jobs counted, and every flagged block left out, "
              "are shown as checks. The rerun within one weighting was added after the main analysis and fills no "
              "shortlist slot. Full tables in `05_strategy.md`.", "",
              "| Brand | Default pick | Rank of the all-jobs pick, default data | Consistent within one weighting: all jobs | "
              "Default data | Every flagged block left out | Rank of the all-jobs pick, every flagged block left out |",
              "| --- | --- | ---: | --- | --- | --- | ---: |",
              *[f"| {b} | {lab(s[b]['main_pick'])} | {s[b]['pick_rank_d73']} | "
                f"{_pairs(s[b]['robust_all'])} | {_pairs(s[b]['robust_d73'])} | {_pairs(s[b]['robust_set_aside'])} | "
                f"{s[b]['pick_rank_set_aside']} |" for b in ("Dunkin", "Starbucks")],
              "", f"Flagged job blocks: {s['flagged_blocks']} ({s['flagged_jobs']:,.0f} jobs, observed).", ""]  # fmt: skip
    h = out["h3"]
    L += ["## Wrong side of the tracks (hypothesis H3)", "",
          f"Candidates within 400 m (straight line) of a rapid-transit entrance: {h['near_station']} "
          f"({h['no_route']} with no stored walk to it). Walking to that same entrance (modeled, 80 m/min) is at least "
          f"twice the straight line and 400 m longer for {h['fail_detour']}; promising sites (top 50 of a brand) among "
          f"them: {', '.join(h['promising_fail']) or 'none'} → H3 **{'supported' if h['supported'] else 'not supported'}**.", "",
          "| Candidate | Street | Entrance | Straight line (m) | Walk (m, modeled) | Extra (m) | Promising |",
          "| --- | --- | --- | ---: | ---: | ---: | --- |",
          *[f"| {x['candidate_id']} | {x['street']} | {x['entrance_id']} | {x['straight_m']:,.0f} | {x['walk_m']:,.0f} | "
            f"{x['extra_m']:,.0f} | {_yn(x['promising'])} |" for x in h["largest_gaps"]], ""]  # fmt: skip
    L = [re.sub(r"\bK-\d{6,}\b", lambda m: lab(m.group(0)), line) for line in L]  # [D79] any ID left in a list or note
    L += [
        "## Site summaries",
        "",
        f"The warehouse table `mart_candidate_card` holds {len(mart)} site summaries, and every field names its metric "
        "(columns starting `m_`).",
        "",
    ]
    (ROOT / "reports" / "05_decision.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def _yn(v) -> str:
    return "yes" if v else "no"


def _money(v, brand: str) -> str:
    import math

    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return f"${v:,.0f}" if brand == "Starbucks" else f"{v:,.1f} (index)"


def _h4(best, naive) -> str:
    if best is None or naive is None:
        return ""
    if abs(best - naive) < 0.005 * max(abs(naive), 1e-9):
        return "H4: the best pair ties the naive top two."
    return (
        f"H4: the best pair beats the naive top two by {best - naive:.3f} points."
        if best > naive
        else ""
    )


def crosscheck_report(res: dict, run_id: str) -> None:
    from coffee import ROOT

    L = ["# Phase 5 gate: Excel pair audit and independent cross-checks", "",
         f"Run `{run_id}`. Run by the automated process, not human-reviewed (D51). Walk times are **modeled**.", "",
         "## Pair audit (base setting: 10 minutes, 80 m/min, alpha 0.5, primary set, 2020 residents)", "",
         "Union weight of each pair computed three ways: Excel formulas recalculated by Excel itself "
         "(`reports/05_pair_audit.xlsx`), a DuckDB SQL query, and the pandas union matrix used by the optimizer.", "",
         "| Brand | Pair | A | B | Origins | Excel | SQL | pandas | Match |",
         "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
         *[f"| {r['brand']} | {r['pair_kind']} | {r['a']} | {r['b']} | {r['origins']:,} | {r['excel']:.6f} | "
           f"{r['sql']:.6f} | {r['pandas']:.6f} | {'yes' if r['match'] else '**no**'} |" for r in res["pair_audit"]],
         "", "## Cross-checks (SQL from the OD table and outlets, against the recorded metric or the pandas path)", "",
         "| Check | Independent | Recorded | Independent people | Recorded people | Match |",
         "| --- | ---: | ---: | ---: | ---: | --- |",
         *[f"| {x['check']} | {x['independent']:,.6f} | {x['recorded']:,.6f} | {x['independent_people']:,.1f} | "
           f"{x['recorded_people']:,.1f} | {'yes' if x['match'] else '**no**'} |" for x in res["cross_checks"]],
         "", "For the outlet removal, the values are residents lost (city reach with the outlet minus without it); "
         "\"independent people\" is a third count: residents whose only door within 10 minutes is that outlet's.", "",
         f"Pair audit: **{'pass' if res['pair_audit_pass'] else 'fail'}**. Cross-checks: "
         f"**{'pass' if res['cross_checks_pass'] else 'fail'}**. Best pair checked: "
         f"{'; '.join(res['best_pair_checked'])}.", ""]  # fmt: skip
    (ROOT / "reports" / "05_crosscheck.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def growth_report(res: dict, fin, run_id: str) -> None:
    from coffee import ROOT
    from coffee.scenarios.growth import COMPLETED_SINCE, HORIZON, SHARES, STATUS

    L = ["# Phase 5E: growth projection (Article 80 pipeline)", "",
         f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). Every number is **projected** from the "
         f"scenario inputs below, at the {HORIZON} horizon; none is an estimate of what will be built.", "",
         "| Article 80 status | Pipeline group | Delivery share by the horizon (scenario input) |",
         "| --- | --- | --- |",
         *[f"| {s} | {g} | {SHARES[g][0]:.0%}–{SHARES[g][1]:.0%} |" for s, g in STATUS.items()],
         "| Construction Complete | not added (assumed in the modeled current residents) | — |", "",
         f"- Projects: {res['projects']:,}; in the pipeline: {res['pipeline_projects']:,}; residential units "
         f"known: {res['pipeline_units_known']:,.0f} ({', '.join(f'{k} {v:,.0f}' for k, v in res['by_group'].items())}).",
         f"- Pipeline projects with no unit count (unknown, left out, never zero): {res['units_unknown_projects']}.",
         "- People per unit: ACS household size times occupancy by block group (the population model's factor).",
         f"- Each project joins its nearest origin point (95th percentile distance {res['join_m_p95']:.0f} m).",
         f"- Projected added residents, city: P10 {res['city_added_p10']:,.0f}, P50 {res['city_added_p50']:,.0f}, "
         f"P90 {res['city_added_p90']:,.0f}.", "",
         "## Corridors closest to the robust bar: new reach now and in the horizon year", "",
         "The ten corridors per brand with the most top-three runs in the 180-run grid (robust needs 63 of 90 under "
         "each resident baseline, D27; see 05_optimize.md for which, if any, pass).", "",
         "New reach = modeled current residents newly within 10 minutes of the corridor's best site (modeled walk "
         "times). Growth = projected residents added in that new reach.", "",
         "| Brand | Corridor | Site | New reach now (modeled) | Growth P10 | P50 | P90 | Rank now | Rank 2030 | Case | "
         f"Completed units, approved since {COMPLETED_SINCE[:4]} |",
         "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |",
         *[f"| {x.brand} | {x.corridor_id} | {x.candidate_id} | {x.new_residents_now_modeled:,.0f} | {x.growth_p10:,.0f} | "
           f"{x.growth_p50:,.0f} | {x.growth_p90:,.0f} | {x.rank_now:.0f} | {x.rank_2030:.0f} | {x.case} | "
           f"{x.completed_units_since_2018:,.0f} |"
           for x in fin.sort_values(["brand", "rank_now"]).itertuples()], "",
         "Completed Article 80 housing approved since 2018 inside a corridor's new reach is the desk check of the "
         "housing change for corridors robust only under modeled current residents (D31, D65): public BPDA records, "
         "independent of the assessor data the population model uses.", ""]  # fmt: skip
    (ROOT / "reports" / "05_growth.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


STRATEGY_NAMES = {1.0: "residents only", 0.75: "mostly residents", 0.5: "even", 0.25: "mostly jobs",
                  0.0: "jobs only"}  # fmt: skip


def strategy_report(res, lab, blocks, ranks, sales, run_id) -> None:
    """reports/05_strategy.md: post hoc per-strategy robustness, the job blocks and their
    plausibility, under each job reading [D69, D73]."""
    from coffee.scenarios.strategy import (
        LABEL_ALL,
        LABEL_D73,
        LABEL_D73_6,
        LABEL_SET_ASIDE,
        READINGS,
    )

    def cell(b, a, jl):
        x = res[b]["per_alpha"][f"{a:g}|{jl}"]
        rob = ", ".join(x["robust"]) or "none"
        return f"{rob}; leader {x['leader']} ({x['leader_runs_2020']} and {x['leader_runs_modeled']} of 18)"

    def money(b, v):
        return "n/a" if v is None else (f"${v / 1e6:.2f}M" if b == "Starbucks" else f"{v:.1f}")

    names = {LABEL_ALL: "All blocks (observed placement)", LABEL_D73: "**Main (D73): likely administrative set aside**",
             LABEL_D73_6: "D73 at 6 jobs per 1,000 sq ft", LABEL_SET_ASIDE: "All flagged blocks set aside"}  # fmt: skip
    L = ["# Post hoc: robustness per strategy, job blocks and their plausibility (D69, D73)", "",
         f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). **Post hoc**: asked for after "
         "the D27 result was seen. D27's bar (63 of 90 runs under each resident baseline) and D31's shortlist rule are "
         "applied the same way under every job reading; scores are **modeled**, sales **projected**, jobs **observed** "
         "(a block set aside has unknown placement: out of numerator and denominator; the counts are not changed).", "",
         "## Job readings", "",
         "| Reading | Blocks set aside | Jobs set aside | D27 robust (best runs of 90, 2020) | Robust corridor-strategy pairs | "
         "Dunkin' pick | Starbucks pick | Starbucks pick, projected P10–P90 |",
         "| --- | ---: | ---: | --- | ---: | --- | --- | --- |"]  # fmt: skip
    for n in READINGS:
        r = res["readings"][n]
        d, s_ = r["Dunkin"], r["Starbucks"]
        ps = s_["pick_sales"]
        L.append(f"| {names[n]} | {r['blocks_set_aside']} | {r['jobs_set_aside']:,.0f} | Dunkin' {d['d27_robust']} "
                 f"({d['d27_best_2020']}), Starbucks {s_['d27_robust']} ({s_['d27_best_2020']}) | "
                 f"{d['strategy_robust'] + s_['strategy_robust']} | {d['pick']} | {s_['pick']} | "
                 + ("not in the 200 projected" if not ps else f"{money('Starbucks', ps['p10'])}–{money('Starbucks', ps['p90'])}")
                 + " |")  # fmt: skip
    L += ["", "## D73: are the flagged blocks dense, or a payroll recorded at one address?", "",
          f"Non-residential gross floor area (FY26 assessment) of the parcels overlapping each block, in proportion to the "
          f"parcel's area inside it. Above {res['plausibility_rule']['threshold']:g} jobs per 1,000 sq ft (about 100 sq ft "
          f"per worker), or under {res['plausibility_rule']['min_floor_sqft']:,.0f} sq ft with none missing: likely "
          "administrative geocoding. A built parcel with no recorded area makes the floor area a lower bound (marked ≥): "
          "if the density is still above the threshold the block is \"floor area unknown\".", "",
          "| Block (2020 GEOID) | Neighborhood | Jobs | Non-residential sq ft | Jobs per 1,000 sq ft | Label (10) | Label at 6 |",
          "| --- | --- | ---: | ---: | ---: | --- | --- |",
          *[f"| {r.geoid20} | {r.neighborhood} | {r.jobs:,.0f} | {'≥ ' if r.floor_area_is_lower_bound else ''}{r.nonres_sqft:,.0f} | "
            f"{'n/a' if r.jobs_per_1000sqft != r.jobs_per_1000sqft else ('≤ ' if r.floor_area_is_lower_bound else '') + format(r.jobs_per_1000sqft, '.1f')} | "
            f"{r.label} | {r.label_at_6} |" for r in blocks.sort_values("jobs", ascending=False).itertuples()],
          "", "Labels: " + ", ".join(f"{k} {v}" for k, v in res["place_labels"].items()) + "; at 6: "
          + ", ".join(f"{k} {v}" for k, v in res["place_labels_at_6"].items()) + ".", ""]  # fmt: skip
    for c in res.get("single_block_check", []):
        L += [f"**One block at a time.** {c['corridor_id']} ({c['brand']}, alpha {c['alpha']:g}) with only its largest "
              f"job block set aside ({c['block']}, {c['block_jobs']:,.0f} jobs, D73: {c['block_label']}): "
              f"{c['runs_2020_without']} and {c['runs_modeled_without']} of 18 runs → "
              f"{'still robust' if c['still_robust'] else 'not robust'}; robust corridor-strategy pairs left for both "
              f"brands: {c['robust_pairs_without']}.", ""]  # fmt: skip
    for b in ("Dunkin", "Starbucks"):
        L += [f"## {b}: robust within one weighting (13 of 18 runs, both baselines)", "",
              "| Strategy (alpha = residents' weight) | All blocks | Main (D73) | All flagged set aside |",
              "| --- | --- | --- | --- |",
              *[f"| {STRATEGY_NAMES[a]} ({a:g}) | {cell(b, a, LABEL_ALL)} | {cell(b, a, LABEL_D73)} | {cell(b, a, LABEL_SET_ASIDE)} |"
                for a in (1.0, 0.75, 0.5, 0.25, 0.0)], ""]  # fmt: skip
        r = ranks[ranks["brand"] == b]
        top = r[(r["rank_all"] <= 8) | (r["rank_d73"] <= 8)].sort_values(["rank_d73", "rank_all"])
        x = res[b]
        L += [f"**{b}, base setting** (10 minutes, 80 m/min, even weighting, street entrances, 2020 residents). Main "
              f"pick (D73) {x['main_pick']} ({x['main_pick_corridor']}); with all blocks {x['base_pick_all']}, which ranks "
              f"{x['base_pick_all_rank_d73']} under D73, {x['base_pick_all_rank_d73_6']} at 6 and "
              f"{x['base_pick_all_rank_set_aside']} with every flagged block set aside.", "",
              "| Candidate | Corridor | Rank, all blocks | Rank, D73 (main) | Rank, D73 at 6 | Rank, all flagged set aside |",
              "| --- | --- | ---: | ---: | ---: | ---: |",
              *[f"| {q.candidate_id} | {q.corridor_id} | {q.rank_all} | {q.rank_d73} | {q.rank_d73_6} | {q.rank_set_aside} |"
                for q in top.itertuples()], ""]  # fmt: skip
        j = None
        for n, tag in READINGS.items():
            s_ = sales[n][sales[n]["brand"] == b].set_index("candidate_id")[["net_p50"]].rename(columns={"net_p50": tag})
            j = s_ if j is None else j.join(s_, how="outer")
        j = j.sort_values("d73", ascending=False).head(10)
        L += [f"**{b}, projected net sales P50** (same 10,000 draws, same 200 candidates; "
              + ("USD a year" if b == "Starbucks" else "index, average existing store = 100") + "), top 10 under D73:", "",
              "| Candidate | All blocks | D73 (main) | D73 at 6 | All flagged set aside |", "| --- | ---: | ---: | ---: | ---: |",
              *[f"| {q.Index} | {money(b, q.all)} | {money(b, q.d73)} | {money(b, q.d73_6)} | {money(b, q.set_aside)} |"
                for q in j.itertuples()], ""]  # fmt: skip
    (ROOT / "reports" / "05_strategy.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
