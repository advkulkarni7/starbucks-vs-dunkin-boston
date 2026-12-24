"""``python -m coffee network``: Phase 3 steps graph, snap, route, features, showcase, checks.

Every step writes a run log. Settings come from config/boston.json (speeds, thresholds, snap
limits, crossing penalty). Points and matrices are EPSG:26986. Calls are decided by the automated process, not
human-reviewed (D51); the hand checks are desk checks of rendered route maps.
"""

from __future__ import annotations

import io
import json
import random
import sys
import zipfile
from collections import Counter

import numpy as np
import pandas as pd

from coffee import ROOT, SEED
from coffee.network import graph as g
from coffee.network import route as r

STEPS = ["graph", "snap", "route", "features", "showcase", "checks"]
PILOTS = {"allston_border": ["Allston"], "north_station": ["West End"]}
DOOR_RADIUS_M = 2500
EXTRA_PER_M2 = 250_000
CACHE = ROOT / "data" / "interim" / "network" / "cache"
REPORTS = ROOT / "reports"


def _setting(cfg, key: str):
    return cfg.setting(key)


# ------------------------------------------------------------------------------------------ graph
def step_graph(cfg, con, run_id: str) -> dict:
    from coffee.governance import latest_accepted

    s11 = latest_accepted(con, "S11", "massachusetts")
    meta = g.build(con, (ROOT / s11["path"]).as_posix())
    meta["extract"] = s11["path"]
    meta["extract_sha256"] = s11.get("sha256")
    folder = g.save(con, meta)
    meta["files"] = folder.relative_to(ROOT).as_posix()
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    by = q("""SELECT highway, COUNT(*), round(SUM(length_m) / 1000, 1) FROM net_edge
              GROUP BY 1 ORDER BY 3 DESC""")
    comp = q("""SELECT component = 0 AS main, COUNT(DISTINCT component), COUNT(*)
                FROM net_node GROUP BY 1 ORDER BY 1 DESC""")
    lines = [
        "# Phase 3: the walking graph",
        "",
        f"Run `{run_id}`. Built from `{meta['extract']}` (Geofabrik Massachusetts extract) under "
        f"the D55 rules, for Boston (S08) plus {meta['buffer_m']} m. EPSG:26986. Graph hash "
        f"`{meta['graph_hash']}`. (c) OpenStreetMap contributors, ODbL.",
        "",
        f"- Nodes {meta['nodes']:,}; directed or two-way edges {meta['edges']:,}.",
        f"- Barrier nodes removed (turnstile, fence, wall, private gate): {meta['blocked_nodes']}.",
        f"- Crossing nodes on primary, secondary or trunk ways: {meta['major_crossings']:,} "
        "(the +15 s scenario).",
        f"- Components: {meta['components']}; the main one holds "
        f"{meta['main_component_nodes']:,} nodes, the others {meta['nodes_outside_main']:,}. "
        "They are kept, never patched (a point on one is a real disconnection, D56).",
        "",
        "| Highway | Edges | km |",
        "| --- | ---: | ---: |",
        *[f"| {a} | {b:,} | {c:,} |" for a, b, c in by],
        "",
        "| Main component | Components | Nodes |",
        "| --- | ---: | ---: |",
        *[f"| {a} | {b} | {c:,} |" for a, b, c in comp],
        "",
    ]
    (REPORTS / "03_graph.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return meta


# ------------------------------------------------------------------------------------------- snap
def _large_block_points(con) -> pd.DataFrame:
    """[D55] One extra point per 0.25 km² of land for large blocks, picked with the seed from a
    25 m grid inside the block; the block's weight is shared by all its points."""
    rows = con.execute(f"""
        WITH big AS (
            SELECT b.geoid20, b.geom, floor(b.aland_m2 / {EXTRA_PER_M2})::INT AS k
            FROM stg_block2020 b JOIN origin_block_point o USING (geoid20)
            WHERE b.aland_m2 > {EXTRA_PER_M2}),
        grid AS (
            SELECT big.geoid20, big.k, x, y
            FROM big,
                 generate_series(floor(ST_XMin(big.geom))::BIGINT,
                                 ceil(ST_XMax(big.geom))::BIGINT, 25) gx(x),
                 generate_series(floor(ST_YMin(big.geom))::BIGINT,
                                 ceil(ST_YMax(big.geom))::BIGINT, 25) gy(y)
            WHERE ST_Contains(big.geom, ST_Point(x, y)))
        SELECT geoid20, k, list(x ORDER BY x, y), list(y ORDER BY x, y) FROM grid GROUP BY 1, 2
        ORDER BY 1""").fetchall()
    out = []
    for geoid, k, xs, ys in rows:
        rng = random.Random(f"{SEED}-{geoid}")
        for i in sorted(rng.sample(range(len(xs)), min(k, len(xs)))):
            out.append({"geoid20": geoid, "x": float(xs[i]), "y": float(ys[i])})
    return pd.DataFrame(out, columns=["geoid20", "x", "y"])


def _gtfs_entrances(con) -> pd.DataFrame:
    from coffee.governance import latest_accepted

    s23 = latest_accepted(con, "S23", "gtfs_feed")
    z = zipfile.ZipFile(ROOT / s23["path"])
    st = pd.read_csv(io.TextIOWrapper(z.open("stops.txt"), encoding="utf-8"), dtype=str)
    names = st.set_index("stop_id")["stop_name"].to_dict()
    ent = st[st["location_type"] == "2"].copy()
    ent["station"] = ent["parent_station"].map(names)
    return ent[["stop_id", "stop_name", "station", "parent_station", "stop_lat", "stop_lon"]]


def points(con) -> pd.DataFrame:
    """Every point to snap: origins (with extra points for large blocks), outlet doors, context
    stores across the border, competitor places and GTFS station entrances."""
    o = con.execute("""
        SELECT geoid20, ST_X(geom) AS x, ST_Y(geom) AS y, coalesce(pop20, 0) AS pop20,
               coalesce(jobs, 0) AS jobs FROM origin_block_point""").df()
    extra = _large_block_points(con)
    n_pts = extra.groupby("geoid20").size().reindex(o["geoid20"]).fillna(0).to_numpy() + 1
    o["share"] = 1.0 / n_pts
    base = pd.DataFrame({"point_id": "O-" + o["geoid20"], "kind": "origin", "ref_id": o["geoid20"],
                         "brand": None, "x": o["x"], "y": o["y"],
                         "pop_w": o["pop20"] * o["share"],
                         "jobs_w": o["jobs"] * o["share"]})  # fmt: skip
    ex = extra.merge(o[["geoid20", "pop20", "jobs", "share"]], on="geoid20")
    ex["n"] = ex.groupby("geoid20").cumcount() + 1
    extras = pd.DataFrame({"point_id": "O-" + ex["geoid20"] + "-" + ex["n"].astype(str),
                           "kind": "origin_extra", "ref_id": ex["geoid20"], "brand": None,
                           "x": ex["x"], "y": ex["y"], "pop_w": ex["pop20"] * ex["share"],
                           "jobs_w": ex["jobs"] * ex["share"]})  # fmt: skip
    doors = con.execute("""
        SELECT 'D-' || e.entrance_id AS point_id, 'door' AS kind, e.outlet_id AS ref_id, o.brand,
               ST_X(e.geom) AS x, ST_Y(e.geom) AS y, o.access_tier AS tier
        FROM dim_entrance e JOIN dim_outlet o USING (outlet_id)""").df()
    context = con.execute("""
        WITH c AS (
            SELECT r.record_id, r.brand, g.geom,
                   row_number() OVER (PARTITION BY r.brand ORDER BY r.record_id) AS rn
            FROM idn_record r JOIN geo_observation g ON g.observation_id = r.record_id
            WHERE NOT r.in_scope AND r.membership = 'cross_border' AND g.geom IS NOT NULL)
        SELECT 'X-' || substr(sha256(a.record_id), 1, 12) AS point_id, 'context_store' AS kind,
               a.record_id AS ref_id, a.brand, ST_X(a.geom) AS x, ST_Y(a.geom) AS y,
               'context' AS tier
        FROM c a
        WHERE NOT EXISTS (SELECT 1 FROM c b WHERE b.brand = a.brand AND b.rn < a.rn
                          AND ST_DWithin(a.geom, b.geom, 50))""").df()
    comp = con.execute("""
        SELECT 'C-' || place_id AS point_id, 'competitor' AS kind, place_id AS ref_id,
               NULL AS brand, ST_X(geom) AS x, ST_Y(geom) AS y, 'competitor' AS tier
        FROM comp_place WHERE active AND class = 'coffee_first'""").df()
    gt = _gtfs_entrances(con)
    con.register("_gt", gt)
    st = con.execute("""
        SELECT 'S-' || stop_id AS point_id, 'station_entrance' AS kind, stop_id AS ref_id,
               station AS brand,
               ST_X(ST_Transform(ST_Point(stop_lon::DOUBLE, stop_lat::DOUBLE), 'EPSG:4326',
                                 'EPSG:26986')) AS x,
               ST_Y(ST_Transform(ST_Point(stop_lon::DOUBLE, stop_lat::DOUBLE), 'EPSG:4326',
                                 'EPSG:26986')) AS y,
               'station' AS tier
        FROM _gt""").df()
    con.unregister("_gt")
    return pd.concat([base, extras, doors, context, comp, st], ignore_index=True)


def step_snap(cfg, con, run_id: str) -> dict:
    nw = r.load(con)
    pts = points(con)
    s = nw.snap(pts[["x", "y"]].to_numpy())
    pts["segment"], pts["t"] = s["segment"], s["t"]
    pts["connector_m"], pts["component"], pts["snap_status"] = (
        s["connector_m"], s["component"], s["status"])  # fmt: skip
    pts["snap_x"], pts["snap_y"] = s["snap_xy"][:, 0], s["snap_xy"][:, 1]
    pts["fragment_resnap"] = False
    minor = np.nonzero(pts["component"].to_numpy() != 0)[0]
    if len(minor):  # [D60] an OSM fragment near the main graph is not a real disconnection
        main = nw.snappable & (nw.component[nw.u] == 0)
        nw_main = r.Network(nw.node_id, nw.xy, nw.u, nw.v, nw.length, nw.direction,
                            nw.major_crossing, nw.component, main)  # fmt: skip
        sm = nw_main.snap(pts[["x", "y"]].to_numpy()[minor])
        ok = sm["connector_m"] <= r.QUARANTINE_M
        idx = minor[ok]
        for col, val in (("segment", sm["segment"][ok]), ("t", sm["t"][ok]),
                         ("connector_m", sm["connector_m"][ok]),
                         ("component", sm["component"][ok]),
                         ("snap_status", sm["status"][ok]),
                         ("snap_x", sm["snap_xy"][ok, 0]),
                         ("snap_y", sm["snap_xy"][ok, 1])):  # fmt: skip
            pts.loc[idx, col] = val
        pts.loc[idx, "fragment_resnap"] = True
    # inside the graph extent? a point beyond it cannot be routed: quarantined
    con.register("_p", pts)
    con.execute("""
        CREATE OR REPLACE TABLE net_point AS  -- EPSG:26986
        SELECT p.*, ST_Point(p.x, p.y) AS geom,
               ST_Within(ST_Point(p.x, p.y), (SELECT ST_Buffer(geom, 4000) FROM geo_boundary))
                   AS in_extent
        FROM _p p""")
    con.unregister("_p")
    con.execute("""UPDATE net_point SET snap_status = 'quarantined'
                   WHERE NOT in_extent AND snap_status <> 'quarantined'""")
    moved = resolve_quarantine(con, nw)
    stats = con.execute("""
        SELECT kind, snap_status, COUNT(*), round(median(connector_m), 1),
               round(quantile_cont(connector_m, 0.95), 1), SUM((component <> 0)::INT)
        FROM net_point GROUP BY ALL ORDER BY 1, 2""").fetchall()
    out = {
        "points": len(pts),
        "by_kind_status": {f"{k}/{st}": n for k, st, n, *_ in stats},
        "moved_within_block": moved,
        "fragment_resnaps": int(pts["fragment_resnap"].sum()),
    }
    res = con.execute("""
        SELECT kind, resolution, COUNT(*), round(SUM(coalesce(pop_w, 0))),
               round(SUM(coalesce(jobs_w, 0)))
        FROM net_point WHERE resolution IS NOT NULL GROUP BY ALL ORDER BY ALL""").fetchall()
    lines = [
        "# Phase 3: snapping",
        "",
        f"Run `{run_id}`. Every point snaps to the nearest walkable segment of any component "
        "(D56), with a straight-line connector at walking speed. Over 50 m is flagged; over "
        "100 m, or outside the graph extent, is quarantined and never routed. Points: block "
        "internal points (Boston, S10 and the S18 crosswalk), extra points for large blocks "
        "(D55), outlet doors (desk-check entrances), context stores across the border, active "
        "coffee-first competitors and GTFS station entrances (S23, feed of 25 Sep 2025).",
        "",
        "| Kind | Status | Points | Median connector (m) | 95th percentile (m) | "
        "On a minor component |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
        *[f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in stats],
        "",
        f"Points on a small OSM fragment (a driveway or parking aisle) with the main graph within "
        f"100 m were re-snapped to the main graph [D60]: {int(pts['fragment_resnap'].sum())}. "
        "Points still on a minor component are real disconnections.",
        "",
        "## Every quarantined snap resolved or excluded [D57]",
        "",
        "| Kind | Resolution | Points | Residents (2020) | Jobs |",
        "| --- | --- | ---: | ---: | ---: |",
        *[f"| {a} | {b} | {c} | {d:,.0f} | {e:,.0f} |" for a, b, c, d, e in res],
        "",
        "Moved within block: a weighted origin whose internal point lies deep in a park, yard "
        "or airfield is moved to the point of its own block nearest the walkable graph and "
        "snapped again; it stays quarantined, and excluded, if that still needs over 100 m.",
        "",
    ]
    (REPORTS / "03_snap.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return out


def resolve_quarantine(con, nw: r.Network) -> int:
    """[D57] Resolve or exclude every quarantined snap. A weighted origin moves to the point of its
    own block nearest the walkable graph (the closest graph node within 1 km, projected onto the
    block) and snaps again; it is resolved when the new connector is at most 100 m. Everything
    else that stays quarantined is excluded with its reason."""
    con.execute("ALTER TABLE net_point ADD COLUMN IF NOT EXISTS resolution VARCHAR")
    q = con.execute("""
        SELECT p.point_id, p.x, p.y, b.geom FROM net_point p
        JOIN stg_block2020 b ON b.geoid20 = p.ref_id
        WHERE p.snap_status = 'quarantined' AND p.in_extent
          AND p.kind IN ('origin', 'origin_extra') AND (p.pop_w > 0 OR p.jobs_w > 0)""").fetchall()
    from scipy.spatial import cKDTree

    tree = cKDTree(nw.xy)
    moved = 0
    for pid, x, y, _ in q:
        idx = tree.query_ball_point((x, y), 1000.0)
        if not idx:
            continue
        cand = nw.xy[idx]
        con.register("_c", pd.DataFrame({"cx": cand[:, 0], "cy": cand[:, 1]}))
        nx, ny = con.execute(f"""
            WITH b AS (SELECT b.geom FROM stg_block2020 b JOIN net_point p
                       ON p.ref_id = b.geoid20 WHERE p.point_id = '{pid}')
            SELECT ST_X(ST_ClosestPoint(b.geom, ST_Point(cx, cy))),
                   ST_Y(ST_ClosestPoint(b.geom, ST_Point(cx, cy)))
            FROM _c, b ORDER BY ST_Distance(b.geom, ST_Point(cx, cy)) LIMIT 1""").fetchall()[0]
        con.unregister("_c")
        s = nw.snap(np.array([[nx, ny]]))
        if s["connector_m"][0] <= r.QUARANTINE_M:
            con.execute(
                """UPDATE net_point SET x = ?, y = ?, geom = ST_Point(?, ?), segment = ?, t = ?,
                       connector_m = ?, component = ?, snap_status = ?, snap_x = ?, snap_y = ?,
                       resolution = 'moved within block (D57)'
                   WHERE point_id = ?""",
                [nx, ny, nx, ny, int(s["segment"][0]), float(s["t"][0]),
                 float(s["connector_m"][0]), int(s["component"][0]), str(s["status"][0]),
                 float(s["snap_xy"][0, 0]), float(s["snap_xy"][0, 1]), pid])  # fmt: skip
            moved += 1
    con.execute("""
        UPDATE net_point SET resolution = CASE
            WHEN NOT in_extent THEN 'excluded: outside Boston plus 4 km'
            WHEN kind IN ('origin', 'origin_extra') AND coalesce(pop_w, 0) = 0
                 AND coalesce(jobs_w, 0) = 0 THEN 'excluded: no residents or jobs'
            ELSE 'excluded: no walkable way within 100 m' END
        WHERE snap_status = 'quarantined'""")
    return moved


# ------------------------------------------------------------------------------------------ route
def _snaps(df: pd.DataFrame) -> dict:
    return {"segment": df["segment"].to_numpy(), "t": df["t"].to_numpy(),
            "component": df["component"].to_numpy()}  # fmt: skip


def od_matrix(nw: r.Network, origins: pd.DataFrame, doors: pd.DataFrame, speed: float,
              penalty: float, cutoff: float = r.CUTOFF_S) -> pd.DataFrame:  # fmt: skip
    """Origin-by-door pairs with network and total seconds and the result class. Every pair
    within the cutoff is kept; an origin with fewer than two doors of a brand within it gets
    the nearest two by a forward search up to 3600 s."""
    m = nw.matrix([_snaps(origins), _snaps(doors)], speed, penalty)
    o_nodes = np.arange(nw.n, nw.n + len(origins))
    d_nodes = np.arange(nw.n + len(origins), nw.n + len(origins) + len(doors))
    net = r.times_from_doors(m, d_nodes, o_nodes, cutoff)  # (doors, origins)
    sp = speed / 60.0
    oc = origins["connector_m"].to_numpy() / sp
    dc = doors["connector_m"].to_numpy() / sp
    ook = origins["snap_status"].to_numpy() != "quarantined"
    dok = doors["snap_status"].to_numpy() != "quarantined"
    ocomp, dcomp = origins["component"].to_numpy(), doors["component"].to_numpy()
    rows = []
    di, oi = np.nonzero(np.isfinite(net))
    for d, o in zip(di, oi, strict=True):
        total = net[d, o] + oc[o] + dc[d]
        res = r.classify(net[d, o], ook[o], dok[d], ocomp[o] == dcomp[d], total, cutoff)
        rows.append((o, d, net[d, o], total, res))
    out = pd.DataFrame(rows, columns=["o", "d", "network_s", "total_s", "result"])
    # two alternatives per brand per origin
    brands = doors["brand"].fillna("").to_numpy()
    have = Counter()
    for o, d, res in zip(out["o"], out["d"], out["result"], strict=True):
        if res == "within":
            have[(o, brands[d])] += 1
    need = [o for o in range(len(origins)) if ook[o] and any(
        have[(o, b)] < 2 for b in ("Dunkin", "Starbucks"))]  # fmt: skip
    if need:
        from scipy.sparse.csgraph import dijkstra

        fw = dijkstra(m, directed=True, indices=o_nodes[need], limit=3600.0)
        fw = np.atleast_2d(fw)[:, d_nodes]
        extra = []
        for k, o in enumerate(need):
            for b in ("Dunkin", "Starbucks"):
                if have[(o, b)] >= 2:
                    continue
                cand = [d for d in np.argsort(fw[k]) if brands[d] == b and np.isfinite(fw[k, d])]
                for d in cand[:2]:
                    if not ((out["o"] == o) & (out["d"] == d)).any():
                        total = fw[k, d] + oc[o] + dc[d]
                        same = ocomp[o] == dcomp[d]
                        res = r.classify(fw[k, d], ook[o], dok[d], same, total, cutoff)
                        extra.append((o, d, fw[k, d], total, res))
        out = pd.concat([out, pd.DataFrame(extra, columns=out.columns)], ignore_index=True)
    # failed snaps and disconnections the search could never reach
    for o in range(len(origins)):
        if not ook[o]:
            out.loc[len(out)] = (o, -1, np.inf, np.inf, "failed_snap")
    out["origin_id"] = origins["point_id"].to_numpy()[out["o"]]
    out["door_id"] = np.where(out["d"] >= 0, doors["point_id"].to_numpy()[out["d"].clip(0)], None)
    out["brand"] = np.where(out["d"] >= 0, brands[out["d"].clip(0)], None)
    return out.drop(columns=["o", "d"])


def _snap_ids(df: pd.DataFrame) -> list[str]:
    """Point ids with their snap (segment and position), so a moved point never reuses a cached
    matrix [D29]."""
    cols = (df["point_id"], df["segment"], df["t"], df["connector_m"])
    return [f"{p}@{s}:{t!r}:{c!r}" for p, s, t, c in zip(*cols, strict=True)]


def step_route(cfg, con, run_id: str) -> dict:
    nw = r.load(con)
    meta = json.loads(sorted((ROOT / "data/interim/network").glob("*/meta.json"))[-1]
                      .read_text(encoding="utf-8"))  # fmt: skip
    speeds = _setting(cfg, "walking_speed_m_per_min")
    penalty = float(_setting(cfg, "crossing_penalty_s"))
    scenarios = [("base", speeds["base"], 0.0)] + [
        (f"speed_{s}", s, 0.0) for s in speeds["sensitivity"]] + [
        ("crossing_penalty", speeds["base"], penalty)]  # fmt: skip
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    nb = con.execute("""SELECT n.neighborhood, p.point_id FROM net_point p
                        JOIN geo_neighborhood n ON ST_Within(p.geom, n.geom)
                        WHERE p.kind IN ('origin', 'origin_extra')""").df()
    doors_all = pts[pts["kind"].isin(["door", "context_store"])
                    & pts["tier"].isin(["primary", "secondary", "context"])]  # fmt: skip
    CACHE.mkdir(parents=True, exist_ok=True)
    results, summary = [], {}
    for pilot, hoods in PILOTS.items():
        oid = set(nb.loc[nb["neighborhood"].isin(hoods), "point_id"])
        origins = pts[pts["point_id"].isin(oid)].reset_index(drop=True)
        ox, oy = origins["x"].to_numpy(), origins["y"].to_numpy()
        dx, dy = doors_all["x"].to_numpy(), doors_all["y"].to_numpy()
        near = np.hypot(dx[:, None] - ox[None, :], dy[:, None] - oy[None, :]).min(axis=1)
        doors = doors_all[near <= DOOR_RADIUS_M].reset_index(drop=True)
        for name, speed, pen in scenarios:
            key = r.cache_key(meta["graph_hash"], _snap_ids(doors), speed, pen,
                              _snap_ids(origins))  # fmt: skip
            path = CACHE / f"{key[:24]}.parquet"
            if path.exists():
                od = pd.read_parquet(path)
            else:
                od = od_matrix(nw, origins, doors, speed, pen)
                od.to_parquet(path)
            od["pilot"], od["scenario"], od["cache_key"] = pilot, name, key
            results.append(od)
            summary[f"{pilot}/{name}"] = {
                "origins": len(origins), "doors": len(doors),
                "pairs": len(od), "by_result": dict(Counter(od["result"]))}  # fmt: skip
    allod = pd.concat(results, ignore_index=True)
    con.register("_od", allod)
    con.execute("CREATE OR REPLACE TABLE net_od_pilot AS SELECT * FROM _od")
    con.unregister("_od")
    write_route_report(con, summary, run_id)
    summary["maps"] = pilot_maps(con)
    return summary


def write_route_report(con, summary: dict, run_id: str) -> None:
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    cover = q("""
        WITH best AS (
            SELECT pilot, scenario, origin_id, brand, MIN(total_s) AS t
            FROM net_od_pilot WHERE result = 'within' AND brand IN ('Dunkin', 'Starbucks')
            GROUP BY ALL),
        w AS (SELECT point_id, pop_w FROM net_point)
        SELECT b.pilot, b.scenario, b.brand,
               round(SUM(w.pop_w) FILTER (WHERE b.t <= 300))::BIGINT,
               round(SUM(w.pop_w) FILTER (WHERE b.t <= 600))::BIGINT,
               round(SUM(w.pop_w) FILTER (WHERE b.t <= 900))::BIGINT,
               round(SUM(w.pop_w) FILTER (WHERE b.t <= 1200))::BIGINT
        FROM best b JOIN w ON w.point_id = b.origin_id GROUP BY ALL ORDER BY 1, 2, 3""")
    pop = dict(
        q("""SELECT n.neighborhood, round(SUM(p.pop_w)) FROM net_point p
                    JOIN geo_neighborhood n ON ST_Within(p.geom, n.geom)
                    WHERE p.kind IN ('origin', 'origin_extra') GROUP BY 1""")
    )
    border = q("""
        SELECT scenario, COUNT(DISTINCT origin_id) FROM net_od_pilot od
        JOIN net_point p ON p.point_id = od.door_id
        WHERE od.pilot = 'allston_border' AND p.kind = 'context_store' AND od.result = 'within'
        GROUP BY 1 ORDER BY 1""")
    lines = [
        "# Phase 3: routing pilots",
        "",
        f"Run `{run_id}`. Shortest walks from every door on the reversed graph with a 1200 s "
        "network cutoff, connectors added at both ends; at least two doors per brand are kept "
        "for each origin (D29 cache key: graph hash, entrance set, speed, crossing penalty, "
        "origin hash). Doors: entrances of primary and secondary outlets and context stores "
        "across the border within 2.5 km. Residents are the 2020 Census (**observed**); walk "
        "times are **modeled** on the OSM graph.",
        "",
        "| Pilot / scenario | Origins | Doors | Pairs | Results |",
        "| --- | ---: | ---: | ---: | --- |",
        *[
            f"| {k} | {v['origins']} | {v['doors']} | {v['pairs']} | {v['by_result']} |"
            for k, v in summary.items()
        ],  # fmt: skip
        "",
        "## Residents within 5, 10, 15 and 20 minutes of the nearest door, by brand",
        "",
        "The nearest door may be a context store across the town line (D44): it is counted as "
        "an alternative a resident can walk to, not as a Boston outlet.",
        "",
        f"Pilot residents (2020): Allston {pop.get('Allston', 0):,.0f}; West End "
        f"{pop.get('West End', 0):,.0f}.",
        "",
        "| Pilot | Scenario | Brand | 5 min | 10 min | 15 min | 20 min |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
        *[f"| {' | '.join(str(x) for x in row)} |" for row in cover],
        "",
        "## Border test (Allston)",
        "",
        "Allston origins that reach a store across the town line (a context store, D44) within "
        "the cutoff: " + "; ".join(f"{s} {n}" for s, n in border) + ". Context stores count "
        "as alternatives, not as Boston outlets.",
        "",
    ]
    (REPORTS / "03_pilots.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


# -------------------------------------------------------------------------------------- features
def step_features(cfg, con, run_id: str, sources: int = 1500, radius_m: float = 800.0) -> dict:
    """net_edge_feature: segment length, sampled local betweenness within 800 m, intersection
    density within 400 m, and OSM sidewalk width where tagged (NULL otherwise)."""
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree

    nw = r.load(con)
    m = nw.matrix([], 60.0)  # 60 m/min: seconds equal metres
    main = np.nonzero(nw.component == 0)[0]
    rng = np.random.default_rng(SEED)
    src = rng.choice(main, size=min(sources, len(main)), replace=False)
    count = np.zeros(nw.n)  # through-traffic counted on the node a path enters
    for chunk in np.array_split(src, max(1, len(src) // 20)):
        dist, pred = dijkstra(m, directed=True, indices=chunk, limit=radius_m,
                              return_predecessors=True)  # fmt: skip
        for row in range(len(chunk)):
            reached = np.nonzero(np.isfinite(dist[row]))[0]
            order = reached[np.argsort(-dist[row][reached])]
            sub = np.ones(nw.n)
            for x in order:
                p = pred[row][x]
                if p >= 0:
                    sub[p] += sub[x]
                    count[x] += sub[x]
    scale = nw.n / len(src)
    edge_btw = (count[nw.u] + count[nw.v]) / 2 * scale
    deg = np.bincount(np.concatenate([nw.u, nw.v]), minlength=nw.n)
    inter = np.nonzero(deg >= 3)[0]
    tree = cKDTree(nw.xy[inter])
    mid = (nw.xy[nw.u] + nw.xy[nw.v]) / 2
    dens = np.array([len(x) for x in tree.query_ball_point(mid, 400.0)]) / (np.pi * 0.16)
    edges = con.execute("SELECT edge_id, length_m, width_tag FROM net_edge ORDER BY edge_id").df()
    width = pd.to_numeric(edges["width_tag"].str.extract(r"([0-9]+(?:\.[0-9]+)?)")[0],
                          errors="coerce")  # fmt: skip
    feat = pd.DataFrame({"edge_id": edges["edge_id"], "length_m": edges["length_m"],
                         "betweenness_800m_sampled": edge_btw,
                         "intersections_per_km2_400m": dens,
                         "sidewalk_width_m": width})  # fmt: skip
    con.register("_f", feat)
    con.execute("CREATE OR REPLACE TABLE net_edge_feature AS SELECT * FROM _f")
    con.unregister("_f")
    out = {"edges": len(feat), "sources": int(len(src)),
           "width_tagged": int(width.notna().sum()),
           "median_intersection_density": float(np.median(dens))}  # fmt: skip
    lines = [
        "# Phase 3: network features",
        "",
        f"Run `{run_id}`. `net_edge_feature`, one row per edge ({out['edges']:,}). **Modeled** "
        "features for the Phase 4 and 5 models:",
        "",
        "- `length_m`: exact segment length.",
        f"- `betweenness_800m_sampled`: shortest-path through-traffic within 800 m from "
        f"{out['sources']:,} seeded sources on the main component, scaled to all nodes (one "
        "shortest path per pair; an approximation).",
        "- `intersections_per_km2_400m`: nodes of degree 3 or more within 400 m of the edge "
        f"midpoint (median {out['median_intersection_density']:.0f} per km²).",
        f"- `sidewalk_width_m`: from OSM width tags where present ({out['width_tagged']:,} "
        "edges); NULL elsewhere, never zero. The optional S15 sidewalk inventory is not loaded.",
        "",
    ]
    (REPORTS / "03_features.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return out


def main(args) -> int:
    from coffee.audit import write_run_log
    from coffee.config import load_config
    from coffee.db import connect
    from coffee.governance import ensure_tables, new_run_id

    steps = STEPS if args.steps == "all" else [s.strip() for s in args.steps.split(",")]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        print(f"unknown step(s): {unknown}; choose from {STEPS}", file=sys.stderr)
        return 2
    cfg = load_config(args.config)
    con = connect()
    ensure_tables(con)
    run_id = new_run_id()
    print(f"network {run_id}: steps {', '.join(steps)}")
    from coffee.network import checks

    fns = {"graph": step_graph, "snap": step_snap, "route": step_route,
           "features": step_features, "showcase": checks.step_showcase,
           "checks": checks.step_checks}  # fmt: skip
    for step in steps:
        try:
            payload = fns[step](cfg, con, run_id)
        except Exception as exc:
            write_run_log(run_id, f"network_{step}", {"run_id": run_id, "status": "failed",
                                                     "error": repr(exc)})  # fmt: skip
            raise
        write_run_log(run_id, f"network_{step}", {"run_id": run_id, **payload})
        print(f"network {step}: {json.dumps(payload, default=str)[:600]}")
    return 0


def pilot_maps(con) -> list[str]:
    """reports/figures/03_pilot_<name>.png: origins coloured by the modeled base-scenario walk to
    the nearest door of each brand (doors as squares; context stores outlined)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = []
    for pilot in PILOTS:
        best = con.execute(f"""
            SELECT p.x, p.y, od.brand, MIN(od.total_s) / 60 AS minutes
            FROM net_od_pilot od JOIN net_point p ON p.point_id = od.origin_id
            WHERE od.pilot = '{pilot}' AND od.scenario = 'base' AND od.result = 'within'
              AND od.brand IN ('Dunkin', 'Starbucks')
            GROUP BY ALL""").df()
        doors = con.execute(f"""
            SELECT DISTINCT p.x, p.y, p.brand, p.kind FROM net_od_pilot od
            JOIN net_point p ON p.point_id = od.door_id
            WHERE od.pilot = '{pilot}' AND od.scenario = 'base'""").df()
        fig, axes = plt.subplots(1, 2, figsize=(11, 5.5), dpi=100)
        for ax, brand in zip(axes, ("Dunkin", "Starbucks"), strict=True):
            b = best[best["brand"] == brand]
            sc = ax.scatter(b["x"], b["y"], c=b["minutes"], cmap="viridis_r", vmin=0, vmax=20,
                            s=14)  # fmt: skip
            d = doors[doors["brand"] == brand]
            ax.scatter(d["x"], d["y"], marker="s", s=40,
                       facecolor=np.where(d["kind"] == "door", "#d62728", "none"),
                       edgecolor="#d62728")  # fmt: skip
            if len(b):
                ax.set_xlim(b["x"].min() - 800, b["x"].max() + 800)
                ax.set_ylim(b["y"].min() - 800, b["y"].max() + 800)
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title(
                f"{pilot}: modeled minutes to the nearest {brand}' door (base)", fontsize=9
            )
            fig.colorbar(sc, ax=ax, shrink=0.7, label="minutes")
        fig.text(0.01, 0.01, "Red squares: doors (outlined: context stores across the border). "
                 "EPSG:26986. (c) OpenStreetMap contributors", fontsize=7)  # fmt: skip
        path = REPORTS / "figures" / f"03_pilot_{pilot}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path)
        plt.close(fig)
        out.append(path.relative_to(ROOT).as_posix())
    return out
