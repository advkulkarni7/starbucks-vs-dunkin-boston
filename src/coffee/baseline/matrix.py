"""Phase 4A: the citywide walk matrices [D29, D55-D58].

Three sparse tables, seconds at the base speed (80 m/min) with connectors at both ends:

- od_access: Boston origin -> door (primary and secondary outlet entrances, context stores across
  the border, and Logan counters for the naive-map diagnostic only), within 1200 s of network
  time, plus the nearest two doors per brand for every origin (forward search up to 3600 s);
- od_transit: origin -> rapid-transit entrance (GTFS entrances of stations served by route type 0
  or 1), within 900 s;
- door_transit: door -> rapid-transit entrance, within 1500 s.

Every matrix is cached under its D29 key (graph hash, door snaps, speed, penalty, origin snaps).
"""

from __future__ import annotations

import io
import json
import zipfile

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra

from coffee import ROOT
from coffee.network import route as r

CACHE = ROOT / "data" / "interim" / "network" / "cache"
CUTOFF, EXTEND, TRANSIT, DOOR_TRANSIT = 1200.0, 3600.0, 900.0, 1500.0


def enterable(stops: pd.DataFrame, pathways: pd.DataFrame) -> set[str]:
    """[D67] Entrances (location_type 2) from which a rider can walk to a boarding location
    (location_type 0 or 4) following GTFS pathway directions; a one-way pathway (exit gates, exit
    escalators) is walked only from its from_stop. Entrances with no pathway at all are kept (no
    evidence either way)."""
    from collections import defaultdict, deque

    adj = defaultdict(list)
    for f, t, b in zip(pathways["from_stop_id"], pathways["to_stop_id"],
                       pathways["is_bidirectional"].astype(str), strict=True):  # fmt: skip
        adj[f].append(t)
        if b == "1":
            adj[t].append(f)
    lt = stops.set_index("stop_id")["location_type"].fillna("0").astype(str).to_dict()
    boarding = {k for k, v in lt.items() if v in ("0", "4", "")}
    touched = set(pathways["from_stop_id"]) | set(pathways["to_stop_id"])
    out = set()
    for e in stops.loc[stops["location_type"].astype(str) == "2", "stop_id"]:
        if e not in touched:
            out.add(e)
            continue
        seen, q = {e}, deque([e])
        while q:
            u = q.popleft()
            if u in boarding:
                out.add(e)
                break
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
    return out


def enterable_entrances(con) -> set[str]:
    from coffee.governance import latest_accepted

    z = zipfile.ZipFile(ROOT / latest_accepted(con, "S23", "gtfs_feed")["path"])
    read = lambda n: pd.read_csv(io.TextIOWrapper(z.open(n), encoding="utf-8"), dtype=str)  # noqa: E731
    return enterable(read("stops.txt"), read("pathways.txt"))


def rapid_stations(con) -> set[str]:
    """Parent stations served by GTFS route types 0 (light rail) or 1 (subway)."""
    from coffee.governance import latest_accepted

    s23 = latest_accepted(con, "S23", "gtfs_feed")
    z = zipfile.ZipFile(ROOT / s23["path"])
    read = lambda n, cols: pd.read_csv(io.TextIOWrapper(z.open(n), encoding="utf-8"),  # noqa: E731
                                       usecols=cols, dtype=str)  # fmt: skip
    routes = read("routes.txt", ["route_id", "route_type"])
    rapid = set(routes.loc[routes["route_type"].isin(["0", "1"]), "route_id"])
    trips = read("trips.txt", ["route_id", "trip_id"])
    tid = set(trips.loc[trips["route_id"].isin(rapid), "trip_id"])
    stops = read("stops.txt", ["stop_id", "parent_station"])
    served = set()
    for chunk in pd.read_csv(io.TextIOWrapper(z.open("stop_times.txt"), encoding="utf-8"),
                             usecols=["trip_id", "stop_id"], dtype=str, chunksize=500_000):  # fmt: skip
        served |= set(chunk.loc[chunk["trip_id"].isin(tid), "stop_id"])
    parents = stops.loc[stops["stop_id"].isin(served), "parent_station"].dropna()
    return set(parents) | (served & set(stops.loc[stops["parent_station"].isna(), "stop_id"]))


def logan_points(con, nw: r.Network) -> pd.DataFrame:
    """Logan counters at their outlet points, snapped like any door (naive map only)."""
    df = con.execute("""
        SELECT 'L-' || outlet_id AS point_id, 'logan_counter' AS kind, outlet_id AS ref_id, brand,
               ST_X(geom) AS x, ST_Y(geom) AS y, 'travel_view' AS tier
        FROM dim_outlet WHERE travel_view AND geom IS NOT NULL""").df()
    s = nw.snap(df[["x", "y"]].to_numpy())
    df["segment"], df["t"], df["connector_m"] = s["segment"], s["t"], s["connector_m"]
    df["component"], df["snap_status"] = s["component"], s["status"]
    return df


def _key(meta: dict, rows: pd.DataFrame, cols: pd.DataFrame, tag: str) -> str:
    ids = lambda df: [f"{p}@{s}:{t!r}" for p, s, t in  # noqa: E731
                      zip(df["point_id"], df["segment"], df["t"], strict=True)]  # fmt: skip
    return r.cache_key(meta["graph_hash"] + tag, ids(cols), 80.0, 0.0, ids(rows))


def _snaps(df: pd.DataFrame) -> dict:
    return {"segment": df["segment"].to_numpy(), "t": df["t"].to_numpy(),
            "component": df["component"].to_numpy()}  # fmt: skip


def _long(net: np.ndarray, rows: pd.DataFrame, cols: pd.DataFrame, sp: float,
          rname: str, cname: str) -> pd.DataFrame:  # fmt: skip
    """(cols, rows) network seconds -> long table with totals (connectors added)."""
    ci, ri = np.nonzero(np.isfinite(net))
    rc = rows["connector_m"].to_numpy() / sp
    cc = cols["connector_m"].to_numpy() / sp
    return pd.DataFrame({
        rname: rows["point_id"].to_numpy()[ri], cname: cols["point_id"].to_numpy()[ci],
        "network_s": net[ci, ri], "total_s": net[ci, ri] + rc[ri] + cc[ci],
    })  # fmt: skip


def build(con, speed: float = 80.0) -> dict:
    meta = json.loads(sorted((ROOT / "data/interim/network").glob("*/meta.json"))[-1]
                      .read_text(encoding="utf-8"))  # fmt: skip
    nw = r.load(con)
    sp = speed / 60.0
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    ok = pts["snap_status"] != "quarantined"
    origins = pts[pts["kind"].isin(["origin", "origin_extra"]) & ok].reset_index(drop=True)
    doors = pd.concat([
        pts[(pts["kind"] == "door") & pts["tier"].isin(["primary", "secondary"]) & ok],
        pts[(pts["kind"] == "context_store") & ok],
        logan_points(con, nw).query("snap_status != 'quarantined'"),
    ], ignore_index=True)  # fmt: skip
    rapid = rapid_stations(con)
    gt = con.execute("""SELECT point_id, ref_id FROM net_point
                        WHERE kind = 'station_entrance'""").df()
    from coffee.network.run import _gtfs_entrances

    parent = _gtfs_entrances(con).set_index("stop_id")["parent_station"].to_dict()
    gt["parent"] = gt["ref_id"].map(parent)
    can_enter = enterable_entrances(con)  # [D67] exit-only doors are not entrances
    rapid_gt = gt[gt["parent"].isin(rapid)]
    exit_only = sorted(rapid_gt.loc[~rapid_gt["ref_id"].isin(can_enter), "ref_id"])
    rapid_ids = set(rapid_gt.loc[rapid_gt["ref_id"].isin(can_enter), "point_id"])
    ent = pts[pts["point_id"].isin(rapid_ids) & ok].reset_index(drop=True)
    ent["station"] = ent["ref_id"].map(parent)
    m = nw.matrix([_snaps(origins), _snaps(doors), _snaps(ent)], speed)
    on = np.arange(nw.n, nw.n + len(origins))
    dn = np.arange(on[-1] + 1, on[-1] + 1 + len(doors))
    en = np.arange(dn[-1] + 1, dn[-1] + 1 + len(ent))
    CACHE.mkdir(parents=True, exist_ok=True)
    out = {}

    def cached(tag, rows, cols, fn):
        path = CACHE / f"4a_{tag}_{_key(meta, rows, cols, tag)[:20]}.parquet"
        if path.exists():
            return pd.read_parquet(path)
        df = fn()
        df.to_parquet(path)
        return df

    def access():
        rt = m.T.tocsr()
        net = np.vstack([np.atleast_2d(dijkstra(rt, directed=True, indices=dn[i:i + 25],
                                                limit=CUTOFF))[:, on]
                         for i in range(0, len(dn), 25)])  # fmt: skip
        od = _long(net, origins, doors, sp, "origin_id", "door_id")
        # two doors per brand per origin: forward search for the origins that lack them
        brand = dict(zip(doors["point_id"], doors["brand"], strict=True))
        kind = dict(zip(doors["point_id"], doors["kind"], strict=True))
        od["brand"], od["door_kind"] = od["door_id"].map(brand), od["door_id"].map(kind)
        city = od[od["door_kind"] == "door"]
        have = city.groupby(["origin_id", "brand"]).size()
        need = [i for i, o in enumerate(origins["point_id"]) if any(
            have.get((o, b), 0) < 2 for b in ("Dunkin", "Starbucks"))]  # fmt: skip
        city_cols = np.nonzero((doors["kind"] == "door").to_numpy())[0]
        extra = []
        for k in range(0, len(need), 50):
            idx = need[k : k + 50]
            fw = np.atleast_2d(dijkstra(m, directed=True, indices=on[idx], limit=EXTEND))
            fw = fw[:, dn[city_cols]]
            for row, i in enumerate(idx):
                o = origins["point_id"].iloc[i]
                for b in ("Dunkin", "Starbucks"):
                    cols_b = [j for j in np.argsort(fw[row])
                              if doors["brand"].iloc[city_cols[j]] == b and np.isfinite(fw[row, j])]  # fmt: skip
                    for j in cols_b[:2]:
                        d = city_cols[j]
                        extra.append((o, doors["point_id"].iloc[d], fw[row, j],
                                      fw[row, j] + (origins["connector_m"].iloc[i]
                                                    + doors["connector_m"].iloc[d]) / sp))  # fmt: skip
        ex = pd.DataFrame(extra, columns=["origin_id", "door_id", "network_s", "total_s"])
        ex["brand"], ex["door_kind"] = ex["door_id"].map(brand), ex["door_id"].map(kind)
        return pd.concat([od, ex], ignore_index=True).drop_duplicates(["origin_id", "door_id"])

    def transit():
        rt = m.T.tocsr()
        dist = np.atleast_2d(dijkstra(rt, directed=True, indices=en, limit=DOOR_TRANSIT))
        o_t = _long(np.where(dist[:, on] <= TRANSIT, dist[:, on], np.inf), origins, ent, sp,
                    "origin_id", "entrance_id")  # fmt: skip
        d_t = _long(dist[:, dn], doors, ent, sp, "door_id", "entrance_id")
        o_t["kind"], d_t["kind"] = "origin", "door"
        return pd.concat([o_t.rename(columns={"origin_id": "from_id"}),
                          d_t.rename(columns={"door_id": "from_id"})], ignore_index=True)  # fmt: skip

    od = cached("access", origins, doors, access)
    tr = cached("transit", pd.concat([origins, doors]), ent, transit)
    for name, df in (("od_access", od), ("od_transit", tr[tr["kind"] == "origin"]),
                     ("door_transit", tr[tr["kind"] == "door"]),
                     ("access_door", doors),
                     ("transit_entrance", ent)):  # fmt: skip
        con.register("_t", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    out.update({"origins": len(origins), "doors": len(doors), "rapid_entrances": len(ent),
                "rapid_stations": len(set(ent["station"])), "exit_only_excluded": exit_only, "od_pairs": len(od),
                "transit_pairs": len(tr)})  # fmt: skip
    return out


def door_doors(con, speed: float = 80.0, limit: float = 600.0) -> pd.DataFrame:
    """Door -> door walk seconds within ``limit`` (head-to-head and same-brand density)."""
    nw = r.load(con)
    doors = con.execute("SELECT * FROM access_door WHERE kind = 'door'").df()
    m = nw.matrix([_snaps(doors)], speed)
    dn = np.arange(nw.n, nw.n + len(doors))
    dist = np.atleast_2d(dijkstra(m, directed=True, indices=dn, limit=limit))[:, dn]
    return _long(dist.T, doors, doors, speed / 60, "from_id", "to_id")


def nearest_competitor(con, speed: float = 80.0, limit: float = CUTOFF) -> pd.Series:
    """Per origin: seconds to the nearest active coffee-first competitor (D53 narrow layer), by one
    multi-source search on the reversed graph; connectors at both ends."""
    nw = r.load(con)
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    ok = pts["snap_status"] != "quarantined"
    origins = pts[pts["kind"].isin(["origin", "origin_extra"]) & ok].reset_index(drop=True)
    comp = pts[(pts["kind"] == "competitor") & ok].reset_index(drop=True)
    m = nw.matrix([_snaps(origins), _snaps(comp)], speed)
    on = np.arange(nw.n, nw.n + len(origins))
    cn = np.arange(nw.n + len(origins), nw.n + len(origins) + len(comp))
    dist, _, src = dijkstra(m.T.tocsr(), directed=True, indices=cn, limit=limit, min_only=True,
                            return_predecessors=True)  # fmt: skip
    sp = speed / 60.0
    d = dist[on]
    s = src[on]
    conn_c = np.where(s >= 0, comp["connector_m"].to_numpy()[np.clip(s - cn[0], 0, None)], 0) / sp
    total = d + origins["connector_m"].to_numpy() / sp + conn_c
    return pd.Series(total, index=origins["point_id"], name="t_competitor")


def competitor_matrix(con, speed: float = 80.0) -> dict:
    """od_competitor (origin -> coffee-first competitor within 1200 s) and competitor_transit
    (competitor -> rapid-transit entrance within 1500 s), for the Huff choice set (5D)."""
    nw = r.load(con)
    sp = speed / 60.0
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    ok = pts["snap_status"] != "quarantined"
    origins = pts[pts["kind"].isin(["origin", "origin_extra"]) & ok].reset_index(drop=True)
    comp = pts[(pts["kind"] == "competitor") & ok].reset_index(drop=True)
    ent = con.execute("SELECT * FROM transit_entrance").df()
    m = nw.matrix([_snaps(origins), _snaps(comp), _snaps(ent)], speed)
    on = np.arange(nw.n, nw.n + len(origins))
    cn = np.arange(on[-1] + 1, on[-1] + 1 + len(comp))
    en = np.arange(cn[-1] + 1, cn[-1] + 1 + len(ent))
    rt = m.T.tocsr()
    net = np.vstack([np.atleast_2d(dijkstra(rt, directed=True, indices=cn[i:i + 25],
                                            limit=CUTOFF))[:, on] for i in range(0, len(cn), 25)])  # fmt: skip
    od = _long(net, origins, comp, sp, "origin_id", "competitor_id")
    dist = np.atleast_2d(dijkstra(rt, directed=True, indices=en, limit=DOOR_TRANSIT))[:, cn]
    ct = _long(dist, comp, ent, sp, "competitor_id", "entrance_id")
    for name, df in (("od_competitor", od), ("competitor_transit", ct)):
        con.register("_t", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    return {"od_competitor": len(od), "competitor_transit": len(ct)}


def comparison_matrix(con, speed: float = 80.0) -> dict:
    """[D76] od_comparison (origin -> comparison-set place within 1200 s) and comparison_transit
    (place -> rapid-transit entrance within 1500 s). The comparison set (D53: bakeries, donut, bagel
    and tea shops that also sell coffee) joins the sales choice set as weaker competitors. Points are
    snapped here, as net_point does for every other kind; quarantined snaps are left out and counted."""
    nw = r.load(con)
    sp = speed / 60.0
    pts = con.execute("SELECT * EXCLUDE (geom) FROM net_point").df()
    ok = pts["snap_status"] != "quarantined"
    origins = pts[pts["kind"].isin(["origin", "origin_extra"]) & ok].reset_index(drop=True)
    place = con.execute("""SELECT place_id, ST_X(geom) AS x, ST_Y(geom) AS y FROM comp_place
                           WHERE active AND class = 'comparison' ORDER BY place_id""").df()
    s = nw.snap(place[["x", "y"]].to_numpy())
    place = place.assign(point_id="P-" + place["place_id"], segment=s["segment"], t=s["t"],
                         connector_m=s["connector_m"], component=s["component"], snap_status=s["status"])  # fmt: skip
    quarantined = int((place["snap_status"] == "quarantined").sum())
    place = place[place["snap_status"] != "quarantined"].reset_index(drop=True)
    ent = con.execute("SELECT * FROM transit_entrance").df()
    m = nw.matrix([_snaps(origins), _snaps(place), _snaps(ent)], speed)
    on = np.arange(nw.n, nw.n + len(origins))
    cn = np.arange(on[-1] + 1, on[-1] + 1 + len(place))
    en = np.arange(cn[-1] + 1, cn[-1] + 1 + len(ent))
    rt = m.T.tocsr()
    net = np.vstack([np.atleast_2d(dijkstra(rt, directed=True, indices=cn[i:i + 25],
                                            limit=CUTOFF))[:, on] for i in range(0, len(cn), 25)])  # fmt: skip
    od = _long(net, origins, place, sp, "origin_id", "place_id")
    dist = np.atleast_2d(dijkstra(rt, directed=True, indices=en, limit=DOOR_TRANSIT))[:, cn]
    ct = _long(dist, place, ent, sp, "place_id", "entrance_id")
    for name, df in (("od_comparison", od), ("comparison_transit", ct),
                     ("comparison_point", place[["point_id", "place_id", "x", "y", "segment", "t", "connector_m",
                                                 "component", "snap_status"]])):  # fmt: skip
        con.register("_t", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    return {"comparison_places": int(len(place)), "quarantined": quarantined,
            "od_comparison": int(len(od)), "comparison_transit": int(len(ct))}  # fmt: skip
