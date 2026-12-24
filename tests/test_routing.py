"""Phase 3 task 9: routing fixtures on synthetic networks [D55, D56]."""

import numpy as np
import pytest

from coffee.network.route import Network, classify, qualifies, times_from_doors

SPEED = 80.0  # m/min -> 4/3 m/s


def net(xy, edges, direction=None, crossing=None, component=None):
    xy = np.asarray(xy, dtype=float)
    u = np.array([e[0] for e in edges])
    v = np.array([e[1] for e in edges])
    length = np.hypot(*(xy[u] - xy[v]).T)
    return Network(
        node_id=np.arange(len(xy)), xy=xy, u=u, v=v, length=length,
        direction=np.array(direction or [0] * len(edges), dtype=np.int8),
        major_crossing=np.array(crossing or [False] * len(xy)),
        component=np.array(component or [0] * len(xy)),
    )  # fmt: skip


def seconds(nw, origin_xy, door_xy, penalty=0.0, cutoff=1e9):
    so, sd = nw.snap(np.array([origin_xy], float)), nw.snap(np.array([door_xy], float))
    m = nw.matrix([so, sd], SPEED, penalty)
    o, d = nw.n, nw.n + 1
    net_s = times_from_doors(m, np.array([d]), np.array([o]), cutoff)[0, 0]
    conn = (so["connector_m"][0] + sd["connector_m"][0]) / (SPEED / 60)
    return net_s, net_s + conn, so, sd


def test_directed_edge_cannot_be_walked_backwards():
    # square A-B-C-D; A->B is one-way (an escalator going up)
    nw = net([(0, 0), (100, 0), (100, 100), (0, 100)],
             [(0, 1), (1, 2), (2, 3), (3, 0)], direction=[1, 0, 0, 0])  # fmt: skip
    fwd, _, _, _ = seconds(nw, (0, 0), (100, 0))
    back, _, _, _ = seconds(nw, (100, 0), (0, 0))
    assert fwd == pytest.approx(100 / (4 / 3))
    assert back == pytest.approx(300 / (4 / 3))  # the long way round


def test_barrier_removed_edge_forces_detour_or_disconnects():
    # a turnstile at (100, 0) was removed with its edges: two pieces remain
    nw = net([(0, 0), (90, 0), (110, 0), (200, 0)], [(0, 1), (2, 3)], component=[0, 0, 1, 1])
    net_s, total, so, sd = seconds(nw, (0, 0), (200, 0))
    same = so["component"][0] == sd["component"][0]
    assert not same and not np.isfinite(net_s)
    assert classify(net_s, True, True, same, total, 600) == "disconnected"
    # with a way round the barrier, the walk is a detour, never a straight line through it
    nw2 = net([(0, 0), (90, 0), (110, 0), (200, 0), (100, 80)],
              [(0, 1), (2, 3), (1, 4), (4, 2)])  # fmt: skip
    net2, _, _, _ = seconds(nw2, (0, 0), (200, 0))
    assert net2 * (SPEED / 60) > 200


def test_bridge_does_not_join_the_road_below():
    # an east-west road and a north-south bridge cross at (50, 0) without a shared node
    nw = net([(0, 0), (100, 0), (50, -50), (50, 50)], [(0, 1), (2, 3)], component=[0, 0, 1, 1])
    _, _, so, sd = seconds(nw, (0, 1), (50, 49))
    assert so["component"][0] != sd["component"][0]


def test_public_entrance_snaps_to_the_nearest_segment_with_a_connector():
    nw = net([(0, 0), (200, 0)], [(0, 1)])
    net_s, total, so, sd = seconds(nw, (0, 0), (150, 30))  # a door 30 m off the street
    assert sd["connector_m"][0] == pytest.approx(30)
    assert sd["t"][0] == pytest.approx(0.75)
    assert net_s == pytest.approx(150 / (4 / 3))
    assert total == pytest.approx(180 / (4 / 3))
    assert sd["status"][0] == "ok"


def test_snap_flags_and_quarantine():
    nw = net([(0, 0), (200, 0)], [(0, 1)])
    s = nw.snap(np.array([(10, 40), (10, 60), (10, 120)], float))
    assert list(s["status"]) == ["ok", "flagged", "quarantined"]
    assert classify(10.0, False, True, True, 10.0, 600) == "failed_snap"


def test_network_length_never_below_straight_line():
    rng = np.random.default_rng(20261223)
    xy = rng.uniform(0, 1000, (40, 2))
    edges = [(i, j) for i in range(40) for j in range(i + 1, 40) if rng.random() < 0.15]
    nw = net(xy, edges)
    pts = rng.uniform(0, 1000, (10, 2))
    s = nw.snap(pts)
    m = nw.matrix([s], SPEED)
    v = np.arange(nw.n, nw.n + 10)
    d = times_from_doors(m, v, v, 1e9) * (SPEED / 60)
    straight = np.hypot(*(s["snap_xy"][:, None, :] - s["snap_xy"][None, :, :]).transpose(2, 0, 1))
    finite = np.isfinite(d)
    assert np.all(d[finite] >= straight.T[finite] - 1e-6)


def test_extra_walk_is_never_negative():
    rng = np.random.default_rng(7)
    xy = rng.uniform(0, 800, (30, 2))
    edges = [(i, i + 1) for i in range(29)] + [(i, j) for i in range(30) for j in range(30)
                                                if i < j and rng.random() < 0.1]  # fmt: skip
    nw = net(xy, edges)
    s = nw.snap(rng.uniform(0, 800, (6, 2)))
    m = nw.matrix([s], SPEED)
    p = np.arange(nw.n, nw.n + 6)
    t = times_from_doors(m, p, p, 1e9)  # t[door, origin]
    station, origin = 0, 1
    direct = t[station, origin]
    for coffee in (2, 3, 4, 5):
        via = t[coffee, origin] + t[station, coffee]
        assert via - direct >= -1e-9


def test_600_seconds_is_the_10_minute_edge():
    assert qualifies(600.0, 600)
    assert not qualifies(600.1, 600)


def test_coverage_never_falls_as_the_threshold_grows():
    rng = np.random.default_rng(3)
    times = rng.exponential(500, 200)
    cover = [np.mean([qualifies(x, th) for x in times]) for th in (300, 600, 900, 1200)]
    assert cover == sorted(cover)


def test_crossing_penalty_is_a_separate_scenario():
    nw = net([(0, 0), (100, 0), (200, 0)], [(0, 1), (1, 2)], crossing=[False, True, False])
    base, _, _, _ = seconds(nw, (0, 0), (200, 0))
    pen, _, _, _ = seconds(nw, (0, 0), (200, 0), penalty=15)
    assert pen - base == pytest.approx(15)


def test_points_never_snap_to_indoor_or_tunnel_ways():
    # a corridor (edge 1) runs right under the door; the street (edge 0) is 20 m away
    nw = net([(0, 0), (200, 0), (0, 20), (200, 20)], [(0, 1), (2, 3)])
    nw.snappable = np.array([True, False])
    s = nw.snap(np.array([(100.0, 21.0)]))
    assert s["segment"][0] == 0 and s["connector_m"][0] == pytest.approx(21)
