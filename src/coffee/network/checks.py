"""Phase 3 tasks 8 and 10: the showcase route and the hand-checked routes [D51].

The hand checks are desk checks by the automated process, not human-reviewed: each route is rendered over the
graph (reports/figures/03_route_NN.png) and its verdict and reason are written to
field/review_routes.csv. A route is valid when it follows walkable ways, crosses rail, water and
limited-access roads only on a bridge, underpass or crossing, and its network length is at least
the straight-line length.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra

from coffee import ROOT
from coffee.network import route as r

FIG = ROOT / "reports" / "figures"
REVIEW = ROOT / "field" / "review_routes.csv"
ROUTES = [  # (label, test, lat, lon, target): target is a brand, "context" or a station name
    ("R01", "Mass Pike barrier, Lower Allston", 42.3625, -71.1290, "Dunkin"),
    ("R02", "Allston/Brookline border", 42.3515, -71.1290, "context"),
    ("R03", "Brighton Center, major road crossing", 42.3490, -71.1530, "Starbucks"),
    ("R04", "West End to the North Station counters", 42.3640, -71.0680, "Dunkin"),
    ("R05", "West End to a station entrance", 42.3625, -71.0640, "North Station"),
    ("R06", "Charlestown, bridge over the Charles", 42.3725, -71.0630, "Starbucks"),
    ("R07", "East Boston, harbor barrier", 42.3690, -71.0390, "Dunkin"),
    ("R08", "South End, Southwest Corridor rail", 42.3410, -71.0830, "Starbucks"),
    ("R09", "Longwood campus", 42.3375, -71.1055, "Dunkin"),
    ("R10", "Savin Hill, I-93 and Red Line barrier", 42.3115, -71.0530, "Dunkin"),
    ("R11", "Seaport, Fort Point Channel bridges", 42.3505, -71.0450, "Starbucks"),
    ("R12", "Back Bay, Storrow and the Pike", 42.3500, -71.0950, "Dunkin"),
    ("R13", "Jamaica Plain, Arborway", 42.3100, -71.1140, "Starbucks"),
    ("R14", "Charlestown Navy Yard", 42.3740, -71.0560, "Dunkin"),
    # fixed far-side targets, so the barrier is crossed or the route proves there is no crossing
    ("R15", "Harbor barrier, East Boston to Downtown", 42.3690, -71.0390, "near:42.3590,-71.0530"),
    (
        "R16",
        "Charles River bridge, Charlestown to North Station",
        42.3725,
        -71.0630,
        "near:42.3660,-71.0620",
    ),
    (
        "R17",
        "Mass Pike barrier, Allston north to south",
        42.3570,
        -71.1330,
        "near:42.3505,-71.1330",
    ),
]


def _xy(con, lat: float, lon: float) -> tuple[float, float]:
    return con.execute(
        "SELECT ST_X(g), ST_Y(g) FROM (SELECT ST_Transform(ST_Point(?, ?), 'EPSG:4326', "
        "'EPSG:26986') AS g)", [lon, lat]).fetchall()[0]  # fmt: skip


def _targets(con) -> pd.DataFrame:
    return con.execute("""
        SELECT * EXCLUDE (geom) FROM net_point
        WHERE (kind IN ('door', 'context_store') AND tier IN ('primary', 'secondary', 'context'))
           OR kind = 'station_entrance'""").df()


def _graph(con, origins: pd.DataFrame, targets: pd.DataFrame, speed: float):
    nw = r.load(con)
    snaps = [{"segment": d["segment"].to_numpy(), "t": d["t"].to_numpy(),
              "component": d["component"].to_numpy()} for d in (origins, targets)]  # fmt: skip
    return nw, nw.matrix(snaps, speed)


def _path_xy(nw: r.Network, pts: pd.DataFrame, nodes: list[int]) -> np.ndarray:
    allxy = np.vstack([nw.xy, pts[["snap_x", "snap_y"]].to_numpy()])
    return allxy[nodes] if nodes else np.empty((0, 2))


def _render(con, path_xy_list, marks, title: str, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    allp = np.vstack([p for p in path_xy_list if len(p)] + [np.array(m[:2])[None] for m in marks])
    x0, y0 = allp.min(axis=0) - 250
    x1, y1 = allp.max(axis=0) + 250
    edges = con.execute(f"""
        SELECT ST_X(ST_StartPoint(geom)), ST_Y(ST_StartPoint(geom)), ST_X(ST_EndPoint(geom)),
               ST_Y(ST_EndPoint(geom)), highway, coalesce(bridge, ''), coalesce(tunnel, '')
        FROM net_edge
        WHERE ST_Intersects(geom, ST_MakeEnvelope({x0}, {y0}, {x1}, {y1}))""").fetchall()
    fig, ax = plt.subplots(figsize=(8, 8), dpi=110)
    major = {"primary", "secondary", "trunk", "primary_link", "secondary_link", "trunk_link"}
    for ax0, ay0, bx, by, hw, br, _tunnel in edges:
        col = "#c9a227" if br and br != "no" else "#7a7a7a" if hw in major else "#c8c8c8"
        ax.plot([ax0, bx], [ay0, by], color=col, lw=1.4 if hw in major else 0.6, zorder=1)
    colors = ["#d62728", "#1f77b4", "#2ca02c"]
    for i, p in enumerate(path_xy_list):
        if len(p):
            ax.plot(p[:, 0], p[:, 1], color=colors[i % 3], lw=3, alpha=0.85, zorder=3)
    for x, y, label, c in marks:
        ax.scatter([x], [y], s=60, color=c, zorder=4, edgecolor="black")
        ax.annotate(label, (x, y), xytext=(6, 6), textcoords="offset points", fontsize=8)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(0.01, 0.01, "grey: walkable ways (dark = major roads); gold: bridges. EPSG:26986. "
            "(c) OpenStreetMap contributors", transform=ax.transAxes, fontsize=6)  # fmt: skip
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)


def _nearest_origin(con, x: float, y: float) -> pd.DataFrame:
    return con.execute(f"""
        SELECT * EXCLUDE (geom) FROM net_point WHERE kind = 'origin'
          AND snap_status <> 'quarantined'
        ORDER BY ST_Distance(geom, ST_Point({x}, {y})) LIMIT 1""").df()


def step_checks(cfg, con, run_id: str) -> dict:
    speed = float(cfg.setting("walking_speed_m_per_min")["base"])
    sp = speed / 60
    targets = _targets(con)
    origins = pd.concat([_nearest_origin(con, *_xy(con, lat, lon)) for _, _, lat, lon, _ in ROUTES],
                        ignore_index=True)  # fmt: skip
    nw, m = _graph(con, origins, targets, speed)
    pts = pd.concat([origins, targets], ignore_index=True)
    o_nodes = np.arange(nw.n, nw.n + len(origins))
    t_nodes = np.arange(nw.n + len(origins), nw.n + len(origins) + len(targets))
    dist, pred = dijkstra(m, directed=True, indices=o_nodes, return_predecessors=True,
                          limit=3600.0)  # fmt: skip
    rows = []
    for i, (rid, test, _, _, want) in enumerate(ROUTES):
        if want in ("Dunkin", "Starbucks"):
            mask = (targets["brand"] == want).to_numpy() & (targets["kind"] == "door").to_numpy()
        elif want == "context":
            mask = (targets["kind"] == "context_store").to_numpy()
        elif want.startswith("near:"):
            lat, lon = (float(v) for v in want[5:].split(","))
            x, y = _xy(con, lat, lon)
            doors = (targets["kind"] == "door").to_numpy()
            gap = np.where(doors, np.hypot(targets["x"] - x, targets["y"] - y), np.inf)
            mask = np.arange(len(targets)) == int(np.argmin(gap))
        else:
            mask = (targets["brand"] == want).to_numpy()
        tt = np.where(mask, dist[i, t_nodes], np.inf)
        j = int(np.argmin(np.where(mask, tt, np.inf))) if np.isfinite(tt).any() else int(
            np.argmax(mask))  # fmt: skip
        nodes, x = [], t_nodes[j]
        if np.isfinite(tt[j]):
            while x != o_nodes[i] and x >= 0:
                nodes.append(x)
                x = pred[i, x]
            nodes = [o_nodes[i], *nodes[::-1]]
        pxy = _path_xy(nw, pts, nodes)
        o, t = origins.iloc[i], targets.iloc[j]
        straight = float(np.hypot(o["x"] - t["x"], o["y"] - t["y"]))
        net_m = float(tt[j] * sp) if np.isfinite(tt[j]) else float("nan")
        total_s = tt[j] + (o["connector_m"] + t["connector_m"]) / sp
        fig = FIG / f"03_route_{rid[1:]}.png"
        title = (f"{rid} {test}: {o['point_id']} to {t['point_id']} ({t['brand']}); "
                 f"network {net_m:,.0f} m, straight {straight:,.0f} m, "
                 f"{total_s / 60:.1f} min")  # fmt: skip
        _render(con, [pxy], [(o["x"], o["y"], "origin", "#2ca02c"),
                             (t["x"], t["y"], str(t["brand"]), "#1f77b4")], title, fig)  # fmt: skip
        rows.append({"route_id": rid, "test": test, "origin_id": o["point_id"],
                     "target_id": t["point_id"], "target": str(t["brand"]),
                     "network_m": round(net_m, 1), "straight_m": round(straight, 1),
                     "total_min": round(total_s / 60, 2),
                     "figure": fig.relative_to(ROOT).as_posix()})  # fmt: skip
    old = {}
    if REVIEW.exists():
        with REVIEW.open(encoding="utf-8") as f:
            old = {x["route_id"]: x for x in csv.DictReader(f)}
    for row in rows:
        prev = old.get(row["route_id"], {})
        same = (
            prev.get("target_id") == row["target_id"] and prev.get("origin_id") == row["origin_id"]
        )
        for k in ("verdict", "reason", "checked_date", "notes"):
            row[k] = prev.get(k, "") if same else ""
    with REVIEW.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    valid = sum(x["verdict"] == "valid" for x in rows)
    write_checks_report(rows, run_id)
    return {"routes": len(rows), "valid": valid,
            "decided": sum(bool(x["verdict"]) for x in rows)}  # fmt: skip


def write_checks_report(rows: list[dict], run_id: str) -> None:
    lines = [
        "# Phase 3: hand-checked routes (desk check)",
        "",
        f"Run `{run_id}`. **Desk check by the automated process, not human-reviewed (D51)**: each route was "
        "rendered over the graph and judged from the image and its numbers, not in QGIS and "
        "not on site. Valid means the route follows walkable ways, crosses rail, water and "
        "limited-access roads only on a bridge, underpass or crossing, and is not shorter than "
        "the straight line.",
        "",
        "| Route | Test | Target | Network m | Straight m | Minutes | Verdict | Reason |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | --- |",
        *[
            f"| [{x['route_id']}](../{x['figure']}) | {x['test']} | {x['target']} | "
            f"{x['network_m']} | {x['straight_m']} | {x['total_min']} | {x['verdict'] or '-'} | "
            f"{x['reason'] or '-'} |"
            for x in rows
        ],  # fmt: skip
        "",
    ]
    (ROOT / "reports" / "03_route_checks.md").write_text("\n".join(lines), encoding="utf-8",
                                                          newline="\n")  # fmt: skip


def step_showcase(cfg, con, run_id: str) -> dict:
    """One origin near North Station: a direct walk to the station and two via-coffee walks (the
    best Dunkin' and Starbucks doors) to the same entrance. Extra walk = via - direct."""
    speed = float(cfg.setting("walking_speed_m_per_min")["base"])
    sp = speed / 60
    targets = _targets(con)
    station = targets[(targets["kind"] == "station_entrance")
                      & (targets["brand"] == "North Station")].reset_index(drop=True)  # fmt: skip
    doors = targets[targets["kind"] == "door"].reset_index(drop=True)
    sx, sy = station["x"].mean(), station["y"].mean()
    cand = con.execute(f"""
        SELECT * EXCLUDE (geom) FROM net_point WHERE kind = 'origin' AND pop_w > 0
          AND snap_status = 'ok'
          AND ST_Distance(geom, ST_Point({sx}, {sy})) BETWEEN 300 AND 700
        ORDER BY abs(ST_Distance(geom, ST_Point({sx}, {sy})) - 500) LIMIT 1""").df()
    pts = pd.concat([cand, doors, station], ignore_index=True)
    nw, m = _graph(con, cand, pd.concat([doors, station], ignore_index=True), speed)
    o = nw.n
    dn = np.arange(nw.n + 1, nw.n + 1 + len(doors))
    sn = np.arange(nw.n + 1 + len(doors), nw.n + 1 + len(doors) + len(station))
    d_o, p_o = dijkstra(m, directed=True, indices=o, return_predecessors=True)
    conn = lambda df, i: df["connector_m"].iloc[i] / sp  # noqa: E731
    oc = cand["connector_m"].iloc[0] / sp
    best_s = int(np.argmin(d_o[sn] + station["connector_m"].to_numpy() / sp))
    direct = d_o[sn[best_s]] + oc + conn(station, best_s)

    def path(src, dst, pred_row):
        out, x = [dst], dst
        while x != src and x >= 0:
            x = pred_row[x]
            out.append(x)
        return out[::-1]

    via = {}
    for brand in ("Dunkin", "Starbucks"):
        idx = np.nonzero((doors["brand"] == brand).to_numpy())[0]
        d_d, p_d = dijkstra(m, directed=True, indices=dn[idx], return_predecessors=True)
        legs = d_o[dn[idx]] + np.atleast_2d(d_d)[:, sn[best_s]]
        k = int(np.argmin(legs))
        total = legs[k] + oc + conn(station, best_s)  # door connectors are walked in and out
        total += 2 * conn(doors, idx[k])
        via[brand] = {"door": doors["point_id"].iloc[idx[k]], "seconds": float(total),
                      "extra_s": float(total - direct),
                      "path": [path(o, dn[idx[k]], p_o),
                               path(dn[idx[k]], sn[best_s], np.atleast_2d(p_d)[k])]}  # fmt: skip
    direct_path = path(o, sn[best_s], p_o)
    _render(con,
            [_path_xy(nw, pts, direct_path),
             _path_xy(nw, pts, via["Dunkin"]["path"][0] + via["Dunkin"]["path"][1][1:]),
             _path_xy(nw, pts, via["Starbucks"]["path"][0] + via["Starbucks"]["path"][1][1:])],
            [(cand["x"].iloc[0], cand["y"].iloc[0], "origin", "#2ca02c"),
             (station["x"].iloc[best_s], station["y"].iloc[best_s], "North Station", "#9467bd")],
            f"Showcase: direct {direct / 60:.1f} min (red); via Dunkin' "
            f"{via['Dunkin']['seconds'] / 60:.1f} min (blue); via Starbucks "
            f"{via['Starbucks']['seconds'] / 60:.1f} min (green)",
            FIG / "03_showcase.png")  # fmt: skip
    out = {"origin": cand["point_id"].iloc[0], "station_entrance": station["point_id"].iloc[best_s],
           "direct_s": float(direct),
           **{f"via_{b}": {k: v for k, v in x.items() if k != "path"}
              for b, x in via.items()}}  # fmt: skip
    lines = [
        "# Phase 3: showcase route (signature question groundwork)",
        "",
        f"Run `{run_id}`. Origin `{out['origin']}` (a 2020 block about 500 m from North "
        f"Station); entrance `{out['station_entrance']}` (GTFS). Walk times are **modeled** at "
        "80 m/min on the OSM graph.",
        "",
        "| Walk | Minutes | Extra walk (minutes) | Door |",
        "| --- | ---: | ---: | --- |",
        f"| Direct to the station | {direct / 60:.2f} | 0 | - |",
        *[
            f"| Via {b}' | {x['seconds'] / 60:.2f} | {x['extra_s'] / 60:.2f} | {x['door']} |"
            for b, x in via.items()
        ],  # fmt: skip
        "",
        "Extra walk is never negative (tested). Map: `reports/figures/03_showcase.png`.",
        "",
    ]
    (ROOT / "reports" / "03_showcase.md").write_text("\n".join(lines), encoding="utf-8",
                                                      newline="\n")  # fmt: skip
    return out
