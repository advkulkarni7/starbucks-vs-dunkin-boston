"""Phase 5B: the survival model (store success) [D07, D20, D21, D26, D34, D39].

Data: fact_store_history, the joined reading (the lower closure count), lives with an observed
opening (first seen 2008 or later) and a point. Time runs from opening; the event is a real
closure (time = closed_after, the last inspection, the conservative bound); relocations,
contradicted closures and open stores are censored.
Features as of the opening year [D20]: jobs within a 10-minute walk from that year's LODES (S17,
2008-2024); other coffee-first stores and same-category stores open within 400 m on the opening
date (from fact_store_history). Static, labeled "static": network betweenness and intersection
density at the nearest edge, straight-line distance to the nearest rapid-transit entrance and to
downtown. Brand flags.
Models [D26]: Kaplan-Meier by category (baseline); Cox (interpretable, proportional-hazards check);
random survival forest, kept only if it beats Cox. Validation: spatial folds by neighborhood,
C-index, integrated Brier score (1-5 years), 5-year calibration. Keep: C-index >= 0.60 and beats
Kaplan-Meier; otherwise descriptive Kaplan-Meier curves only.
Output: 3- and 5-year survival per candidate and brand, **modeled**.
"""

from __future__ import annotations

import gzip
import io

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from coffee import ROOT, SEED
from coffee.network import route as r

FEATURES = ["is_dunkin", "is_starbucks", "jobs_10min", "competitors_400m", "same_category_400m",
            "betweenness_static", "intersections_static", "rapid_m_static", "downtown_m_static"]  # fmt: skip
YEAR_S = 365.25 * 86400


def lodes_by_year(con) -> pd.DataFrame:
    rows = con.execute("""SELECT label, path FROM source_manifest
                          WHERE source_id = 'S17' AND status = 'accepted'""").fetchall()
    out = []
    for label, path in rows:
        year = int(label.split("_")[1])
        with gzip.open(ROOT / path, "rt") as f:
            df = pd.read_csv(
                io.StringIO(f.read()), usecols=["w_geocode", "C000"], dtype={"w_geocode": str}
            )
        df["year"] = year
        out.append(df.rename(columns={"w_geocode": "geoid20", "C000": "jobs"}))
    return pd.concat(out, ignore_index=True)


def _xy(con, lon, lat) -> np.ndarray:
    df = pd.DataFrame({"lon": np.asarray(lon, float), "lat": np.asarray(lat, float)})
    con.register("_ll", df)
    out = con.execute("""SELECT ST_X(g), ST_Y(g) FROM (SELECT ST_Transform(ST_Point(lon, lat),
                         'EPSG:4326', 'EPSG:26986') AS g FROM _ll)""").fetchnumpy()  # fmt: skip
    con.unregister("_ll")
    return np.column_stack(list(out.values()))


def jobs_within(con, nw: r.Network, xy: np.ndarray, years: np.ndarray, lodes: pd.DataFrame,
                limit: float = 600.0) -> np.ndarray:  # fmt: skip
    """Jobs (the given LODES year) at blocks whose internal point is within a 10-minute walk."""
    pts = con.execute("""SELECT point_id, ref_id AS geoid20, segment, t, component, connector_m
                         FROM net_point WHERE kind = 'origin' AND snap_status <> 'quarantined'""").df()
    s = nw.snap(xy)
    m = nw.matrix([{"segment": pts["segment"].to_numpy(), "t": pts["t"].to_numpy(),
                    "component": pts["component"].to_numpy()},
                   {"segment": s["segment"], "t": s["t"], "component": s["component"]}], 80.0)  # fmt: skip
    on = np.arange(nw.n, nw.n + len(pts))
    sn = np.arange(on[-1] + 1, on[-1] + 1 + len(xy))
    piv = lodes.pivot_table(index="geoid20", columns="year", values="jobs", aggfunc="sum").fillna(0)
    jobs = piv.reindex(pts["geoid20"]).fillna(0)
    out = np.zeros(len(xy))
    rt = m.T.tocsr()
    sp = 80.0 / 60
    for k in range(0, len(sn), 50):
        d = np.atleast_2d(dijkstra(rt, directed=True, indices=sn[k : k + 50], limit=limit))[:, on]
        d = d + pts["connector_m"].to_numpy()[None, :] / sp
        for row in range(d.shape[0]):
            i = k + row
            y = int(np.clip(years[i], piv.columns.min(), piv.columns.max()))
            out[i] = jobs[y].to_numpy()[d[row] <= limit].sum()
    return out


def statics(con, nw: r.Network, xy: np.ndarray) -> pd.DataFrame:
    s = nw.snap(xy)
    f = con.execute("""SELECT betweenness_800m_sampled AS b, intersections_per_km2_400m AS i
                       FROM net_edge_feature ORDER BY edge_id""").df()
    ent = con.execute("SELECT x, y FROM transit_entrance").df()
    downtown = _xy(con, [-71.0605], [42.3555])[0]
    return pd.DataFrame({
        "betweenness_static": f["b"].to_numpy()[s["segment"]],
        "intersections_static": f["i"].to_numpy()[s["segment"]],
        "rapid_m_static": cKDTree(ent[["x", "y"]].to_numpy()).query(xy)[0],
        "downtown_m_static": np.hypot(*(xy - downtown).T),
    })  # fmt: skip


def dataset(con, nw: r.Network, lodes: pd.DataFrame) -> pd.DataFrame:
    h = con.execute("""SELECT * FROM fact_store_history WHERE reading = 'joined'""").df()
    h = h.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    h["opened"] = pd.to_datetime(h["opened"])
    snap = pd.to_datetime(
        con.execute("SELECT MAX(result_at) FROM stg_inspection").fetchall()[0][0]
    ).tz_localize(None)
    end_open = pd.to_datetime(h["last_evidence"]).where(
        h["event"].isin(["closed", "relocated"]), snap
    )
    xy = _xy(con, h["lon"], h["lat"])
    tree = cKDTree(xy)
    comp, same = [], []
    for i, nb in enumerate(tree.query_ball_point(xy, 400)):
        t0 = h.loc[i, "opened"]
        nb = [j for j in nb if j != i and h.loc[j, "opened"] <= t0 <= end_open[j]]
        comp.append(len(nb))
        same.append(sum(h.loc[j, "category"] == h.loc[i, "category"] for j in nb))
    h["competitors_400m"], h["same_category_400m"] = comp, same
    h["jobs_10min"] = jobs_within(con, nw, xy, h["opened"].dt.year.to_numpy(), lodes)
    h = pd.concat([h, statics(con, nw, xy)], axis=1)
    h["is_dunkin"] = (h["category"] == "Dunkin").astype(int)
    h["is_starbucks"] = (h["category"] == "Starbucks").astype(int)
    h["event_flag"] = (h["event"] == "closed").astype(bool)
    end = pd.to_datetime(h["closed_after"]).where(h["event"] == "closed", end_open)
    h["years"] = ((end - h["opened"]).dt.days / 365.25).clip(lower=1 / 365.25)
    con.register("_xy", pd.DataFrame({"i": range(len(xy)), "x": xy[:, 0], "y": xy[:, 1]}))
    hood = con.execute("""SELECT x.i, n.neighborhood FROM _xy x
                          LEFT JOIN geo_neighborhood n ON ST_Within(ST_Point(x.x, x.y), n.geom)
                          ORDER BY x.i""").df()
    con.unregister("_xy")
    h["neighborhood"] = hood["neighborhood"].fillna("(outside)").to_numpy()
    return h


def run(con, run_id: str) -> dict:
    from lifelines import CoxPHFitter, KaplanMeierFitter
    from lifelines.statistics import proportional_hazard_test
    from lifelines.utils import concordance_index
    from sklearn.model_selection import GroupKFold
    from sksurv.ensemble import RandomSurvivalForest
    from sksurv.metrics import integrated_brier_score
    from sksurv.util import Surv

    nw = r.load(con)
    lodes = lodes_by_year(con)
    h = dataset(con, nw, lodes)
    obs = h[h["opening_observed"]].reset_index(drop=True)
    res = {"lives": int(len(h)), "observed_openings": int(len(obs)),
           "events": int(obs["event_flag"].sum())}  # fmt: skip
    if res["events"] < 50:
        res.update(keep=False, reason="fewer than 50 real closures (D34, D39): descriptive only")
        return _finish(con, res, obs, None, run_id)
    X = obs[FEATURES].astype(float)
    X = (X - X.mean()) / X.std().replace(0, 1)
    T, E = obs["years"].to_numpy(), obs["event_flag"].to_numpy()
    groups = obs["neighborhood"].to_numpy()
    risk = {"km": np.zeros(len(obs)), "cox": np.zeros(len(obs)), "rsf": np.zeros(len(obs))}
    s5 = {"km": np.zeros(len(obs)), "cox": np.zeros(len(obs)), "rsf": np.zeros(len(obs))}
    times = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    surv = {k: np.zeros((len(obs), len(times))) for k in risk}
    for tr, te in GroupKFold(n_splits=5).split(X, T, groups):
        for cat in obs["category"].unique():
            km = KaplanMeierFitter().fit(T[tr][obs["category"].to_numpy()[tr] == cat],
                                         E[tr][obs["category"].to_numpy()[tr] == cat])  # fmt: skip
            idx = te[obs["category"].to_numpy()[te] == cat]
            sf = km.survival_function_at_times(times).to_numpy()
            surv["km"][idx] = sf
            s5["km"][idx] = sf[-1]
            risk["km"][idx] = 1 - sf[-1]
        df = X.iloc[tr].assign(T=T[tr], E=E[tr])
        cox = CoxPHFitter(penalizer=0.1).fit(df, "T", "E")
        risk["cox"][te] = cox.predict_partial_hazard(X.iloc[te]).to_numpy()
        sfc = cox.predict_survival_function(X.iloc[te], times=times).T.to_numpy()
        surv["cox"][te], s5["cox"][te] = sfc, sfc[:, -1]
        rsf = RandomSurvivalForest(
            n_estimators=300, min_samples_leaf=10, random_state=SEED, n_jobs=1
        )
        rsf.fit(X.iloc[tr].to_numpy(), Surv.from_arrays(E[tr], T[tr]))
        risk["rsf"][te] = rsf.predict(X.iloc[te].to_numpy())
        fn = rsf.predict_survival_function(X.iloc[te].to_numpy())
        sfr = np.array([[f(min(t, f.x.max())) for t in times] for f in fn])
        surv["rsf"][te], s5["rsf"][te] = sfr, sfr[:, -1]
    y = Surv.from_arrays(E, T)
    tmax = min(5.0, T[E].max() * 0.99) if E.any() else 5.0
    tt = times[times <= tmax] if (times <= tmax).any() else times[:1]
    scores = {}
    for k in risk:
        cidx = concordance_index(T, -risk[k], E)
        try:
            ibs = (
                float(integrated_brier_score(y, y, surv[k][:, : len(tt)], tt))
                if len(tt) > 1
                else None
            )
        except Exception:
            ibs = None
        km_all = KaplanMeierFitter().fit(T, E).survival_function_at_times([5.0]).iloc[0]
        scores[k] = {"c_index": float(cidx), "ibs": ibs, "mean_s5_predicted": float(s5[k].mean()),
                     "km_s5_observed": float(km_all)}  # fmt: skip
    res["scores"] = scores
    # [D70] the margin: paired bootstrap of the stores with observed openings
    from coffee import margin as mg

    def cmp(a, b):
        def f(idx):
            if not E[idx].any():
                return None, None
            return (concordance_index(T[idx], -risk[a][idx], E[idx]),
                    concordance_index(T[idx], -risk[b][idx], E[idx]))  # fmt: skip

        return f

    res["margin"] = {"cox_vs_km": mg.paired_share(cmp("cox", "km"), len(obs)),
                     "rsf_vs_cox": mg.paired_share(cmp("rsf", "cox"), len(obs))}  # fmt: skip
    cox_point = (
        scores["cox"]["c_index"] >= 0.60 and scores["cox"]["c_index"] > scores["km"]["c_index"]
    )
    res["status_cox"] = mg.status(bool(cox_point), res["margin"]["cox_vs_km"]["higher"])
    rsf_point = res["status_cox"] == "kept" and scores["rsf"]["c_index"] > scores["cox"]["c_index"]
    res["status_rsf"] = mg.status(bool(rsf_point), res["margin"]["rsf_vs_cox"]["higher"])
    cox_keep = res["status_cox"] == "kept"
    rsf_keep = cox_keep and res["status_rsf"] == "kept"
    res["keep_cox"], res["keep_rsf"] = bool(cox_keep), bool(rsf_keep)
    full = X.assign(T=T, E=E)
    cox = CoxPHFitter(penalizer=0.1).fit(full, "T", "E")
    try:
        ph = proportional_hazard_test(cox, full, time_transform="rank")
        res["ph_test_min_p"] = float(ph.summary["p"].min())
    except Exception as exc:
        res["ph_test_min_p"] = repr(exc)
    res["cox_hazard_ratios"] = {k: float(v) for k, v in np.exp(cox.params_).items()}
    model = None
    if rsf_keep:
        model = ("rsf", RandomSurvivalForest(n_estimators=300, min_samples_leaf=10,
                                              random_state=SEED, n_jobs=1).fit(
                                                  X.to_numpy(), Surv.from_arrays(E, T)))  # fmt: skip
    elif res["status_cox"] in ("kept", "tied"):  # a tied Cox model is scored as context only [D70]
        model = ("cox", cox)
    res["keep"] = bool(cox_keep)
    stats = (obs[FEATURES].astype(float).mean(), obs[FEATURES].astype(float).std().replace(0, 1))
    return _finish(con, res, obs, model, run_id, stats, nw)


def _finish(con, res, obs, model, run_id, stats=None, nw=None) -> dict:
    from lifelines import KaplanMeierFitter

    km = {}
    for cat, g in obs.groupby("category"):
        f = KaplanMeierFitter().fit(g["years"], g["event_flag"])
        km[cat] = {f"s{y}": float(f.survival_function_at_times([y]).iloc[0]) for y in (1, 3, 5)}
    res["km_by_category"] = km
    if model is not None:
        c = con.execute("SELECT candidate_id, fx AS x, fy AS y FROM cand_point").df()
        xy = c[["x", "y"]].to_numpy()
        f = statics(con, nw, xy)
        jobs = (
            con.execute("""SELECT k.candidate_id, SUM(m.jobs) AS j FROM cand_catchment k
                              JOIN mart_origin_access m ON m.point_id = k.origin_id
                              WHERE k.total_s <= 600 GROUP BY 1""")
            .df()
            .set_index("candidate_id")["j"]
        )
        f["jobs_10min"] = c["candidate_id"].map(jobs).fillna(0).to_numpy()
        stores = con.execute("""SELECT x, y, brand FROM net_point WHERE kind = 'door'
                                UNION ALL SELECT x, y, NULL FROM net_point WHERE kind = 'competitor'""").df()
        t = cKDTree(stores[["x", "y"]].to_numpy())
        rows = []
        for b in ("Dunkin", "Starbucks"):
            nb = t.query_ball_point(xy, 400)
            g = f.copy()
            g["competitors_400m"] = [len(i) for i in nb]
            g["same_category_400m"] = [int((stores["brand"].to_numpy()[i] == b).sum()) for i in nb]
            g["is_dunkin"], g["is_starbucks"] = int(b == "Dunkin"), int(b == "Starbucks")
            Z = (g[FEATURES].astype(float) - stats[0]) / stats[1]
            if model[0] == "cox":
                sf = model[1].predict_survival_function(Z, times=[3.0, 5.0]).T.to_numpy()
            else:
                fn = model[1].predict_survival_function(Z.to_numpy())
                sf = np.array([[fx(min(3.0, fx.x.max())), fx(min(5.0, fx.x.max()))] for fx in fn])
            rows.append(pd.DataFrame({"candidate_id": c["candidate_id"], "brand": b,
                                      "s3_modeled": sf[:, 0], "s5_modeled": sf[:, 1],
                                      "model": model[0],
                                      "status": res.get("status_rsf" if model[0] == "rsf" else "status_cox")}))  # fmt: skip
        out = pd.concat(rows, ignore_index=True)
        con.register("_s", out)
        con.execute("CREATE OR REPLACE TABLE pred_survival AS SELECT * FROM _s")
        con.unregister("_s")
        res["candidates_scored"] = int(len(out))
    from coffee.scenarios.cards import survival_card

    survival_card(res, run_id)
    return res
