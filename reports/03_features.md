# Phase 3: network features

Run `r20261224T090549Z`. `net_edge_feature`, one row per edge (716,893). **Modeled** features for the Phase 4 and 5 models:

- `length_m`: exact segment length.
- `betweenness_800m_sampled`: shortest-path through-traffic within 800 m from 1,500 seeded sources on the main component, scaled to all nodes (one shortest path per pair; an approximation).
- `intersections_per_km2_400m`: nodes of degree 3 or more within 400 m of the edge midpoint (median 507 per km²).
- `sidewalk_width_m`: from OSM width tags where present (11,801 edges); NULL elsewhere, never zero. The optional S15 sidewalk inventory is not loaded.
