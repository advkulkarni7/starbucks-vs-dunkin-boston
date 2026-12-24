# Phase 3 gate report: Walking network pilot

Prepared 24 Dec 2026.

**Provenance [D51]:** the task plan approval, every call in this phase, the hand checks, this gate's ticks and the `phase-3` tag were **decided by the automated process, not human-reviewed**. The 17 hand-checked routes are desk checks of rendered maps, not QGIS checks and not field checks. Walk times are **modeled**; residents and jobs are the **observed** 2020 Census and LODES counts.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| All routing fixtures and the eight-origin fixture pass | **Met** | `tests/test_routing.py` passes 11 of 11 (see the cases below). `tests/test_fixture_unions.py` passes: X gives 250 and 45, X + Y gives 310 and 125, and the wrong answers 280 and 490 cannot occur. |
| At least 12 hand-checked routes are valid | **Met** | 17 of 17 are valid (desk check, D51). `reports/03_route_checks.md`, `field/review_routes.csv`, `reports/figures/03_route_NN.png`. |
| Snap statistics reviewed; every quarantined snap resolved or excluded | **Met** | 199 quarantined snaps: 28 moved within their own block (D57) and 171 excluded with their reasons. Excluded origins carry 4 residents. `reports/03_snap.md` |

The routing fixtures cover:
- a directed edge;
- a barrier;
- a bridge;
- a public entrance and its connector;
- an isolated component;
- the 600.0 s and 600.1 s cases;
- network length never below the straight line;
- extra walk never negative;
- coverage that never falls as the threshold grows;
- the crossing penalty scenario;
- street-level snapping (D58).

The 17 hand-checked routes cover:
- barriers that held:
  - the harbor (no route East Boston to Downtown within 60 minutes);
  - the Mass Pike, crossed on an overpass;
  - the Southwest Corridor rail line, crossed on the Mass Ave bridge;
  - the Charles, crossed on the North Washington St bridge;
- the Allston/Brookline border;
- a station entrance;
- a campus;
- ordinary streets.

## What Phase 3 built

- **Graph** (D55, D56, D58): 631,863 nodes and 716,893 edges for Boston plus 4 km, from the Geofabrik extract of 23 Dec 2026 (S11).
  - Graph hash `8c32723c…5c1a55`.
  - 714 components: the main one has 617,021 nodes, and the rest are kept, not patched.
  - 169 barrier nodes removed; 7,746 major-road crossings.
  - `reports/03_graph.md`
- **Snapping** (D56–D58): 7,348 points (origins with extra points for large blocks, outlet doors, context stores, competitors and GTFS station entrances).
  - 6,947 snapped ok, 202 flagged (50–100 m) and 199 quarantined.
  - Snaps go to street-level ways only.
- **Routing:** per-door Dijkstra on the reversed graph with a 1200 s network cutoff plus connectors.
  - Every origin keeps at least two doors per brand.
  - The D29 cache key hashes the graph, the entrance snaps, speed, penalty and the origin snaps.
  - Result classes: failed snap, disconnected, beyond the cutoff, within it.
- **Pilots** (4 scenarios: 80 m/min, 60, 96, and 80 with the crossing penalty):

  | Pilot | Origins | Doors | Base-scenario pairs | Within | Beyond | Failed snap |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | Allston border test | 210 | 70 | 1,899 | 1,769 | 111 | 19 |
  | North Station / West End | 51 | 74 | 1,172 | 1,142 | 30 | 0 |

  - In Allston, 186 origins reach a store across the town line within 20 minutes (base).
  - `reports/03_pilots.md`, `reports/figures/03_pilot_*.png`
- **Showcase** (signature-question groundwork): from a West End block about 500 m from North Station (all times **modeled**):

  | Walk to the station | Minutes | Extra walk |
  | --- | ---: | ---: |
  | Direct | 7.1 | — |
  | Via Dunkin' | 11.5 | 4.5 |
  | Via Starbucks | 18.0 | 10.9 |

  `reports/03_showcase.md`
- **Network features:** `net_edge_feature` (716,893 edges) holds:
  - length;
  - sampled 800 m betweenness;
  - intersection density;
  - sidewalk width where OSM tags it (11,801 edges; NULL elsewhere, never zero).

  `reports/03_features.md`

## Commands run

```powershell
conda activate coffee
python -m coffee network --steps graph,snap,route,features,showcase,checks
python -m pytest
ruff check .
```

## Exact row counts

| Table | Rows |
| --- | ---: |
| net_node | 631,863 |
| net_edge | 716,893 |
| net_point | 7,348 |
| net_od_pilot (2 pilots × 4 scenarios) | 11,971 |
| net_edge_feature | 716,893 |

## Test results

- `python -m pytest`: 241 passed (offline).
- `ruff check .`: clean.
- The live network checks passed at the Phase 2 gate the same day; no source changed.

## Exceptions

None open. Decisions taken in this phase:

| Decision | What changed | Trigger |
| --- | --- | --- |
| D55 | Graph rules | — |
| D56 | Snap to any component, so real disconnections show | — |
| D57 | Resolving quarantined snaps | — |
| D58 | Street-level snapping only | A door at North Station landed on an indoor corridor sealed off by a one-way escalator, so a 10-minute walk read as unreachable. It was found by a hand check and fixed. |

## Data lineage

1. S11 OSM → `net_node`, `net_edge` (EPSG:26986). Files are in `data/interim/network/<graph hash>/` (not committed).
2. Points → `net_point`, from these sources:
   - origins: `origin_block_point` and `stg_block2020`;
   - doors: `dim_entrance` (Phase 2);
   - context stores: `idn_record` cross-border records;
   - competitors: `comp_place`;
   - station entrances: S23 GTFS `stops.txt` (`location_type` 2).
3. `net_point` → `net_od_pilot`, through the cache in `data/interim/network/cache/`.
4. `net_edge` → `net_edge_feature`.

## Open items for the user (none blocks the gate)

1. **Same-system checks.** The hand checks are the automated process's own desk checks. Several nearest-door routes never reached the barrier they were named for, so three fixed far-side routes (R15–R17) were added to test the harbor, the Charles and the Pike.
2. **OSM data, not code.** One-way escalators mapped without a matching stair or opposite escalator can seal an indoor level. D58 keeps doors and origins off those levels, but routes through stations still follow OSM's indoor mapping.
3. **Sidewalk width** comes only from OSM tags (11,801 of 716,893 edges). The optional S15 sidewalk inventory is not loaded.
