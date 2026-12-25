# Phase 3 task plan: Walking network pilot

Written and approved 24 Dec 2026 by the automated process under D51 (not human-reviewed). Source of truth: `docs/plan.md` (Phase 3) and the playbook. Seed 20261223.

## 1. Goal and gate

Build one auditable walking graph for Boston plus 4 km, and prove routing on two pilot areas before any citywide run (that run is Phase 4).

Gate (docs/plan.md, Phase 3), ticked 24 Dec 2026 by the automated process under D51 (not human-reviewed):

- [x] All routing fixtures and the eight-origin fixture pass.
- [x] At least 12 hand-checked routes are valid. [D51] This is a desk check by the automated process from rendered route maps over the OSM data, not QGIS.
- [x] Snap statistics reviewed; every quarantined snap resolved or excluded.

## 2. Starting point

- **S11** OSM Massachusetts extract (Geofabrik, 23 Dec 2026), already accepted.
- **S23** MBTA GTFS, the feed of 25 Sep 2025 (reference date 2025-10-01), already accepted. Station entrances are its `stops.txt` rows with `location_type = 2`.
- **Origins:** `stg_block2020` internal points.
- **Doors:** `dim_entrance` (Phase 2) and `comp_place`.
- **Settings** in config/boston.json:
  - walking speed 80 m/min (60 and 96 for sensitivity);
  - thresholds 300, 600 and 900 s, cached to 1200 s;
  - snap limits 50 and 100 m;
  - crossing penalty 15 s.

## 3. Tasks

1. **Setup.** The command `python -m coffee network --steps graph,snap,route,features,pilots,showcase,checks` writes a run log for each step. The code lives in the `coffee.network` package.
2. **Graph** (`net_node`, `net_edge`, EPSG:26986; files with metadata and a content hash). Edge rules [D55]:
   - **Walkable ways:** footway, path, pedestrian, steps, living_street, residential, unclassified, service, track, tertiary, secondary, primary and their links, plus trunk only where `foot=yes|designated` or a sidewalk is tagged.
   - **Never included:** motorways; `foot=no`; `access=private|no` unless foot is allowed; construction or proposed ways; area outlines.
   - **Connections:** ways connect only at shared OSM nodes. Bridges, tunnels and levels therefore never join the ways below or above them, and nothing connects across rail, water or a limited-access road.
   - **Barriers:** a node tagged turnstile, a fence or wall, or a gate with private access is removed.
   - **Direction:** edges are two-way except escalators and steps tagged `conveying=forward|backward` or `oneway:foot`.
   - **Disconnected components** are kept and numbered, never patched.
   - **Step-free variant:** drops steps and raised kerbs. It makes no accessibility claim.
   - **Extent:** Boston (S08) buffered by 4 km. The 2.5 km and city-only runs are subsets.
3. **Travel time.**
   - Seconds = length ÷ (speed / 60). Never rounded.
   - The penalty scenario adds 15 s on entering a crossing node that lies on a primary, secondary or trunk way.
4. **Snapping.**
   - Each point projects onto its nearest walkable segment (main graph); a virtual node sits at the projection.
   - The connector (point to projection) costs time at the same speed.
   - Snaps over 50 m are flagged; over 100 m are quarantined.
   - **Points:** block internal points, plus extra points for large blocks (one per 0.25 km² of land, on a seeded grid inside the block, sharing the block's weight equally); outlet doors; competitor places; GTFS station entrances.
   - Candidate points come in Phase 5.
5. **Routing.**
   - Multi-source shortest paths from each door on the reversed graph (scipy csgraph Dijkstra), with a 1200 s network cutoff; connectors are added at both ends.
   - Results are a sparse origin-by-door matrix.
   - Each origin keeps at least two alternatives per brand: if fewer lie within the cutoff, a forward search from the origin adds the nearest two, up to 3600 s.
   - **Cache key [D29]:** graph hash, entrance-set hash, speed, crossing penalty and origin hash.
   - **Result classes:** failed snap, real disconnection, beyond the cutoff, within it.
6. **Network features** (`net_edge_feature`):
   - segment length;
   - local betweenness within 800 m from a seeded sample of sources;
   - intersection density per km² within 400 m;
   - sidewalk width from OSM `sidewalk:width`/`width` where tagged. Unknown widths stay NULL, and coverage is reported. S15 is optional and not loaded.
7. **Pilots.**
   - Allston/Brookline border (the border test: walks that cross into Brookline and back).
   - North Station/West End (the shared-host test: two concourse counters at one station).
   - Each pilot gets an origin-by-door matrix, maps and statistics.
8. **Showcase route.** One origin near North Station: a direct walk to the station entrance, and two via-coffee walks (the nearest Dunkin' door, the nearest Starbucks door) to the same entrance. Extra walk = via − direct.
9. **Routing tests** (synthetic fixtures):
   - directed edge, barrier, bridge, public entrance, isolated component and connector cases;
   - 600.0 s qualifies at 10 minutes and 600.1 s does not;
   - network length is never below straight-line length;
   - extra walk is never negative;
   - coverage never falls as the threshold grows.
10. **Hand checks** [D51]: 12 or more varied routes (barriers, bridges, borders, stations, campus), rendered as maps over the graph and checked by the automated process. Each verdict and its reason is recorded.
11. **Gate report:** `reports/03_gate_report.md`.

## 4. Out of scope

- Citywide matrices and access baselines (Phase 4).
- Candidate points and scenarios (Phase 5).
- Posted hours (Phase 5, D13).

## 5. Review log

| Item | Date | Outcome |
| --- | --- | --- |
| Plan approval | 24 Dec 2026 | Approved by the automated process under D51 (not human-reviewed). Graph rules logged as D55. |
| Snapping | 24 Dec 2026 | D56 changes D55: snap to any component, so real disconnections are reported rather than hidden. |
| Gate | 24 Dec 2026 | Checked and tagged `phase-3` by the automated process under D51 (not human-reviewed): fixtures pass, 17 of 17 hand-checked routes valid (desk check), 199 quarantined snaps resolved (28) or excluded (171). D57 and D58 added during the phase. `reports/03_gate_report.md`. |
