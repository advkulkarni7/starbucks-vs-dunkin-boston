"""Phase 5F: corridor clustering [D11, D51].

Features per corridor (its candidates pooled): residents and jobs newly or already within 10
minutes (the corridor's best candidate catchment, observed weights), station entries within 400 m
(S24), the commuter detour share, modeled foot traffic (P50, mean over its candidates), other
coffee-first stores within 400 m, and college and hospital presence within 400 m. Renter share
and households without cars are not loaded (ACS B25003, B08201), so they are left out.
Standardized; k-means and a Gaussian mixture for k = 3..7; k chosen by silhouette (k-means) with
BIC (mixture) beside it; stability by bootstrap resampling (adjusted Rand index against the full
fit). Types are named from the centroid profile. Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from coffee import SEED

FEATURES = ["residents_10min", "jobs_10min", "station_entries_400m", "commuter_share",
            "foot_traffic_p50", "competitors_400m", "college_400m", "hospital_400m"]  # fmt: skip


def features(con) -> pd.DataFrame:
    from coffee.models.foot_traffic import Sources

    c = con.execute(
        "SELECT candidate_id, corridor_id, fx AS x, fy AS y, segment FROM cand_point"
    ).df()
    rk = con.execute("""SELECT candidate_id, MAX(commuter_share) AS commuter_share FROM cand_rank
                        GROUP BY 1""").df()
    w = con.execute("""SELECT k.candidate_id, SUM(m.pop) AS residents_10min, SUM(m.jobs) AS jobs_10min
                       FROM cand_catchment k JOIN mart_origin_access m ON m.point_id = k.origin_id
                       WHERE k.total_s <= 600 GROUP BY 1""").df()
    ft = con.execute("""SELECT c.candidate_id, f.p50 AS foot_traffic_p50 FROM cand_point c
                        LEFT JOIN pred_foot_traffic f ON f.edge_id = c.segment""").df()
    c = c.merge(rk, on="candidate_id", how="left").merge(w, on="candidate_id", how="left").merge(
        ft, on="candidate_id", how="left")  # fmt: skip
    src = Sources(con)
    xy = c[["x", "y"]].to_numpy()
    comp = con.execute("SELECT x, y FROM net_point WHERE kind = 'competitor'").df()
    c["competitors_400m"] = [
        len(i) for i in cKDTree(comp[["x", "y"]].to_numpy()).query_ball_point(xy, 400)
    ]
    ent = []
    for idx in src.stations.query_ball_point(xy, 400):
        ent.append(float(src.entries[idx].sum()) if idx else 0.0)
    c["station_entries_400m"] = ent
    c["college_400m"] = (src.college.query(xy)[0] <= 400).astype(float)
    c["hospital_400m"] = (src.hospital.query(xy)[0] <= 400).astype(float)
    agg = {"residents_10min": "max", "jobs_10min": "max", "station_entries_400m": "max",
           "commuter_share": "max", "foot_traffic_p50": "mean", "competitors_400m": "max",
           "college_400m": "max", "hospital_400m": "max", "candidate_id": "count"}  # fmt: skip
    g = (
        c.groupby("corridor_id")
        .agg(agg)
        .rename(columns={"candidate_id": "candidates"})
        .reset_index()
    )
    # no origin within 10 minutes is a real zero; a segment without a foot-traffic prediction is
    # unknown, so it takes the median for clustering only and is flagged (never stored as zero)
    g["foot_traffic_imputed"] = g["foot_traffic_p50"].isna()
    g["foot_traffic_p50"] = g["foot_traffic_p50"].fillna(g["foot_traffic_p50"].median())
    return g.fillna({"residents_10min": 0, "jobs_10min": 0})


def name_type(profile: pd.Series) -> str:
    """A readable type from a standardized centroid."""
    if profile["hospital_400m"] > 1.0:
        return "medical"
    if profile["college_400m"] > 1.0:
        return "campus"
    if profile["station_entries_400m"] > 0.75 or profile["commuter_share"] > 0.75:
        return "commuter hub"
    if profile["jobs_10min"] > 0.5 and profile["jobs_10min"] > profile["residents_10min"]:
        return "job center"
    if profile["residents_10min"] > 0.25:
        return "residential"
    return "mixed or quiet"


def run(con, run_id: str) -> dict:
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    from sklearn.mixture import GaussianMixture

    g = features(con)
    X = np.log1p(g[FEATURES].clip(lower=0))
    Z = ((X - X.mean()) / X.std().replace(0, 1)).to_numpy()
    sel = {}
    for k in range(3, 8):
        km = KMeans(k, n_init=10, random_state=SEED).fit(Z)
        gm = GaussianMixture(k, random_state=SEED).fit(Z)
        sel[k] = {"silhouette": float(silhouette_score(Z, km.labels_)), "bic": float(gm.bic(Z))}
    k = max(sel, key=lambda x: sel[x]["silhouette"])
    km = KMeans(k, n_init=10, random_state=SEED).fit(Z)
    rng = np.random.default_rng(SEED)
    ari = []
    for _ in range(50):
        idx = rng.choice(len(Z), len(Z), replace=True)
        kb = KMeans(k, n_init=5, random_state=SEED).fit(Z[idx])
        ari.append(adjusted_rand_score(km.labels_, kb.predict(Z)))
    cent = pd.DataFrame(km.cluster_centers_, columns=FEATURES)
    names = {i: name_type(cent.loc[i]) for i in range(k)}
    seen: dict[str, int] = {}
    for i in range(k):  # disambiguate repeated names
        n = names[i]
        seen[n] = seen.get(n, 0) + 1
        if list(names.values()).count(n) > 1:
            names[i] = f"{n} {seen[n]}"
    g["cluster"] = km.labels_
    g["corridor_type"] = g["cluster"].map(names)
    con.register("_g", g)
    con.execute("CREATE OR REPLACE TABLE corridor_type AS SELECT * FROM _g")
    con.unregister("_g")
    res = {"corridors": int(len(g)), "k": int(k), "selection": sel,
           "stability_ari_median": float(np.median(ari)),
           "types": g["corridor_type"].value_counts().to_dict(),
           "stable_share": float(np.mean(np.array(ari) >= 0.6)), "refits": len(ari)}  # fmt: skip
    # [D70] no baseline: kept only if stable (ARI >= 0.6) in at least 80% of the bootstrap refits
    res["stable"] = bool(np.median(ari) >= 0.6 and res["stable_share"] >= 0.8)
    res["status"] = "kept" if res["stable"] else "tied" if np.median(ari) >= 0.6 else "dropped"
    from coffee import ROOT

    L = ["# Phase 5F: corridor types", "",
         f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). {len(g):,} corridors; k = {k} "
         f"by silhouette (k-means), Gaussian-mixture BIC beside it. Bootstrap stability (50 resamples, "
         f"adjusted Rand index against the full fit): median {np.median(ari):.2f}, at least 0.6 in "
         f"{res['stable_share']:.0%} of refits (D70 asks 80%) → "
         f"**{'stable' if res['stable'] else 'not stable (types are descriptive only)'}** (keep rule: "
         "stable and readable clusters).", "",
         "| k | Silhouette | BIC |", "| ---: | ---: | ---: |",
         *[f"| {kk} | {v['silhouette']:.3f} | {v['bic']:,.0f} |" for kk, v in sel.items()], "",
         "| Type | Corridors |", "| --- | ---: |",
         *[f"| {t} | {n} |" for t, n in res["types"].items()], "",
         "Centroids (standardized log features):", "",
         "| Type | " + " | ".join(FEATURES) + " |", "| --- |" + " ---: |" * len(FEATURES),
         *[f"| {names[i]} | " + " | ".join(f"{v:.2f}" for v in cent.loc[i]) + " |" for i in range(k)],
         "", "Renter share and households without cars are not loaded and are left out.", ""]  # fmt: skip
    (ROOT / "reports" / "05_corridors.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    return res
