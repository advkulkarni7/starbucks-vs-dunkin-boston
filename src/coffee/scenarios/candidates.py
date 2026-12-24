"""Phase 5A: candidate sites, corridors and gains [D41, D44, D63, D64].

Candidates: FY26 parcels (S12) with commercial or mixed-use land use (C, CC, RC) that no brand
outlet occupies. Each gets a frontage point: the point of the parcel's outline nearest the
walkable street it faces (never a centroid), snapped to that street (the near-side sidewalk).
No plausible frontage (street over 60 m away) excludes it. At most one point per 100 m: points are
kept greedily by the residents and jobs within 400 m, seeded order for ties. Flags: zoning
subdistrict (S13); the coastal flood overlay is not loaded (S35), so it reads "not checked".
Corridors: points on one named street spine, chained while consecutive points are within 400 m
(a 5-minute walk at 80 m/min).

Gains per brand, candidate and weight (10 minutes, primary set; 2020 residents, jobs, modeled
current residents): gross catchment, prior overlap, new reach, rival-only, neither, rival-unknown,
new reach that already has a third café, shorter-walk gain (already reached, at least 60 s faster),
reassignment exposure (the candidate becomes the nearest door), and new reach under an uncertain
inventory (plausible unresolved outlets counted as existing). Identities: gross = new + overlap;
new = rival-only + neither + rival-unknown. Walk times are **modeled**.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from coffee import SEED
from coffee.network import route as r

LAND_USE = ("C", "CC", "RC")
SPACING_M, FRONTAGE_M, CORRIDOR_M = 100.0, 60.0, 400.0
T = 600.0
CATCH = 900.0


def build_candidates(con, nw: r.Network) -> pd.DataFrame:
    lu = ", ".join(f"'{x}'" for x in LAND_USE)
    parcels = con.execute(f"""
        WITH p AS (SELECT gis_id, any_value(land_use) AS land_use, any_value(geom) AS geom
                   FROM geo_parcel GROUP BY 1)
        SELECT gis_id, land_use, ST_X(ST_PointOnSurface(geom)) AS cx,
               ST_Y(ST_PointOnSurface(geom)) AS cy
        FROM p
        WHERE land_use IN ({lu})
          AND gis_id NOT IN (SELECT DISTINCT g.gis_id FROM dim_outlet o
                             JOIN geo_record_parcel g ON g.record_id = o.point_from
                             WHERE g.gis_id IS NOT NULL)""").df()
    main = nw.snappable & (nw.component[nw.u] == 0)
    nwm = r.Network(nw.node_id, nw.xy, nw.u, nw.v, nw.length, nw.direction, nw.major_crossing,
                    nw.component, main)  # fmt: skip
    s0 = nwm.snap(parcels[["cx", "cy"]].to_numpy())
    parcels["sx"], parcels["sy"] = s0["snap_xy"][:, 0], s0["snap_xy"][:, 1]
    con.register("_pc", parcels)
    front = con.execute("""
        WITH p AS (SELECT gis_id, any_value(geom) AS geom FROM geo_parcel GROUP BY 1)
        SELECT c.gis_id, ST_X(f) AS fx, ST_Y(f) AS fy
        FROM _pc c JOIN p USING (gis_id),
             LATERAL (SELECT ST_ClosestPoint(ST_Boundary(p.geom), ST_Point(c.sx, c.sy)) AS f)""").df()
    con.unregister("_pc")
    c = parcels.merge(front, on="gis_id")
    s = nwm.snap(c[["fx", "fy"]].to_numpy())
    c["segment"], c["t"], c["connector_m"] = s["segment"], s["t"], s["connector_m"]
    c["component"], c["snap_status"] = s["component"], s["status"]
    # a stable order first, so the seeded tie-breaks and the thinning are reproducible
    c = c[c["connector_m"] <= FRONTAGE_M].sort_values("gis_id").reset_index(drop=True)
    # thin to one point per 100 m, keeping the denser site first (seeded ties)
    o = con.execute("SELECT x, y, coalesce(pop_w, 0) + coalesce(jobs_w, 0) AS w FROM net_point "
                    "WHERE kind IN ('origin', 'origin_extra')").df()  # fmt: skip
    ot = cKDTree(o[["x", "y"]].to_numpy())
    c["density_400"] = [
        o["w"].to_numpy()[i].sum() for i in ot.query_ball_point(c[["fx", "fy"]].to_numpy(), 400)
    ]
    rng = np.random.default_rng(SEED)
    c["tie"] = rng.random(len(c))
    c = c.sort_values(["density_400", "tie"], ascending=[False, True]).reset_index(drop=True)
    tree = cKDTree(c[["fx", "fy"]].to_numpy())
    keep = np.ones(len(c), dtype=bool)
    for i in range(len(c)):
        if keep[i]:
            for j in tree.query_ball_point(c.loc[i, ["fx", "fy"]].to_numpy(), SPACING_M):
                if j > i:
                    keep[j] = False
    c = c[keep].reset_index(drop=True)
    c["candidate_id"] = "K-" + c["gis_id"]
    return c


def street_names(con, nw: r.Network, xy: np.ndarray) -> np.ndarray:
    """The nearest named street (not a footway, path, steps or service way) for each point: the
    corridor spine, since sidewalks in OSM are usually unnamed."""
    e = con.execute("""SELECT name, highway FROM net_edge ORDER BY edge_id""").df()
    named = e["name"].notna().to_numpy() & ~e["highway"].isin(
        ["footway", "path", "steps", "corridor", "cycleway", "service", "track"]).to_numpy()  # fmt: skip
    nwn = r.Network(nw.node_id, nw.xy, nw.u, nw.v, nw.length, nw.direction, nw.major_crossing,
                    nw.component, named)  # fmt: skip
    s = nwn.snap(xy)
    return e["name"].to_numpy()[s["segment"]]


def flag_and_corridor(con, c: pd.DataFrame, nw: r.Network | None = None) -> pd.DataFrame:
    from coffee import ROOT
    from coffee.governance import latest_accepted

    con.register("_c", c[["candidate_id", "fx", "fy", "segment"]])
    s13 = latest_accepted(con, "S13", "zoning_subdistricts")
    z = con.execute(f"""
        WITH z AS (SELECT Subdistrict_Type || ' (' || Zoning_Subdistrict || ', '
                          || Zoning_District || ')' AS zoning, Subdistrict_Use AS zoning_use, geom
                   FROM ST_Read('{(ROOT / s13["path"]).as_posix()}',
                                allowed_drivers = ['GeoJSONSeq']))
        SELECT c.candidate_id, any_value(z.zoning) AS zoning, any_value(z.zoning_use) AS zoning_use
        FROM _c c JOIN z
          ON ST_Within(ST_Transform(ST_Point(c.fx, c.fy), 'EPSG:26986', 'EPSG:4326'), z.geom)
        GROUP BY 1""").df()
    flags = con.execute("""
        SELECT c.candidate_id,
               ST_Within(ST_Point(c.fx, c.fy), b.geom) AS in_s08,
               ST_DWithin(ST_Point(c.fx, c.fy), b.geom, 100) AS within_100m,
               e.name AS street
        FROM _c c, geo_boundary b
        LEFT JOIN (SELECT edge_id, name FROM net_edge) e ON e.edge_id = c.segment""").df()
    con.unregister("_c")
    c = c.merge(flags, on="candidate_id", how="left")
    c = c.merge(z, on="candidate_id", how="left")
    c["zoning"] = c["zoning"].fillna("no subdistrict found")
    c["zoning_question"] = ~c["zoning_use"].fillna("").isin(["Commercial", "Business", "Mixed-Use"])
    c["flood_overlay"] = "not checked (S35 not loaded)"
    c["status"] = np.where(c["in_s08"], "candidate",
                           np.where(c["within_100m"], "shore_review (D41)", "context (D44)"))  # fmt: skip
    # corridors: one named street spine, consecutive points within 400 m
    if nw is not None:
        c["street"] = street_names(con, nw, c[["fx", "fy"]].to_numpy())
    c["street"] = c["street"].fillna("(unnamed way)")
    c["corridor_id"] = None
    for street, g in c.groupby("street"):
        pts = g[["fx", "fy"]].to_numpy()
        tree = cKDTree(pts)
        comp = -np.ones(len(g), dtype=int)
        k = 0
        for i in range(len(g)):
            if comp[i] >= 0:
                continue
            stack = [i]
            comp[i] = k
            while stack:
                x = stack.pop()
                for j in tree.query_ball_point(pts[x], CORRIDOR_M):
                    if comp[j] < 0:
                        comp[j] = k
                        stack.append(j)
            k += 1
        c.loc[g.index, "corridor_id"] = [f"{street} #{n + 1}" for n in comp]
    return c


def catchments(
    con, nw: r.Network, c: pd.DataFrame, speed: float = 80.0
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(candidate, origin, total_s) within 15 minutes, and (candidate, entrance, total_s)."""
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    origins = pts[
        pts["kind"].isin(["origin", "origin_extra"]) & (pts["snap_status"] != "quarantined")
    ].reset_index(drop=True)
    ent = con.execute("SELECT * FROM transit_entrance").df()
    snaps = [{"segment": d["segment"].to_numpy(), "t": d["t"].to_numpy(),
              "component": d["component"].to_numpy()} for d in (origins, c, ent)]  # fmt: skip
    m = nw.matrix(snaps, speed)
    sp = speed / 60.0
    on = np.arange(nw.n, nw.n + len(origins))
    cn = np.arange(on[-1] + 1, on[-1] + 1 + len(c))
    en = np.arange(cn[-1] + 1, cn[-1] + 1 + len(ent))
    rt = m.T.tocsr()
    oc, cc, ec = (d["connector_m"].to_numpy() / sp for d in (origins, c, ent))
    rows = []
    for k in range(0, len(cn), 40):
        dist = np.atleast_2d(dijkstra(rt, directed=True, indices=cn[k : k + 40], limit=CATCH))[
            :, on
        ]
        ci, oi = np.nonzero(np.isfinite(dist))
        tot = dist[ci, oi] + oc[oi] + cc[k + ci]
        ok = tot <= CATCH
        rows.append(pd.DataFrame({"candidate_id": c["candidate_id"].to_numpy()[k + ci[ok]],
                                  "origin_id": origins["point_id"].to_numpy()[oi[ok]],
                                  "total_s": tot[ok]}))  # fmt: skip
    catch = pd.concat(rows, ignore_index=True)
    dist = np.atleast_2d(dijkstra(rt, directed=True, indices=en, limit=1500.0))[:, cn]
    ei, ci = np.nonzero(np.isfinite(dist))
    to_ent = pd.DataFrame({"candidate_id": c["candidate_id"].to_numpy()[ci],
                           "entrance_id": ent["point_id"].to_numpy()[ei],
                           "total_s": dist[ei, ci] + cc[ci] + ec[ei]})  # fmt: skip
    return catch, to_ent


def gains(con, catch: pd.DataFrame, weights: list[str]) -> pd.DataFrame:
    """One row per candidate, brand and weight, with the identity components."""
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    unresolved = con.execute("""
        SELECT a.origin_id, o.brand, MIN(a.total_s) AS t
        FROM od_access a JOIN access_door d ON d.point_id = a.door_id
        JOIN dim_outlet o ON o.outlet_id = d.ref_id
        WHERE o.access_tier = 'unresolved' GROUP BY 1, 2""").df()
    cat = catch[catch["total_s"] <= T].copy()
    out = []
    rival = {"Dunkin": "Starbucks", "Starbucks": "Dunkin"}
    for b in ("Dunkin", "Starbucks"):
        tb = mart[f"t_{b.lower()}_primary_set"]
        tr = mart[f"t_{rival[b].lower()}_primary_set"]
        g = cat.join(mart[weights + ["state", "t_competitor"]], on="origin_id")
        g["has_b"] = g["origin_id"].map(tb) <= T
        g["has_r"] = g["origin_id"].map(tr) <= T
        g["unknown"] = g["state"] == "unknown"
        g["third"] = g["origin_id"].map(mart["t_competitor"]) <= T
        g["faster"] = g["has_b"] & (g["total_s"] <= g["origin_id"].map(tb) - 60)
        g["reassign"] = g["has_b"] & (g["total_s"] < g["origin_id"].map(tb))
        ub = unresolved[unresolved["brand"] == b].set_index("origin_id")["t"]
        g["has_b_unres"] = g["has_b"] | (g["origin_id"].map(ub) <= T)
        for w in weights:
            agg = g.groupby("candidate_id").apply(lambda x, w=w: pd.Series({
                "gross": x[w].sum(),
                "overlap": x.loc[x["has_b"], w].sum(),
                "new": x.loc[~x["has_b"], w].sum(),
                "rival_only": x.loc[~x["has_b"] & x["has_r"] & ~x["unknown"], w].sum(),
                "neither": x.loc[~x["has_b"] & ~x["has_r"] & ~x["unknown"], w].sum(),
                "rival_unknown": x.loc[~x["has_b"] & x["unknown"], w].sum(),
                "new_with_third_cafe": x.loc[~x["has_b"] & x["third"], w].sum(),
                "shorter_walk": x.loc[x["faster"], w].sum(),
                "reassignment": x.loc[x["reassign"], w].sum(),
                "new_uncertain_inventory": x.loc[~x["has_b_unres"], w].sum(),
            }), include_groups=False).reset_index()  # fmt: skip
            agg["brand"], agg["weight"] = b, w
            out.append(agg)
    return pd.concat(out, ignore_index=True)


def identities(g: pd.DataFrame) -> dict:
    a = np.abs(g["gross"] - (g["new"] + g["overlap"]))
    b = np.abs(g["new"] - (g["rival_only"] + g["neither"] + g["rival_unknown"]))
    tol = 1e-6 * np.maximum(1.0, g["gross"].to_numpy())
    return {"gross_identity": bool((a <= tol).all()), "new_identity": bool((b <= tol).all()),
            "rows": int(len(g))}  # fmt: skip


def rank(
    con, g: pd.DataFrame, to_ent: pd.DataFrame, catch: pd.DataFrame, c: pd.DataFrame
) -> pd.DataFrame:
    """Pareto frontier on new residents and jobs, the alpha scores and the commuter ranking."""
    totals = con.execute("SELECT SUM(pop), SUM(jobs) FROM mart_origin_access").fetchall()[0]
    wide = g.pivot_table(
        index=["candidate_id", "brand"], columns="weight", values="new"
    ).reset_index()
    wide["R"] = wide["pop"] / totals[0]
    wide["J"] = wide["jobs"] / totals[1]
    for a in (1.0, 0.75, 0.5, 0.25, 0.0):
        wide[f"score_a{round(a * 100)}"] = 100 * (a * wide["R"] + (1 - a) * wide["J"])
    wide["pareto"] = False
    for _b, sub in wide.groupby("brand"):
        v = sub[["pop", "jobs"]].to_numpy()
        dom = np.array([((v >= x).all(axis=1) & (v > x).any(axis=1)).any() for x in v])
        wide.loc[sub.index, "pareto"] = ~dom
    # commuter ranking: eligible origins newly within a 2-minute detour via the candidate
    ot = con.execute("SELECT from_id AS origin_id, entrance_id, total_s FROM od_transit").df()
    first = ot.sort_values("total_s").groupby("origin_id").head(1).set_index("origin_id")
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    sig = {}
    for b in ("Dunkin", "Starbucks"):
        dt = con.execute(f"""SELECT d.from_id AS door_id, d.entrance_id, d.total_s FROM door_transit d
                             JOIN access_door a ON a.point_id = d.from_id
                             JOIN dim_outlet o ON o.outlet_id = a.ref_id
                             WHERE o.brand = '{b}' AND o.eligible_primary""").df()  # fmt: skip
        od = con.execute(f"""SELECT a.origin_id, a.door_id, a.total_s FROM od_access a
                             JOIN access_door d ON d.point_id = a.door_id
                             JOIN dim_outlet o ON o.outlet_id = d.ref_id
                             WHERE o.brand = '{b}' AND o.eligible_primary""").df()  # fmt: skip
        j = od.merge(
            first[["entrance_id", "total_s"]].rename(columns={"total_s": "direct"}),
            left_on="origin_id",
            right_index=True,
        )
        j = j.merge(dt.rename(columns={"total_s": "leg2"}), on=["door_id", "entrance_id"])
        have = set(j.loc[j["total_s"] + j["leg2"] - j["direct"] <= 120, "origin_id"])
        sig[b] = have
    elig_w = mart.loc[mart.index.intersection(first.index), "pop"].sum()
    cj = catch[catch["origin_id"].isin(first.index)].merge(
        first[["entrance_id", "total_s"]].rename(columns={"total_s": "direct"}),
        left_on="origin_id",
        right_index=True,
    )
    cj = cj.merge(to_ent.rename(columns={"total_s": "leg2"}), on=["candidate_id", "entrance_id"])
    cj = cj[cj["total_s"] + cj["leg2"] - cj["direct"] <= 120]
    for b in ("Dunkin", "Starbucks"):
        new = cj[~cj["origin_id"].isin(sig[b])]
        share = new.join(mart["pop"], on="origin_id").groupby("candidate_id")["pop"].sum() / elig_w
        m = wide["brand"] == b
        wide.loc[m, "commuter_share"] = wide.loc[m, "candidate_id"].map(share).fillna(0).to_numpy()
    return wide.merge(
        c[["candidate_id", "corridor_id", "street", "status", "zoning", "land_use"]],
        on="candidate_id",
    )
