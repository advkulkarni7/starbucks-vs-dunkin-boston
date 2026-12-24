-- 03_geography.sql, Phase 2 task 4: coordinates and city membership for every observation.
-- Membership [D37, D41, D44]: inside the S08 water-included polygon is Boston. Outside it:
--   inside another MassGIS town (S16)      -> cross_border (context set, the town is named);
--   inside S16 Boston only                 -> boundary_review (the two outlines disagree);
--   inside no town and within {{shore_m}} m -> shore_review (piers, water: your call);
--   inside no town and farther             -> outside (context set).
-- Nothing is excluded automatically. Coordinates: license rows without them are recovered from
-- MassGIS address points by house number + street (+ ZIP), never at Logan (the Logan case study
-- places those). A license coordinate is never overwritten. Analysis CRS: EPSG:26986.
-- GeoJSONSeq files are read with allowed_drivers = ['GeoJSONSeq']: GDAL's default driver can stop
-- after the first feature when that feature is large.
-- Parameters: {{boundary_path}}, {{towns_src}}, {{neighborhoods_path}}, {{neighborhoods_expected}},
-- {{shore_m}}, {{max_spread_m}}.

-- geo_logan (the Logan airport zone, EPSG:26986) is built before this file by
-- coffee.identity.geography.build_logan_zone from the OSM aerodrome outline for BOS.

CREATE OR REPLACE TABLE geo_boundary AS
SELECT ST_Transform(ST_Union_Agg(geom), 'EPSG:4326', 'EPSG:26986') AS geom
FROM ST_Read('{{boundary_path}}', allowed_drivers = ['GeoJSONSeq']);

CREATE OR REPLACE TABLE geo_town AS
SELECT TOWN AS town, CAST(TOWN_ID AS VARCHAR) AS town_id, geom  -- EPSG:26986 (MassGIS native)
FROM ST_Read('{{towns_src}}');

CREATE OR REPLACE TABLE geo_neighborhood AS
SELECT name AS neighborhood, CAST(neighborhood_id AS VARCHAR) AS neighborhood_id,
       ST_Transform(geom, 'EPSG:4326', 'EPSG:26986') AS geom
FROM ST_Read('{{neighborhoods_path}}', allowed_drivers = ['GeoJSONSeq']);

-- Address-point candidates for license rows without coordinates, one row per street and ZIP.
CREATE OR REPLACE TABLE geo_coord_candidate AS
SELECT n.observation_id, a.street_name, a.postcode, (a.postcode = n.zip5) AS same_zip,
       COUNT(*) AS points, ST_Centroid(ST_Collect(list(a.geom))) AS geom,
       sqrt(pow(max(ST_X(a.geom)) - min(ST_X(a.geom)), 2)
            + pow(max(ST_Y(a.geom)) - min(ST_Y(a.geom)), 2)) AS spread_m
FROM obs_license n
JOIN stg_address_point a ON a.street_key = n.street_key
WHERE n.geom IS NULL AND NOT n.is_logan
GROUP BY n.observation_id, a.street_name, a.postcode, n.zip5;

CREATE OR REPLACE TABLE geo_license_coord AS
WITH s AS (
    SELECT n.observation_id, n.is_logan,
           COUNT(c.street_name) FILTER (WHERE c.same_zip) AS exact_groups,
           COUNT(c.street_name) AS all_groups,
           any_value(c.geom) FILTER (WHERE c.same_zip) AS exact_geom,
           any_value(c.spread_m) FILTER (WHERE c.same_zip) AS exact_spread,
           any_value(c.geom) AS any_geom, any_value(c.spread_m) AS any_spread,
           string_agg(c.street_name || ' ' || c.postcode || ' (' || c.points || ' pt)', '; '
                      ORDER BY c.postcode, c.street_name) AS candidates
    FROM obs_license n LEFT JOIN geo_coord_candidate c USING (observation_id)
    WHERE n.geom IS NULL
    GROUP BY ALL
)
SELECT observation_id,
       CASE WHEN is_logan THEN 'logan_case_study'
            WHEN exact_groups = 1 AND exact_spread <= {{max_spread_m}} THEN 'address_point'
            WHEN exact_groups = 0 AND all_groups = 1 AND any_spread <= {{max_spread_m}}
                 THEN 'address_point_other_zip'
            WHEN all_groups > 0 THEN 'ambiguous'
            ELSE 'unresolved'
       END AS coord_method,
       CASE WHEN NOT is_logan AND exact_groups = 1 AND exact_spread <= {{max_spread_m}}
                 THEN exact_geom
            WHEN NOT is_logan AND exact_groups = 0 AND all_groups = 1
                 AND any_spread <= {{max_spread_m}} THEN any_geom
       END AS geom,
       candidates
FROM s;

-- One row per observation: license rows and Overture/OSM brand places.
CREATE OR REPLACE TABLE geo_observation AS
WITH obs AS (
    SELECT l.observation_id, l.source_id, l.brand, 'license' AS kind,
           CASE WHEN l.geom IS NOT NULL THEN 'license' ELSE c.coord_method END AS coord_method,
           coalesce(l.geom, c.geom) AS geom, c.candidates AS coord_candidates
    FROM obs_license l LEFT JOIN geo_license_coord c USING (observation_id)
    UNION ALL
    SELECT observation_id, source_id, brand, 'evidence', 'source', geom, NULL FROM ev_brand_place
), t AS (
    SELECT o.*, o.geom IS NOT NULL AND ST_Intersects(o.geom, b.geom) AS in_s08,
           ST_Distance(o.geom, b.geom) AS dist_s08_m,
           (SELECT string_agg(t.town, ',' ORDER BY t.town) FROM geo_town t
            WHERE ST_Intersects(t.geom, o.geom)) AS towns,
           (SELECT string_agg(n.neighborhood, ',' ORDER BY n.neighborhood) FROM geo_neighborhood n
            WHERE ST_Intersects(n.geom, o.geom)) AS neighborhoods
    FROM obs o, geo_boundary b
)
SELECT observation_id, source_id, brand, kind, coord_method, coord_candidates, geom,
       CASE WHEN geom IS NOT NULL THEN ST_X(ST_Transform(geom, 'EPSG:26986', 'EPSG:4326')) END
         AS lon,
       CASE WHEN geom IS NOT NULL THEN ST_Y(ST_Transform(geom, 'EPSG:26986', 'EPSG:4326')) END
         AS lat,
       in_s08, round(dist_s08_m, 1) AS dist_s08_m, towns,
       coalesce(observation_id IN (SELECT observation_id FROM obs_license WHERE is_logan), false)
         OR coalesce(ST_Intersects(geom, (SELECT geom FROM geo_logan)), false) AS at_logan,
       CASE WHEN geom IS NULL THEN 'unlocated'
            WHEN in_s08 THEN 'boston'
            WHEN towns IS NOT NULL AND towns <> 'BOSTON' THEN 'cross_border'
            WHEN towns = 'BOSTON' THEN 'boundary_review'
            WHEN dist_s08_m <= {{shore_m}} THEN 'shore_review'
            ELSE 'outside'
       END AS membership,
       in_s08 AND towns IS NOT NULL AND NOT contains(',' || towns || ',', ',BOSTON,')
         AS town_conflict,
       CASE WHEN neighborhoods IS NULL THEN NULL
            WHEN NOT contains(neighborhoods, ',') THEN neighborhoods END AS neighborhood,
       neighborhoods AS neighborhood_candidates,
       CASE WHEN geom IS NULL OR NOT in_s08 THEN NULL
            WHEN neighborhoods IS NULL THEN 'none'
            WHEN contains(neighborhoods, ',') THEN 'tie'
            ELSE 'one' END AS neighborhood_flag
FROM t;

-- @check logan_zone_built
SELECT COUNT(*) FROM geo_logan HAVING COUNT(*) <> 1 OR bool_or(NOT ST_IsValid(geom));

-- @check every_logan_license_row_is_at_logan
SELECT g.observation_id FROM geo_observation g JOIN obs_license l USING (observation_id)
WHERE l.is_logan AND NOT g.at_logan LIMIT 5;

-- @check neighborhoods_fully_read
SELECT COUNT(*) FROM geo_neighborhood HAVING COUNT(*) <> {{neighborhoods_expected}};

-- @check one_geography_row_per_observation
SELECT observation_id, COUNT(*) FROM geo_observation GROUP BY 1 HAVING COUNT(*) > 1 LIMIT 5;

-- @check every_observation_is_placed
SELECT (SELECT COUNT(*) FROM geo_observation),
       (SELECT COUNT(*) FROM obs_license) + (SELECT COUNT(*) FROM ev_brand_place)
WHERE (SELECT COUNT(*) FROM geo_observation)
      <> (SELECT COUNT(*) FROM obs_license) + (SELECT COUNT(*) FROM ev_brand_place);

-- @check license_coordinates_never_overwritten
SELECT g.observation_id FROM geo_observation g JOIN obs_license l USING (observation_id)
WHERE l.geom IS NOT NULL AND (g.coord_method <> 'license' OR NOT ST_Equals(g.geom, l.geom))
LIMIT 5;

-- @check logan_rows_never_placed_from_address_points
SELECT g.observation_id FROM geo_observation g JOIN obs_license l USING (observation_id)
WHERE l.is_logan AND g.coord_method LIKE 'address_point%' LIMIT 5;

-- @check cross_border_names_another_town
SELECT observation_id FROM geo_observation
WHERE membership = 'cross_border' AND (towns IS NULL OR towns = 'BOSTON') LIMIT 5;

-- @check recovered_points_inside_their_candidates
SELECT g.observation_id FROM geo_observation g JOIN geo_license_coord c USING (observation_id)
WHERE c.geom IS NOT NULL AND NOT ST_Equals(g.geom, c.geom) LIMIT 5;
