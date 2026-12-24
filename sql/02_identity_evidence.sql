-- 02_identity_evidence.sql, Phase 2 part 2 (task 3): evidence tables, one row per observation.
-- Every observation keeps its source, an observation_id and its date. Nothing is matched or
-- merged here: candidate pairs and the matching model come in task 5. Locators (S03, S04) enter
-- only as the user's dated manual checks. Analysis geometry is EPSG:26986; lon/lat are EPSG:4326.
-- Needs the SQL functions norm_text(), address_key(address, zip) and street_key(address).
-- Parameters: {{boundary_path}}, {{buffer_m}}, {{overture_path}}, {{overture_release}},
-- {{pbf_path}}, {{s05_src}}, {{license_date}}, {{dunkin_brand}}, {{starbucks_brand}},
-- {{dunkin_wikidata}}, {{starbucks_wikidata}}, {{name_regex}}.

CREATE OR REPLACE TABLE ev_boundary AS
SELECT ST_Transform(ST_Union_Agg(geom), 'EPSG:4326', 'EPSG:26986') AS geom
FROM ST_Read('{{boundary_path}}', allowed_drivers = ['GeoJSONSeq']);

CREATE OR REPLACE TABLE ev_bbox AS
WITH b AS (
    SELECT ST_Transform(ST_Buffer(geom, {{buffer_m}}), 'EPSG:26986', 'EPSG:4326') AS g
    FROM ev_boundary
)
SELECT ST_XMin(g) AS xmin, ST_YMin(g) AS ymin, ST_XMax(g) AS xmax, ST_YMax(g) AS ymax FROM b;

-- S01: the 153 substring-set rows, parsed in part 1.
CREATE OR REPLACE TABLE obs_license AS
SELECT 'S01:' || n.snapshot_id || ':' || n.row_number AS observation_id, 'S01' AS source_id,
       n.snapshot_id, n.row_number, n.record_key, n.brand, n.name_norm, n.host, n.operator,
       n.venue_name, n.location_label, n.store_number, n.gate, n.terminal, n.security_side,
       n.format_hint, n.has_franchisee_label, n.address_raw, n.address_key_norm, n.street_key,
       n.zip5, n.is_logan, n.in_portal_set,
       h.longitude AS lon, h.latitude AS lat,
       CASE WHEN h.latitude IS NOT NULL AND h.longitude IS NOT NULL
            THEN ST_Transform(ST_Point(h.longitude, h.latitude), 'EPSG:4326', 'EPSG:26986')
       END AS geom,
       CAST('{{license_date}}' AS DATE) AS observed_date
FROM stg_license_norm n
JOIN audit_license_hits h USING (snapshot_id, row_number, brand);

-- S02: Overture places in every category whose brand, Wikidata ID or name matches an alias.
CREATE OR REPLACE TABLE obs_overture AS
WITH p AS (
    SELECT *, norm_text(names."primary") AS nn FROM read_parquet('{{overture_path}}')
), m AS (
    SELECT p.*,
        CASE WHEN brand.names."primary" = '{{dunkin_brand}}' OR brand.wikidata = '{{dunkin_wikidata}}'
                  OR nn LIKE '%dunkin%' THEN 'Dunkin'
             WHEN brand.names."primary" = '{{starbucks_brand}}'
                  OR brand.wikidata = '{{starbucks_wikidata}}' OR nn LIKE '%starbucks%' THEN 'Starbucks'
        END AS brand_key,
        CASE WHEN brand.wikidata IN ('{{dunkin_wikidata}}', '{{starbucks_wikidata}}') THEN 'wikidata'
             WHEN brand.names."primary" IN ('{{dunkin_brand}}', '{{starbucks_brand}}') THEN 'brand_name'
             ELSE 'name_pattern'
        END AS match_basis
    FROM p
)
SELECT 'S02:' || id AS observation_id, 'S02' AS source_id, id AS overture_id,
       brand_key AS brand, match_basis, names."primary" AS name, nn AS name_norm,
       brand.names."primary" AS brand_name, brand.wikidata AS brand_wikidata, basic_category,
       taxonomy."primary" AS taxonomy_primary, operating_status, confidence,
       addresses[1].freeform AS address_freeform, addresses[1].postcode AS postcode,
       addresses[1].locality AS locality,
       address_key(addresses[1].freeform, addresses[1].postcode) AS address_key_norm,
       street_key(addresses[1].freeform) AS street_key,
       array_to_string(list_transform(sources, lambda s: s.dataset), ',') AS source_datasets,
       ST_X(geometry) AS lon, ST_Y(geometry) AS lat,
       ST_Transform(geometry, 'EPSG:4326', 'EPSG:26986') AS geom,
       '{{overture_release}}' AS release
FROM m WHERE brand_key IS NOT NULL;

-- S11: OpenStreetMap nodes and ways with a brand tag, a brand Wikidata ID, a matching name, or
-- amenity=cafe (the café tags feed the competitor layer in task 9). Ways get the mean of their
-- node coordinates. OSM data: (c) OpenStreetMap contributors, ODbL.
CREATE OR REPLACE TEMP TABLE osm_raw AS
SELECT kind, id, tags, refs, lat, lon FROM ST_ReadOSM('{{pbf_path}}')
WHERE kind IN ('node', 'way') AND tags IS NOT NULL AND (
    regexp_matches(lower(coalesce(tags['brand'], '') || ' ' || coalesce(tags['name'], '')),
                   '{{name_regex}}')
    OR tags['brand:wikidata'] IN ('{{dunkin_wikidata}}', '{{starbucks_wikidata}}')
    OR tags['amenity'] = 'cafe');

CREATE OR REPLACE TEMP TABLE osm_way_nodes AS
SELECT id, lat, lon FROM ST_ReadOSM('{{pbf_path}}')
WHERE kind = 'node' AND id IN (SELECT unnest(refs) FROM osm_raw WHERE kind = 'way');

CREATE OR REPLACE TABLE obs_osm AS
WITH ways AS (
    SELECT r.id, avg(n.lat) AS lat, avg(n.lon) AS lon
    FROM (SELECT id, unnest(refs) AS ref FROM osm_raw WHERE kind = 'way') r
    JOIN osm_way_nodes n ON n.id = r.ref
    GROUP BY r.id
), pts AS (
    SELECT o.kind, o.id, o.tags, coalesce(o.lat, w.lat) AS lat, coalesce(o.lon, w.lon) AS lon
    FROM osm_raw o LEFT JOIN ways w ON o.kind = 'way' AND w.id = o.id
), b AS (
    SELECT pts.*, lower(coalesce(tags['brand'], '') || ' ' || coalesce(tags['name'], '')) AS bn
    FROM pts, ev_bbox
    WHERE lon BETWEEN xmin AND xmax AND lat BETWEEN ymin AND ymax
)
SELECT 'S11:' || kind || '/' || id AS observation_id, 'S11' AS source_id, kind AS osm_type,
       id AS osm_id,
       CASE WHEN tags['brand:wikidata'] = '{{dunkin_wikidata}}' OR bn LIKE '%dunkin%' THEN 'Dunkin'
            WHEN tags['brand:wikidata'] = '{{starbucks_wikidata}}' OR bn LIKE '%starbucks%'
                 THEN 'Starbucks'
       END AS brand,
       CASE WHEN tags['brand:wikidata'] IN ('{{dunkin_wikidata}}', '{{starbucks_wikidata}}')
                 THEN 'wikidata'
            WHEN regexp_matches(lower(coalesce(tags['brand'], '')), '{{name_regex}}') THEN 'brand_tag'
            WHEN regexp_matches(lower(coalesce(tags['name'], '')), '{{name_regex}}') THEN 'name_pattern'
            ELSE 'cafe_tag'
       END AS match_basis,
       tags['name'] AS name, norm_text(tags['name']) AS name_norm, tags['brand'] AS brand_tag,
       tags['brand:wikidata'] AS brand_wikidata, tags['amenity'] AS amenity, tags['shop'] AS shop,
       tags['cuisine'] AS cuisine, tags['operator'] AS operator_tag, tags['level'] AS level,
       tags['addr:housenumber'] AS addr_housenumber, tags['addr:street'] AS addr_street,
       tags['addr:postcode'] AS addr_postcode,
       address_key(tags['addr:housenumber'] || ' ' || tags['addr:street'], tags['addr:postcode'])
         AS address_key_norm,
       street_key(tags['addr:housenumber'] || ' ' || tags['addr:street']) AS street_key,
       tags['opening_hours'] AS opening_hours_tag, tags['check_date'] AS check_date,
       lon, lat, ST_Transform(ST_Point(lon, lat), 'EPSG:4326', 'EPSG:26986') AS geom
FROM b;

-- S05: MassGIS address points in Boston, for coordinate recovery in task 4.
CREATE OR REPLACE TABLE stg_address_point AS
SELECT CAST(MASTER_ADDRESS_ID AS VARCHAR) AS master_address_id,
       FULL_NUMBER_STANDARDIZED AS house_number_raw, STREET_NAME AS street_name,
       STR_NAME_BASE AS street_base, POST_TYPE AS post_type, PRE_DIR AS pre_dir,
       POST_DIR AS post_dir, UNIT AS unit, UNIT_TYPE AS unit_type, FLOOR AS floor,
       BUILDING_NAME AS building_name, COMMUNITY_NAME AS community_name, POSTCODE AS postcode,
       POINT_TYPE AS point_type,
       address_key(FULL_NUMBER_STANDARDIZED || ' ' || STREET_NAME, POSTCODE) AS address_key_norm,
       street_key(FULL_NUMBER_STANDARDIZED || ' ' || STREET_NAME) AS street_key,
       SHAPE AS geom,  -- EPSG:26986 (MassGIS native)
       ST_X(ST_Transform(SHAPE, 'EPSG:26986', 'EPSG:4326')) AS lon,
       ST_Y(ST_Transform(SHAPE, 'EPSG:26986', 'EPSG:4326')) AS lat
FROM ST_Read('{{s05_src}}', layer = 'MAD_ADDRESS_POINTS_GC')
WHERE GEOGRAPHIC_TOWN = 'BOSTON';

-- @check obs_license_covers_every_parsed_row
SELECT (SELECT COUNT(*) FROM obs_license), (SELECT COUNT(*) FROM stg_license_norm)
WHERE (SELECT COUNT(*) FROM obs_license) <> (SELECT COUNT(*) FROM stg_license_norm);

-- @check observation_ids_unique
SELECT observation_id, COUNT(*) FROM (
    SELECT observation_id FROM obs_license UNION ALL SELECT observation_id FROM obs_overture
    UNION ALL SELECT observation_id FROM obs_osm
) GROUP BY 1 HAVING COUNT(*) > 1 LIMIT 5;

-- @check osm_points_have_coordinates
SELECT observation_id FROM obs_osm WHERE lon IS NULL OR lat IS NULL LIMIT 5;

-- @check address_points_have_geometry
SELECT master_address_id FROM stg_address_point WHERE geom IS NULL LIMIT 5;

-- Every analysis point must sit in Massachusetts in EPSG:26986 meters (axis-order guard).
-- @check evidence_points_in_massachusetts_meters
SELECT observation_id FROM (
    SELECT observation_id, geom FROM obs_license WHERE geom IS NOT NULL
    UNION ALL SELECT observation_id, geom FROM obs_overture
    UNION ALL SELECT observation_id, geom FROM obs_osm
) WHERE NOT (ST_X(geom) BETWEEN 30000 AND 340000 AND ST_Y(geom) BETWEEN 770000 AND 960000)
LIMIT 5;
