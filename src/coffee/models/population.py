"""Phase 4B: the population model (current residents) [D03, D04, D17, D19, D36, D61].

Target: 2020 household population per Boston block = POP20 minus group quarters (P5 P0050001).
Features: the FY21 assessment (as of 1 Jan 2020) by parcel, joined to blocks by the parcel's
point on surface (S12 parcels), plus HOUSING20 and land area. Owner and mailing fields are never
read (only the columns named in FIELDS are selected).

Baseline A (the keep rule, D19): calibrated units x ACS household size x ACS occupancy by block
group (B25010, B25002, 2020-2024). [D61] Assessor RES_UNITS is missing for apartment land uses
(A, R4, RC) in FY21 and FY26, so units are calibrated to Census HOUSING20 (2020) and moved to now
by the block's change in residential living area; condo main and parking rows carry no units. Baseline B (comparison only): ACS block-group
household population spread by 2020 block shares, which uses the 2020 target.
Model: LightGBM on log1p household population; GroupKFold by neighborhood, 5 folds. Kept only if
its held-out MAE beats baseline A's (D17, D19); otherwise baseline A is the prediction.
Prediction: FY26 features (as of 1 Jan 2025), 2020 group quarters added back. **Modeled.**
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from coffee import ROOT, SEED

FIELDS = {  # assessment columns used; nothing else is read
    "FY21": ["PID", "CM_ID", "GIS_ID", "LU", "BLDG_TYPE", "RES_UNITS", "LIVING_AREA", "BED_RMS",
             "YR_BUILT", "NUM_BLDGS"],
    "FY26": ["PID", "CM_ID", "GIS_ID", "LU", "BLDG_TYPE", "RES_UNITS", "LIVING_AREA", "BED_RMS",
             "YR_BUILT", "NUM_BLDGS"],
}  # fmt: skip
RES_LU = {"R1": 1, "R2": 2, "R3": 3}  # one-to-three-family: units when RES_UNITS is blank
APT_LU = {"R4", "A", "RC", "RL"}
MODEL_CARD = ROOT / "models" / "population" / "model_card.md"


def _gq(con, pl_zip: Path, workdir: Path) -> pd.DataFrame:
    """2020 group-quarters population per block (P5 P0050001, segment 3 field 6)."""
    workdir.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(pl_zip)
    for n in ("ma000032020.pl", "mageo2020.pl"):
        if not (workdir / n).exists():
            z.extract(n, workdir)
    return con.execute(f"""
        WITH geo AS (
            SELECT #8 AS logrecno, #10 AS geoid20
            FROM read_csv('{(workdir / "mageo2020.pl").as_posix()}', delim = '|', header = false,
                          all_varchar = true, encoding = 'latin-1', quote = '', escape = '')
            WHERE #3 = '750'),
        s3 AS (
            SELECT #5 AS logrecno, CAST(#6 AS BIGINT) AS gq
            FROM read_csv('{(workdir / "ma000032020.pl").as_posix()}', delim = '|',
                          header = false, all_varchar = true))
        SELECT geoid20, gq FROM geo JOIN s3 USING (logrecno)""").df()


def _assessment(con, path: Path, year: str) -> pd.DataFrame:
    cols = ", ".join(f'"{c}"' for c in FIELDS[year])
    df = con.execute(f"""SELECT {cols} FROM read_csv('{path.as_posix()}', all_varchar = true,
                                                     header = true)""").df()  # fmt: skip
    num = lambda s: pd.to_numeric(s.astype(str).str.replace(r"[$, ]", "", regex=True),  # noqa: E731
                                  errors="coerce")  # fmt: skip
    for c in ("RES_UNITS", "LIVING_AREA", "BED_RMS", "YR_BUILT"):
        df[c] = num(df[c])
    lu = df["LU"].fillna("")
    units = df["RES_UNITS"].copy()
    units = units.where(units.notna(), lu.map(RES_LU))
    units = np.where(lu == "CD", 1, units)  # a condo unit row is one unit
    units = np.where(lu.isin(["CM", "CP"]), 0, units)  # condo main and condo parking: no units
    units = np.where(lu.isin(list(APT_LU)), np.nan, units)  # [D61] apartment units are unknown
    df["units"] = pd.Series(pd.to_numeric(units, errors="coerce"), index=df.index)  # NaN = unknown
    df["parcel"] = df["GIS_ID"].where(df["GIS_ID"].notna() & (df["GIS_ID"] != ""),
                                      df["PID"]).str.zfill(10)  # fmt: skip
    df["lu"] = lu
    return df


def block_features(con, a: pd.DataFrame, parcel_block: pd.DataFrame) -> pd.DataFrame:
    """Aggregate an assessment to blocks."""
    a = a.merge(parcel_block, on="parcel", how="inner")
    is_res = a["lu"].isin(list(RES_LU) + list(APT_LU) + ["CD"])
    g = a.groupby("geoid20")
    f = pd.DataFrame({
        "units_known": g["units"].sum(min_count=1),
        "units_1_3": a[a["lu"].isin(RES_LU)].groupby("geoid20")["units"].sum(),
        "apartment_buildings": a[a["lu"].isin(APT_LU)].groupby("geoid20").size(),
        "apartment_area": a[a["lu"].isin(APT_LU)].groupby("geoid20")["LIVING_AREA"].sum(),
        "units_condo": a[a["lu"] == "CD"].groupby("geoid20").size(),
        "living_area": a[is_res].groupby("geoid20")["LIVING_AREA"].sum(),
        "bedrooms": a[is_res].groupby("geoid20")["BED_RMS"].sum(),
        "yr_built_median": a[is_res & (a["YR_BUILT"] > 1700)].groupby("geoid20")["YR_BUILT"].median(),
        "parcels_commercial": a[a["lu"].isin(["C", "CC", "CL", "CP"])].groupby("geoid20").size(),
        "parcels_exempt": a[a["lu"].isin(["E", "EA"])].groupby("geoid20").size(),
        "parcels": g["parcel"].nunique(),
    })  # fmt: skip
    return f.fillna({c: 0 for c in f.columns if c != "yr_built_median"})


def parcel_blocks(con) -> pd.DataFrame:
    """Each S12 parcel's block, by its point on surface (EPSG:26986)."""
    return con.execute("""
        WITH p AS (SELECT gis_id AS parcel, ST_PointOnSurface(any_value(geom)) AS pt
                   FROM geo_parcel GROUP BY 1)
        SELECT p.parcel, b.geoid20
        FROM p JOIN stg_block2020 b ON ST_Within(p.pt, b.geom)
        WHERE b.geoid20 IN (SELECT geoid20 FROM origin_block_point)""").df()


def acs_bg(con) -> pd.DataFrame:
    """Block-group household size and occupancy from the ACS summary files (2020-2024). Negative
    sentinel codes (suppressed or missing estimates) become missing, never numbers."""
    from coffee.governance import latest_accepted

    def table(label):
        row = latest_accepted(con, "S19", label)
        return con.execute(f"""SELECT * FROM read_csv('{(ROOT / row['path']).as_posix()}',
                                    delim = '|', header = true, all_varchar = true)
                               WHERE GEO_ID LIKE '1500000US25025%'""").df()  # fmt: skip

    hh = table("acsdt5y2024-b25010")
    occ = table("acsdt5y2024-b25002")
    out = pd.DataFrame({"bg": hh["GEO_ID"].str[-12:],
                        "hh_size": pd.to_numeric(hh["B25010_E001"], errors="coerce")})  # fmt: skip
    o = pd.DataFrame({"bg": occ["GEO_ID"].str[-12:],
                      "units_acs": pd.to_numeric(occ["B25002_E001"], errors="coerce"),
                      "occupied": pd.to_numeric(occ["B25002_E002"], errors="coerce")})  # fmt: skip
    out = out.merge(o, on="bg", how="outer")
    # the summary files code suppressed or missing estimates as large negative numbers
    for c in ("hh_size", "units_acs", "occupied"):
        out[c] = out[c].where(out[c] >= 0)
    out["occupancy"] = out["occupied"] / out["units_acs"].replace(0, np.nan)
    out["hh_pop_acs"] = out["hh_size"] * out["occupied"]
    return out


def run(con, run_id: str) -> dict:
    import lightgbm as lgb
    from sklearn.model_selection import GroupKFold

    from coffee.governance import latest_accepted

    n02 = latest_accepted(con, "N02", "ma2020")
    gq = _gq(con, ROOT / n02["path"], ROOT / "data" / "interim" / "n02_pl")
    pb = parcel_blocks(con)
    paths = {r[0]: ROOT / r[1] for r in con.execute(
        "SELECT label, path FROM source_manifest WHERE source_id = 'N03' AND status = 'accepted'"
    ).fetchall()}  # fmt: skip
    f21 = block_features(con, _assessment(con, paths["FY21"], "FY21"), pb)
    f26 = block_features(con, _assessment(con, paths["FY26"], "FY26"), pb)
    blocks = con.execute("""
        SELECT o.geoid20, o.pop20, b.housing20, b.aland_m2, n.neighborhood
        FROM origin_block_point o
        LEFT JOIN stg_block2020 b USING (geoid20)
        LEFT JOIN geo_neighborhood n ON ST_Within(o.geom, n.geom)""").df()
    blocks = blocks.merge(gq, on="geoid20", how="left").fillna({"gq": 0, "pop20": 0})
    blocks["hh_pop"] = (blocks["pop20"] - blocks["gq"]).clip(lower=0)
    blocks["bg"] = blocks["geoid20"].str[:12]
    blocks["neighborhood"] = blocks["neighborhood"].fillna("(none)")
    acs = acs_bg(con)
    blocks = blocks.merge(acs[["bg", "hh_size", "occupancy", "hh_pop_acs"]], on="bg", how="left")
    X21 = blocks[["geoid20"]].merge(f21, left_on="geoid20", right_index=True, how="left")
    X26 = blocks[["geoid20"]].merge(f26, left_on="geoid20", right_index=True, how="left")
    # [D61] calibrated units: 2020 = HOUSING20; now = HOUSING20 x the block's change in residential
    # living area FY21 -> FY26 (assessor apartment units are unknown, so units are calibrated)
    h20 = blocks["housing20"].fillna(0).to_numpy(dtype=float)
    a21 = X21["living_area"].fillna(0).to_numpy(dtype=float)
    a26 = X26["living_area"].fillna(0).to_numpy(dtype=float)
    ratio = np.where(a21 > 0, np.clip(a26 / np.where(a21 > 0, a21, 1), 0.5, 3.0), 1.0)
    X21["units_cal"] = h20
    X26["units_cal"] = h20 * ratio
    feats = [c for c in f21.columns] + ["units_cal", "aland_m2"]
    for X in (X21, X26):
        X["aland_m2"] = blocks["aland_m2"].to_numpy()
    X21[feats] = X21[feats].astype(float)
    X26[feats] = X26[feats].astype(float)
    # baseline A: calibrated units x household size x occupancy (block group, ACS)
    hh = blocks["hh_size"].fillna(blocks["hh_size"].median())
    occ = blocks["occupancy"].fillna(blocks["occupancy"].median())
    base_a = X21["units_cal"].to_numpy() * hh.to_numpy() * occ.to_numpy()
    # baseline B: ACS block-group household population spread by 2020 shares (comparison only)
    bg_tot = blocks.groupby("bg")["hh_pop"].transform("sum").replace(0, np.nan)
    base_b = (blocks["hh_pop"] / bg_tot * blocks["hh_pop_acs"]).fillna(0).to_numpy()
    y = blocks["hh_pop"].to_numpy(dtype=float)
    groups = blocks["neighborhood"].to_numpy()
    pred = np.zeros(len(blocks))
    params = {"objective": "regression", "learning_rate": 0.05, "num_leaves": 31,
              "min_data_in_leaf": 20, "feature_fraction": 0.9, "bagging_fraction": 0.9,
              "bagging_freq": 1, "seed": SEED, "verbose": -1, "deterministic": True}  # fmt: skip
    folds = []
    for k, (tr, te) in enumerate(GroupKFold(n_splits=5).split(X21, y, groups)):
        m = lgb.train(params, lgb.Dataset(X21.iloc[tr][feats], np.log1p(y[tr])),
                      num_boost_round=400)  # fmt: skip
        pred[te] = np.expm1(m.predict(X21.iloc[te][feats])).clip(min=0)
        folds.append({"fold": k, "neighborhoods": sorted(set(groups[te])),
                      "mae_model": float(np.mean(np.abs(pred[te] - y[te]))),
                      "mae_a": float(np.mean(np.abs(base_a[te] - y[te])))})  # fmt: skip

    def scores(p):
        bg_err = pd.DataFrame({"bg": blocks["bg"], "p": p, "y": y}).groupby("bg").sum()
        return {"mae": float(np.mean(np.abs(p - y))), "rmse": float(np.sqrt(np.mean((p - y) ** 2))),
                "bg_mae": float(np.mean(np.abs(bg_err["p"] - bg_err["y"]))),
                "city_total": float(p.sum())}  # fmt: skip

    res = {"model": scores(pred), "baseline_a": scores(base_a), "baseline_b": scores(base_b),
           "target_total": float(y.sum()), "folds": folds,
           "blocks": len(blocks), "gq_total": float(blocks["gq"].sum())}  # fmt: skip
    # [D70] the margin: paired bootstrap of the held-out blocks (neighborhoods as a sensitivity)
    from coffee import margin as mg

    em, ea = np.abs(pred - y), np.abs(base_a - y)
    mfn = lambda idx: (float(em[idx].mean()), float(ea[idx].mean()))  # noqa: E731
    res["margin"] = mg.paired_share(mfn, len(y), higher_is_better=False)
    cl = {g: np.flatnonzero(groups == g) for g in np.unique(groups)}
    res["margin_neighborhoods"] = mg.paired_share(mfn, len(y), higher_is_better=False, clusters=cl)
    point = res["model"]["mae"] < res["baseline_a"]["mae"]
    res["status"] = mg.status(bool(point), res["margin"]["higher"])
    keep = res["status"] == "kept"
    res["keep"] = bool(keep)
    final = lgb.train(params, lgb.Dataset(X21[feats], np.log1p(y)), num_boost_round=400)
    if keep:
        hh_now = np.expm1(final.predict(X26[feats])).clip(min=0)
        method = "LightGBM on FY26 features (modeled)"
    else:
        hh_now = X26["units_cal"].to_numpy() * hh.to_numpy() * occ.to_numpy()
        method = f"baseline A on FY26 units (modeled; the model is {res['status']}, D17, D70)"
    out = pd.DataFrame({"geoid20": blocks["geoid20"], "hh_pop_2020": y, "gq_2020": blocks["gq"],
                        "hh_pop_now": hh_now, "pop_now": hh_now + blocks["gq"].to_numpy(),
                        "method": method})  # fmt: skip
    con.register("_p", out)
    con.execute("CREATE OR REPLACE TABLE pred_population AS SELECT * FROM _p")
    con.unregister("_p")
    imp = dict(zip(feats, final.feature_importance("gain").round(1).tolist(), strict=True))
    res.update({"method": method, "pop_now_total": float(out["pop_now"].sum()),
                "pop20_total": float(blocks["pop20"].sum()), "importance": imp,
                "features": feats})  # fmt: skip
    (ROOT / "models" / "population").mkdir(parents=True, exist_ok=True)
    (ROOT / "models" / "population" / "evaluation.json").write_text(
        json.dumps({"run_id": run_id, **res}, indent=2), encoding="utf-8")  # fmt: skip
    write_card(res, run_id)
    return res


def _status_text(res: dict) -> str:
    st = res.get("status", "kept" if res["keep"] else "dropped")
    return {"kept": "kept",
            "tied": "tied with baseline A; baseline A is the prediction, the model is context only",
            "dropped": "dropped; baseline A is the prediction"}[st]  # fmt: skip


def write_card(res: dict, run_id: str) -> None:
    m, a, b = res["model"], res["baseline_a"], res["baseline_b"]
    L = [
        "# Model card: population (current residents)",
        "",
        f"Run `{run_id}`. Status: **{_status_text(res)}**. "
        "Every modeling call is decided by the automated process, not human-reviewed. Predictions are **modeled**.",
        "",
        "## Target and data",
        "",
        f"2020 household population per Boston block (POP20 minus P5 group quarters; {res['blocks']:,} "
        f"blocks, {res['target_total']:,.0f} household residents, {res['gq_total']:,.0f} in group "
        "quarters). Features from the FY21 assessment (1 Jan 2020) by parcel point on surface, plus "
        "HOUSING20 and land area: "
        + ", ".join(res["features"])
        + ". Owner and mailing fields are never read.",
        "",
        "## Validation (GroupKFold by neighborhood, 5 folds, held out)",
        "",
        "| Prediction | MAE per block | RMSE per block | Block-group MAE | City total |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| LightGBM (log1p) | {m['mae']:.2f} | {m['rmse']:.2f} | {m['bg_mae']:.1f} | {m['city_total']:,.0f} |",
        f"| Baseline A: calibrated units x household size x occupancy (keep rule) | {a['mae']:.2f} | {a['rmse']:.2f} | {a['bg_mae']:.1f} | {a['city_total']:,.0f} |",
        f"| Baseline B: ACS block-group totals by 2020 shares (comparison only; uses the target) | {b['mae']:.2f} | {b['rmse']:.2f} | {b['bg_mae']:.1f} | {b['city_total']:,.0f} |",
        f"| Target | | | | {res['target_total']:,.0f} |",
        "",
        f"Keep rule: the model's held-out MAE must beat baseline A's ({m['mae']:.2f} vs "
        f"{a['mae']:.2f}), in at least 80% of 4,000 paired bootstrap resamples of the blocks: it beats "
        f"it in {res['margin']['higher']:.1%} (whole neighborhoods resampled: "
        f"{res['margin_neighborhoods']['higher']:.1%}) → **{res['status']}**. "
        + (
            f"RMSE is {'better' if m['rmse'] < a['rmse'] else 'worse'} than baseline A's "
            f"({m['rmse']:.2f} vs {a['rmse']:.2f}): "
            + (
                "the model also wins on large blocks."
                if m["rmse"] < a["rmse"]
                else "the model's errors on a few large blocks are larger than A's."
            )
        ),
        "",
        "Per fold (held-out neighborhoods): "
        + "; ".join(
            f"fold {f['fold']}: model {f['mae_model']:.2f}, A {f['mae_a']:.2f}"
            for f in res["folds"]
        )
        + ".",
        "",
        "## Prediction",
        "",
        f"{res['method']}; 2020 group quarters added back. Modeled current residents: "
        f"{res['pop_now_total']:,.0f} (2020 observed: {res['pop20_total']:,.0f}).",
        "",
        "## Limits and checks not run",
        "",
        "- The FY11 backtest needs 2010 block populations and the 2010-2020 block "
        "relationship file, which are not loaded; baseline B is reported side by side instead.",
        "- The city-total check against the Census city estimate (within 3%) is not run: that estimate is not "
        "loaded. The 2021-2025 ACS block-group comparison waits for its 21 Jan 2027 release.",
        "- Not run as a model check: whether blocks with completed projects from the city's large-project "
        "development pipeline gain modeled residents. The scenarios use that project list only to confirm housing "
        "change in candidate corridors (`reports/05_growth.md`).",
        "- Group quarters are held at 2020 values.",
        "",
        "## Feature importance (gain, final model)",
        "",
        *[f"- {k}: {v:,.0f}" for k, v in sorted(res["importance"].items(), key=lambda x: -x[1])],
        "",
    ]
    MODEL_CARD.parent.mkdir(parents=True, exist_ok=True)
    MODEL_CARD.write_text("\n".join(L), encoding="utf-8", newline="\n")
