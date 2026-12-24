"""Phase 5C: the suitability model (where to open) [D08, D17, D25, D26, D32].

Positive-unlabeled learning (Elkan-Noto) with LightGBM, one model per brand. Labeled positives are
the brand's stores; every other frontage point is unlabeled, never negative. Features are the
environment only: jobs and 2020 residents within a 10-minute walk, distance to rapid transit and to
downtown, other coffee-first stores within 400 m, and the parcel's commercial or mixed-use status.
Excluded: same-brand distance or density (D08) and predicted foot traffic (D32). Income and renter
context are not loaded (ACS tables beyond B08301, B25002 and B25010), so they are left out.
Temporal holdout (D25): positives are the brand's stores open on 1 Jan 2016, features built as of
2016 (that year's LODES; other stores open then); the test asks whether stores opened from 2016 on
score high against the unlabeled frontage points. Baseline: rank by jobs plus residents within 10
minutes (D26). Keep: temporal AUC at least 0.60 and above the baseline's; otherwise the score is
context only. Output: suitability percentile per candidate and brand (**modeled**), with SHAP drivers.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from coffee import SEED
from coffee.network import route as r
from coffee.scenarios.survival import _xy, jobs_within, lodes_by_year, statics

FEATURES = ["jobs_10min", "residents_10min", "rapid_m_static", "downtown_m_static",
            "other_coffee_400m", "commercial_parcel"]  # fmt: skip
CUTOFF = pd.Timestamp("2016-01-01")


def residents_within(con, nw, xy, limit=600.0) -> np.ndarray:
    from scipy.sparse.csgraph import dijkstra

    pts = con.execute("""SELECT pop_w, segment, t, component, connector_m FROM net_point
                         WHERE kind IN ('origin', 'origin_extra') AND snap_status <> 'quarantined'""").df()
    s = nw.snap(xy)
    m = nw.matrix([{"segment": pts["segment"].to_numpy(), "t": pts["t"].to_numpy(),
                    "component": pts["component"].to_numpy()},
                   {"segment": s["segment"], "t": s["t"], "component": s["component"]}], 80.0)  # fmt: skip
    on = np.arange(nw.n, nw.n + len(pts))
    sn = np.arange(on[-1] + 1, on[-1] + 1 + len(xy))
    rt = m.T.tocsr()
    w = pts["pop_w"].fillna(0).to_numpy()
    oc = pts["connector_m"].to_numpy() / (80.0 / 60)
    out = np.zeros(len(xy))
    for k in range(0, len(sn), 50):
        d = (
            np.atleast_2d(dijkstra(rt, directed=True, indices=sn[k : k + 50], limit=limit))[:, on]
            + oc
        )
        out[k : k + d.shape[0]] = (d <= limit) @ w
    return out


def features(
    con, nw, xy, year: int, others_xy: np.ndarray, lodes, commercial: np.ndarray
) -> pd.DataFrame:
    f = statics(con, nw, xy)[["rapid_m_static", "downtown_m_static"]].copy()
    f["jobs_10min"] = jobs_within(con, nw, xy, np.full(len(xy), year), lodes)
    f["residents_10min"] = residents_within(con, nw, xy)
    t = cKDTree(others_xy) if len(others_xy) else None
    f["other_coffee_400m"] = [len(i) for i in t.query_ball_point(xy, 400)] if t else 0
    f["commercial_parcel"] = commercial.astype(float)
    return f[FEATURES]


def _pu(X, labeled, seed=SEED):
    """Elkan-Noto: g(x) = P(labeled | x); c = mean g on held-out labeled; returns (model, c)."""
    import lightgbm as lgb
    from sklearn.model_selection import StratifiedKFold

    params = {"objective": "binary", "learning_rate": 0.05, "num_leaves": 15,
              "min_data_in_leaf": 10, "seed": seed, "verbose": -1, "deterministic": True}  # fmt: skip
    g_oof = np.zeros(len(X))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(X, labeled):
        m = lgb.train(params, lgb.Dataset(X.iloc[tr], labeled[tr]), num_boost_round=200)
        g_oof[te] = m.predict(X.iloc[te])
    c = float(g_oof[labeled == 1].mean()) or 1.0
    return lgb.train(params, lgb.Dataset(X, labeled), num_boost_round=200), c


def run(con, run_id: str) -> dict:
    from sklearn.metrics import roc_auc_score

    nw = r.load(con)
    lodes = lodes_by_year(con)
    cand = con.execute("SELECT candidate_id, fx AS x, fy AS y, land_use FROM cand_point").df()
    cxy = cand[["x", "y"]].to_numpy()
    h = con.execute("""SELECT * FROM fact_store_history WHERE reading = 'joined'
                       AND lat IS NOT NULL""").df()
    h["opened"] = pd.to_datetime(h["opened"])
    snap = pd.to_datetime(
        con.execute("SELECT MAX(result_at) FROM stg_inspection").fetchall()[0][0]
    ).tz_localize(None)
    h["end"] = pd.to_datetime(h["last_evidence"]).where(
        h["event"].isin(["closed", "relocated"]), snap
    )
    hxy = _xy(con, h["lon"], h["lat"])
    res, scored = {}, []
    for b in ("Dunkin", "Starbucks"):
        mine = (h["category"] == b).to_numpy()
        open_cut = mine & (h["opened"] <= CUTOFF).to_numpy() & (h["end"] >= CUTOFF).to_numpy()
        later = mine & (h["opened"] > CUTOFF).to_numpy()
        others_cut = hxy[
            ~mine & (h["opened"] <= CUTOFF).to_numpy() & (h["end"] >= CUTOFF).to_numpy()
        ]
        # universe as of the cutoff: candidate frontages, plus the brand's stores open then
        Xu = features(
            con,
            nw,
            cxy,
            2016,
            others_cut,
            lodes,
            cand["land_use"].isin(["C", "CC", "RC"]).to_numpy(),
        )
        Xp = features(con, nw, hxy[open_cut], 2016, others_cut, lodes, np.ones(open_cut.sum()))
        Xl = features(con, nw, hxy[later], 2016, others_cut, lodes, np.ones(later.sum()))
        X = pd.concat([Xp, Xu], ignore_index=True)
        lab = np.r_[np.ones(len(Xp)), np.zeros(len(Xu))].astype(int)
        model, c = _pu(X, lab)
        test = pd.concat([Xl, Xu], ignore_index=True)
        y = np.r_[np.ones(len(Xl)), np.zeros(len(Xu))]
        p_model = model.predict(test) / c
        p_base = test["jobs_10min"] + test["residents_10min"]
        auc_m, auc_b = float(roc_auc_score(y, p_model)), float(roc_auc_score(y, p_base))
        top = np.argsort(-p_model)[: max(1, len(p_model) // 10)]
        # [D70] the margin: paired bootstrap, test openings and unlabeled points resampled separately
        from coffee import margin as mg

        pm_, pb_ = np.asarray(p_model), np.asarray(p_base, dtype=float)
        strata = [np.flatnonzero(y == 1), np.flatnonzero(y == 0)]
        def mfn(idx, y=y, pm_=pm_, pb_=pb_):
            return roc_auc_score(y[idx], pm_[idx]), roc_auc_score(y[idx], pb_[idx])

        share = mg.paired_share(mfn, len(y), strata=strata)
        status = mg.status(bool(auc_m >= 0.60 and auc_m > auc_b), share["higher"])
        keep = status == "kept"
        res[b] = {"train_positives": int(open_cut.sum()), "test_openings": int(later.sum()),
                  "unlabeled": int(len(Xu)), "c": c, "auc_model": auc_m, "auc_baseline": auc_b,
                  "precision_top10pct": float(y[top].mean()), "keep": bool(keep),
                  "margin": share, "status": status}  # fmt: skip
        # final model: today's stores (the brand's eligible primary outlets) vs candidates, features now
        doors = con.execute(f"""SELECT x, y FROM net_point p JOIN dim_outlet o ON o.outlet_id = p.ref_id
                                WHERE p.kind = 'door' AND o.brand = '{b}' AND o.eligible_primary""").df()
        dxy = doors[["x", "y"]].to_numpy()
        others_now = con.execute(f"""SELECT x, y FROM net_point WHERE kind = 'competitor'
                                     UNION ALL SELECT p.x, p.y FROM net_point p JOIN dim_outlet o
                                     ON o.outlet_id = p.ref_id WHERE p.kind = 'door' AND o.brand <> '{b}'""").df()
        oxy = others_now[["x", "y"]].to_numpy()
        Xu2 = features(
            con, nw, cxy, 2024, oxy, lodes, cand["land_use"].isin(["C", "CC", "RC"]).to_numpy()
        )
        Xp2 = features(con, nw, dxy, 2024, oxy, lodes, np.ones(len(dxy)))
        X2 = pd.concat([Xp2, Xu2], ignore_index=True)
        m2, c2 = _pu(X2, np.r_[np.ones(len(Xp2)), np.zeros(len(Xu2))].astype(int))
        p = m2.predict(Xu2) / c2
        pct = pd.Series(p).rank(pct=True).to_numpy() * 100
        drivers = _drivers(m2, Xu2)
        scored.append(pd.DataFrame({"candidate_id": cand["candidate_id"], "brand": b,
                                    "suitability_pct": pct, "kept": keep, "status": status,
                                    "top_drivers": drivers}))  # fmt: skip
    out = pd.concat(scored, ignore_index=True)
    con.register("_s", out)
    con.execute("CREATE OR REPLACE TABLE pred_suitability AS SELECT * FROM _s")
    con.unregister("_s")
    from coffee.scenarios.cards import suitability_card

    suitability_card(res, run_id)
    return res


def _drivers(model, X: pd.DataFrame) -> list[str]:
    try:
        import shap

        vals = shap.TreeExplainer(model).shap_values(X)
        vals = vals[1] if isinstance(vals, list) else vals
        cols = np.array(X.columns)
        return [", ".join(cols[np.argsort(-np.abs(v))[:3]]) for v in vals]
    except Exception:
        return [""] * len(X)
