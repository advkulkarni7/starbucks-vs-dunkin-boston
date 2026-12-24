"""Phase 3 task 2: the walking graph from the dated Geofabrik extract [D55].

Edges join consecutive OSM nodes of walkable ways, so ways meet only where they share a node:
bridges, tunnels, levels, rail and water never join what they pass over. Barrier nodes
(turnstiles, fences, walls, private gates) are removed with their edges. Lengths are metres in
EPSG:26986. Disconnected components are numbered, never patched. (c) OpenStreetMap contributors.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from coffee import ROOT

WALKABLE = (
    "footway", "path", "pedestrian", "steps", "living_street", "residential", "unclassified",
    "service", "track", "tertiary", "tertiary_link", "secondary", "secondary_link", "primary",
    "primary_link", "corridor", "crossing", "sidewalk", "cycleway", "bridleway",
)  # fmt: skip
MAJOR = ("primary", "primary_link", "secondary", "secondary_link", "trunk", "trunk_link")
FOOT_OK = ("yes", "designated", "permissive")
BARRIERS = ("turnstile", "fence", "wall", "retaining_wall", "full-height_turnstile", "hedge")
BUFFER_M = 4000
RULES = "D55 v1"


def build(con, pbf: str, buffer_m: int = BUFFER_M) -> dict:
    """net_node and net_edge (EPSG:26986) for Boston (S08) plus ``buffer_m``."""
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _extent AS
        SELECT ST_Buffer(geom, {buffer_m}) AS geom,
               ST_Extent(ST_Transform(ST_Buffer(geom, {buffer_m} + 200), 'EPSG:26986',
                                      'EPSG:4326')) AS box
        FROM geo_boundary""")
    x0, y0, x1, y1 = con.execute(
        "SELECT ST_XMin(box), ST_YMin(box), ST_XMax(box), ST_YMax(box) FROM _extent"
    ).fetchall()[0]
    walk = ", ".join(f"'{h}'" for h in WALKABLE)
    foot = ", ".join(f"'{f}'" for f in FOOT_OK)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _way AS
        SELECT id AS way_id, tags['highway'] AS highway, tags['foot'] AS foot,
               tags['access'] AS access, tags['conveying'] AS conveying,
               tags['oneway:foot'] AS oneway_foot, tags['bridge'] AS bridge,
               tags['tunnel'] AS tunnel, tags['footway'] AS footway, tags['name'] AS name,
               coalesce(tags['sidewalk:width'], tags['sidewalk:both:width'],
                        CASE WHEN tags['highway'] IN ('footway', 'pedestrian', 'path')
                             THEN tags['width'] END) AS width_tag,
               refs
        FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'way' AND tags['highway'] IS NOT NULL
          AND coalesce(tags['area'], 'no') <> 'yes'
          AND (tags['highway'] IN ({walk})
               OR (tags['highway'] IN ('trunk', 'trunk_link')
                   AND (tags['foot'] IN ({foot})
                        OR coalesce(tags['sidewalk'], 'no') NOT IN ('no', 'none', 'separate'))))
          AND coalesce(tags['foot'], '') NOT IN ('no', 'use_sidepath')
          AND NOT (coalesce(tags['access'], '') IN ('private', 'no')
                   AND coalesce(tags['foot'], '') NOT IN ({foot}))
          AND tags['highway'] NOT IN ('construction', 'proposed', 'motorway', 'motorway_link')""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _major_node AS
        SELECT DISTINCT unnest(refs) AS node_id FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'way' AND tags['highway'] IN ({", ".join(f"'{m}'" for m in MAJOR)})""")
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _seq AS
        SELECT way_id, highway, foot, conveying, oneway_foot, bridge, tunnel, footway, name,
               width_tag, unnest(refs) AS node_id, generate_subscripts(refs, 1) AS seq
        FROM _way""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _node AS
        SELECT n.id AS node_id, n.lon, n.lat, n.tags['barrier'] AS barrier,
               n.tags['access'] AS access, n.tags['kerb'] AS kerb,
               (n.tags['highway'] = 'crossing' OR n.tags['crossing'] IS NOT NULL) AS crossing
        FROM ST_ReadOSM('{pbf}') n
        WHERE n.kind = 'node' AND n.lon BETWEEN {x0} AND {x1} AND n.lat BETWEEN {y0} AND {y1}
          AND n.id IN (SELECT node_id FROM _seq)""")
    barriers = ", ".join(f"'{b}'" for b in BARRIERS)
    con.execute(f"""
        CREATE OR REPLACE TABLE net_node AS  -- EPSG:26986
        SELECT n.node_id, n.lon, n.lat,
               ST_Transform(ST_Point(n.lon, n.lat), 'EPSG:4326', 'EPSG:26986') AS geom,
               n.barrier, n.kerb,
               coalesce(n.crossing, FALSE)
                   AND n.node_id IN (SELECT node_id FROM _major_node) AS major_crossing,
               coalesce(n.barrier IN ({barriers})
                        OR (n.barrier = 'gate' AND coalesce(n.access, '') IN ('private', 'no')),
                        FALSE) AS blocked
        FROM _node n, _extent e
        WHERE ST_Within(ST_Transform(ST_Point(n.lon, n.lat), 'EPSG:4326', 'EPSG:26986'), e.geom)""")
    con.execute("""
        CREATE OR REPLACE TABLE net_edge AS  -- EPSG:26986
        WITH pairs AS (
            SELECT way_id, highway, foot, conveying, oneway_foot, bridge, tunnel, footway, name,
                   width_tag, node_id AS u,
                   lead(node_id) OVER (PARTITION BY way_id ORDER BY seq) AS v
            FROM _seq)
        SELECT row_number() OVER (ORDER BY p.way_id, p.u, p.v) - 1 AS edge_id,
               p.way_id, p.u, p.v, p.highway, p.name, p.bridge, p.tunnel, p.footway, p.width_tag,
               CASE WHEN p.conveying IN ('forward', 'yes') OR p.oneway_foot = 'yes' THEN 1
                    WHEN p.conveying = 'backward' OR p.oneway_foot = '-1' THEN -1
                    ELSE 0 END AS direction,
               p.highway = 'steps' OR coalesce(a.kerb, '') = 'raised'
                   OR coalesce(b.kerb, '') = 'raised' AS not_step_free,
               ST_Distance(a.geom, b.geom) AS length_m,
               ST_MakeLine(a.geom, b.geom) AS geom
        FROM pairs p
        JOIN net_node a ON a.node_id = p.u AND NOT a.blocked
        JOIN net_node b ON b.node_id = p.v AND NOT b.blocked
        WHERE p.v IS NOT NULL AND p.u <> p.v""")
    comp = components(con)
    meta = {
        "rules": RULES, "buffer_m": buffer_m, "nodes": con.execute(
            "SELECT COUNT(*) FROM net_node").fetchall()[0][0],
        "edges": con.execute("SELECT COUNT(*) FROM net_edge").fetchall()[0][0],
        "blocked_nodes": con.execute(
            "SELECT COUNT(*) FROM net_node WHERE blocked").fetchall()[0][0],
        "major_crossings": con.execute(
            "SELECT COUNT(*) FROM net_node WHERE major_crossing").fetchall()[0][0],
        **comp,
    }  # fmt: skip
    meta["graph_hash"] = graph_hash(con)
    return meta


def components(con) -> dict:
    """Number the weakly connected components; the largest is the main graph."""
    e = con.execute("SELECT u, v FROM net_edge").fetchnumpy()
    nodes = con.execute(
        "SELECT DISTINCT node_id FROM (SELECT u AS node_id FROM net_edge UNION ALL "
        "SELECT v FROM net_edge) ORDER BY 1"
    ).fetchnumpy()["node_id"]
    index = {n: i for i, n in enumerate(nodes)}
    ui = np.fromiter((index[x] for x in e["u"]), dtype=np.int64, count=len(e["u"]))
    vi = np.fromiter((index[x] for x in e["v"]), dtype=np.int64, count=len(e["v"]))
    n = len(nodes)
    m = coo_matrix((np.ones(len(ui)), (ui, vi)), shape=(n, n))
    k, labels = connected_components(m, directed=False)
    sizes = np.bincount(labels)
    order = np.argsort(-sizes, kind="stable")
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    import pandas as pd

    con.register("_comp", pd.DataFrame({"node_id": nodes, "component": rank[labels]}))
    con.execute("""
        CREATE OR REPLACE TABLE net_node AS
        SELECT n.*, coalesce(c.component, -1) AS component
        FROM net_node n LEFT JOIN _comp c USING (node_id)""")
    con.unregister("_comp")
    con.execute("""
        CREATE OR REPLACE TABLE net_edge AS
        SELECT e.*, n.component FROM net_edge e JOIN net_node n ON n.node_id = e.u""")
    return {"components": int(k), "main_component_nodes": int(sizes.max()),
            "nodes_outside_main": int(n - sizes.max())}  # fmt: skip


def graph_hash(con) -> str:
    """A content hash of the edge list (ids, direction and exact lengths) [D29]."""
    h = hashlib.sha256()
    for u, v, d, length in con.execute(
        "SELECT u, v, direction, length_m FROM net_edge ORDER BY u, v, direction"
    ).fetchall():
        h.update(f"{u},{v},{d},{length!r};".encode())
    return h.hexdigest()


def save(con, meta: dict, folder: Path | None = None) -> Path:
    """data/interim/network/<hash>/: edges and nodes as Parquet, with meta.json."""
    folder = folder or ROOT / "data" / "interim" / "network" / meta["graph_hash"][:16]
    folder.mkdir(parents=True, exist_ok=True)
    con.execute(f"""COPY (SELECT * EXCLUDE (geom) FROM net_edge)
                    TO '{(folder / "edges.parquet").as_posix()}' (FORMAT parquet)""")
    con.execute(f"""COPY (SELECT * EXCLUDE (geom) FROM net_node)
                    TO '{(folder / "nodes.parquet").as_posix()}' (FORMAT parquet)""")
    (folder / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return folder
