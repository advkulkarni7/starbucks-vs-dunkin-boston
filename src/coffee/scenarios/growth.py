"""Phase 5E: growth projection from the Article 80 pipeline [D10, D51, D65].

Every number here is **projected** from the stated scenario inputs below, never estimated.
Projects (S31, BPDA Article 80) by status: permitted or under construction, board approved, and
filed (under review or letter of intent). Delivery shares by the 2030 horizon are scenario inputs
(uniform ranges, 10,000 draws). People per unit come from the population model's own factor:
ACS household size times occupancy for the project's block group (B25010, B25002; the same factors
baseline A uses), else the city median. A project with no residential-unit count is unknown: it is
left out and counted, never read as zero. Each project joins the origin point nearest to it.
Completed projects are assumed to be in the modeled current residents already (FY26 assessor
units) and are not added again; they serve as the desk check of the housing change for corridors
that are robust only under modeled current residents (D31, D65). Decided by the automated process, not
human-reviewed (D51).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from coffee import ROOT, SEED

HORIZON = 2030
DRAWS = 10_000
STATUS = {  # Article 80 status -> pipeline group
    "Permitted / Under Construction": "under_construction",
    "Board Approved": "approved",
    "Under Review": "filed",
    "Letter of Intent": "filed",
}
SHARES = {"under_construction": (0.8, 1.0), "approved": (0.3, 0.7), "filed": (0.05, 0.3)}
GROUPS = tuple(SHARES)
NEAR = 10  # corridors per brand shown, closest to the robust bar
COMPLETED_SINCE = (
    "2018-01-01"  # board approval on or after this date: likely delivered after April 2020
)


def projects(con) -> pd.DataFrame:
    from coffee.governance import latest_accepted

    row = latest_accepted(con, "S31", "article80")
    if row is None:
        raise RuntimeError(
            "S31 (Article 80) is not loaded: growth is dropped under its stop rule (D63)"
        )
    path = (ROOT / row["path"]).as_posix()
    p = con.execute(f"""
        SELECT project_id::VARCHAR AS project_id, project_status, total_residential_units AS units,
               last_board_approved_date AS approved, longitude, latitude,
               ST_X(ST_Transform(ST_Point(longitude, latitude), 'EPSG:4326', 'EPSG:26986')) AS x,
               ST_Y(ST_Transform(ST_Point(longitude, latitude), 'EPSG:4326', 'EPSG:26986')) AS y
        FROM ST_Read('{path}', allowed_drivers = ['GeoJSONSeq'])
        WHERE longitude IS NOT NULL AND latitude IS NOT NULL""").df()
    n = con.execute(
        f"SELECT COUNT(*) FROM ST_Read('{path}', allowed_drivers = ['GeoJSONSeq'])"
    ).fetchall()[0][0]
    if row.get("rows") is not None and int(n) != int(row["rows"]):
        raise RuntimeError(f"S31 read {n} features, manifest says {row['rows']}")
    return p


def people_per_unit(con) -> pd.Series:
    from coffee.governance import latest_accepted

    out = {}
    for name, cols in (("b25010", ("B25010_E001",)), ("b25002", ("B25002_E001", "B25002_E002"))):
        row = latest_accepted(con, "S19", f"acsdt5y2024-{name}")
        sel = ", ".join(cols)
        df = con.execute(f"""SELECT GEO_ID, {sel} FROM read_csv('{(ROOT / row["path"]).as_posix()}',
                                 delim = '|', header = true, all_varchar = true)
                             WHERE GEO_ID LIKE '1500000US25025%'""").df()  # fmt: skip
        df["bg"] = df["GEO_ID"].str[-12:]
        for c in cols:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            df[c] = df[c].where(df[c] >= 0)  # ACS negative sentinels are missing
        out[name] = df.set_index("bg")
    hh = out["b25010"]["B25010_E001"]
    occ = out["b25002"]["B25002_E002"] / out["b25002"]["B25002_E001"].replace(0, np.nan)
    return (hh * occ.reindex(hh.index)).dropna()


def run(con, run_id: str) -> dict:
    p = projects(con)
    o = con.execute("""SELECT p.point_id, p.ref_id AS geoid20, p.x, p.y FROM net_point p
                       WHERE p.kind IN ('origin', 'origin_extra')""").df()
    t = cKDTree(o[["x", "y"]].to_numpy())
    dist, idx = t.query(p[["x", "y"]].to_numpy())
    p["origin_id"] = o["point_id"].to_numpy()[idx]
    p["bg"] = o["geoid20"].str[:12].to_numpy()[idx]
    p["join_m"] = dist
    ppu = people_per_unit(con)
    p["ppu"] = p["bg"].map(ppu).fillna(float(ppu.median()))
    p["group"] = p["project_status"].map(STATUS)
    pipe = p[p["group"].notna()].copy()
    unknown_units = int(pipe["units"].isna().sum())
    pipe = pipe[pipe["units"].notna()]
    pipe["people"] = pipe["units"] * pipe["ppu"]
    # per origin and group: people if fully delivered
    A = pipe.pivot_table(index="origin_id", columns="group", values="people", aggfunc="sum").reindex(
        columns=list(GROUPS), fill_value=0.0).fillna(0.0)  # fmt: skip
    rng = np.random.default_rng(SEED)
    S = np.vstack([rng.uniform(*SHARES[g], DRAWS) for g in GROUPS])  # groups x draws
    add = A.to_numpy() @ S  # origins x draws
    blk = pd.DataFrame({"origin_id": A.index, "horizon": HORIZON, "scenario": "article80_pipeline",
                        "added_p10": np.percentile(add, 10, axis=1), "added_p50": np.percentile(add, 50, axis=1),
                        "added_p90": np.percentile(add, 90, axis=1), "label": "projected"})  # fmt: skip
    con.register("_g", blk)
    con.execute("CREATE OR REPLACE TABLE proj_growth AS SELECT * FROM _g")
    con.unregister("_g")
    # finalists: new reach of modeled current residents now and in 2030
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    if "pop_now" not in mart:
        mart["pop_now"] = mart["pop"]
    catch = con.execute(
        "SELECT candidate_id, origin_id FROM cand_catchment WHERE total_s <= 600"
    ).df()
    rk = con.execute("SELECT candidate_id, brand, corridor_id, score_a50 FROM cand_rank").df()
    have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    # [D77] the ten corridors closest to the robust bar under every job reading (D73 main), each
    # represented by its best site under that reading; before the strategy step, every block counted
    if {"opt_robust_readings", "diag_rank_set_aside"} <= have:
        from coffee.scenarios.strategy import READINGS

        robust = con.execute("SELECT brand, corridor_id, runs_2020, runs_modeled, jobs FROM opt_robust_readings").df()
        sc = con.execute("SELECT * FROM diag_rank_set_aside").df()
        sites = pd.concat([sc[["brand", "candidate_id", "corridor_id", f"score_{t}"]]
                           .rename(columns={f"score_{t}": "score"}).assign(jobs=n) for n, t in READINGS.items()],
                          ignore_index=True)  # fmt: skip
    else:
        robust = con.execute("SELECT brand, corridor_id, runs_2020, runs_modeled FROM opt_robust").df()
        robust["jobs"] = "all blocks"
        sites = rk.rename(columns={"score_a50": "score"}).assign(jobs="all blocks")
    best = sites.sort_values("score", ascending=False).groupby(["jobs", "brand", "corridor_id"]).head(1)
    best = best.merge(robust, on=["jobs", "brand", "corridor_id"])
    # the corridors closest to the robust bar (D27): the ten with the most top-three runs per brand
    # (every robust corridor would be among them), so growth is shown even when none is robust (D66)
    best["total_runs"] = best["runs_2020"] + best["runs_modeled"]
    best = (best.sort_values(["total_runs", "corridor_id"], ascending=[False, True])
            .groupby(["jobs", "brand"]).head(NEAR))  # fmt: skip
    completed = p[(p["project_status"] == "Construction Complete") & p["units"].notna()
                  & (pd.to_datetime(p["approved"]) >= COMPLETED_SINCE)]  # fmt: skip
    comp_units = completed.groupby("origin_id")["units"].sum()
    Ai = A.reindex(mart.index, fill_value=0.0)
    rows = []
    for x in best.itertuples():
        orig = catch.loc[catch["candidate_id"] == x.candidate_id, "origin_id"]
        served = mart.loc[orig, f"t_{x.brand.lower()}_primary_set"] <= 600
        new = orig[~served.to_numpy()]
        now = float(mart.loc[new, "pop_now"].sum())
        g = Ai.loc[new].sum().to_numpy() @ S
        rows.append({"brand": x.brand, "jobs": x.jobs, "corridor_id": x.corridor_id, "candidate_id": x.candidate_id,
                     "new_residents_now_modeled": now, "growth_p10": float(np.percentile(g, 10)),
                     "growth_p50": float(np.percentile(g, 50)), "growth_p90": float(np.percentile(g, 90)),
                     "completed_units_since_2018": float(comp_units.reindex(new).fillna(0).sum()),
                     "runs_2020": int(x.runs_2020), "runs_modeled": int(x.runs_modeled)})  # fmt: skip
    fin = pd.DataFrame(rows)
    fin["future_p50"] = fin["new_residents_now_modeled"] + fin["growth_p50"]
    for _key, m in fin.groupby(["brand", "jobs"]).groups.items():
        m = fin.index.isin(m)
        fin.loc[m, "rank_now"] = fin.loc[m, "new_residents_now_modeled"].rank(
            ascending=False, method="min"
        )
        fin.loc[m, "rank_2030"] = fin.loc[m, "future_p50"].rank(ascending=False, method="min")
    fin["case"] = np.where(fin["rank_2030"] < fin["rank_now"], "strengthens",
                           np.where(fin["rank_2030"] > fin["rank_now"], "weakens", "holds"))  # fmt: skip
    fin["housing_change_confirmed"] = fin["completed_units_since_2018"] > 0
    fin["label"] = "projected"
    con.register("_c", fin)
    con.execute("CREATE OR REPLACE TABLE proj_growth_corridor AS SELECT * FROM _c")
    con.unregister("_c")
    # the report follows the main reading (D73) when the readings exist
    main = fin[fin["jobs"] == "likely administrative set aside"]
    fin_report = main if len(main) else fin
    res = {"projects": int(len(p)), "pipeline_projects": int(p["group"].notna().sum()),
           "pipeline_units_known": float(pipe["units"].sum()), "units_unknown_projects": unknown_units,
           "by_group": pipe.groupby("group")["units"].sum().to_dict(),
           "completed_since_2018": int(len(completed)),
           "join_m_p95": float(np.percentile(p["join_m"], 95)),
           "city_added_p10": float(np.percentile(add.sum(axis=0), 10)),
           "city_added_p50": float(np.percentile(add.sum(axis=0), 50)),
           "city_added_p90": float(np.percentile(add.sum(axis=0), 90)),
           "corridors": int(len(fin_report)), "cases": fin_report["case"].value_counts().to_dict()}  # fmt: skip
    from coffee.scenarios.cards import growth_report

    growth_report(res, fin_report, run_id)
    return res
