"""Phase 5I: field validation under D51 and D63.

Site review becomes a desk check of every finalist: entrance (the frontage point and its snap),
frontage (parcel and land use), barriers (major-road crossings within 100 m), availability signs
(not observable at a desk), nearby cafés (coffee-first and brand doors within 400 m), zoning (S13)
and the coastal flood overlay (not loaded). Pedestrian counts and price checks are dropped under
their stop rules: they need a person in Boston, and the brands' menu prices sit on sites that bar
automated access or whose terms could not be read. The foot-traffic predictions are frozen (their
hash is recorded) so any later count remains an independent test. Decided by the automated process, not
human-reviewed (D51).
"""

from __future__ import annotations

import hashlib

import pandas as pd
from scipy.spatial import cKDTree


def finalists(con) -> pd.DataFrame:
    rows = []
    runs = con.execute("SELECT brand, pick FROM opt_runs GROUP BY 1, 2").df()
    for b, pick in zip(runs["brand"], runs["pick"], strict=True):
        rows.append((b, pick, "base-setting pick"))
    rob = con.execute("""
        SELECT r.brand, r.corridor_id, r.candidate_id FROM cand_rank r
        QUALIFY row_number() OVER (PARTITION BY r.brand, r.corridor_id ORDER BY r.score_a50 DESC) = 1""").df()
    top = rob.merge(con.execute("""SELECT brand, top3_corridors FROM opt_runs""").df()
                    .assign(c=lambda d: d["top3_corridors"].str.split("; ")).explode("c")
                    .groupby(["brand", "c"]).size().rename("runs").reset_index(),
                    left_on=["brand", "corridor_id"], right_on=["brand", "c"])  # fmt: skip
    top = top.sort_values("runs", ascending=False).groupby("brand").head(5)
    for r in top.itertuples():
        rows.append(
            (r.brand, r.candidate_id, f"best site of a top corridor ({r.runs} of 180 runs)")
        )
    df = pd.DataFrame(rows, columns=["brand", "candidate_id", "why"]).drop_duplicates(
        ["brand", "candidate_id"]
    )
    return df


def review_rows(con, f: pd.DataFrame) -> pd.DataFrame:
    """Desk site review for (brand, candidate_id, why) rows."""
    c = con.execute("SELECT * FROM cand_point").df().set_index("candidate_id")
    comp = con.execute("SELECT x, y FROM net_point WHERE kind = 'competitor'").df()
    doors = con.execute("SELECT x, y, brand FROM net_point WHERE kind = 'door'").df()
    cross = con.execute(
        "SELECT ST_X(geom) AS x, ST_Y(geom) AS y FROM net_node WHERE major_crossing"
    ).df()
    tc, td, tx = (cKDTree(d[["x", "y"]].to_numpy()) for d in (comp, doors, cross))
    surv = con.execute("SELECT * FROM pred_survival").df() if _has(con, "pred_survival") else None
    suit = (
        con.execute("SELECT * FROM pred_suitability").df()
        if _has(con, "pred_suitability")
        else None
    )
    sales = con.execute("SELECT * FROM proj_sales").df() if _has(con, "proj_sales") else None
    rows = []
    for r in f.itertuples():
        k = c.loc[r.candidate_id]
        xy = (k["fx"], k["fy"])
        nb_d = td.query_ball_point(xy, 400)
        row = {
            "brand": r.brand, "candidate_id": r.candidate_id, "why_finalist": r.why,
            "corridor_id": k["corridor_id"],
            "entrance": f"frontage point of parcel {k['gis_id']} snapped to {k['street']} "
                        f"({k['connector_m']:.0f} m connector)",
            "frontage": f"land use {k['land_use']}; plausible (connector at most 60 m)",
            "barriers": f"{len(tx.query_ball_point(xy, 100))} major-road crossings within 100 m",
            "availability_signs": "not observable at a desk (no site visit, D51)",
            "nearby_cafes": f"{len(tc.query_ball_point(xy, 400))} coffee-first, "
                            f"{sum(doors['brand'].iloc[i] == 'Dunkin' for i in nb_d)} Dunkin', "
                            f"{sum(doors['brand'].iloc[i] == 'Starbucks' for i in nb_d)} Starbucks within 400 m",
            "zoning": k["zoning"] + (" (zoning question)" if k["zoning_question"] else ""),
            "flood": k["flood_overlay"], "status": k["status"],
            "review": "desk check, decided by the automated process, not human-reviewed (D51)",
        }  # fmt: skip
        for name, df, col in (("survival_5y_modeled", surv, "s5_modeled"),
                              ("suitability_pct_modeled", suit, "suitability_pct"),
                              ("net_sales_p50_projected", sales, "net_p50")):  # fmt: skip
            if df is not None:
                m = df[(df["candidate_id"] == r.candidate_id) & (df["brand"] == r.brand)]
                row[name] = float(m[col].iloc[0]) if len(m) else None
        rows.append(row)
    return pd.DataFrame(rows)


def run(con, run_id: str) -> dict:
    out = review_rows(con, finalists(con))
    con.register("_f", out)
    con.execute("CREATE OR REPLACE TABLE desk_site_review AS SELECT * FROM _f")
    con.unregister("_f")
    h = hashlib.sha256()
    for e, p50 in con.execute(
        "SELECT edge_id, p50 FROM pred_foot_traffic ORDER BY edge_id"
    ).fetchall():
        h.update(f"{e}:{p50!r};".encode())
    res = {"finalists": int(len(out)), "foot_traffic_frozen_sha256": h.hexdigest(),
           "dropped": {"pedestrian_counts": "needs a person in Boston (stop rule, D63)",
                       "price_checks": "needs in-store or menu-page checks; brand sites bar automated access or terms unread (D52, D63)"}}  # fmt: skip
    from coffee.scenarios.cards import field_report

    field_report(out, res, run_id)
    return res


def _has(con, t: str) -> bool:
    return bool(con.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                            [t]).fetchall()[0][0])  # fmt: skip
