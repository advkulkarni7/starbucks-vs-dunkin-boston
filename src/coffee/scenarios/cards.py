"""Model cards for the Phase 5 models (decided by the automated process, not human-reviewed, D51)."""

from __future__ import annotations

from coffee import ROOT


def survival_card(res: dict, run_id: str) -> None:
    sc = res.get("scores", {})
    mg = res.get("margin", {})
    status = ("random survival forest kept" if res.get("keep_rsf") else
              "Cox kept (the random survival forest did not beat it)" if res.get("keep_cox") else
              "Cox tied with Kaplan-Meier (D70): its scores are context only" if res.get("status_cox") == "tied" else
              "dropped: descriptive Kaplan-Meier curves only (D26)")  # fmt: skip
    L = [
        "# Model card: survival (store success), Phase 5B",
        "",
        f"Run `{run_id}`. Status: **{status}**. Decided by the automated process, not human-reviewed (D51). "
        "Outputs are **modeled** survival probabilities, not predictions of any real store's fate.",
        "",
        f"Data: {res['lives']} store lives (joined reading, D34, D39) with a point; {res['observed_openings']} "
        f"with an observed opening (2008 or later) enter the models; {res['events']} real closures among them.",
        "",
        "Features as of the opening year (D20): jobs within 10 minutes from that year's LODES; other "
        "coffee-first and same-category stores open within 400 m on the opening date. **Static** "
        "(no history): betweenness and intersection density at the nearest edge, distance to the "
        "nearest rapid-transit entrance and to downtown. No 2025 model output is a feature (D20).",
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
              "Keep rules (D26): Cox needs a C-index of at least 0.60 and must beat Kaplan-Meier by "
              "category; the random survival forest must beat Cox. Each must also win in at least 80% of "
              "4,000 paired bootstrap resamples of the stores (D70): Cox beats Kaplan-Meier in "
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
        "# Model card: suitability (where to open), Phase 5C",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). Positive-unlabeled learning "
        "(Elkan-Noto) with LightGBM, one model per brand; the score is a **modeled** percentile among "
        "candidates, not a probability that a store would succeed.",
        "",
        "Features (environment only): jobs and 2020 residents within a 10-minute walk, distance to "
        "rapid transit and downtown, other coffee-first stores within 400 m, commercial parcel. "
        "Excluded: same-brand distance and density (D08); predicted foot traffic (D32). Income and "
        "renter context are not loaded.",
        "",
        "## Temporal holdout (cutoff 1 Jan 2016, features as of 2016, D25)",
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
        "Keep rule (D26, D70): temporal AUC at least 0.60 and above the baseline, and above it in at "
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
        "from the assumption ranges below; none is predicted from sales data. Starbucks values are "
        "dollars calibrated so the brand's average modeled existing store matches the derived $2.41M "
        "a year (N06, D38); Dunkin' values are an index (its average existing store = 100), with no "
        "dollars until its franchise disclosure document is obtained (D38).",
        "",
        "Demand occasions (non-overlapping, D22): pass-by (residents within 15 minutes of a rapid-transit "
        "entrance times their block group's transit-commuting share, ACS B08301; cost = the extra "
        "detour), home-based (other 2020 residents; cost = walk), work-based (LODES 2024 jobs; cost = "
        "walk). Huff choice across every coffee option within 20 minutes (candidates: 15 minutes).",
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


def decision_report(out: dict, mart, run_id: str) -> None:
    from coffee import ROOT

    L = ["# Phase 5J: the decision, per brand", "",
         f"Run `{run_id}`. **Every call here is decided by the automated process, not human-reviewed (D51).** Walk times, "
         "gains, scores and model outputs are **modeled**; sales are **projected** from stated assumptions "
         "(Starbucks in USD a year against a derived benchmark; Dunkin' as an index, D38); store counts are "
         "**observed**. No site was visited: the field review is a desk check (D63).", "",
         f"Population model kept: {'yes' if out['population_model_kept'] else 'no'} (it decides whether corridors "
         "robust only under modeled current residents can be eligible, D31). Model status under the D70 margin: "
         + "; ".join(f"{b} survival {v['survival']}, suitability {v['suitability']}"
                     + (" (context only)" if "tied" in (v["survival"], v["suitability"]) else "")
                     for b, v in out.get("model_status", {}).items())
         + ".", ""]  # fmt: skip
    for b in ("Dunkin", "Starbucks"):
        o = out[b]
        L += [f"## {b}' " if b == "Dunkin" else f"## {b}", ""]
        L += ["### Shortlisted corridors (D27, D31)", ""]
        if o["shortlisted"]:
            L += ["| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (modeled current) | Label |",
                  "| --- | --- | --- | --- | ---: | ---: | --- |",
                  *[f"| {x['corridor_id']} | {x['candidate_id']} | {x['street']} | {x.get('corridor_type') or 'n/a'} | "
                    f"{x['runs_2020']} of 90 | {x['runs_modeled']} of 90 | "
                    f"{'baseline-sensitive' if 'baseline-sensitive' in x['role'] else 'robust'} |"
                    for x in o["shortlisted"]], ""]  # fmt: skip
        else:
            L += [
                "No corridor is robust under both resident baselines, so none is shortlisted.",
                "",
            ]
        if o["fewer_than_three"]:
            L += [f"Only {o['shortlist_count']} corridor(s) qualify, so {o['shortlist_count']} are recommended "
                  "(the plan's limit: fewer corridors qualify → recommend fewer). The bar is not lowered after "
                  "seeing the result (D66).", ""]  # fmt: skip
        if o["closest_not_robust"]:
            L += ["Closest to the robust bar, **not robust** (shown for scouting context only; none is recommended):", "",
                  "| Corridor | Best site | Street | Type | Top-3 runs (2020) | Top-3 runs (modeled current) |",
                  "| --- | --- | --- | --- | ---: | ---: |",
                  *[f"| {x['corridor_id']} | {x['candidate_id']} | {x['street']} | {x.get('corridor_type') or 'n/a'} | "
                    f"{x['runs_2020']} of 90 | {x['runs_modeled']} of 90 |" for x in o["closest_not_robust"]], ""]  # fmt: skip
        L += ["Leader under each residents/jobs weighting (10 minutes, 80 m/min, primary set, 2020 residents; "
              "modeled): a brand that fixes its strategy first can read its site here.", "",
              "| α (residents share) | Top site | Score | Top-3 corridors |", "| ---: | --- | ---: | --- |",
              *[f"| {x['alpha']:.2f} | {x['top_site']} | {x['top_score']:.2f} | {x['top3_corridors']} |"
                for x in o["leaders_by_weight"]], ""]  # fmt: skip
        jc = o["jobs_concentration"]
        L += ["Jobs-concentration diagnostic (LODES places an employer's jobs at its reported block; observed "
              "data are not changed). Each of the three largest job blocks set aside in turn:", "",
              "| Block origin | Neighborhood | Jobs | Share of city jobs | Base pick without it | Pick changes |",
              "| --- | --- | ---: | ---: | --- | --- |",
              *[f"| {x['block_origin']} | {x['neighborhood']} | {x['jobs']:,.0f} | {x['share_city_jobs']:.1%} | "
                f"{x['pick_without']} | {_yn(x['pick_changes'])} |" for x in jc["set_aside"]], ""]  # fmt: skip
        if jc.get("top_sales_site"):
            ts = jc["top_sales_site"]
            L += [f"The top projected-sales site {ts['site']} has {ts['jobs_10min']:,.0f} jobs within 10 minutes; "
                  f"{ts['largest_block_share']:.0%} of them sit in one block ({ts['largest_block']}), so its "
                  "projection rests on where LODES placed one employer's jobs.", ""]  # fmt: skip
        cards = mart[(mart["brand"] == b) & mart["role"].str.startswith("shortlist")]
        for x in cards.itertuples():
            L += [f"**{x.corridor_id}, site {x.candidate_id}:** +{_people(x.new_residents_10min_modeled)} residents "
                  f"(2020) and +{_people(x.new_jobs_10min_modeled)} jobs newly within 10 minutes (modeled); "
                  f"{_people(x.neither_residents_modeled)} of those residents are near neither chain and "
                  f"{_people(x.rival_only_residents_modeled)} near only the rival. 5-year survival "
                  f"{_fmt3(x.survival_5y_modeled)} (modeled); suitability percentile {_fmt3(x.suitability_pct_modeled)} "
                  f"(modeled); net new sales P10/P50/P90 {_money(x.net_sales_p10_projected, b)} / "
                  f"{_money(x.net_sales_p50_projected, b)} / {_money(x.net_sales_p90_projected, b)} (projected).", ""]  # fmt: skip
        r = o["reserve"]
        L += ["### Reserve", "",
              (f"{r['corridor_id']} (site {r['candidate_id']}; top three in {r['runs_2020']} and {r['runs_modeled']} "
               f"of 90 runs). Promote if {r['promote_if']}." if r else "No reserve corridor qualifies."), ""]  # fmt: skip
        j = o["rejection"]
        L += ["### Rejection", "",
              (f"{j['candidate_id']}: attractive as the crow flies ({_people(j['straight_people'])} residents and "
               f"jobs within 800 m) but fails a check: {j['check_failed']} ({_people(j['walk_people'])} within a "
               "10-minute walk, modeled)." if j else "No candidate failed a check."), ""]  # fmt: skip
        L += ["### Baseline-sensitive corridors", ""]
        L += ([f"- {x['corridor_id']}: top three in {x['runs_2020']} (2020) and {x['runs_modeled']} (modeled "
               f"current) of 90 runs; {x['role']}." for x in o["baseline_sensitive"]] or ["None."]) + [
            "", "A housing change counts as confirmed when completed Article 80 housing approved since 2018 lies in "
            "the corridor's new reach (desk check from BPDA records, D65; see 05_growth.md).", ""]  # fmt: skip
        bs = o["best_single"] or {}
        pa = o["best_pair_access"] or {}
        ps = o["best_pair_sales"]
        pb = o["pair_baselines"] or {}
        u, d = pa.get("unconstrained", {}), pa.get("distinct_corridors", {})
        L += ["### Best single site and best pair (base setting: 10 minutes, 80 m/min, alpha 0.5, primary set, 2020)", "",
              f"- Best single: {bs.get('site')} on {bs.get('corridor')} (score {bs.get('score', float('nan')):.3f}, modeled).",
              f"- Best pair, access objective: {', '.join(u.get('pair', []))} (score {u.get('score', float('nan')):.3f}); "
              f"with distinct corridors: {', '.join(d.get('pair', []))} ({d.get('score', float('nan')):.3f}).",
              f"- Against the naive top two {pb.get('naive_top_two', float('nan')):.3f}, greedy {pb.get('greedy', float('nan')):.3f}, "
              f"random pairs mean {pb.get('random_mean', float('nan')):.3f} (P90 {pb.get('random_p90', float('nan')):.3f}). "
              + _h4(u.get("score"), pb.get("naive_top_two")),
              (f"- Best pair, projected-net-sales objective: {', '.join(ps['pair'])} (P50 {_money(ps['net_p50'], b)}, "
               f"projected; {ps['note']}). The objectives "
               f"{'agree' if set(ps['pair']) == set(u.get('pair', [])) else 'disagree'} on the pair."
               if ps else "- Best pair, projected-net-sales objective: not available."),
              "- Plausibility: the sales projection is a Huff scenario with no outside option, so a site that becomes "
              "an origin's only coffee option within 20 minutes takes all of its occasions, and LODES places some "
              "employers' jobs in one block (diagnostic above). The top projected sites therefore run far above the "
              "average existing store; read them as a ranking under stated assumptions, not as revenue.", ""]  # fmt: skip
        e = o["earlier_opening"]
        L += ["### Earlier opening against a new store (D28; desk-check hours)", ""]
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
            L += ["### Challenge: why the base-setting pick might be wrong", "",
                  f"- Site {o['pick']} ({x['street']}, {x['corridor_id']}): top site in only {o['pick_top_in_runs']} of "
                  f"180 runs; {len(o['reversal'])} single setting changes each move the top site (below).",
                  f"- Zoning (S13, desk check): {x['field_zoning']}"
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
              f"Base-setting pick {o['pick']}: top site in {o['pick_top_in_runs']} of 180 runs; worst regret "
              f"{o['regret_worst']:.3f} (score points).", "",
              *[f"- {x}" for x in o["reversal"]], ""]  # fmt: skip
        L += [
            "### Field checklist (desk check now; a site visit would confirm)",
            "",
            "- Public entrance and usable frontage: frontage point and snap from the parcel (see 05_field.md).",
            "- Crossings: major-road crossings within 100 m counted from the graph.",
            "- Posted hours: OSM opening_hours tags (desk check), not the brands' locators (D52).",
            "- Missed cafés: competitor layer within 400 m; a visit could find unlisted ones.",
            "- Storefront availability signs: not observable at a desk; this stays unverified.",
            "",
        ]
        L += ["### Stop condition", "",
              "Drop a corridor if its frontage is inaccessible, its route is invalid, a missed store already covers "
              "it, or its robust label fails after corrections.", "",
              "| Corridor | Site | Role | Frontage inaccessible | Route invalid | Missed store covers it | Robust label fails | Drop |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |",
              *[f"| {x['corridor_id']} | {x['candidate_id']} | {x['role']} | {_yn(x['frontage_inaccessible'])} | {_yn(x['route_invalid'])} | "
                f"{_yn(x['missed_store_covers_it'])} | {_yn(x['robust_label_fails'])} | {_yn(x['drop'])} |"
                for x in o["stop_condition"]], "",
              "\"Missed store covers it\" uses the uncertain-inventory check: the new reach left if every plausible "
              "unresolved outlet of the brand were real. Under half the new reach left → drop.", ""]  # fmt: skip
    s = out.get("strategy")
    if s:
        def _pairs(xs):
            return ", ".join(f"{c} ({STRATEGY_NAMES.get(a, a)}, alpha {a:g})" for a, c in xs) or "none"

        L += ["## Post hoc: per strategy and with flagged job blocks set aside (D69)", "",
              "Labeled **post hoc**: asked for after the D27 result. It informs the reading of the result and fills no "
              "shortlist slot. Full tables in `05_strategy.md`.", "",
              "| Brand | Robust within one weighting (13 of 18, both baselines) | Same, flagged blocks set aside | "
              "Base pick's rank with flagged blocks set aside | Leader with them set aside |",
              "| --- | --- | --- | ---: | --- |",
              *[f"| {b} | {_pairs(s[b]['robust_all'])} | {_pairs(s[b]['robust_set_aside'])} | {s[b]['pick_rank_set_aside']} "
                f"| {s[b]['leader_set_aside']} ({s[b]['leader_set_aside_corridor']}) |" for b in ("Dunkin", "Starbucks")],
              "", f"Flagged job blocks: {s['flagged_blocks']} ({s['flagged_jobs']:,.0f} jobs, observed).", ""]  # fmt: skip
    h = out["h3"]
    L += ["## H3: wrong side of the tracks", "",
          f"Candidates within 400 m (straight line) of a rapid-transit entrance: {h['near_station']} "
          f"({h['no_route']} with no stored walk to it). Walking to that same entrance (modeled, 80 m/min) is at least "
          f"twice the straight line and 400 m longer for {h['fail_detour']}; promising sites (top 50 of a brand) among "
          f"them: {', '.join(h['promising_fail']) or 'none'} → H3 **{'supported' if h['supported'] else 'not supported'}**.", "",
          "| Candidate | Street | Entrance | Straight line (m) | Walk (m, modeled) | Extra (m) | Promising |",
          "| --- | --- | --- | ---: | ---: | ---: | --- |",
          *[f"| {x['candidate_id']} | {x['street']} | {x['entrance_id']} | {x['straight_m']:,.0f} | {x['walk_m']:,.0f} | "
            f"{x['extra_m']:,.0f} | {_yn(x['promising'])} |" for x in h["largest_gaps"]], ""]  # fmt: skip
    L += [
        "## Evidence cards",
        "",
        f"`mart_candidate_card` holds {len(mart)} cards; every field names its metric (columns starting `m_`).",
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


def strategy_report(res, lab, blocks, ranks, sales_all, sales_u, run_id) -> None:
    """reports/05_strategy.md: post hoc per-strategy robustness and the job-block test [D69]."""
    from coffee.scenarios.strategy import LABEL_ALL, LABEL_SET_ASIDE

    def cell(b, a, jl):
        x = res[b]["per_alpha"][f"{a:g}|{jl}"]
        rob = ", ".join(x["robust"]) or "none"
        sens = f"; baseline-sensitive: {', '.join(x['baseline_sensitive'])}" if x["baseline_sensitive"] else ""
        return (f"{rob}{sens} | {x['leader']} ({x['leader_runs_2020']} and "
                f"{x['leader_runs_modeled']} of 18)")  # fmt: skip

    L = ["# Post hoc: robustness per strategy, and the job-block test (D69)", "",
         f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). **Post hoc**: this analysis was "
         "asked for after the D27 result was seen. D27 stands exactly as reported: no corridor is in the "
         "top three in 63 of 90 runs under each resident baseline, and the D31 shortlist stays empty. "
         "Scores are **modeled**; sales are **projected**.", "",
         f"The residents/jobs weighting (alpha) is a strategy the director chooses, so each alpha's own "
         f"{res['runs_per_alpha']} runs (3 walk limits x 3 speeds x 2 venue sets) get the same 70% bar: "
         f"robust = top three in at least {res['bar']} of {res['runs_per_alpha']} runs under the 2020 "
         "residents and under the modeled current residents.", ""]  # fmt: skip
    for b in ("Dunkin", "Starbucks"):
        L += [f"## {b}", "",
              "| Strategy (alpha = residents' weight) | Robust, all blocks | Leader, all blocks (runs, 2020 and modeled) "
              "| Robust, flagged blocks set aside | Leader, set aside |",
              "| --- | --- | --- | --- | --- |"]  # fmt: skip
        for a in (1.0, 0.75, 0.5, 0.25, 0.0):
            L.append(f"| {STRATEGY_NAMES[a]} ({a:g}) | {cell(b, a, LABEL_ALL)} | {cell(b, a, LABEL_SET_ASIDE)} |")
        L += ["", f"Robust corridor-strategy pairs: {res[b]['robust_any_alpha_all']} with all blocks, "
              f"{res[b]['robust_any_alpha_set_aside']} with the flagged blocks set aside.", ""]  # fmt: skip
    for c in res.get("single_block_check", []):
        L += [f"**One block at a time.** {c['corridor_id']} ({c['brand']}, alpha {c['alpha']:g}) with only its largest "
              f"job block set aside ({c['block']}, {c['block_jobs']:,.0f} jobs): {c['runs_2020_without']} and "
              f"{c['runs_modeled_without']} of 18 runs → {'still robust' if c['still_robust'] else 'not robust'}; "
              f"robust corridor-strategy pairs left for both brands: {c['robust_pairs_without']}.", ""]  # fmt: skip
    L += ["## Job blocks that dominate a catchment", "",
          f"A block is flagged when it holds at least {res['flag_rule']['share']:.0%} of the jobs in some "
          f"candidate's 10-minute catchment and at least {res['flag_rule']['min_jobs']:,.0f} jobs (LODES 2024, "
          f"**observed**): one employer's payroll reported at one place, not a small catchment's only shop. "
          f"{res['flagged_blocks']} blocks are flagged; they hold {res['flagged_jobs']:,.0f} jobs, "
          f"{res['flagged_share_city_jobs']:.1%} of Boston's, and dominate {res['candidates_dominated']:,} of "
          f"{res['candidates']:,} candidates' catchments. Setting a block aside means its placement is unknown "
          "(out of numerator and denominator); the observed counts are not changed.", "",
          "| Block (2020 GEOID) | Neighborhood | Jobs (observed) | Share of city jobs | Candidates dominated | Largest share |",
          "| --- | --- | ---: | ---: | ---: | ---: |",
          *[f"| {r.geoid20} | {r.neighborhood} | {r.jobs:,.0f} | {r.share_city_jobs:.1%} | {r.candidates_dominated} | {r.max_share:.0%} |"
            for r in blocks.itertuples()], ""]  # fmt: skip
    L += ["## Rankings with and without the flagged blocks", "",
          "Base setting: 10 minutes, 80 m/min, even weighting (alpha 0.5), street entrances, 2020 residents.", ""]
    for b in ("Dunkin", "Starbucks"):
        r = ranks[ranks["brand"] == b]
        top = r[(r["rank_all"] <= 10) | (r["rank_set_aside"] <= 10)].sort_values(["rank_all", "rank_set_aside"])
        x = res[b]
        L += [f"**{b}.** Base pick with all blocks {x['base_pick_all']}; with the flagged blocks set aside "
              f"{x['base_pick_set_aside']} ({'changes' if x['base_pick_changes'] else 'unchanged'}; the original "
              f"pick ranks {x['base_pick_all_rank_set_aside']} without them).", "",
              "| Candidate | Corridor | Rank, all blocks | Rank, set aside | Score, all | Score, set aside |",
              "| --- | --- | ---: | ---: | ---: | ---: |",
              *[f"| {q.candidate_id} | {q.corridor_id} | {q.rank_all} | {q.rank_set_aside} | {q.score_all:.3f} | {q.score_set_aside:.3f} |"
                for q in top.itertuples()], ""]  # fmt: skip
    L += ["## Projected sales with and without the flagged blocks", "",
          "Same 10,000 draws and the same 200 candidates per brand; Starbucks in projected USD a year, "
          "Dunkin' as a projected index (average existing store = 100).", ""]
    for b in ("Dunkin", "Starbucks"):
        s = res["sales"][b]
        a_ = sales_all[sales_all["brand"] == b].set_index("candidate_id")
        u_ = sales_u[sales_u["brand"] == b].set_index("candidate_id")
        j = a_[["net_p50"]].join(u_[["net_p50"]], rsuffix="_u")
        j["rank"] = j["net_p50"].rank(ascending=False, method="min").astype(int)
        j["rank_u"] = j["net_p50_u"].rank(ascending=False, method="min").astype(int)
        top = j[(j["rank"] <= 10) | (j["rank_u"] <= 10)].sort_values(["rank", "rank_u"])
        fmt = (lambda v: f"${v / 1e6:.2f}M") if b == "Starbucks" else (lambda v: f"{v:.1f}")
        L += [f"**{b}.** Top site with all blocks {s['top_all']}, set aside {s['top_set_aside']} "
              f"({'changes' if s['top_changes'] else 'unchanged'}; the original top site ranks "
              f"{s['top_all_rank_set_aside']} without them). Spearman of the P50s {s['spearman_p50']:.2f}; "
              f"{s['top10_kept']} of the top 10 stay in the top 10.", "",
              "| Candidate | P50, all blocks | Rank | P50, set aside | Rank |", "| --- | ---: | ---: | ---: | ---: |",
              *[f"| {q.Index} | {fmt(q.net_p50)} | {q.rank} | {fmt(q.net_p50_u)} | {q.rank_u} |" for q in top.itertuples()], ""]  # fmt: skip
    d = res["d27_set_aside_best"]
    L += ["## D27 on the full grid with the flagged blocks set aside", "",
          f"Robust corridors (63 of 90 under each baseline): Dunkin' {res['d27_set_aside_robust']['Dunkin']}, "
          f"Starbucks {res['d27_set_aside_robust']['Starbucks']}. Best counts: Dunkin' {d['Dunkin']['runs_2020']} "
          f"and {d['Dunkin']['runs_modeled']} of 90; Starbucks {d['Starbucks']['runs_2020']} and "
          f"{d['Starbucks']['runs_modeled']} of 90. Reported only; the D27 result is the one with all blocks.", ""]  # fmt: skip
    (ROOT / "reports" / "05_strategy.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
