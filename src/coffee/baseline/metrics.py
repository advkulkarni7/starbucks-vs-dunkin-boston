"""Phase 4A metrics [D59]. Walk times are **modeled** (80 m/min on the OSM graph); residents and jobs
are **observed** (2020 Census, LODES 2024); modeled current residents join after 4B.

An origin's state is reached, beyond (no door within 20 min), disconnected (on a minor component
with no door reached) or unknown (its snap failed or was excluded). Unknown weight stays in every
denominator: the lower bound counts it as not reached and the upper bound as reached.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from coffee import SEED

THRESHOLDS = (300, 600, 900)
TIE_S = 60.0
TIE_PP = 1.0  # [D59] Q1 and Q3: reach shares within 1 percentage point are a tie
BRANDS = ("Dunkin", "Starbucks")
DRAWS = 1000


def origins(con) -> pd.DataFrame:
    """Every Boston origin with weights, state and neighborhood (quarantined ones included as
    unknown, with their weight)."""
    df = con.execute("""
        SELECT p.point_id, p.kind, p.ref_id AS geoid20, coalesce(p.pop_w, 0) AS pop,
               coalesce(p.jobs_w, 0) AS jobs, p.snap_status, p.resolution, p.component,
               p.x, p.y, n.neighborhood
        FROM net_point p
        LEFT JOIN geo_neighborhood n ON ST_Within(p.geom, n.geom)
        WHERE p.kind IN ('origin', 'origin_extra')""").df()
    df["neighborhood"] = df["neighborhood"].fillna("(outside the S09 neighborhoods)")
    df["reviewed"] = (df["snap_status"].isin(["ok", "flagged"])) | df["resolution"].fillna(
        "").str.startswith("moved")  # fmt: skip
    df["unknown"] = df["snap_status"] == "quarantined"
    return df


def door_sets(con) -> pd.DataFrame:
    """Every door with its brand and the sets it belongs to."""
    return con.execute("""
        SELECT a.point_id AS door_id, a.kind, a.brand, a.ref_id,
               coalesce(o.eligible_primary, FALSE) AS primary_set,
               coalesce(o.eligible_secondary, FALSE) AS secondary_set,
               a.kind = 'context_store' AS context, a.kind = 'logan_counter' AS logan,
               a.x, a.y
        FROM access_door a LEFT JOIN dim_outlet o ON o.outlet_id = a.ref_id""").df()


def best_times(od: pd.DataFrame, doors: pd.DataFrame, mask: pd.Series, o_ids) -> pd.DataFrame:
    """Per origin and brand: the shortest walk to a door in ``mask`` (inf when none within the
    stored pairs), and the count of such doors within each threshold."""
    keep = set(doors.loc[mask, "door_id"])
    sub = od[od["door_id"].isin(keep)]
    out = pd.DataFrame(index=pd.Index(o_ids, name="point_id"))
    for b in BRANDS:
        s = sub[sub["brand"] == b]
        out[f"t_{b}"] = s.groupby("origin_id")["total_s"].min().reindex(out.index).fillna(np.inf)
        for th in THRESHOLDS:
            out[f"n_{b}_{th}"] = (s[s["total_s"] <= th].groupby("origin_id").size()
                                  .reindex(out.index).fillna(0).astype(int))  # fmt: skip
    return out


def state(o: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    reached = np.isfinite(t[[f"t_{b}" for b in BRANDS]]).any(axis=1).to_numpy()
    s = np.where(o["unknown"], "unknown",
                 np.where(reached, "reached",
                          np.where(o["component"] != 0, "disconnected", "beyond")))  # fmt: skip
    return pd.Series(s, index=o.index)


def reach(o: pd.DataFrame, t: pd.DataFrame, w: str, th: float) -> dict:
    """Reach with bounds for each brand, and the four groups plus unknown (all as weights)."""
    W = o[w].to_numpy()
    unk = o["unknown"].to_numpy()
    total = W.sum()
    d = (t["t_Dunkin"].to_numpy() <= th) & ~unk
    s = (t["t_Starbucks"].to_numpy() <= th) & ~unk
    groups = {"dunkin_only": W[d & ~s].sum(), "starbucks_only": W[s & ~d].sum(),
              "both": W[d & s].sum(), "neither": W[~d & ~s & ~unk].sum(), "unknown": W[unk].sum()}  # fmt: skip
    out = {"total": total, "groups": groups}
    for b, m in (("Dunkin", d), ("Starbucks", s)):
        lo = W[m].sum()
        out[b] = {"reach": lo, "lower": lo, "upper": lo + W[unk].sum(),
                  "share": lo / total if total else np.nan}  # fmt: skip
    return out


def advantage(o: pd.DataFrame, t: pd.DataFrame, w: str) -> dict:
    """Relative walk advantage (Starbucks seconds minus Dunkin' seconds), +-60 s tie."""
    W = o[w].to_numpy()
    known = ~o["unknown"].to_numpy()
    td, ts = t["t_Dunkin"].to_numpy(), t["t_Starbucks"].to_numpy()
    both_out = ~np.isfinite(td) & ~np.isfinite(ts)
    with np.errstate(invalid="ignore"):
        diff = np.where(both_out, 0.0, ts - td)
    dun = known & ~both_out & (diff > TIE_S)
    sta = known & ~both_out & (diff < -TIE_S)
    tie = known & ~both_out & ~dun & ~sta
    return {"dunkin_closer": W[dun].sum(), "starbucks_closer": W[sta].sum(), "tie": W[tie].sum(),
            "neither_within_20_min": W[known & both_out].sum(), "unknown": W[~known].sum()}  # fmt: skip


def wquantile(x: np.ndarray, w: np.ndarray, q: float) -> float:
    """Weighted quantile; inf means the quantile falls in the censored mass (over 20 min)."""
    order = np.argsort(x)
    x, w = x[order], w[order]
    c = np.cumsum(w)
    if c[-1] == 0:
        return np.nan
    return float(x[np.searchsorted(c, q * c[-1])])


def equal_footprint(o: pd.DataFrame, od: pd.DataFrame, doors: pd.DataFrame, setcol: str,
                    w: str, th: float = 600.0, external: str = "none") -> dict:  # fmt: skip
    """[Q2] k = the smaller chain's in-city count; 1,000 seeded draws of k from the larger chain.
    ``external``: "none" (Boston stores only) or "fixed" (each brand's context stores kept)."""
    city = doors[doors[setcol]]
    counts = city.groupby("brand").size().reindex(list(BRANDS)).fillna(0).astype(int)
    big, small = (("Dunkin", "Starbucks") if counts["Dunkin"] >= counts["Starbucks"]
                  else ("Starbucks", "Dunkin"))  # fmt: skip
    k = int(counts[small])
    oid = o.loc[~o["unknown"], "point_id"].to_numpy()
    W = o.set_index("point_id").loc[oid, w].to_numpy()
    pos = {p: i for i, p in enumerate(oid)}

    def tmat(brand):
        ids = list(city.loc[city["brand"] == brand, "door_id"])
        ext = list(doors.loc[doors["context"] & (doors["brand"] == brand), "door_id"]) if (
            external == "fixed") else []  # fmt: skip
        sub = od[od["door_id"].isin(ids + ext) & od["origin_id"].isin(pos)]
        cols = {d: j for j, d in enumerate(ids + ext)}
        m = np.full((len(oid), len(cols)), np.inf)
        m[sub["origin_id"].map(pos).to_numpy(), sub["door_id"].map(cols).to_numpy()] = sub[
            "total_s"
        ]
        return m[:, : len(ids)], m[:, len(ids) :]

    big_city, big_ext = tmat(big)
    small_city, small_ext = tmat(small)

    def r(city_cols, ext):
        best = np.min(np.hstack([city_cols, ext]), axis=1) if city_cols.shape[1] + ext.shape[1] else (
            np.full(len(oid), np.inf))  # fmt: skip
        return float(W[best <= th].sum())

    rng = np.random.default_rng(SEED)
    draws = np.array([r(big_city[:, rng.choice(big_city.shape[1], k, replace=False)], big_ext)
                      for _ in range(DRAWS)])  # fmt: skip
    full_big, full_small = r(big_city, big_ext), r(small_city, small_ext)
    total = float(o[w].sum())
    return {"larger": big, "smaller": small, "k": k, "n_larger": int(counts[big]),
            "reach_larger": full_big, "reach_smaller": full_small,
            "draw_mean": float(draws.mean()), "draw_p10": float(np.percentile(draws, 10)),
            "draw_p90": float(np.percentile(draws, 90)),
            "lead": full_big - full_small, "extra_stores": full_big - float(draws.mean()),
            "placement": float(draws.mean()) - full_small,
            "share_draws_beating_smaller": float(np.mean(draws > full_small)),
            "total": total, "threshold_s": th, "external": external}  # fmt: skip


def leader(share_d: float, share_s: float) -> str:
    gap = (share_d - share_s) * 100
    return "tie" if abs(gap) <= TIE_PP else ("Dunkin" if gap > 0 else "Starbucks")


def signature(o: pd.DataFrame, od: pd.DataFrame, ot: pd.DataFrame, dt: pd.DataFrame,
              doors: pd.DataFrame, setcol: str, ent_station: dict,
              budgets=(60, 120, 180, 300)) -> dict:  # fmt: skip
    """Origins within 15 min of a rapid-transit entrance (that entrance fixed for both brands):
    extra walk to pass a brand's door on the way, by budget; plus alternate-entrance and
    alternate-station scenarios, and cases where the nearest café is not the smallest detour."""
    ent = ot.sort_values("total_s")
    first = ent.groupby("from_id").head(1).set_index("from_id")
    out = {"eligible": first.index.size}
    city = set(doors.loc[doors[setcol], "door_id"])
    dtt = dt[dt["from_id"].isin(city)]
    odc = od[od["door_id"].isin(city)][["origin_id", "door_id", "brand", "total_s"]]

    def extra(entry: pd.DataFrame) -> pd.DataFrame:
        j = odc.merge(entry[["entrance_id", "total_s"]].rename(columns={"total_s": "direct"}),
                      left_on="origin_id", right_index=True)  # fmt: skip
        j = j.merge(dtt[["from_id", "entrance_id", "total_s"]].rename(
            columns={"from_id": "door_id", "total_s": "leg2"}), on=["door_id", "entrance_id"])  # fmt: skip
        j["via"] = j["total_s"] + j["leg2"]
        j["extra"] = j["via"] - j["direct"]
        return j

    j = extra(first)
    best = j.groupby(["origin_id", "brand"])["extra"].min().unstack()
    W = o.set_index("point_id")
    for w in [x for x in ("pop", "jobs", "pop_now") if x in o]:  # modeled current residents too, when present
        base = W.loc[first.index, w].sum()
        out[w] = {"eligible_weight": float(base)}
        for b in BRANDS:
            e = best[b] if b in best else pd.Series(dtype=float)
            out[w][b] = {str(bu): float(W.loc[e[e <= bu].index, w].sum() / base) if base else np.nan
                         for bu in budgets}  # fmt: skip
    # nearest café vs smallest detour
    near = j.loc[
        j.groupby(["origin_id", "brand"])["total_s"].idxmin(), ["origin_id", "brand", "door_id"]
    ]
    small = j.loc[
        j.groupby(["origin_id", "brand"])["extra"].idxmin(), ["origin_id", "brand", "door_id"]
    ]
    cmp_ = near.merge(small, on=["origin_id", "brand"], suffixes=("_near", "_detour"))
    out["nearest_not_smallest_detour"] = {
        b: int((cmp_.query("brand == @b")["door_id_near"] != cmp_.query("brand == @b")["door_id_detour"]).sum())
        for b in BRANDS}  # fmt: skip
    # alternate entrance (second-nearest entrance of the same station) and alternate station
    ent["station"] = ent["entrance_id"].map(ent_station)
    alt_e, alt_s = [], []
    for oid, g in ent.groupby("from_id", sort=False):
        g = g.reset_index(drop=True)
        st0 = g.loc[0, "station"]
        same = g[(g["station"] == st0) & (g.index > 0)]
        other = g[g["station"] != st0]
        if len(same):
            alt_e.append((oid, same.iloc[0]["entrance_id"], same.iloc[0]["total_s"]))
        if len(other):
            alt_s.append((oid, other.iloc[0]["entrance_id"], other.iloc[0]["total_s"]))
    for name, rows in (("alternate_entrance", alt_e), ("alternate_station", alt_s)):
        entry = pd.DataFrame(rows, columns=["from_id", "entrance_id", "total_s"]).set_index(
            "from_id"
        )
        jj = extra(entry)
        bb = jj.groupby(["origin_id", "brand"])["extra"].min().unstack()
        base = W.loc[entry.index, "pop"].sum()
        out[name] = {"origins": len(entry), "pop": float(base)} | {
            b: float(W.loc[bb[b][bb[b] <= 120].index, "pop"].sum() / base)
            if b in bb and base else np.nan for b in BRANDS}  # fmt: skip
    return out
