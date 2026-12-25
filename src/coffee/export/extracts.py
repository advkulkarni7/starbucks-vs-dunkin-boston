"""Phase 6B: public extracts for the dashboard, aggregated and labeled [D42, D51, D68].

Only aggregated or public-geometry data leaves the warehouse: no personal or owner fields, no
business or franchisee names, no store addresses, no bulk copies of locator listings. Every row
carries `label` (observed, modeled, projected), `metric_id` (the report_metric family it belongs
to), `scenario` and `source_dates`. A missing value stays empty, never zero. Built by the automated process, not
human-reviewed (D51).
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from coffee import ROOT

OUT = ROOT / "public_data"
SOURCES = {  # which sources each extract rests on
    "decision_corridors": ["S12", "S13", "S10", "S17", "S11"],
    "candidates": ["S12", "S13", "S10", "S17", "S11"],
    "outlet_waterfall": ["N01", "S01", "S02", "S05"],
    "access_by_neighborhood": ["S10", "S17", "S11", "S09", "N01"],
    "coverage_curves": ["S10", "S17", "S11", "N01"],
    "signature_detour": ["S10", "S11", "S23", "N01"],
    "equal_footprint": ["S10", "S17", "S11", "N01"],
    "survival_curves": ["N01", "S01"],
    "sales_finalists": ["S10", "S17", "S19", "S11", "S27", "N06"],
    "growth_corridors": ["S31", "S19", "S10"],
    "pair_partners": ["S12", "S10", "S17", "S11"],
    "rank_heatmap": ["S12", "S10", "S17", "S11"],
    "model_validation": ["N01", "S10", "S27", "N03"],
    "field_desk_review": ["S12", "S13", "S11", "S05"],
    "source_dates": [],
    "robust_counts": ["S12", "S10", "S17", "S11"],
    "robust_readings": ["S12", "S10", "S17", "S11"],
    "strategy_robust": ["S12", "S10", "S17", "S11"],
    "job_blocks": ["S11", "S10"],
    "sales_set_aside": ["S10", "S17", "S19", "S11", "S27", "N06"],
    "model_status": ["N01", "S10", "S27", "N03", "S01"],
    "headline_metrics": ["N01", "S01", "S10", "S11", "S12", "S17", "S27"],
}
HEADLINE = [  # metric IDs the dashboard prints (D71); each must be in report_metric
    "opt_robust_dunkin", "opt_robust_starbucks", "opt_best_runs_2020_dunkin", "opt_best_runs_2020_starbucks",
    "opt_best_runs_modeled_dunkin", "opt_best_runs_modeled_starbucks", "strategy_robust_pairs_dunkin",
    "strategy_robust_pairs_starbucks", "strategy_robust_pairs_set_aside_total", "job_blocks_flagged",
    "strategy_robust_pairs_d73_total", "d73_blocks_admin", "d73_blocks_plausible", "d73_blocks_unknown",
    "d73_d27_best_2020_dunkin", "d73_d27_best_2020_starbucks",
    "job_blocks_flagged_jobs", "job_blocks_flagged_share", "job_candidates_dominated",
]  # fmt: skip
DESCRIPTIONS: dict[str, dict[str, str]] = {}


def _iso(v) -> str:
    """A source date as YYYY-MM-DD: manifests hold ISO stamps and HTTP Last-Modified strings."""
    from email.utils import parsedate_to_datetime

    s = str(v)
    try:
        return pd.Timestamp(s).strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        try:
            return parsedate_to_datetime(s).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            return s


def source_dates(con) -> dict[str, str]:
    df = con.execute("""SELECT source_id, list(coalesce(source_date, fetched_utc)) AS d
                        FROM source_manifest WHERE status = 'accepted' GROUP BY 1""").df()
    return {sid: max(_iso(x) for x in ds) for sid, ds in zip(df["source_id"], df["d"], strict=True)}


def _write(name: str, df: pd.DataFrame, label, metric_id: str, scenario: str, dates: dict,
           described: dict[str, str]) -> dict:  # fmt: skip
    df = df.copy()
    df["label"] = label if isinstance(label, str) else label
    if "metric_id" not in df.columns:
        df["metric_id"] = metric_id
    df["scenario"] = scenario
    df["source_dates"] = (
        "; ".join(f"{s} {dates.get(s, 'unknown')[:10]}" for s in SOURCES[name]) or "n/a"
    )
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False, lineterminator="\n", float_format="%.6g")
    DESCRIPTIONS[name] = described | {
        "label": "observed, modeled or projected",
        "metric_id": "the metric family the row belongs to (report_metric)",
        "scenario": "the scenario or setting the row was computed under",
        "source_dates": "source IDs (key in ATTRIBUTION.md) and their source dates",
    }
    return {"rows": int(len(df)), "columns": list(df.columns)}


def build(con) -> dict:
    d = source_dates(con)
    out = {}
    # Decision: near-miss corridors and the cards
    card = con.execute("""SELECT brand, candidate_id, role, corridor_id, corridor_type, street,
                                 new_residents_10min_modeled, new_jobs_10min_modeled, neither_residents_modeled,
                                 rival_only_residents_modeled, survival_5y_modeled, suitability_pct_modeled,
                                 net_sales_p10_projected, net_sales_p50_projected, net_sales_p90_projected, sales_unit,
                                 field_zoning, field_barriers, field_nearby_cafes, field_availability,
                                 main_reading, net_sales_p10_d73, net_sales_p50_d73, net_sales_p90_d73,
                                 new_jobs_10min_d73, best_sales_main, cannibalized_share_d73
                          FROM mart_candidate_card""").df()  # fmt: skip
    rob = con.execute(
        "SELECT brand, corridor_id, runs_2020, runs_modeled, label AS robust_label FROM opt_robust"
    ).df()
    card = card.merge(rob, on=["brand", "corridor_id"], how="left")
    # [D75] the candidate's frontage point, so the Tableau map can place each card
    xy = con.execute("""SELECT candidate_id,
               round(ST_X(ST_Transform(ST_Point(fx, fy), 'EPSG:26986', 'EPSG:4326')), 6) AS lon,
               round(ST_Y(ST_Transform(ST_Point(fx, fy), 'EPSG:26986', 'EPSG:4326')), 6) AS lat
        FROM cand_point""").df()  # fmt: skip
    card = card.merge(xy, on="candidate_id", how="left")
    labels = site_labels(con)
    card["site_label"] = card["candidate_id"].map(labels)
    # [D77] one map number per site, in card order (main pick, every-block pick, near misses, best sales, rejection)
    pri = card["role"].map(lambda r: 1 if r == "base-setting pick" else 2 if r.startswith("closest")
                           else 3 if r.startswith("best projected") else 4 if r.startswith("rejection") else 5)  # fmt: skip
    pri = pri.where(~card["main_reading"].astype(bool), 0)
    order = card.assign(_p=pri).sort_values(["brand", "_p", "candidate_id"])["candidate_id"]
    card["map_no"] = card["candidate_id"].map({c: k for k, c in enumerate(dict.fromkeys(order), 1)})
    # [D70] each model's status travels with its output on the cards
    from coffee.export.metrics import latest_log

    surv, suit = latest_log("scenarios_survival")[1], latest_log("scenarios_suitability")[1]
    sstat = surv.get("status_rsf") if surv.get("keep_rsf") else surv.get("status_cox", "kept" if surv.get("keep") else "dropped")
    card["survival_status"] = f"modeled; Cox {sstat}" + (", context only" if sstat == "tied" else "")
    card["suitability_status"] = card["brand"].map(
        lambda b: f"modeled; {suit[b]['status']}" + (", context only" if suit[b].get("status") == "tied" else "")
        if b in suit else "modeled")  # fmt: skip
    out["decision_corridors"] = _write("decision_corridors", card, "modeled (sales: projected)", "mart_candidate_card",
                                       "phase5_base", d, {"role": "card role (pick, near miss, rejection)",
                                                          "runs_2020": "top-three runs of 90, 2020 residents",
                                                          "runs_modeled": "top-three runs of 90, modeled residents",
                                                          "new_jobs_10min_d73": "new jobs within 10 minutes, likely payroll-address blocks set aside (D73)",
                                                          "best_sales_main": "the brand's best projected-sales site under the main reading (D77)",
                                                          "site_label": "plain site name; sites on one corridor numbered west to east (D77)",
                                                          "map_no": "the site's number on the decision map (D77)",
                                                          "lon": "frontage point longitude (EPSG:4326)",
                                                          "lat": "frontage point latitude (EPSG:4326)"})  # fmt: skip
    # Candidates with gains, Pareto flag and corridor type
    cand = con.execute("""
        SELECT r.brand, r.candidate_id, r.corridor_id, t.corridor_type, p.street, p.status,
               round(ST_X(ST_Transform(ST_Point(p.fx, p.fy), 'EPSG:26986', 'EPSG:4326')), 6) AS lon,
               round(ST_Y(ST_Transform(ST_Point(p.fx, p.fy), 'EPSG:26986', 'EPSG:4326')), 6) AS lat,
               r.score_a50, op.new_residents, op.new_jobs, op.pareto
        FROM cand_rank r JOIN cand_point p USING (candidate_id)
        LEFT JOIN corridor_type t ON t.corridor_id = r.corridor_id
        LEFT JOIN opt_pareto op ON op.candidate_id = r.candidate_id AND op.brand = r.brand""").df()
    reach = con.execute("""SELECT brand, candidate_id, new_jobs_d73, new_jobs_d73_6, new_jobs_set_aside, pareto_all,
                                  pareto_d73, pareto_d73_6, pareto_set_aside FROM cand_new_reach_readings""").df()  # fmt: skip
    cand = cand.merge(reach, on=["brand", "candidate_id"], how="left")
    cand["site_label"] = cand["candidate_id"].map(labels)
    out["candidates"] = _write("candidates", cand, "modeled", "cand_rank", "phase5_base", d,
                               {"score_a50": "new-reach score at alpha 0.5 (10 min, primary set, 2020)",
                                "pareto": "on the residents-jobs Pareto frontier",
                                "new_jobs_d73": "new jobs, likely payroll-address blocks set aside (D73, D77)",
                                "pareto_d73": "on the frontier under that reading (D77)"})  # fmt: skip
    # From license to door
    from coffee.qa import waterfall

    wf = pd.DataFrame(waterfall(con), columns=["step", "dunkin", "starbucks"])
    out["outlet_waterfall"] = _write("outlet_waterfall", wf, "observed", "dim_outlet", "phase2", d,
                                     {"step": "reconciliation step", "dunkin": "Dunkin' count",
                                      "starbucks": "Starbucks count"})  # fmt: skip
    # Who has the shorter walk: neighborhood groups, 3 thresholds, 3 weights (primary set)
    m = con.execute("SELECT * FROM mart_origin_access").df()
    unk = m["state"] == "unknown"
    rows = []
    for th in (300, 600, 900):
        dd = (m["t_dunkin_primary_set"] <= th) & ~unk
        ss = (m["t_starbucks_primary_set"] <= th) & ~unk
        grp = np.select(
            [unk, dd & ss, dd, ss], ["unknown", "both", "dunkin_only", "starbucks_only"], "neither"
        )
        for w in ("pop", "pop_now", "jobs"):
            g = (
                m.assign(group=grp)
                .groupby(["neighborhood", "group"])[w]
                .sum()
                .unstack(fill_value=0.0)
            )
            for hood, r in g.iterrows():
                rows.append({"neighborhood": hood, "minutes": th // 60, "weight": w, **r.to_dict(),
                             "total": float(r.sum())})  # fmt: skip
    acc = pd.DataFrame(rows)
    out["access_by_neighborhood"] = _write("access_by_neighborhood", acc, "modeled walk times; weights observed "
                                           "(pop_now modeled)", "q1_reach", "phase4_base", d,
                                           {"minutes": "walk limit at 80 m/min", "weight": "pop (2020), pop_now, jobs"})  # fmt: skip
    # Coverage curves: share within t minutes, 1..20
    rows = []
    for w in ("pop", "pop_now", "jobs"):
        tot = m[w].sum()
        for t in range(1, 21):
            for b in ("dunkin", "starbucks"):
                for s in ("primary_set", "secondary_set"):
                    x = m.loc[(m[f"t_{b}_{s}"] <= t * 60) & ~unk, w].sum()
                    rows.append(
                        {"weight": w, "minutes": t, "brand": b, "venue_set": s, "share": x / tot}
                    )
    out["coverage_curves"] = _write("coverage_curves", pd.DataFrame(rows), "modeled", "q1_reach", "phase4_base",
                                    d, {"share": "share of the weight within the walk limit"})  # fmt: skip
    # Signature question (registered metrics)
    sig = con.execute("""SELECT metric_id, value AS share, numerator, denominator, universe AS weight, run_id
                         FROM report_metric WHERE metric_id LIKE 'sig_detour_%'
                         QUALIFY row_number() OVER (PARTITION BY metric_id ORDER BY run_id DESC) = 1""").df()
    parts = sig["metric_id"].str.extract(
        r"sig_detour_(?P<brand>[a-z]+)_(?P<venue_set>[a-z]+_set)_(?:pop_now|pop|jobs)_(?P<budget_s>\d+)"
    )
    sig = pd.concat([parts, sig.drop(columns=["metric_id"])], axis=1)
    out["signature_detour"] = _write("signature_detour", sig, "modeled", "sig_detour", "phase4_base", d,
                                     {"budget_s": "extra walking seconds allowed", "share": "share of eligible weight"})  # fmt: skip
    q2 = con.execute("""SELECT metric_id, value, denominator, unit, universe AS weight, limitation, run_id
                        FROM report_metric WHERE metric_id LIKE 'q2_%'
                        QUALIFY row_number() OVER (PARTITION BY metric_id ORDER BY run_id DESC) = 1""").df()
    parts = q2["metric_id"].str.extract(
        r"q2_(?P<part>lead|extra_stores|placement)_(?P<venue_set>[a-z]+_set)_(?:pop_now|pop|jobs)_(?P<border>[a-z]+)"
    )
    q2 = pd.concat([parts, q2], axis=1)
    out["equal_footprint"] = _write("equal_footprint", q2, "modeled", "q2", "phase4_base", d,
                                    {"part": "lead, extra stores or placement (weight units)",
                                     "border": "cross-border stores: none or fixed"})  # fmt: skip
    # Survival curves: Kaplan-Meier by category, observed openings only (D39)
    from lifelines import KaplanMeierFitter

    # same definition as coffee.scenarios.survival.dataset: joined reading, observed openings,
    # closure time = closed_after (conservative bound), open lives censored at the last inspection
    h = con.execute("""SELECT category, opened, last_evidence, closed_after, event FROM fact_store_history
                       WHERE reading = 'joined' AND opening_observed""").df()
    snap = pd.to_datetime(
        con.execute("SELECT MAX(result_at) FROM stg_inspection").fetchall()[0][0]
    ).tz_localize(None)
    end_open = pd.to_datetime(h["last_evidence"]).where(
        h["event"].isin(["closed", "relocated"]), snap
    )
    end = pd.to_datetime(h["closed_after"]).where(h["event"] == "closed", end_open)
    h["years"] = ((end - pd.to_datetime(h["opened"])).dt.days / 365.25).clip(lower=1 / 365.25)
    h["event"] = h["event"] == "closed"
    rows = []
    for cat, g in h[h["years"] > 0].groupby("category"):
        kmf = KaplanMeierFitter().fit(g["years"], g["event"])
        for t in np.arange(0, 11, 0.5):
            rows.append(
                {
                    "category": cat,
                    "years": float(t),
                    "survival": float(kmf.predict(t)),
                    "stores": int(len(g)),
                }
            )
    out["survival_curves"] = _write("survival_curves", pd.DataFrame(rows), "observed (Kaplan-Meier estimate)",
                                    "surv_cindex_km", "phase5", d, {"survival": "share of store lives still open"})  # fmt: skip
    # Projections
    sales = con.execute("SELECT * FROM proj_sales").df()
    out["sales_finalists"] = _write("sales_finalists", sales.drop(columns=["label"]), "projected", "sales_top",
                                    "phase5_sales", d, {"net_p10": "projected net new, P10", "unit": "USD a year or index"})  # fmt: skip
    gr = con.execute("SELECT * FROM proj_growth_corridor").df().drop(columns=["label"])
    out["growth_corridors"] = _write("growth_corridors", gr, "projected", "growth_city", "phase5_growth_2030", d,
                                     {"growth_p50": "projected residents added in the new reach by 2030"})  # fmt: skip
    # Pick two sites: each top-50 site's best partner (union first)
    # [D75] corridor names beside the site IDs, so a chart can label each site
    # [D77] under every job reading
    pp = pd.concat([partners(con, jobs).assign(jobs=n) for n, jobs in reading_jobs(con).items()], ignore_index=True)
    names = con.execute("SELECT DISTINCT candidate_id, corridor_id FROM cand_rank").df().set_index("candidate_id")["corridor_id"]
    for c in ("first_site", "best_partner", "naive_partner"):
        pp[f"{c}_corridor"] = pp[c].map(names)
        pp[f"{c}_label"] = pp[c].map(labels)
    out["pair_partners"] = _write("pair_partners", pp, "modeled", "pair_best", "phase5_base", d,
                                  {"union_score": "pair score, union of new origins first",
                                   "first_site_corridor": "corridor of the first site",
                                   "best_partner_corridor": "corridor of the best partner",
                                   "naive_partner_corridor": "corridor of the naive partner",
                                   "jobs": "job reading (D73 main)"})  # fmt: skip
    # Verify: rank heatmap over the 180 runs
    runs = con.execute("SELECT * FROM opt_runs").df()
    runs = runs.assign(corridor=runs["top3_corridors"].str.split("; ")).explode("corridor")
    runs["rank"] = (
        runs.groupby(
            ["brand", "resident_baseline", "limit_min", "speed", "alpha", "venue_set"]
        ).cumcount()
        + 1
    )
    out["rank_heatmap"] = _write("rank_heatmap", runs.drop(columns=["top3_corridors"]), "modeled", "opt_best_runs",
                                 "phase5_grid", d, {"rank": "rank among the run's top three corridors"})  # fmt: skip
    mv = con.execute("""SELECT metric_id, value, label, unit, query FROM report_metric
                        WHERE metric_id LIKE 'surv_%' OR metric_id LIKE 'suit_%' OR metric_id LIKE 'pop_mae%'
                           OR metric_id LIKE 'match_test_f1%' OR metric_id LIKE 'corr_%'
                        QUALIFY row_number() OVER (PARTITION BY metric_id ORDER BY run_id DESC) = 1""").df()
    out["model_validation"] = _write("model_validation", mv.drop(columns=["label"]), mv["label"].to_numpy(), "model_register",
                                     "validation", d, {"value": "validation figure", "query": "where it comes from"})  # fmt: skip
    fr = con.execute("""SELECT brand, candidate_id, why_finalist, corridor_id, entrance, frontage, barriers,
                               availability_signs, nearby_cafes, zoning, flood, status, review
                        FROM desk_site_review""").df()
    out["field_desk_review"] = _write("field_desk_review", fr, "desk check", "desk_site_review", "phase5_field",
                                      d, {"review": "desk check, decided by the automated process, not human-reviewed"})  # fmt: skip
    sd = con.execute("""SELECT source_id, label AS file_label, source_date, fetched_utc, license_note
                        FROM source_manifest WHERE status = 'accepted'
                        QUALIFY row_number() OVER (PARTITION BY source_id, label ORDER BY fetched_utc DESC) = 1
                        ORDER BY 1, 2""").df()
    out["source_dates"] = _write("source_dates", sd, "observed", "source_manifest", "all", d,
                                 {"license_note": "the publisher's license or terms"})  # fmt: skip
    out.update(review_extracts(con, d))
    attribution()
    write_dictionary()
    return out


def review_extracts(con, d: dict) -> dict:
    """[D69, D70, D71] The v1 review's extracts: D27 counts, per-strategy labels (post hoc), the
    flagged job blocks, sales with and without them, each model's margin, the dashboard's headline
    metrics and the neighborhood outlines for its map."""
    out = {}
    rc = con.execute("""SELECT brand, corridor_id, runs_2020, runs_modeled, label AS robust_label FROM opt_robust
                        ORDER BY brand, runs_2020 + runs_modeled DESC, corridor_id""").df()
    out["robust_counts"] = _write("robust_counts", rc, "modeled", "opt_robust", "phase5_grid", d,
                                  {"robust_label": "D27: robust, baseline-sensitive or not robust (63 of 90)"})  # fmt: skip
    # [D75] D27 counts under each job reading (D73 main), for the Tableau decision view
    rr = con.execute("""SELECT brand, jobs, corridor_id, runs_2020, runs_modeled, label AS robust_label
                        FROM opt_robust_readings
                        ORDER BY brand, jobs, runs_2020 + runs_modeled DESC, corridor_id""").df()
    out["robust_readings"] = _write("robust_readings", rr, "modeled", "opt_robust_readings", "phase5_grid", d,
                                    {"jobs": "job reading (D73 main: likely administrative set aside)",
                                     "robust_label": "D27: robust, baseline-sensitive or not robust (63 of 90)"})  # fmt: skip
    sr = con.execute("""SELECT brand, alpha, jobs, corridor_id, runs_2020, runs_modeled, runs_per_baseline, bar,
                               label AS robust_label FROM opt_strategy_robust
                        ORDER BY brand, alpha DESC, jobs, runs_2020 + runs_modeled DESC, corridor_id""").df()
    out["strategy_robust"] = _write("strategy_robust", sr, "modeled (post hoc, per strategy, D69)", "opt_strategy_robust",
                                    "phase5_grid_per_alpha", d,
                                    {"alpha": "residents' weight (1 residents only, 0 jobs only)",
                                     "jobs": "all blocks, or flagged job blocks set aside",
                                     "robust_label": "13 of 18 runs under each resident baseline (post hoc)"})  # fmt: skip
    jb = con.execute("""SELECT b.geoid20, b.neighborhood, b.jobs, b.share_city_jobs, b.candidates_dominated, b.max_share,
                               round(p.nonres_sqft) AS nonres_sqft, p.floor_area_is_lower_bound, p.jobs_per_1000sqft,
                               p.label AS plausibility, p.label_at_6 AS plausibility_at_6
                        FROM diag_job_block b LEFT JOIN diag_job_place p USING (geoid20) ORDER BY b.jobs DESC""").df()
    out["job_blocks"] = _write("job_blocks", jb, "observed (flag: D69 rule; plausibility: D73 rule)", "job_blocks_flagged",
                               "phase5_base", d,
                               {"geoid20": "2020 census block", "jobs": "LODES 2024 jobs at the block (observed)",
                                "max_share": "largest share of a candidate's 10-minute jobs held by the block",
                                "nonres_sqft": "non-residential gross floor area of the overlapping parcels (FY26, area-weighted)",
                                "floor_area_is_lower_bound": "a built parcel has no recorded area, so the floor area is a lower bound",
                                "plausibility": "D73 at 10 jobs per 1,000 sq ft",
                                "plausibility_at_6": "D73 sensitivity at 6 jobs per 1,000 sq ft"})  # fmt: skip
    ss = con.execute("""
        SELECT a.candidate_id, a.brand, r.corridor_id, a.net_p10 AS p10_all, a.net_p50 AS p50_all, a.net_p90 AS p90_all,
               u.net_p10 AS p10_set_aside, u.net_p50 AS p50_set_aside, u.net_p90 AS p90_set_aside,
               rank() OVER (PARTITION BY a.brand ORDER BY a.net_p50 DESC) AS rank_all,
               rank() OVER (PARTITION BY a.brand ORDER BY u.net_p50 DESC) AS rank_set_aside,
               m.net_p10 AS p10_d73, m.net_p50 AS p50_d73, m.net_p90 AS p90_d73,
               rank() OVER (PARTITION BY a.brand ORDER BY m.net_p50 DESC) AS rank_d73,
               s6.net_p50 AS p50_d73_6, m.cannibalized_share_p50 AS cannibalized_share_d73,
               c.top_share AS top_block_share, a.unit
        FROM proj_sales a JOIN proj_sales_set_aside u USING (candidate_id, brand)
        JOIN proj_sales_d73 m USING (candidate_id, brand) JOIN proj_sales_d73_6 s6 USING (candidate_id, brand)
        LEFT JOIN cand_rank r ON r.candidate_id = a.candidate_id AND r.brand = a.brand
        LEFT JOIN diag_candidate_jobs c ON c.candidate_id = a.candidate_id
        ORDER BY a.brand, rank_all""").df()
    ss["site_label"] = ss["candidate_id"].map(site_labels(con))
    out["sales_set_aside"] = _write("sales_set_aside", ss, "projected", "sales_set_aside", "phase5_sales", d,
                                    {"p50_set_aside": "P50 with the flagged job blocks set aside (D69)",
                                     "top_block_share": "largest block's share of the candidate's 10-minute jobs"})  # fmt: skip
    out["model_status"] = _write("model_status", model_status(), "modeled (agreement with automated labels where labeled)",
                                 "model_margin", "validation", d,
                                 {"beats_share": "share of 4,000 paired resamples in which the model beats its baseline (D70)",
                                  "status": "kept, tied (context only) or dropped"})  # fmt: skip
    hm = con.execute(f"""SELECT metric_id, value, unit, label, scenario, run_id FROM report_metric
                         WHERE metric_id IN ({", ".join(repr(m) for m in HEADLINE)})
                         QUALIFY row_number() OVER (PARTITION BY metric_id ORDER BY run_id DESC) = 1""").df()
    missing = sorted(set(HEADLINE) - set(hm["metric_id"]))
    if missing:
        raise RuntimeError(f"headline metrics not registered: {missing}")
    hm = hm.drop(columns=["label"]).assign(_l=hm["label"])
    out["headline_metrics"] = _write("headline_metrics", hm.drop(columns=["_l"]), hm["_l"].to_numpy(), "report_metric",
                                     "headline", d, {"value": "the metric's latest value"})  # fmt: skip
    geo = con.execute("""SELECT neighborhood, ST_AsGeoJSON(ST_Transform(ST_SimplifyPreserveTopology(geom, 25),
                                'EPSG:26986', 'EPSG:4326')) AS g FROM geo_neighborhood ORDER BY neighborhood""").df()
    import json

    feats = []
    for r in geo.itertuples():
        g = json.loads(r.g)

        def rnd(c):
            return [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 5), round(c[1], 5)]

        g["coordinates"] = rnd(g["coordinates"])
        feats.append({"type": "Feature", "properties": {"neighborhood": r.neighborhood}, "geometry": g})
    (OUT / "neighborhoods.geojson").write_text(json.dumps({"type": "FeatureCollection", "name": "S09 neighborhoods, simplified 25 m",
                                                           "features": feats}, separators=(",", ":")),
                                               encoding="utf-8", newline="\n")  # fmt: skip
    out["neighborhoods_geojson"] = {"rows": len(feats)}
    return out


def model_status() -> pd.DataFrame:
    """One row per keep-rule comparison, from the latest run logs (D70)."""
    from coffee.export.metrics import latest_log

    pop, ft = latest_log("models_population")[1], latest_log("models_foot_traffic")[1]
    mm, sv = latest_log("models_matching_margin")[1], latest_log("scenarios_survival")[1]
    su, co = latest_log("scenarios_suitability")[1], latest_log("scenarios_corridors")[1]
    rows = [
        ("Store matching: logistic vs name + 75 m rule", "F1, frozen test pairs", mm["f1_model"], mm["f1_rule"],
         mm["margin"]["higher"], f"{mm['pairs']} test pairs", mm["status"], "margin_match"),
        ("Population vs baseline A", "MAE per block (lower is better)", pop["model"]["mae"], pop["baseline_a"]["mae"],
         pop["margin"]["higher"], f"{pop['blocks']:,} blocks", pop["status"], "margin_pop"),
        ("Foot traffic vs log-linear model", "leave-town-out Spearman", ft["cv"]["model"]["spearman"],
         ft["cv"]["baseline"]["spearman"], ft["margin"]["higher"], f"{ft['locations']} count locations", ft["status"], "margin_ft"),
        ("Survival: Cox vs Kaplan-Meier", "C-index", sv["scores"]["cox"]["c_index"], sv["scores"]["km"]["c_index"],
         sv["margin"]["cox_vs_km"]["higher"], f"{sv['observed_openings']} stores", sv["status_cox"], "margin_cox_km"),
        ("Survival: forest vs Cox", "C-index", sv["scores"]["rsf"]["c_index"], sv["scores"]["cox"]["c_index"],
         sv["margin"]["rsf_vs_cox"]["higher"], f"{sv['observed_openings']} stores", sv["status_rsf"], "margin_rsf_cox"),
        ("Suitability, Dunkin' vs jobs + residents", "temporal AUC", su["Dunkin"]["auc_model"], su["Dunkin"]["auc_baseline"],
         su["Dunkin"]["margin"]["higher"], f"{su['Dunkin']['test_openings']} openings, {su['Dunkin']['unlabeled']:,} unlabeled",
         su["Dunkin"]["status"], "margin_suit_dunkin"),
        ("Suitability, Starbucks vs jobs + residents", "temporal AUC", su["Starbucks"]["auc_model"], su["Starbucks"]["auc_baseline"],
         su["Starbucks"]["margin"]["higher"], f"{su['Starbucks']['test_openings']} openings, {su['Starbucks']['unlabeled']:,} unlabeled",
         su["Starbucks"]["status"], "margin_suit_starbucks"),
        ("Corridor types: refit stability (no baseline)", "refits with ARI at least 0.6", co["stability_ari_median"], None,
         co["stable_share"], f"{co['refits']} bootstrap refits", co["status"], "corr_stable_share"),
    ]  # fmt: skip
    df = pd.DataFrame(rows, columns=["model", "measure", "model_value", "baseline_value", "beats_share", "resampled",
                                     "status", "metric_id"])  # fmt: skip
    df["model_value"] = df["model_value"].astype(float).round(3)
    df["baseline_value"] = pd.to_numeric(df["baseline_value"]).round(3)
    return df


def attribution() -> None:
    """[D79] Credits in plain words, with a key to the source IDs the `source_dates` column uses."""
    import glob
    import re

    from coffee.export.tableau import SOURCE_NAMES

    used = set()
    for f in glob.glob(str(OUT / "*.csv")):
        d = pd.read_csv(f, usecols=lambda c: c == "source_dates")
        if "source_dates" in d:
            used |= set(re.findall(r"\b[NS]\d{2}\b", " ".join(d["source_dates"].dropna().astype(str))))
    key = "\n".join(f"| {k} | {SOURCE_NAMES.get(k, 'see reports/source_manifest.csv')} |" for k in sorted(used))
    (OUT / "ATTRIBUTION.md").write_text(
        f"""# Attribution for `public_data/`

These extracts are derived from the sources below. Built by the automated process, not human-reviewed.

- **OpenStreetMap** contributors: walking network, entrances and opening hours. Open Database License
  (ODbL 1.0): derived data stay under the ODbL, with attribution.
- **Overture Maps Foundation**: place records (CDLA Permissive 2.0, with each upstream source's credits).
- **City of Boston** open data (Analyze Boston): food licenses, inspections, parcels and assessments.
- **Boston Planning** (BPDA) open data: zoning subdistricts and the city's large-project (Article 80)
  development pipeline.
- **MassGIS**: colleges, hospitals and boundary layers.
- **U.S. Census Bureau**: 2020 decennial counts, ACS 2020–2024 summary files and LEHD LODES 2024 jobs.
- **MBTA**: GTFS stops, pathways and gate entries.
- **Boston Region MPO** (CTPS): pedestrian counts.
- **Massport**: the public Logan map feed (desk check).
- Starbucks' benchmark revenue is derived from its public Form 10-K.

No store locator, menu, rating or personal data is included.

## Source IDs in the `source_dates` column

| ID | Source |
| --- | --- |
{key}
""",
        encoding="utf-8",
        newline="\n",
    )


def site_labels(con) -> pd.Series:
    """[D77] A plain name for every candidate site: its corridor and, where a corridor has more
    than one site, its number counted west to east ("Brooks Street #1, site 2 of 3")."""
    s = con.execute("""SELECT DISTINCT r.candidate_id, r.corridor_id, p.fx FROM cand_rank r
                       JOIN cand_point p USING (candidate_id)""").df().drop_duplicates("candidate_id")  # fmt: skip
    s = s.sort_values(["corridor_id", "fx", "candidate_id"])
    k = s.groupby("corridor_id").cumcount() + 1
    n = s.groupby("corridor_id")["candidate_id"].transform("size")
    lab = s["corridor_id"].where(n == 1, s["corridor_id"] + ", site " + k.astype(str) + " of " + n.astype(str))
    return pd.Series(lab.to_numpy(), index=s["candidate_id"].to_numpy())


def reading_jobs(con) -> dict:
    """[D77] Jobs per origin under each job reading (None = every block counted), as the strategy
    step sets them aside."""
    from coffee.scenarios import jobplace as J
    from coffee.scenarios.strategy import (
        LABEL_ALL,
        LABEL_D73,
        LABEL_D73_6,
        LABEL_SET_ASIDE,
        set_aside_jobs,
    )

    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    place = con.execute("SELECT * FROM diag_job_place").df()
    flagged = set(con.execute("SELECT geoid20 FROM diag_job_block").df()["geoid20"])
    sets = {LABEL_D73: set(place.loc[place["label"] == J.ADMIN, "geoid20"]),
            LABEL_D73_6: set(place.loc[place["label_at_6"] == J.ADMIN, "geoid20"]), LABEL_SET_ASIDE: flagged}  # fmt: skip
    return {LABEL_ALL: None, **{n: set_aside_jobs(mart, b) for n, b in sets.items()}}


def partners(con, jobs=None) -> pd.DataFrame:
    from scipy.sparse import csr_matrix

    from coffee.scenarios.optimize import _new_reach, pair_union

    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    catch = con.execute("SELECT candidate_id, origin_id, total_s FROM cand_catchment").df()
    rk = con.execute("SELECT candidate_id, brand, score_a50 FROM cand_rank").df()
    oi = {o: i for i, o in enumerate(mart.index)}
    jv = mart["jobs"].to_numpy(dtype=float) if jobs is None else np.asarray(jobs, dtype=float)
    w = (0.5 * mart["pop"].to_numpy() / mart["pop"].sum() + 0.5 * jv / jv.sum()) * 100
    rows = []
    for b in ("Dunkin", "Starbucks"):
        cid = (
            rk[rk["brand"] == b].sort_values("score_a50", ascending=False)["candidate_id"].tolist()
        )
        ci = {c: j for j, c in enumerate(cid)}
        nr = _new_reach(catch[catch["candidate_id"].isin(ci)], mart, b, "primary_set", 600.0)
        M = csr_matrix((np.ones(len(nr)), (nr["origin_id"].map(oi), nr["candidate_id"].map(ci))),
                       shape=(len(oi), len(cid)))  # fmt: skip
        single, union = pair_union(M, w)
        np.fill_diagonal(union, -np.inf)
        for j in range(50):
            k = int(np.argmax(union[j]))
            rows.append({"brand": b, "first_site": cid[j], "first_score": float(single[j]), "best_partner": cid[k],
                         "union_score": float(union[j, k]), "naive_partner": cid[1 if j == 0 else 0],
                         "naive_union_score": float(union[j, 1 if j == 0 else 0])})  # fmt: skip
    return pd.DataFrame(rows)


# [D79] Meanings for every column the per-file descriptions leave open: shared names first, then
# file-specific ones. Low, middle and high (p10, p50, p90) are percentiles of 10,000 simulations.
COMMON = {
    "brand": "Dunkin or Starbucks", "candidate_id": "candidate site ID (K- and the parcel ID)",
    "corridor_id": "corridor: a named street spine, numbered when one street has several",
    "corridor": "corridor: a named street spine, numbered when one street has several",
    "corridor_type": "corridor type from the clustering (for example commuter hub, medical)",
    "street": "street of the site's frontage point",
    "site_label": "plain site name: the corridor and, where it has several sites, the site's number west to east",
    "venue_set": "stores counted: primary_set = street stores only, secondary_set = also counters in other businesses",
    "weight": "people counted: pop = 2020 residents, pop_now = current residents (modeled), jobs = jobs",
    "unit": "unit of the value", "run_id": "pipeline run that produced the row",
    "lon": "longitude (EPSG:4326)", "lat": "latitude (EPSG:4326)",
    "minutes": "walk limit in minutes", "limit_min": "walk limit in minutes", "speed": "walking speed, m/min",
    "alpha": "residents' share of the weight (1 = residents only, 0 = jobs only)",
    "runs_2020": "runs in which the corridor is top three, counting 2020 residents",
    "runs_modeled": "runs in which the corridor is top three, counting current residents (modeled)",
    "neighborhood": "Boston neighborhood",
}
FILL = {
    "access_by_neighborhood": {
        "both": "people within the walk of both brands", "dunkin_only": "people within the walk of Dunkin' only",
        "starbucks_only": "people within the walk of Starbucks only", "neither": "people within the walk of neither brand",
        "unknown": "people whose walk could not be placed (a bound, never counted as zero)",
        "total": "all people counted in the neighborhood"},
    "candidates": {
        "status": "candidate, or a site under shore review or cross-border context outside Boston",
        "new_residents": "residents newly within a 10-minute walk if the site opened (modeled)",
        "new_jobs": "jobs newly within a 10-minute walk, all jobs counted (modeled)",
        "new_jobs_d73_6": "new jobs with the stricter payroll test (6 jobs per 1,000 sq ft) applied",
        "new_jobs_set_aside": "new jobs with every flagged block left out",
        "pareto_all": "True if no other site beats it on both new residents and new jobs, all jobs counted",
        "pareto_d73_6": "the same, with the stricter payroll test", "pareto_set_aside": "the same, every flagged block left out"},
    "coverage_curves": {"brand": "dunkin or starbucks"},
    "decision_corridors": {
        "new_residents_10min_modeled": "residents newly within 10 minutes (modeled)",
        "new_jobs_10min_modeled": "jobs newly within 10 minutes, all jobs counted (modeled)",
        "neither_residents_modeled": "of those residents, how many are near neither chain",
        "rival_only_residents_modeled": "of those residents, how many are near only the rival",
        "survival_5y_modeled": "5-year survival probability (modeled)",
        "suitability_pct_modeled": "site suitability percentile among candidates (modeled)",
        "net_sales_p10_projected": "projected net new sales, low (10th percentile), all jobs counted",
        "net_sales_p50_projected": "projected net new sales, middle (50th percentile), all jobs counted",
        "net_sales_p90_projected": "projected net new sales, high (90th percentile), all jobs counted",
        "sales_unit": "Starbucks: dollars a year; Dunkin': index, average existing street store = 100",
        "field_zoning": "zoning from the city map (desk check)", "field_barriers": "major-road crossings within 100 m",
        "field_nearby_cafes": "coffee shops within 400 m", "field_availability": "storefront availability (not observable at a desk)",
        "main_reading": "True for the pick under the default job data",
        "net_sales_p10_d73": "projected net new sales, low, default job data",
        "net_sales_p50_d73": "projected net new sales, middle, default job data",
        "net_sales_p90_d73": "projected net new sales, high, default job data",
        "cannibalized_share_d73": "share of the middle projection taken from the brand's own stores",
        "robust_label": "whether the corridor ranks consistently (63 of 90 runs under both resident counts)",
        "survival_status": "how the survival model fared", "suitability_status": "how the suitability model fared"},
    "equal_footprint": {
        "value": "people (or jobs) within 10 minutes in this part of the lead (modeled)",
        "denominator": "city total of the people counted",
        "limitation": "the comparison: Dunkin' cut to as many stores as Starbucks (k)"},
    "field_desk_review": {
        "why_finalist": "why the site was reviewed", "entrance": "where the entrance point comes from",
        "frontage": "parcel land use and whether the frontage is usable", "barriers": "major-road crossings within 100 m",
        "availability_signs": "storefront availability (not observable at a desk)", "nearby_cafes": "coffee shops within 400 m",
        "zoning": "zoning from the city map (desk check)", "flood": "flood overlay (not checked)",
        "status": "candidate status"},
    "growth_corridors": {
        "jobs": "job data option the row uses",
        "new_residents_now_modeled": "residents newly within 10 minutes today (modeled)",
        "growth_p10": "residents added by 2030, low (10th percentile)",
        "growth_p90": "residents added by 2030, high (90th percentile)",
        "completed_units_since_2018": "completed housing units approved since 2018 in the site's new reach",
        "future_p50": "new reach in 2030, middle projection", "rank_now": "rank today", "rank_2030": "rank in 2030",
        "case": "effect of growth on the rank: strengthens, holds or weakens",
        "housing_change_confirmed": "True if completed housing lies in the new reach (desk check)"},
    "headline_metrics": {},
    "job_blocks": {
        "share_city_jobs": "share of all Boston jobs", "candidates_dominated": "sites whose nearby jobs this block dominates",
        "jobs_per_1000sqft": "jobs per 1,000 sq ft of non-residential floor space"},
    "model_status": {
        "model": "model and the baseline it must beat", "measure": "the test score used",
        "model_value": "the model's score", "baseline_value": "the baseline's score", "resampled": "what was resampled"},
    "pair_partners": {
        "first_site": "first site", "first_score": "first site's score: average % of city residents and jobs newly reached",
        "best_partner": "the second site that adds the most", "naive_partner": "the next-best single site",
        "naive_union_score": "pair score with the next-best single site (average % of residents and jobs)",
        "first_site_label": "first site, plain name", "best_partner_label": "best partner, plain name",
        "naive_partner_label": "next-best single site, plain name"},
    "rank_heatmap": {
        "resident_baseline": "resident count: pop = 2020, pop_now = current (modeled)",
        "truncated": "True if the walk limit exceeds the stored 15-minute catchment",
        "top_site": "the run's top site", "top_score": "its score", "pick": "the pick with default settings",
        "pick_score": "the pick's score in this run", "regret": "how far the pick falls short of the run's top site"},
    "robust_counts": {}, "robust_readings": {},
    "sales_finalists": {
        "net_p50": "projected net new sales, middle", "net_p90": "projected net new sales, high",
        "gross_p50": "projected gross new sales, middle (before sales taken from own stores)",
        "cannibalized_share_p50": "share of the middle projection taken from the brand's own stores"},
    "sales_set_aside": {
        "p10_all": "projected net new sales, low, all jobs counted", "p50_all": "middle, all jobs counted",
        "p90_all": "high, all jobs counted", "p10_set_aside": "low, every flagged block left out",
        "p90_set_aside": "high, every flagged block left out", "rank_all": "rank, all jobs counted",
        "rank_set_aside": "rank, every flagged block left out", "p10_d73": "low, default job data",
        "p50_d73": "middle, default job data", "p90_d73": "high, default job data", "rank_d73": "rank, default job data",
        "p50_d73_6": "middle, stricter payroll test",
        "cannibalized_share_d73": "share of the middle projection taken from the brand's own stores"},
    "signature_detour": {
        "brand": "dunkin or starbucks", "numerator": "people who can stop on the way",
        "denominator": "people walking to rapid transit"},
    "source_dates": {
        "source_id": "source ID (key in ATTRIBUTION.md)", "file_label": "file within the source",
        "source_date": "date the source states", "fetched_utc": "when it was downloaded (UTC)"},
    "strategy_robust": {
        "runs_per_baseline": "runs per weighting under each resident count", "bar": "runs needed to count as consistent"},
    "survival_curves": {"category": "Dunkin, Starbucks or other coffee-first stores", "years": "years since opening",
                        "stores": "stores still being followed at that point"},
}  # fmt: skip
DTYPE = {"object": "text", "int64": "integer", "float64": "number", "bool": "true/false"}
# [D79] meanings written in plain words where the per-file description used codes or project terms
OVERRIDE = {
    ("candidates", "score_a50"): "score with residents and jobs weighted equally: average % of city residents and jobs "
                                 "newly within 10 minutes (street stores, 2020 residents)",
    ("candidates", "new_jobs_d73"): "new jobs with the default job data (likely payroll addresses left out)",
    ("candidates", "pareto_d73"): "True if no other site beats it on both new residents and new jobs, default job data",
    ("decision_corridors", "role"): "the site's role: pick, runner-up, top projected sales or ruled out",
    ("decision_corridors", "new_jobs_10min_d73"): "new jobs within 10 minutes, default job data",
    ("decision_corridors", "best_sales_main"): "True for the brand's top projected-sales site, default job data",
    ("decision_corridors", "site_label"): "plain site name; sites on one corridor numbered west to east",
    ("decision_corridors", "map_no"): "the site's number on the decision map",
    ("job_blocks", "plausibility"): "floor-space check at 10 jobs per 1,000 sq ft: likely payroll address, plausible "
                                    "density or floor space unknown",
    ("job_blocks", "plausibility_at_6"): "the same check at 6 jobs per 1,000 sq ft",
    ("model_status", "beats_share"): "share of 4,000 paired resamples in which the model beats its baseline (kept at 80%)",
    ("pair_partners", "jobs"): "job data option (\"likely administrative set aside\" is the default)",
    ("robust_readings", "jobs"): "job data option (\"likely administrative set aside\" is the default)",
    ("robust_counts", "robust_label"): "robust: top three in 63 of 90 runs under both resident counts; baseline-sensitive: "
                                       "under one only; not robust: neither",
    ("robust_readings", "robust_label"): "robust: top three in 63 of 90 runs under both resident counts; "
                                         "baseline-sensitive: under one only; not robust: neither",
    ("sales_finalists", "net_p10"): "projected net new sales, low (10th percentile)",
    ("sales_set_aside", "p50_set_aside"): "projected net new sales, middle, every flagged block left out",
    ("strategy_robust", "robust_label"): "whether the corridor is top three in 13 of 18 runs under both resident counts, "
                                         "within one weighting (a later check)",
}  # fmt: skip


def _plain(m: str) -> str:
    """[D79] No decision codes or project terms in a column meaning."""
    m = re.sub(r"\s*\((?:D\d{2}(?:, D\d{2})*)\)", "", m)
    m = re.sub(r"\bD\d{2}:?\s*", "", m)
    for a, b in (("P10", "low (10th percentile)"), ("P50", "middle (50th percentile)"), ("P90", "high (90th percentile)"),
                 ("primary set", "street stores"), ("main reading", "default job data"), ("job reading", "job data option"),
                 ("set aside", "left out"), ("resident baseline", "resident count"), ("near miss", "runner-up")):  # fmt: skip
        m = m.replace(a, b)
    return m


def write_dictionary() -> None:
    L = ["# Data dictionary: public extracts (`public_data/`)", "",
         "Built by `python -m coffee export --steps extracts`. Every file is aggregated or public-geometry data. None "
         "holds personal or owner fields, business or franchisee names, or store addresses. Every row carries `label`, "
         "`metric_id`, `scenario` and `source_dates`. A missing value is empty, never zero. Low, middle and high "
         "(p10, p50, p90) are the 10th, 50th and 90th percentiles of 10,000 simulations. Built by the automated "
         "process, not human-reviewed.", ""]  # fmt: skip
    for name in sorted(DESCRIPTIONS):
        df = pd.read_csv(OUT / f"{name}.csv", nrows=5)
        L += [f"## `{name}.csv`", "", "| Column | Type | Meaning |", "| --- | --- | --- |"]
        for c in df.columns:
            meaning = (OVERRIDE.get((name, c)) or _plain(DESCRIPTIONS[name].get(c) or "") or FILL.get(name, {}).get(c)
                       or COMMON.get(c, ""))  # fmt: skip
            L.append(f"| `{c}` | {DTYPE.get(str(df[c].dtype), str(df[c].dtype))} | {meaning} |")
        L.append("")
    (ROOT / "docs" / "data_dictionary.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
