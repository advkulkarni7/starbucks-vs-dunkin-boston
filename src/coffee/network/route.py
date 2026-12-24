"""Phase 3 tasks 3-5: travel time, snapping and the routing engine [D29, D55, D56].

The network is arrays: node coordinates (EPSG:26986 metres), directed or two-way edges with
exact lengths, a major-crossing flag per node and a component per node. Points snap to the
nearest street-level walkable segment of any component (D56; D58: indoor corridors, steps and
tunnels are walked through but never snapped to); a virtual node sits at the projection and the
straight-line connector costs time at the same speed. Snaps over 50 m are flagged and over 100 m
quarantined. Seconds = metres / (speed / 60), never rounded. The crossing scenario adds a penalty
on every edge that enters a major-crossing node.

Routing runs Dijkstra (scipy csgraph) from each door on the reversed graph with a network cutoff,
then adds both connectors. A pair is: failed_snap (either end quarantined), disconnected (ends in
different components), beyond (over the cutoff) or within.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

FLAG_M, QUARANTINE_M = 50.0, 100.0
CUTOFF_S = 1200.0
DENSIFY_M = 20.0


@dataclass
class Network:
    node_id: np.ndarray  # OSM ids
    xy: np.ndarray  # (n, 2) metres
    u: np.ndarray  # edge start index
    v: np.ndarray  # edge end index
    length: np.ndarray  # metres
    direction: np.ndarray  # 0 two-way, 1 u->v only, -1 v->u only
    major_crossing: np.ndarray  # bool per node
    component: np.ndarray  # int per node (0 = main)
    snappable: np.ndarray | None = None  # bool per edge: street level (D58); None = all
    _tree: cKDTree | None = field(default=None, repr=False)
    _seg_of: np.ndarray | None = field(default=None, repr=False)

    @property
    def n(self) -> int:
        return len(self.node_id)

    def _index(self) -> None:
        """A KD-tree over points densified along every segment (every 20 m), so a long segment
        is found even when its midpoint is far."""
        keep = np.arange(len(self.u)) if self.snappable is None else np.nonzero(self.snappable)[0]
        a, b = self.xy[self.u[keep]], self.xy[self.v[keep]]
        steps = np.maximum(1, np.ceil(self.length[keep] / DENSIFY_M).astype(int))
        local = np.repeat(np.arange(len(keep)), steps + 1)
        seg = keep[local]
        t = np.concatenate([np.linspace(0, 1, s + 1) for s in steps])
        a, b = a[local], b[local]
        pts = a + (b - a) * t[:, None]
        self._tree, self._seg_of = cKDTree(pts), seg

    def snap(self, pts: np.ndarray, k: int = 24) -> dict:
        """Nearest segment for each point: segment index, fraction t along it, snap point and
        connector length (metres)."""
        if self._tree is None:
            self._index()
        _, idx = self._tree.query(pts, k=min(k, len(self._seg_of)))
        idx = np.atleast_2d(idx)
        best_seg = np.full(len(pts), -1)
        best_d = np.full(len(pts), np.inf)
        best_t = np.zeros(len(pts))
        for j in range(idx.shape[1]):
            seg = self._seg_of[idx[:, j]]
            a, b = self.xy[self.u[seg]], self.xy[self.v[seg]]
            ab = b - a
            denom = np.einsum("ij,ij->i", ab, ab)
            t = np.clip(np.einsum("ij,ij->i", pts - a, ab) / np.where(denom == 0, 1, denom), 0, 1)
            proj = a + ab * t[:, None]
            d = np.hypot(*(pts - proj).T)
            better = d < best_d
            best_d[better], best_seg[better], best_t[better] = d[better], seg[better], t[better]
        a, b = self.xy[self.u[best_seg]], self.xy[self.v[best_seg]]
        return {"segment": best_seg, "t": best_t, "connector_m": best_d,
                "snap_xy": a + (b - a) * best_t[:, None],
                "component": self.component[self.u[best_seg]],
                "status": np.where(best_d > QUARANTINE_M, "quarantined",
                                   np.where(best_d > FLAG_M, "flagged", "ok"))}  # fmt: skip

    def matrix(self, snaps: list[dict], speed_m_min: float, penalty_s: float = 0.0) -> csr_matrix:
        """Travel-time matrix (seconds) over graph nodes plus one virtual node per snapped point,
        in the order of ``snaps`` (lists concatenated)."""
        sp = speed_m_min / 60.0
        rows, cols, w = [], [], []

        def add(a, b, metres):
            rows.append(a)
            cols.append(b)
            w.append(metres / sp)

        fwd = self.direction >= 0
        bwd = self.direction <= 0
        add(self.u[fwd], self.v[fwd], self.length[fwd])
        add(self.v[bwd], self.u[bwd], self.length[bwd])
        nxt = self.n
        for s in snaps:
            seg, t = s["segment"], s["t"]
            p = np.arange(nxt, nxt + len(seg))
            nxt += len(seg)
            lu, lv = self.length[seg] * t, self.length[seg] * (1 - t)
            f, bk = self.direction[seg] >= 0, self.direction[seg] <= 0
            add(self.u[seg][f], p[f], lu[f])  # u -> P -> v
            add(p[f], self.v[seg][f], lv[f])
            add(self.v[seg][bk], p[bk], lv[bk])  # v -> P -> u
            add(p[bk], self.u[seg][bk], lu[bk])
        r, c, ww = np.concatenate(rows), np.concatenate(cols), np.concatenate(w)
        if penalty_s:
            target = c < self.n
            hit = np.zeros(len(c), dtype=bool)
            hit[target] = self.major_crossing[c[target]]
            ww = ww + np.where(hit, penalty_s, 0.0)
        # tiny epsilon keeps zero-length edges as stored entries
        return csr_matrix((np.maximum(ww, 1e-9), (r, c)), shape=(nxt, nxt))

    def virtual_component(self, snaps: list[dict]) -> np.ndarray:
        return np.concatenate([self.component, *[s["component"] for s in snaps]])


def times_from_doors(
    m: csr_matrix, door_nodes: np.ndarray, origin_nodes: np.ndarray, cutoff_s: float = CUTOFF_S
) -> np.ndarray:
    """(doors, origins) network seconds, origin to door: Dijkstra from each door on the reversed
    graph, limited to ``cutoff_s`` (inf beyond)."""
    dist = dijkstra(m.T.tocsr(), directed=True, indices=door_nodes, limit=cutoff_s)
    return np.atleast_2d(dist)[:, origin_nodes]


def classify(network_s: float, o_ok: bool, d_ok: bool, same_component: bool,
             total_s: float, cutoff_s: float) -> str:  # fmt: skip
    if not (o_ok and d_ok):
        return "failed_snap"
    if not same_component:
        return "disconnected"
    if not np.isfinite(network_s) or total_s > cutoff_s:
        return "beyond"
    return "within"


def qualifies(seconds: float, threshold_s: float) -> bool:
    """A walk qualifies at a threshold when it takes at most that many seconds (600.0 qualifies
    at 10 minutes, 600.1 does not)."""
    return bool(seconds <= threshold_s)


def cache_key(graph_hash: str, entrance_ids: list[str], speed: float, penalty_s: float,
              origin_ids: list[str]) -> str:  # fmt: skip
    """[D29] graph hash, entrance set, speed, crossing penalty and origin hash."""
    h = hashlib.sha256()
    for part in (graph_hash, "|".join(sorted(entrance_ids)), repr(float(speed)),
                 repr(float(penalty_s)), "|".join(sorted(origin_ids))):  # fmt: skip
        h.update(part.encode())
        h.update(b"\x00")
    return h.hexdigest()


def path_nodes(m: csr_matrix, src: int, dst: int) -> list[int]:
    """Node sequence of the shortest path from ``src`` to ``dst`` (forward graph)."""
    dist, pred = dijkstra(m, directed=True, indices=src, return_predecessors=True)
    if not np.isfinite(dist[dst]):
        return []
    out, x = [dst], dst
    while x != src:
        x = pred[x]
        out.append(x)
    return out[::-1]


def load(con) -> Network:
    """The graph tables as a Network (EPSG:26986)."""
    nodes = con.execute("""SELECT node_id, ST_X(geom) AS x, ST_Y(geom) AS y, major_crossing,
                                  component FROM net_node ORDER BY node_id""").fetchnumpy()
    ids = nodes["node_id"]
    edges = con.execute("""
        SELECT u, v, length_m, direction,
               highway NOT IN ('corridor', 'steps')
               AND coalesce(tunnel, 'no') NOT IN ('yes', 'culvert') AS snappable
        FROM net_edge ORDER BY edge_id""").fetchnumpy()
    pos = np.searchsorted(ids, edges["u"]), np.searchsorted(ids, edges["v"])
    return Network(
        node_id=ids, xy=np.column_stack([nodes["x"], nodes["y"]]),
        u=pos[0], v=pos[1], length=np.asarray(edges["length_m"], dtype=float),
        direction=np.asarray(edges["direction"], dtype=np.int8),
        major_crossing=np.asarray(nodes["major_crossing"], dtype=bool),
        component=np.asarray(nodes["component"], dtype=np.int64),
        snappable=np.asarray(edges["snappable"], dtype=bool),
    )  # fmt: skip
