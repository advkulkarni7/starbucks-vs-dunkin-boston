"""Phase 4C: the foot-traffic model [D06, D17, D23, D24, D35, D61].

Label: MPO weekday pedestrian (P) counts 7:00-9:00 a.m. (sessions with all eight 15-minute
intervals), every movement of a count session summed,
in pedestrians per hour; count years 2020-2021 excluded and the count year kept as a feature;
each location's label is the mean over its sessions (log1p). Regional: every MPO town (D35).
Features have statewide coverage, measured in straight-line buffers (the walking graph covers only
Boston plus 4 km): jobs (LODES 2024) and 2020 residents within 400 and 800 m; weekday 7-9 a.m.
gated entries at MBTA stations within 400 m, distance-decayed (S24 2025, months with at least 10
valid weekdays; a feature only, D23); OSM food and retail places and street junctions within 400 m;
distance to a college, a hospital and downtown; the count year.
Baseline: log-linear direct demand on five features. Model: LightGBM with monotone constraints on
the density features for P50; P10 and P90 add the 10th and 90th percentiles of its leave-town-out
residuals (D62: LightGBM cannot combine monotone constraints with the quantile objective). Validation: leave-town-out folds;
the model must beat the baseline on Spearman (D17). Final test: the Boston locations, with the
model trained on the other towns. Fallback: a composite activity index labeled "index" (D35).
"""

from __future__ import annotations

import io
import json
import zipfile

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from coffee import ROOT, SEED

REGION = (-71.75, 42.00, -70.60, 42.80)  # lon/lat box around the MPO region
DOWNTOWN = (-71.0605, 42.3555)
MIN_LOCATIONS = 40
DENSITY = ["jobs_400", "res_400", "entries_400", "food_retail_400", "junctions_400"]
FEATURES = DENSITY + ["jobs_800", "res_800", "college_m", "hospital_m", "downtown_m", "count_year"]
CARD = ROOT / "models" / "foot_traffic" / "model_card.md"


def _xy(con, lon, lat) -> np.ndarray:
    df = pd.DataFrame({"lon": np.asarray(lon, float), "lat": np.asarray(lat, float)})
    con.register("_ll", df)
    out = con.execute("""SELECT ST_X(g), ST_Y(g) FROM (SELECT ST_Transform(ST_Point(lon, lat),
                         'EPSG:4326', 'EPSG:26986') AS g FROM _ll)""").fetchnumpy()  # fmt: skip
    con.unregister("_ll")
    return np.column_stack(list(out.values()))


def labels(con) -> pd.DataFrame:
    sessions = con.execute("""
        SELECT c.bp_loc_id AS loc_id, c.count_id, any_value(c.town) AS town,
               any_value(year(c.count_date)) AS count_year,
               SUM(coalesce(c0700,0) + coalesce(c0715,0) + coalesce(c0730,0) + coalesce(c0745,0)
                   + coalesce(c0800,0) + coalesce(c0815,0) + coalesce(c0830,0)
                   + coalesce(c0845,0)) / 2.0 AS ped_per_hour
        FROM stg_ped_count c
        WHERE c.count_type = 'P' AND c.count_dow IN ('Mon', 'Tue', 'Wed', 'Thu', 'Fri')
          AND year(c.count_date) NOT IN (2020, 2021)
          AND c.c0700 IS NOT NULL AND c.c0715 IS NOT NULL AND c.c0730 IS NOT NULL
          AND c.c0745 IS NOT NULL AND c.c0800 IS NOT NULL AND c.c0815 IS NOT NULL
          AND c.c0830 IS NOT NULL AND c.c0845 IS NOT NULL  -- the full 7-9 a.m. window
        GROUP BY 1, 2""").df()
    loc = con.execute(
        "SELECT loc_id, town AS loc_town, latitude, longitude FROM stg_ped_location"
    ).df()
    loc["loc_id"] = loc["loc_id"].astype(str)
    sessions["loc_id"] = sessions["loc_id"].astype(str)
    lab = sessions.groupby("loc_id").agg(town=("town", "first"), sessions=("count_id", "nunique"),
                                         count_year=("count_year", "median"),
                                         ped_per_hour=("ped_per_hour", "mean")).reset_index()  # fmt: skip
    lab = lab.merge(loc, on="loc_id", how="inner").dropna(subset=["latitude", "longitude"])
    lab["y"] = np.log1p(lab["ped_per_hour"])
    return lab


class Sources:
    """Point layers for the buffer features, EPSG:26986."""

    def __init__(self, con):
        from coffee.governance import latest_accepted

        b = con.execute("""
            SELECT ST_X(ST_Transform(ST_Point(intpt_lon::DOUBLE, intpt_lat::DOUBLE), 'EPSG:4326',
                                     'EPSG:26986')) AS x,
                   ST_Y(ST_Transform(ST_Point(intpt_lon::DOUBLE, intpt_lat::DOUBLE), 'EPSG:4326',
                                     'EPSG:26986')) AS y,
                   coalesce(pop20, 0) AS pop, coalesce(w.c000, 0) AS jobs
            FROM stg_block2020 b LEFT JOIN stg_lodes_wac w USING (geoid20)""").df()
        self.blocks = cKDTree(b[["x", "y"]].to_numpy())
        self.pop, self.jobs = b["pop"].to_numpy(float), b["jobs"].to_numpy(float)
        s11 = latest_accepted(con, "S11", "massachusetts")
        pbf = (ROOT / s11["path"]).as_posix()
        x0, y0, x1, y1 = REGION
        poi = con.execute(f"""
            SELECT lon, lat FROM ST_ReadOSM('{pbf}')
            WHERE kind = 'node' AND lon BETWEEN {x0} AND {x1} AND lat BETWEEN {y0} AND {y1}
              AND (tags['amenity'] IN ('cafe', 'restaurant', 'fast_food', 'bar', 'pub', 'bakery')
                   OR tags['shop'] IS NOT NULL)""").df()
        self.poi = cKDTree(_xy(con, poi["lon"], poi["lat"]))
        junc = con.execute(f"""
            WITH w AS (SELECT unnest(refs) AS ref FROM ST_ReadOSM('{pbf}')
                       WHERE kind = 'way' AND tags['highway'] IN ('residential', 'tertiary',
                             'secondary', 'primary', 'unclassified', 'living_street', 'trunk',
                             'pedestrian', 'footway', 'service')),
                 j AS (SELECT ref FROM w GROUP BY 1 HAVING COUNT(*) >= 3)
            SELECT n.lon, n.lat FROM ST_ReadOSM('{pbf}') n
            WHERE n.kind = 'node' AND n.lon BETWEEN {x0} AND {x1} AND n.lat BETWEEN {y0} AND {y1}
              AND n.id IN (SELECT ref FROM j)""").df()
        self.junctions = cKDTree(_xy(con, junc["lon"], junc["lat"]))
        st = self._stations(con)
        self.stations = cKDTree(st[["x", "y"]].to_numpy())
        self.entries = st["entries"].to_numpy(float)
        col = con.execute(f"""SELECT ST_X(geom), ST_Y(geom) FROM ST_Read('{self._zip(con, "S32",
                          "colleges", "COLLEGES_PT.shp")}')""").fetchnumpy()  # fmt: skip
        hos = con.execute(f"""SELECT ST_X(geom), ST_Y(geom) FROM ST_Read('{self._zip(con, "S34",
                          "hospitals", "hospitals/HOSPITALS_PT.shp")}')""").fetchnumpy()  # fmt: skip
        self.college = cKDTree(np.column_stack(list(col.values())))
        self.hospital = cKDTree(np.column_stack(list(hos.values())))
        self.downtown = _xy(con, [DOWNTOWN[0]], [DOWNTOWN[1]])[0]

    @staticmethod
    def _zip(con, sid, label, inner) -> str:
        from coffee.governance import latest_accepted

        row = latest_accepted(con, sid, label)
        return f"/vsizip/{(ROOT / row['path']).as_posix()}/{inner}"

    @staticmethod
    def _stations(con) -> pd.DataFrame:
        """Average weekday 7-9 a.m. gated entries per station (S24, 2025; months with >= 10 valid
        weekdays), at the GTFS parent-station point."""
        from coffee.governance import latest_accepted

        s24 = latest_accepted(con, "S24", "GSE_by_year")
        z = zipfile.ZipFile(ROOT / s24["path"])
        df = pd.read_csv(z.open("GSE_by_year/GSE_2025.csv"),
                         usecols=["service_date", "time_period", "stop_id", "gated_entries"])  # fmt: skip
        df["service_date"] = pd.to_datetime(df["service_date"])
        df = df[df["service_date"].dt.dayofweek < 5]
        df = df[df["time_period"].isin(["(07:00:00)", "(07:30:00)", "(08:00:00)", "(08:30:00)"])]
        day = df.groupby(["stop_id", "service_date"])["gated_entries"].sum().reset_index()
        day["month"] = day["service_date"].dt.to_period("M")
        ok = day.groupby("month")["service_date"].nunique()
        day = day[day["month"].isin(ok[ok >= 10].index)]
        ent = day.groupby("stop_id")["gated_entries"].mean().rename("entries").reset_index()
        s23 = latest_accepted(con, "S23", "gtfs_feed")
        with zipfile.ZipFile(ROOT / s23["path"]) as zf:
            st = pd.read_csv(io.TextIOWrapper(zf.open("stops.txt"), encoding="utf-8"), dtype=str)
        st = st[st["stop_id"].isin(ent["stop_id"])][["stop_id", "stop_lat", "stop_lon"]]
        ent = ent.merge(st, on="stop_id")
        xy = _xy(con, ent["stop_lon"], ent["stop_lat"])
        ent["x"], ent["y"] = xy[:, 0], xy[:, 1]
        return ent

    def features(self, xy: np.ndarray, year: np.ndarray) -> pd.DataFrame:
        f = {}
        for r in (400, 800):
            idx = self.blocks.query_ball_point(xy, r)
            f[f"jobs_{r}"] = [self.jobs[i].sum() for i in idx]
            f[f"res_{r}"] = [self.pop[i].sum() for i in idx]
        f["food_retail_400"] = [len(i) for i in self.poi.query_ball_point(xy, 400)]
        f["junctions_400"] = [len(i) for i in self.junctions.query_ball_point(xy, 400)]
        ent = []
        for p, idx in zip(xy, self.stations.query_ball_point(xy, 400), strict=True):
            d = np.hypot(*(self.stations.data[idx] - p).T) if idx else np.array([])
            ent.append(float(np.sum(self.entries[idx] * (1 - d / 400))) if idx else 0.0)
        f["entries_400"] = ent
        f["college_m"] = self.college.query(xy)[0]
        f["hospital_m"] = self.hospital.query(xy)[0]
        f["downtown_m"] = np.hypot(*(xy - self.downtown).T)
        f["count_year"] = year
        return pd.DataFrame(f)[FEATURES].astype(float)


def _baseline(Xtr, ytr, Xte):
    from sklearn.linear_model import LinearRegression

    t = lambda X: np.log1p(X[DENSITY].to_numpy())  # noqa: E731
    return LinearRegression().fit(t(Xtr), ytr).predict(t(Xte))


def _lgb(Xtr, ytr, Xte, alpha=None):
    import lightgbm as lgb

    mono = [1 if c in DENSITY or c in ("jobs_800", "res_800") else 0 for c in FEATURES]
    params = {"objective": "quantile" if alpha else "regression", "learning_rate": 0.05,
              "num_leaves": 7, "min_data_in_leaf": 5, "monotone_constraints": mono,
              "seed": SEED, "verbose": -1, "deterministic": True}  # fmt: skip
    if alpha:
        params["alpha"] = alpha
    m = lgb.train(params, lgb.Dataset(Xtr, ytr), num_boost_round=200)
    return m.predict(Xte), m


def run(con, run_id: str) -> dict:
    from sklearn.model_selection import GroupKFold

    lab = labels(con)
    res = {"locations": int(len(lab)), "towns": int(lab["town"].nunique()),
           "boston_locations": int((lab["town"] == "Boston").sum()),
           "sessions": int(lab["sessions"].sum())}  # fmt: skip
    src = Sources(con)
    xy = _xy(con, lab["longitude"], lab["latitude"])
    X = src.features(xy, lab["count_year"].to_numpy())
    y = lab["y"].to_numpy()
    if len(lab) < MIN_LOCATIONS:
        res.update(keep=False, reason=f"fewer than {MIN_LOCATIONS} regional locations (D35)")
        return _index(con, src, res, run_id)
    towns = lab["town"].to_numpy()
    pm, pb = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=min(5, len(set(towns)))).split(X, y, towns):
        pm[te] = _lgb(X.iloc[tr], y[tr], X.iloc[te])[0]
        pb[te] = _baseline(X.iloc[tr], y[tr], X.iloc[te])
    rmse = lambda p: float(np.sqrt(np.mean((p - y) ** 2)))  # noqa: E731
    sp = lambda p, t=y: float(spearmanr(p, t).statistic)  # noqa: E731
    res["cv"] = {"model": {"rmse_log": rmse(pm), "spearman": sp(pm)},
                 "baseline": {"rmse_log": rmse(pb), "spearman": sp(pb)}}  # fmt: skip
    boston = towns == "Boston"
    if boston.sum() >= 5 and (~boston).sum() >= 10:
        tm = _lgb(X[~boston], y[~boston], X[boston])[0]
        tb = _baseline(X[~boston], y[~boston], X[boston])
        res["boston_test"] = {"n": int(boston.sum()),
                              "model": {"spearman": sp(tm, y[boston]),
                                        "rmse_log": float(np.sqrt(np.mean((tm - y[boston]) ** 2)))},
                              "baseline": {"spearman": sp(tb, y[boston]),
                                           "rmse_log": float(np.sqrt(np.mean((tb - y[boston]) ** 2)))}}  # fmt: skip
    # [D70] the margin: paired bootstrap of the leave-town-out locations
    from coffee import margin as mg

    def mfn(idx):
        if len(np.unique(y[idx])) < 3:
            return None, None
        return sp(pm[idx], y[idx]), sp(pb[idx], y[idx])

    res["margin"] = mg.paired_share(mfn, len(y))
    point = res["cv"]["model"]["spearman"] > res["cv"]["baseline"]["spearman"]
    res["status"] = mg.status(bool(point), res["margin"]["higher"])
    keep = res["status"] == "kept"
    res["keep"] = bool(keep)
    edges = segments(con)
    exy = edges[["x", "y"]].to_numpy()
    EX = src.features(exy, np.full(len(edges), 2019.0))
    if keep:
        # [D62] P50 from the monotone model; P10 and P90 from its leave-town-out residuals (LightGBM
        # cannot combine monotone constraints with the quantile objective)
        p50, final = _lgb(X, y, EX)
        r10, r90 = np.quantile(y - pm, [0.1, 0.9])
        res["residual_band_log"] = {"p10": float(r10), "p90": float(r90)}
        pred = {"p10": np.expm1(p50 + r10).clip(min=0), "p50": np.expm1(p50).clip(min=0),
                "p90": np.expm1(p50 + r90).clip(min=0)}  # fmt: skip
        res["shap_top"] = _shap(final, EX)
        out = pd.DataFrame({"edge_id": edges["edge_id"], **pred, "label": "modeled"})
        res["method"] = (
            "LightGBM with monotone density features for the middle estimate; the low and high (10th and 90th "
            "percentile) estimates from its leave-town-out residuals (modeled pedestrians per hour, weekday 7-9 a.m.)"
        )
    else:
        out = _index_frame(edges, EX)
        res["method"] = f"activity index (labeled 'index'; the model is {res['status']}, D17, D35, D70)"
    con.register("_f", out)
    con.execute("CREATE OR REPLACE TABLE pred_foot_traffic AS SELECT * FROM _f")
    con.unregister("_f")
    res["segments_predicted"] = int(len(out))
    (ROOT / "models" / "foot_traffic").mkdir(parents=True, exist_ok=True)
    (ROOT / "models" / "foot_traffic" / "evaluation.json").write_text(
        json.dumps({"run_id": run_id, **res}, indent=2, default=float), encoding="utf-8")  # fmt: skip
    write_card(res, run_id)
    return res


def segments(con, limit_s: float = 900.0) -> pd.DataFrame:
    """Edges whose both ends are within 15 minutes of an outlet door (base speed), midpoints."""
    from scipy.sparse.csgraph import dijkstra

    from coffee.network import route as r

    nw = r.load(con)
    doors = con.execute("""SELECT segment, t, component FROM net_point
                           WHERE kind = 'door' AND snap_status <> 'quarantined'""").df()
    m = nw.matrix([{"segment": doors["segment"].to_numpy(), "t": doors["t"].to_numpy(),
                    "component": doors["component"].to_numpy()}], 80.0)  # fmt: skip
    src = np.arange(nw.n, nw.n + len(doors))
    dist = dijkstra(m, directed=False, indices=src, limit=limit_s, min_only=True)
    ok = np.isfinite(dist[nw.u]) & np.isfinite(dist[nw.v])
    ids = con.execute("SELECT edge_id FROM net_edge ORDER BY edge_id").fetchnumpy()["edge_id"]
    mid = (nw.xy[nw.u] + nw.xy[nw.v]) / 2
    return pd.DataFrame({"edge_id": ids[ok], "x": mid[ok, 0], "y": mid[ok, 1]})


def _shap(model, X: pd.DataFrame, n: int = 2000) -> dict:
    try:
        import shap

        sample = X.sample(min(n, len(X)), random_state=SEED)
        vals = shap.TreeExplainer(model).shap_values(sample)
        return dict(sorted(zip(X.columns, np.abs(vals).mean(axis=0).round(4).tolist(), strict=True),
                           key=lambda kv: -kv[1]))  # fmt: skip
    except Exception as exc:  # SHAP is interpretation only; its absence never blocks the model
        return {"unavailable": repr(exc)}


def _index_frame(edges: pd.DataFrame, EX: pd.DataFrame) -> pd.DataFrame:
    z = np.log1p(EX[DENSITY]).apply(lambda c: (c - c.mean()) / (c.std() or 1))
    return pd.DataFrame({"edge_id": edges["edge_id"], "index": z.mean(axis=1), "label": "index"})


def _index(con, src, res, run_id):
    edges = segments(con)
    EX = src.features(edges[["x", "y"]].to_numpy(), np.full(len(edges), 2019.0))
    out = _index_frame(edges, EX)
    con.register("_f", out)
    con.execute("CREATE OR REPLACE TABLE pred_foot_traffic AS SELECT * FROM _f")
    con.unregister("_f")
    res["method"] = "activity index (labeled 'index'; too few regional labels, D35)"
    write_card(res, run_id)
    return res


def write_card(res: dict, run_id: str) -> None:
    cv = res.get("cv", {})
    L = [
        "# Model card: foot traffic",
        "",
        f"Run `{run_id}`. Status: **{'kept (beats its baseline in at least 80% of resamples)' if res.get('keep') else (res.get('status', 'dropped') + '; the activity index labeled index is in place')}**. "
        "Every modeling call is decided by the automated process, not human-reviewed. Outputs are **modeled** "
        "(or an **index** when the model is dropped).",
        "",
        "## Labels",
        "",
        f"MPO weekday pedestrian (P) counts, 7-9 a.m., every movement summed, pedestrians per hour; "
        f"2020-2021 excluded, count year a feature. {res['locations']} locations in "
        f"{res['towns']} towns ({res['boston_locations']} in Boston), {res['sessions']} sessions "
        "(regional counts, because Boston alone has too few count locations).",
        "",
        "## Features (statewide coverage, straight-line buffers)",
        "",
        ", ".join(FEATURES) + ". Station entries are 2025 gated entries, a feature only; "
        "they post-date most count years. No Boston-only layer is used.",
        "",
    ]
    if cv:
        L += [
            "## Validation (leave-town-out, 5 folds)",
            "",
            "| Model | Spearman | RMSE (log1p pedestrians per hour) |",
            "| --- | ---: | ---: |",
            f"| LightGBM, monotone density features | {cv['model']['spearman']:.3f} | {cv['model']['rmse_log']:.3f} |",
            f"| Baseline: log-linear direct demand (five features) | {cv['baseline']['spearman']:.3f} | {cv['baseline']['rmse_log']:.3f} |",
            "",
            f"Keep rule: beat the baseline on Spearman, in at least 80% of 4,000 paired bootstrap "
            f"resamples of the {res['locations']} locations: it beats it in "
            f"{res['margin']['higher']:.1%} → **{res['status']}**.",
            "",
        ]
        if "boston_test" in res:
            bt = res["boston_test"]
            L += [f"Final test on the {bt['n']} Boston locations (trained on the other towns): model "
                  f"Spearman {bt['model']['spearman']:.3f} (RMSE {bt['model']['rmse_log']:.3f}); "
                  f"baseline {bt['baseline']['spearman']:.3f} ({bt['baseline']['rmse_log']:.3f}). "
                  "The 18 planned field count sessions were not done (dropped under their stop rule).", ""]  # fmt: skip
    L += [
        "## Prediction",
        "",
        f"{res.get('method', '')}. Segments: every edge within 15 minutes of an outlet door "
        f"({res.get('segments_predicted', 0):,}). Table `pred_foot_traffic`.",
        "",
    ]
    if "shap_top" in res:
        L += ["## Interpretation (mean absolute SHAP, log scale)", "",
              *[f"- {k}: {v}" for k, v in list(res["shap_top"].items())[:11]], ""]  # fmt: skip
    CARD.parent.mkdir(parents=True, exist_ok=True)
    CARD.write_text("\n".join(L), encoding="utf-8", newline="\n")
