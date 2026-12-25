"""Phase 6A: register the headline Phase 2 to Phase 5 numbers in `report_metric` [D51, D68].

Each metric names its query: SQL over the warehouse, or the run log and key of the Python step
that computed it. Labels follow the honesty rules: observed counts, modeled outputs, projected
scenarios. Registered by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import json

from coffee import ROOT

RUNS = ROOT / "reports" / "runs"


def latest_log(step: str) -> tuple[str, dict]:
    """The newest successful run log for a step (file name, payload)."""
    for path in sorted(RUNS.glob(f"*_{step}.json"), reverse=True):
        d = json.loads(path.read_text(encoding="utf-8"))
        if d.get("status") != "failed":
            return path.name, d
    raise FileNotFoundError(f"no successful run log for {step}")


def _dig(d, keys: str):
    for k in keys.split("."):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


SQL = [  # (metric_id, label, unit, scenario, universe, sql)
    ("out_licensed_total", "observed", "outlets", "phase2", "all",
     "SELECT COUNT(*) FROM dim_outlet WHERE license_id IS NOT NULL"),
    ("out_evidence_only_total", "observed", "outlets", "phase2", "all",
     "SELECT COUNT(*) FROM dim_outlet WHERE license_id IS NULL"),
    ("out_primary_dunkin", "observed", "outlets", "phase2", "Dunkin",
     "SELECT COUNT(*) FROM dim_outlet WHERE eligible_primary AND brand = 'Dunkin'"),
    ("out_primary_starbucks", "observed", "outlets", "phase2", "Starbucks",
     "SELECT COUNT(*) FROM dim_outlet WHERE eligible_primary AND brand = 'Starbucks'"),
    ("out_included_total", "observed", "outlets", "phase2", "all",
     "SELECT COUNT(*) FROM dim_outlet WHERE eligible_secondary"),
    ("inv_records_dispositioned", "observed", "records", "phase2", "all",
     "SELECT COUNT(*) FROM idn_disposition"),
    ("cand_total", "modeled", "candidates", "phase5", "all", "SELECT COUNT(*) FROM cand_point"),
    ("cand_corridors", "modeled", "corridors", "phase5", "all",
     "SELECT COUNT(DISTINCT corridor_id) FROM cand_point"),
    ("opt_robust_dunkin", "modeled", "corridors", "phase5", "Dunkin",
     "SELECT COUNT(*) FROM opt_robust WHERE brand = 'Dunkin' AND label = 'robust'"),
    ("opt_robust_starbucks", "modeled", "corridors", "phase5", "Starbucks",
     "SELECT COUNT(*) FROM opt_robust WHERE brand = 'Starbucks' AND label = 'robust'"),
    ("opt_best_runs_2020_dunkin", "modeled", "runs of 90", "phase5", "Dunkin",
     "SELECT MAX(runs_2020) FROM opt_robust WHERE brand = 'Dunkin'"),
    ("opt_best_runs_modeled_dunkin", "modeled", "runs of 90", "phase5", "Dunkin",
     "SELECT MAX(runs_modeled) FROM opt_robust WHERE brand = 'Dunkin'"),
    ("opt_best_runs_2020_starbucks", "modeled", "runs of 90", "phase5", "Starbucks",
     "SELECT MAX(runs_2020) FROM opt_robust WHERE brand = 'Starbucks'"),
    ("opt_best_runs_modeled_starbucks", "modeled", "runs of 90", "phase5", "Starbucks",
     "SELECT MAX(runs_modeled) FROM opt_robust WHERE brand = 'Starbucks'"),
    # [D69] post hoc, per strategy (13 of 18 runs under each resident baseline)
    ("strategy_robust_pairs_dunkin", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "Dunkin",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE brand = 'Dunkin' AND label = 'robust' AND jobs = 'all blocks'"),
    ("strategy_robust_pairs_starbucks", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "Starbucks",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE brand = 'Starbucks' AND label = 'robust' AND jobs = 'all blocks'"),
    ("strategy_robust_pairs_set_aside_dunkin", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "Dunkin",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE brand = 'Dunkin' AND label = 'robust' AND jobs = 'flagged blocks set aside'"),
    ("strategy_robust_pairs_set_aside_starbucks", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "Starbucks",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE brand = 'Starbucks' AND label = 'robust' AND jobs = 'flagged blocks set aside'"),
    ("strategy_robust_pairs_set_aside_total", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "all",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE label = 'robust' AND jobs = 'flagged blocks set aside'"),
    ("strategy_sensitive_pairs_total", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "all",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE label = 'baseline-sensitive' AND jobs = 'all blocks'"),
    ("job_blocks_flagged", "observed", "blocks", "phase5_base", "all", "SELECT COUNT(*) FROM diag_job_block"),
    ("job_blocks_flagged_jobs", "observed", "jobs", "phase5_base", "all", "SELECT SUM(jobs) FROM diag_job_block"),
    ("job_blocks_flagged_share", "observed", "share of Boston jobs", "phase5_base", "all",
     "SELECT SUM(jobs) / (SELECT SUM(jobs) FROM mart_origin_access) FROM diag_job_block"),
    ("job_candidates_dominated", "observed", "candidates", "phase5_base", "all",
     "SELECT COUNT(*) FROM diag_candidate_jobs WHERE dominated"),
    ("job_top_block_jobs", "observed", "jobs", "phase5_base", "all", "SELECT MAX(jobs) FROM diag_job_block"),
    # [D73] floor-area plausibility of the flagged blocks and the main reading
    ("d73_blocks_admin", "observed", "blocks", "phase5_base", "all",
     "SELECT COUNT(*) FROM diag_job_place WHERE label = 'likely administrative geocoding'"),
    ("d73_blocks_plausible", "observed", "blocks", "phase5_base", "all",
     "SELECT COUNT(*) FROM diag_job_place WHERE label = 'plausible density'"),
    ("d73_blocks_unknown", "observed", "blocks", "phase5_base", "all",
     "SELECT COUNT(*) FROM diag_job_place WHERE label = 'floor area unknown'"),
    ("d73_jobs_admin", "observed", "jobs", "phase5_base", "all",
     "SELECT SUM(jobs) FROM diag_job_place WHERE label = 'likely administrative geocoding'"),
    ("d73_blocks_admin_at6", "observed", "blocks", "phase5_base", "all",
     "SELECT COUNT(*) FROM diag_job_place WHERE label_at_6 = 'likely administrative geocoding'"),
    ("d73_density_allston", "observed", "jobs per 1,000 sq ft", "phase5_base", "250250008071004",
     "SELECT jobs_per_1000sqft FROM diag_job_place WHERE geoid20 = '250250008071004'"),
    ("d73_density_roxbury", "observed", "jobs per 1,000 sq ft", "phase5_base", "250250806013000",
     "SELECT jobs_per_1000sqft FROM diag_job_place WHERE geoid20 = '250250806013000'"),
    ("d73_jobs_roxbury", "observed", "jobs", "phase5_base", "250250806013000",
     "SELECT jobs FROM diag_job_place WHERE geoid20 = '250250806013000'"),
    ("d73_sqft_per_job_roxbury", "observed", "sq ft per job", "phase5_base", "250250806013000",
     "SELECT sqft_per_job FROM diag_job_place WHERE geoid20 = '250250806013000'"),
    ("d73_sqft_roxbury", "observed", "sq ft", "phase5_base", "250250806013000",
     "SELECT nonres_sqft FROM diag_job_place WHERE geoid20 = '250250806013000'"),
    ("d73_density_west_end", "observed", "jobs per 1,000 sq ft", "phase5_base", "250250203011008",
     "SELECT jobs_per_1000sqft FROM diag_job_place WHERE geoid20 = '250250203011008'"),
    ("d73_jobs_west_end", "observed", "jobs", "phase5_base", "250250203011008",
     "SELECT jobs FROM diag_job_place WHERE geoid20 = '250250203011008'"),
    ("strategy_robust_pairs_d73_total", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "all",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE label = 'robust' AND jobs = 'likely administrative set aside'"),
    ("strategy_robust_pairs_d73_6_total", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "all",
     "SELECT COUNT(*) FROM opt_strategy_robust WHERE label = 'robust' AND jobs = 'likely administrative set aside (6 per 1,000 sq ft)'"),
    ("d73_d27_robust_dunkin", "modeled", "corridors", "phase5_grid_d73", "Dunkin",
     "SELECT COUNT(*) FROM opt_robust_readings WHERE brand = 'Dunkin' AND label = 'robust' AND jobs = 'likely administrative set aside'"),
    ("d73_d27_robust_starbucks", "modeled", "corridors", "phase5_grid_d73", "Starbucks",
     "SELECT COUNT(*) FROM opt_robust_readings WHERE brand = 'Starbucks' AND label = 'robust' AND jobs = 'likely administrative set aside'"),
    ("d73_d27_best_2020_dunkin", "modeled", "runs of 90", "phase5_grid_d73", "Dunkin",
     "SELECT MAX(runs_2020) FROM opt_robust_readings WHERE brand = 'Dunkin' AND jobs = 'likely administrative set aside'"),
    ("d73_d27_best_2020_starbucks", "modeled", "runs of 90", "phase5_grid_d73", "Starbucks",
     "SELECT MAX(runs_2020) FROM opt_robust_readings WHERE brand = 'Starbucks' AND jobs = 'likely administrative set aside'"),
]  # fmt: skip
MAIN_SQL = """SELECT {col} FROM mart_candidate_card WHERE brand = '{b}' AND main_reading LIMIT 1"""
for _b in ("Dunkin", "Starbucks"):  # [D69] the best per-strategy counts, all blocks and set aside
    for _a in (1.0, 0.75, 0.5, 0.25, 0.0):
        for _j, _tag in (("all blocks", "all"), ("flagged blocks set aside", "aside")):
            for _col, _short in (("runs_2020", "2020"), ("runs_modeled", "modeled")):
                SQL.append((f"strat_best_{_short}_{_b.lower()}_{str(_a).replace('.', '')}_{_tag}", "modeled", "runs of 18",
                            "phase5_grid_per_alpha", _b,
                            f"SELECT MAX({_col}) FROM opt_strategy_robust WHERE brand = '{_b}' AND alpha = {_a} "
                            f"AND jobs = '{_j}'"))  # fmt: skip

TABLES = ("dim_outlet", "idn_disposition", "net_point", "od_access", "od_transit", "mart_origin_access",
          "pred_population", "pred_foot_traffic", "cand_point", "cand_gain", "pred_survival", "pred_suitability",
          "proj_sales", "proj_growth", "opt_runs", "mart_candidate_card", "opt_strategy_robust", "diag_job_block",
          "proj_sales_set_aside", "diag_job_place", "proj_sales_d73")  # fmt: skip

PICK_SQL = (
    """SELECT {col} FROM mart_candidate_card WHERE brand = '{b}' AND role = 'base-setting pick'"""
)

LOGS = [  # (metric_id, label, unit, scenario, universe, step, key)
    ("surv_cindex_cox", "modeled", "C-index", "phase5", "all", "scenarios_survival", "scores.cox.c_index"),
    ("surv_cindex_km", "modeled", "C-index", "phase5", "all", "scenarios_survival", "scores.km.c_index"),
    ("surv_cindex_rsf", "modeled", "C-index", "phase5", "all", "scenarios_survival", "scores.rsf.c_index"),
    ("surv_events", "observed", "closures", "phase5", "all", "scenarios_survival", "events"),
    ("surv_observed_openings", "observed", "stores", "phase5", "all", "scenarios_survival", "observed_openings"),
    ("suit_auc_dunkin", "modeled", "AUC", "phase5", "Dunkin", "scenarios_suitability", "Dunkin.auc_model"),
    ("suit_auc_base_dunkin", "modeled", "AUC", "phase5", "Dunkin", "scenarios_suitability", "Dunkin.auc_baseline"),
    ("suit_auc_starbucks", "modeled", "AUC", "phase5", "Starbucks", "scenarios_suitability", "Starbucks.auc_model"),
    ("suit_auc_base_starbucks", "modeled", "AUC", "phase5", "Starbucks", "scenarios_suitability",
     "Starbucks.auc_baseline"),
    ("pop_mae_model", "modeled", "residents per block", "phase4", "all", "models_population", "model.mae"),
    ("pop_mae_baseline_a", "modeled", "residents per block", "phase4", "all", "models_population",
     "baseline_a.mae"),
    ("pair_best_dunkin", "modeled", "score", "phase5", "Dunkin", "scenarios_optimize",
     "Dunkin.best_pair_access.unconstrained.score"),
    ("pair_naive_dunkin", "modeled", "score", "phase5", "Dunkin", "scenarios_optimize", "Dunkin.baselines.naive_top_two"),
    ("pair_best_starbucks", "modeled", "score", "phase5", "Starbucks", "scenarios_optimize",
     "Starbucks.best_pair_access.unconstrained.score"),
    ("pair_naive_starbucks", "modeled", "score", "phase5", "Starbucks", "scenarios_optimize",
     "Starbucks.baselines.naive_top_two"),
    ("pairs_enumerated", "modeled", "pairs per brand", "phase5", "all", "scenarios_optimize", "Dunkin.pairs_enumerated"),
    ("pick_top_runs_dunkin", "modeled", "runs of 180", "phase5", "Dunkin", "scenarios_optimize",
     "Dunkin.pick_is_top_in_runs"),
    ("pick_top_runs_starbucks", "modeled", "runs of 180", "phase5", "Starbucks", "scenarios_optimize",
     "Starbucks.pick_is_top_in_runs"),
    ("early_people_dunkin", "modeled", "residents", "phase5_hours_desk", "Dunkin", "scenarios_hours",
     "earlier_opening.Dunkin.best_earlier_opening.people"),
    ("early_new_store_people_dunkin", "modeled", "residents", "phase5_hours_desk", "Dunkin", "scenarios_hours",
     "earlier_opening.Dunkin.new_store_people_same_hour"),
    ("early_people_starbucks", "modeled", "residents", "phase5_hours_desk", "Starbucks", "scenarios_hours",
     "earlier_opening.Starbucks.best_earlier_opening.people"),
    ("early_new_store_people_starbucks", "modeled", "residents", "phase5_hours_desk", "Starbucks", "scenarios_hours",
     "earlier_opening.Starbucks.new_store_people_same_hour"),
    ("hours_parsed", "observed", "outlets", "phase5_hours_desk", "all", "scenarios_hours", "parsed"),
    ("hours_in_scope", "observed", "outlets", "phase5_hours_desk", "all", "scenarios_hours", "outlets"),
    ("longwood_0630_with", "modeled", "residents", "phase5_hours_desk", "Longwood", "scenarios_hours",
     "longwood_0630.with_institutional"),
    ("longwood_0630_without", "modeled", "residents", "phase5_hours_desk", "Longwood", "scenarios_hours",
     "longwood_0630.without_institutional"),
    ("corr_k", "modeled", "types", "phase5", "all", "scenarios_corridors", "k"),
    ("ft_spearman_ltwo", "modeled", "Spearman", "phase4", "all", "models_foot_traffic", "cv.model.spearman"),
    ("ft_spearman_ltwo_baseline", "modeled", "Spearman", "phase4", "all", "models_foot_traffic", "cv.baseline.spearman"),
    ("ft_spearman_boston", "modeled", "Spearman", "phase4", "Boston", "models_foot_traffic",
     "boston_test.model.spearman"),
    ("ft_locations", "observed", "count locations", "phase4", "all", "models_foot_traffic", "locations"),
    ("jobs_top_block_allston", "observed", "jobs", "phase5", "O-250250008071004", "scenarios_assemble",
     "Starbucks.jobs_concentration.set_aside.1.jobs"),
    ("sales_top_site_one_block_share", "observed", "share", "phase5", "all", "scenarios_assemble",
     "Starbucks.jobs_concentration.top_sales_site.largest_block_share"),
    ("sales_top_jobs_10min_starbucks", "observed", "jobs", "phase5", "Starbucks", "scenarios_assemble",
     "Starbucks.jobs_concentration.top_sales_site.jobs_10min"),
    ("growth_city_p10", "projected", "residents", "phase5_growth_2030", "all", "scenarios_growth", "city_added_p10"),
    ("growth_city_p50", "projected", "residents", "phase5_growth_2030", "all", "scenarios_growth", "city_added_p50"),
    ("growth_city_p90", "projected", "residents", "phase5_growth_2030", "all", "scenarios_growth", "city_added_p90"),
    ("corr_ari", "modeled", "ARI", "phase5", "all", "scenarios_corridors", "stability_ari_median"),
    # [D70] keep-rule margins: share of 4,000 paired resamples in which the model beats its baseline
    ("margin_match", "modeled", "share of resamples", "validation", "all", "models_matching_margin", "margin.higher"),
    ("margin_pop", "modeled", "share of resamples", "validation", "all", "models_population", "margin.higher"),
    ("margin_pop_neighborhoods", "modeled", "share of resamples", "validation", "all", "models_population",
     "margin_neighborhoods.higher"),
    ("margin_ft", "modeled", "share of resamples", "validation", "all", "models_foot_traffic", "margin.higher"),
    ("margin_cox_km", "modeled", "share of resamples", "validation", "all", "scenarios_survival", "margin.cox_vs_km.higher"),
    ("margin_rsf_cox", "modeled", "share of resamples", "validation", "all", "scenarios_survival", "margin.rsf_vs_cox.higher"),
    ("margin_suit_dunkin", "modeled", "share of resamples", "validation", "Dunkin", "scenarios_suitability",
     "Dunkin.margin.higher"),
    ("margin_suit_starbucks", "modeled", "share of resamples", "validation", "Starbucks", "scenarios_suitability",
     "Starbucks.margin.higher"),
    ("corr_stable_share", "modeled", "share of refits", "validation", "all", "scenarios_corridors", "stable_share"),
    ("match_test_f1_logistic_d70", "observed", "share", "validation", "all", "models_matching_margin", "f1_model"),
    ("match_test_f1_rule_d70", "observed", "share", "validation", "all", "models_matching_margin", "f1_rule"),
    # [D69] rankings with the flagged job blocks set aside
    ("sales_set_aside_spearman_dunkin", "projected", "Spearman", "phase5_sales", "Dunkin", "scenarios_strategy",
     "sales.Dunkin.spearman_p50"),
    ("sales_set_aside_spearman_starbucks", "projected", "Spearman", "phase5_sales", "Starbucks", "scenarios_strategy",
     "sales.Starbucks.spearman_p50"),
    ("sales_set_aside_top10_kept_dunkin", "projected", "of 10", "phase5_sales", "Dunkin", "scenarios_strategy",
     "sales.Dunkin.top10_kept"),
    ("sales_set_aside_top10_kept_starbucks", "projected", "of 10", "phase5_sales", "Starbucks", "scenarios_strategy",
     "sales.Starbucks.top10_kept"),
    ("sales_set_aside_top_rank_dunkin", "projected", "rank", "phase5_sales", "Dunkin", "scenarios_strategy",
     "sales.Dunkin.top_all_rank_set_aside"),
    ("sales_set_aside_top_rank_starbucks", "projected", "rank", "phase5_sales", "Starbucks", "scenarios_strategy",
     "sales.Starbucks.top_all_rank_set_aside"),
    ("pick_rank_set_aside_dunkin", "modeled", "rank", "phase5_base", "Dunkin", "scenarios_strategy",
     "Dunkin.base_pick_all_rank_set_aside"),
    ("pick_rank_set_aside_starbucks", "modeled", "rank", "phase5_base", "Starbucks", "scenarios_strategy",
     "Starbucks.base_pick_all_rank_set_aside"),
    ("d27_set_aside_best_2020_dunkin", "modeled", "runs of 90", "phase5_grid", "Dunkin", "scenarios_strategy",
     "d27_set_aside_best.Dunkin.runs_2020"),
    ("d27_set_aside_best_2020_starbucks", "modeled", "runs of 90", "phase5_grid", "Starbucks", "scenarios_strategy",
     "d27_set_aside_best.Starbucks.runs_2020"),
    ("d27_set_aside_robust_dunkin", "modeled", "corridors", "phase5_grid", "Dunkin", "scenarios_strategy",
     "d27_set_aside_robust.Dunkin"),
    ("pick_rank_d73_dunkin", "modeled", "rank", "phase5_base_d73", "Dunkin", "scenarios_strategy",
     "Dunkin.base_pick_all_rank_d73"),
    ("pick_rank_d73_starbucks", "modeled", "rank", "phase5_base_d73", "Starbucks", "scenarios_strategy",
     "Starbucks.base_pick_all_rank_d73"),
    ("pick_rank_d73_6_starbucks", "modeled", "rank", "phase5_base_d73", "Starbucks", "scenarios_strategy",
     "Starbucks.base_pick_all_rank_d73_6"),
    ("main_pick_rank_all_dunkin", "modeled", "rank", "phase5_base_d73", "Dunkin", "scenarios_strategy",
     "Dunkin.main_pick_rank_all"),
    ("main_pick_rank_all_starbucks", "modeled", "rank", "phase5_base_d73", "Starbucks", "scenarios_strategy",
     "Starbucks.main_pick_rank_all"),
    ("main_top_runs_dunkin", "modeled", "runs of 180", "phase5_grid_d73", "Dunkin", "scenarios_strategy",
     "readings.likely administrative set aside.Dunkin.top_in_runs"),
    ("main_top_runs_starbucks", "modeled", "runs of 180", "phase5_grid_d73", "Starbucks", "scenarios_strategy",
     "readings.likely administrative set aside.Starbucks.top_in_runs"),
    ("main_pair_gain_residents_dunkin", "modeled", "residents", "phase5_base_d73", "Dunkin", "scenarios_strategy",
     "readings.likely administrative set aside.Dunkin.pair.gain_residents"),
    ("main_pair_gain_residents_starbucks", "modeled", "residents", "phase5_base_d73", "Starbucks", "scenarios_strategy",
     "readings.likely administrative set aside.Starbucks.pair.gain_residents"),
    ("d73_top_sales_rank_starbucks", "projected", "rank", "phase5_sales_d73", "Starbucks", "scenarios_strategy",
     "readings.likely administrative set aside.sales.Starbucks.top_all_rank_set_aside"),
    ("d73_top_sales_rank_dunkin", "projected", "rank", "phase5_sales_d73", "Dunkin", "scenarios_strategy",
     "readings.likely administrative set aside.sales.Dunkin.top_all_rank_set_aside"),
    ("strategy_one_block_runs_2020", "modeled", "runs of 18", "phase5_grid_per_alpha", "Dunkin", "scenarios_strategy",
     "single_block_check.0.runs_2020_without"),
    ("strategy_one_block_pairs_left", "modeled", "corridor-strategy pairs", "phase5_grid_per_alpha", "all",
     "scenarios_strategy", "single_block_check.0.robust_pairs_without"),
    ("strategy_one_block_jobs", "observed", "jobs", "phase5_grid_per_alpha", "Dunkin", "scenarios_strategy",
     "single_block_check.0.block_jobs"),
    ("d27_set_aside_robust_starbucks", "modeled", "corridors", "phase5_grid", "Starbucks", "scenarios_strategy",
     "d27_set_aside_robust.Starbucks"),
]  # fmt: skip


def register(con, run_id: str) -> dict:
    from coffee.governance import add_metric

    n = 0
    for mid, label, unit, scen, uni, sql in SQL:
        v = con.execute(sql).fetchall()[0][0]
        add_metric(con, mid, None if v is None else float(v), run_id=run_id, label=label, unit=unit,
                   scenario=scen, universe=uni, query=" ".join(sql.split()))  # fmt: skip
        n += 1
    for t in TABLES:
        sql = f"SELECT COUNT(*) FROM {t}"
        add_metric(con, f"rows_{t}", float(con.execute(sql).fetchall()[0][0]), run_id=run_id, label="observed",
                   unit="rows", scenario="phase6_export", universe=t, query=sql)  # fmt: skip
        n += 1
    for b in ("Dunkin", "Starbucks"):
        for col, mid, unit, label in (
            ("new_residents_10min_modeled", "pick_new_residents", "residents", "modeled"),
            ("new_jobs_10min_modeled", "pick_new_jobs", "jobs", "modeled"),
            ("neither_residents_modeled", "pick_neither_residents", "residents", "modeled"),
            ("net_sales_p10_projected", "pick_sales_p10", "USD a year" if b == "Starbucks" else "index", "projected"),
            ("net_sales_p50_projected", "pick_sales_p50", "USD a year" if b == "Starbucks" else "index", "projected"),
            ("net_sales_p90_projected", "pick_sales_p90", "USD a year" if b == "Starbucks" else "index", "projected"),
        ):  # fmt: skip
            sql = PICK_SQL.format(col=col, b=b)
            v = con.execute(sql).fetchall()[0][0]
            add_metric(con, f"{mid}_{b.lower()}", None if v is None else float(v), run_id=run_id, label=label,
                       unit=unit, scenario="phase5_base", universe=b, query=" ".join(sql.split()))  # fmt: skip
            n += 1
    # [D73] the main reading's pick (likely administrative job blocks set aside)
    for b in ("Dunkin", "Starbucks"):
        unit = "USD a year" if b == "Starbucks" else "index"
        for col, mid, u, label in (
            ("new_residents_10min_modeled", "main_new_residents", "residents", "modeled"),
            ("new_jobs_10min_modeled", "main_new_jobs", "jobs", "modeled"),
            ("neither_residents_modeled", "main_neither_residents", "residents", "modeled"),
            ("net_sales_p10_d73", "main_sales_p10", unit, "projected"),
            ("net_sales_p50_d73", "main_sales_p50", unit, "projected"),
            ("net_sales_p90_d73", "main_sales_p90", unit, "projected"),
        ):  # fmt: skip
            sql = MAIN_SQL.format(col=col, b=b)
            rows = con.execute(sql).fetchall()
            v = rows[0][0] if rows else None
            add_metric(con, f"{mid}_{b.lower()}", None if v is None else float(v), run_id=run_id, label=label,
                       unit=u, scenario="phase5_base_d73", universe=b, query=" ".join(sql.split()))  # fmt: skip
            n += 1
        sname, st = latest_log("scenarios_strategy")
        rev = st["readings"]["likely administrative set aside"][b]["reversal_single_changes"]
        add_metric(con, f"main_reversal_changes_{b.lower()}", float(len(rev)), run_id=run_id, label="modeled",
                   unit="single setting changes", scenario="phase5_grid_d73", universe=b,
                   query=f"run log reports/runs/{sname}: len(readings.likely administrative set aside.{b}.reversal_single_changes)")  # fmt: skip
        n += 1
    # the pair comparison in residents (union of 2020 residents newly within 10 minutes)
    for b in ("Dunkin", "Starbucks"):
        _, opt = latest_log("scenarios_optimize")
        best = opt[b]["best_pair_access"]["unconstrained"]["pair"]
        naive = con.execute(f"""SELECT candidate_id FROM cand_rank WHERE brand = '{b}'
                                ORDER BY score_a50 DESC LIMIT 2""").df()["candidate_id"].tolist()  # fmt: skip
        for tag, pair in (("best", best), ("naive", naive)):
            sql = f"""SELECT SUM(m.pop) FROM mart_origin_access m WHERE m.point_id IN (
                        SELECT origin_id FROM cand_catchment WHERE total_s <= 600
                          AND candidate_id IN ('{pair[0]}', '{pair[1]}'))
                        AND NOT (coalesce(m.t_{b.lower()}_primary_set, 1e18) <= 600)"""
            v = con.execute(sql).fetchall()[0][0]
            add_metric(con, f"pair_{tag}_residents_{b.lower()}", float(v or 0), run_id=run_id, label="modeled",
                       unit="residents", scenario="phase5_base", universe=b, query=" ".join(sql.split()))  # fmt: skip
            n += 1
    for b in ("dunkin", "starbucks"):
        v = con.execute(f"""SELECT MAX(value) FILTER (WHERE metric_id = 'pair_best_residents_{b}')
                                 - MAX(value) FILTER (WHERE metric_id = 'pair_naive_residents_{b}')
                            FROM report_metric WHERE run_id = ?""", [run_id]).fetchall()[0][0]  # fmt: skip
        add_metric(con, f"pair_gain_residents_{b}", float(v), run_id=run_id, label="modeled", unit="residents",
                   scenario="phase5_base", universe=b,
                   query="pair_best_residents minus pair_naive_residents (same run)")  # fmt: skip
        n += 1
    for mid, label, unit, scen, uni, step, key in LOGS:
        name, d = latest_log(step)
        v = _dig(d, key)
        add_metric(con, mid, None if v is None else float(v), run_id=run_id, label=label, unit=unit,
                   scenario=scen, universe=uni, query=f"run log reports/runs/{name}: {key}")  # fmt: skip
        n += 1
    # counts that the documents would otherwise spell out in words
    oname, opt = latest_log("scenarios_optimize")
    aname, asm = latest_log("scenarios_assemble")
    for b in ("Dunkin", "Starbucks"):
        add_metric(con, f"reversal_changes_{b.lower()}", float(len(opt[b]["reversal_single_changes"])),
                   run_id=run_id, label="modeled", unit="single setting changes", scenario="phase5_grid", universe=b,
                   query=f"run log reports/runs/{oname}: len({b}.reversal_single_changes)")  # fmt: skip
        sa = asm[b]["jobs_concentration"]["set_aside"]
        add_metric(con, f"jobs_set_aside_pick_changes_{b.lower()}", float(sum(x["pick_changes"] for x in sa)),
                   run_id=run_id, label="modeled", unit=f"of {len(sa)} blocks", scenario="phase5_diagnostic",
                   universe=b, query=f"run log reports/runs/{aname}: sum({b}.jobs_concentration.set_aside.pick_changes)")  # fmt: skip
        n += 2
    # the top projected-sales site (both brands share the candidate set)
    for b in ("Dunkin", "Starbucks"):
        for q in ("p10", "p50", "p90"):
            sql = f"""SELECT net_{q} FROM proj_sales WHERE brand = '{b}' ORDER BY net_p50 DESC LIMIT 1"""
            v = con.execute(sql).fetchall()[0][0]
            add_metric(con, f"sales_top_{q}_{b.lower()}", float(v), run_id=run_id, label="projected",
                       unit="USD a year" if b == "Starbucks" else "index", scenario="phase5_sales",
                       universe=b, query=" ".join(sql.split()))  # fmt: skip
            n += 1
    # [D76] BU West's best Starbucks site, the top projected-sales site before the sales correction: its rank
    # under the main job reading
    sql = """WITH m AS (SELECT candidate_id, rank() OVER (ORDER BY net_p50 DESC) AS rk FROM proj_sales_d73
                        WHERE brand = 'Starbucks'),
                  a AS (SELECT p.candidate_id FROM proj_sales p JOIN cand_rank r ON r.candidate_id = p.candidate_id
                        AND r.brand = p.brand WHERE p.brand = 'Starbucks' AND r.corridor_id = 'Harry Agganis Way #1'
                        ORDER BY p.net_p50 DESC LIMIT 1)
             SELECT m.rk FROM m JOIN a USING (candidate_id)"""  # fmt: skip
    v = con.execute(sql).fetchall()
    if v:
        add_metric(con, "bu_west_sales_rank_d73_starbucks", float(v[0][0]), run_id=run_id, label="projected",
                   unit="rank of 200", scenario="phase5_sales_d73", universe="Starbucks", query=" ".join(sql.split()))  # fmt: skip
        n += 1
    return {"metrics_registered": n}


def latest_values(con) -> dict[str, dict]:
    """The newest row per metric ID (scenario, geography and universe kept with it)."""
    df = con.execute("""SELECT * FROM report_metric
                        QUALIFY row_number() OVER (PARTITION BY metric_id ORDER BY run_id DESC) = 1""").df()
    return {r["metric_id"]: r for r in df.to_dict("records")}
