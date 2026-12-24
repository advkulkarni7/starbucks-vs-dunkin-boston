-- 04_origins.sql, Phase 1 part: the 2020 block spine, the resident control, the job control and
-- one origin point per Boston block. Phase 4 extends this file with weighted origins.
-- Parameters: {{blocks_src}}, {{xwalk_path}}, {{wac_path}}, {{wac_year}}, {{boston_town}},
-- {{boston_mcd}}, {{boston_pop_control}}, {{pl_geo_path}}, {{pl_seg1_path}}, {{pl_seg2_path}}.
-- IDs stay 15-character strings. Zero-resident blocks are kept (they can hold jobs).

CREATE OR REPLACE TABLE stg_block2020 AS
SELECT
    GEOID20 AS geoid20, STATEFP20 AS statefp, COUNTYFP20 AS countyfp, TRACT20 AS tract,
    BLKGRP20 AS blkgrp, TOWN AS town, TOWN_ID AS town_id, COUSUBFP AS cousubfp,
    CAST(POP20 AS BIGINT) AS pop20, CAST(HOUSING20 AS BIGINT) AS housing20,
    ALAND20 AS aland_m2, AWATER20 AS awater_m2,
    TRY_CAST(INTPTLAT20 AS DOUBLE) AS intpt_lat, TRY_CAST(INTPTLON20 AS DOUBLE) AS intpt_lon,
    geom  -- EPSG:26986 (MassGIS native)
FROM ST_Read('{{blocks_src}}');

CREATE OR REPLACE TABLE stg_lodes_xwalk AS
SELECT tabblk2020 AS geoid20, cty, ctyname, ctycsub, ctycsubname, stplc, stplcname,
       TRY_CAST(blklatdd AS DOUBLE) AS lat, TRY_CAST(blklondd AS DOUBLE) AS lon
FROM read_csv('{{xwalk_path}}', all_varchar = true, header = true);

CREATE OR REPLACE TABLE stg_lodes_wac AS
SELECT w_geocode AS geoid20, {{wac_year}} AS year, CAST(C000 AS BIGINT) AS c000,
       CAST(COLUMNS('^CNS\d\d$') AS INTEGER)
FROM read_csv('{{wac_path}}', all_varchar = true, header = true);

-- [D40] 2020 P.L. 94-171 block counts (N02): P1 total population and H1 housing units.
-- The files have no header row. Positions follow the 2020 P.L. 94-171 documentation:
-- geo header #3 SUMLEV, #8 LOGRECNO, #10 GEOCODE (15-digit block GEOID), #15 COUNTY,
-- #18 COUSUB; segment 1 #5 LOGRECNO, #6 P0010001; segment 2 #5 LOGRECNO, #150 H0010001.
CREATE OR REPLACE TABLE stg_pl_block AS
WITH geo AS (
    SELECT #8 AS logrecno, #10 AS geoid20, #15 AS county, #18 AS cousub
    FROM read_csv('{{pl_geo_path}}', delim = '|', header = false, all_varchar = true,
                  encoding = 'latin-1', quote = '', escape = '')
    WHERE #3 = '750'
), s1 AS (
    SELECT #5 AS logrecno, CAST(#6 AS BIGINT) AS pop20
    FROM read_csv('{{pl_seg1_path}}', delim = '|', header = false, all_varchar = true)
), s2 AS (
    SELECT #5 AS logrecno, CAST(#150 AS BIGINT) AS housing20
    FROM read_csv('{{pl_seg2_path}}', delim = '|', header = false, all_varchar = true)
)
SELECT g.geoid20, g.county, g.cousub, s1.pop20, s2.housing20
FROM geo g JOIN s1 USING (logrecno) JOIN s2 USING (logrecno);

CREATE OR REPLACE TABLE control_residents AS
SELECT
    COUNT(*) AS blocks,
    SUM(pop20) AS pop20,
    SUM(housing20) AS housing20,
    SUM(CASE WHEN pop20 = 0 THEN 1 ELSE 0 END) AS zero_pop_blocks,
    {{boston_pop_control}} AS control_pop20
FROM stg_block2020 WHERE town = '{{boston_town}}';

CREATE OR REPLACE TABLE control_jobs_joined AS
SELECT w.geoid20, w.c000, x.ctycsub, x.ctycsubname, b.town, b.pop20,
       x.geoid20 IS NOT NULL AS in_xwalk, b.geoid20 IS NOT NULL AS in_s10
FROM stg_lodes_wac w
LEFT JOIN stg_lodes_xwalk x USING (geoid20)
LEFT JOIN stg_block2020 b USING (geoid20);

CREATE OR REPLACE TABLE control_jobs AS
SELECT
    COUNT(*) AS wac_blocks,
    SUM(c000) AS ma_total,
    SUM(CASE WHEN ctycsub = '{{boston_mcd}}' THEN c000 ELSE 0 END) AS boston_xwalk,
    SUM(CASE WHEN in_xwalk AND ctycsub <> '{{boston_mcd}}' THEN c000 ELSE 0 END) AS other_ma,
    SUM(CASE WHEN NOT in_xwalk THEN c000 ELSE 0 END) AS unresolved,
    SUM(CASE WHEN town = '{{boston_town}}' THEN c000 ELSE 0 END) AS boston_s10,
    SUM(CASE WHEN NOT in_s10 THEN c000 ELSE 0 END) AS not_in_s10,
    SUM(CASE WHEN town = '{{boston_town}}' THEN 1 ELSE 0 END) AS boston_job_blocks,
    SUM(CASE WHEN town = '{{boston_town}}' AND pop20 = 0 THEN 1 ELSE 0 END)
      AS boston_zero_res_job_blocks,
    SUM(CASE WHEN town = '{{boston_town}}' AND pop20 = 0 THEN c000 ELSE 0 END)
      AS boston_zero_res_jobs
FROM control_jobs_joined;

-- Blocks where the MassGIS town and the LODES county subdivision disagree about Boston.
-- in_s10 asks whether the block is anywhere in the MassGIS layer, under any town. Blocks absent
-- from the layer take their 2020 residents from N02 [D40]; pop20_source says which file.
-- jobs: LODES lists only blocks with jobs, so a block with no WAC row has zero primary jobs.
CREATE OR REPLACE TABLE control_boston_assignment AS
SELECT
    coalesce(b.geoid20, x.geoid20) AS geoid20,
    coalesce(b.town, s.town) AS town, x.ctycsubname,
    coalesce(s.pop20, pl.pop20) AS pop20,
    CASE WHEN s.geoid20 IS NOT NULL THEN 'S10' WHEN pl.geoid20 IS NOT NULL THEN 'N02' END
      AS pop20_source,
    s.awater_m2, s.aland_m2,
    coalesce(w.c000, 0) AS jobs,
    s.geoid20 IS NOT NULL AS in_s10
FROM (SELECT * FROM stg_block2020 WHERE town = '{{boston_town}}') b
FULL OUTER JOIN (SELECT * FROM stg_lodes_xwalk WHERE ctycsub = '{{boston_mcd}}') x USING (geoid20)
LEFT JOIN stg_block2020 s ON s.geoid20 = coalesce(b.geoid20, x.geoid20)
LEFT JOIN stg_pl_block pl ON pl.geoid20 = coalesce(b.geoid20, x.geoid20)
LEFT JOIN stg_lodes_wac w ON w.geoid20 = coalesce(b.geoid20, x.geoid20)
WHERE b.geoid20 IS NULL OR x.geoid20 IS NULL;

-- One origin point per Boston 2020 block: the Phase 1 seed of dim_origin (Phase 4 adds weights).
-- Blocks in the MassGIS layer with TOWN = BOSTON use the MassGIS internal point. Blocks the LODES
-- crosswalk assigns to Boston that are absent from the MassGIS layer use the crosswalk's
-- internal-point coordinates, so no job weight is dropped. Their 2020 residents and housing
-- units come from N02 (0 in 2020) [D40], so none of them can fall into the "unknown" access
-- group. lon, lat: NAD83 degrees as published (EPSG:4269); geom: EPSG:26986.
CREATE OR REPLACE TABLE origin_block_point AS
WITH pts AS (
    SELECT geoid20, 'S10 internal point' AS point_source, TRUE AS in_s10,
           intpt_lon AS lon, intpt_lat AS lat, pop20, housing20, 'S10' AS pop20_source
    FROM stg_block2020 WHERE town = '{{boston_town}}'
    UNION ALL
    SELECT x.geoid20, 'S18 crosswalk internal point', FALSE, x.lon, x.lat,
           pl.pop20, pl.housing20, 'N02'
    FROM stg_lodes_xwalk x
    LEFT JOIN stg_pl_block pl USING (geoid20)
    WHERE x.ctycsub = '{{boston_mcd}}'
      AND NOT EXISTS (SELECT 1 FROM stg_block2020 s WHERE s.geoid20 = x.geoid20)
)
SELECT p.geoid20, p.point_source, p.in_s10, p.lon, p.lat,
       ST_Transform(ST_Point(p.lon, p.lat), 'EPSG:4269', 'EPSG:26986') AS geom,
       p.pop20, p.housing20, p.pop20_source,
       coalesce(w.c000, 0) AS jobs, {{wac_year}} AS jobs_year, w.geoid20 IS NOT NULL AS in_wac
FROM pts p
LEFT JOIN stg_lodes_wac w USING (geoid20);

-- @check boston_pop20_matches_control
SELECT pop20, control_pop20 FROM control_residents WHERE pop20 <> control_pop20;

-- @check block_geoid_is_15_chars
SELECT geoid20 FROM stg_block2020 WHERE length(geoid20) <> 15 LIMIT 5;

-- @check wac_geoid_is_15_chars
SELECT geoid20 FROM stg_lodes_wac WHERE length(geoid20) <> 15 LIMIT 5;

-- @check xwalk_geoid_is_15_chars
SELECT geoid20 FROM stg_lodes_xwalk WHERE length(geoid20) <> 15 LIMIT 5;

-- @check block_keys_unique
SELECT geoid20, COUNT(*) FROM stg_block2020 GROUP BY 1 HAVING COUNT(*) > 1 LIMIT 5;

-- @check wac_keys_unique
SELECT geoid20, COUNT(*) FROM stg_lodes_wac GROUP BY 1 HAVING COUNT(*) > 1 LIMIT 5;

-- @check join_kept_every_wac_block
SELECT (SELECT COUNT(*) FROM control_jobs_joined), (SELECT COUNT(*) FROM stg_lodes_wac)
WHERE (SELECT COUNT(*) FROM control_jobs_joined) <> (SELECT COUNT(*) FROM stg_lodes_wac);

-- @check jobs_partition_reconciles
SELECT * FROM control_jobs WHERE ma_total <> boston_xwalk + other_ma + unresolved;

-- @check origin_keys_unique
SELECT geoid20, COUNT(*) FROM origin_block_point GROUP BY 1 HAVING COUNT(*) > 1 LIMIT 5;

-- @check every_origin_has_a_point
SELECT geoid20 FROM origin_block_point
WHERE lon IS NULL OR lat IS NULL OR geom IS NULL OR ST_IsEmpty(geom) LIMIT 5;

-- A crosswalk Boston block that MassGIS places in another town needs adjudication, not a guess.
-- @check xwalk_boston_blocks_not_in_another_town
SELECT x.geoid20, s.town FROM stg_lodes_xwalk x JOIN stg_block2020 s USING (geoid20)
WHERE x.ctycsub = '{{boston_mcd}}' AND s.town <> '{{boston_town}}' LIMIT 5;

-- @check no_boston_job_weight_dropped
SELECT w.geoid20 FROM stg_lodes_wac w
LEFT JOIN stg_lodes_xwalk x USING (geoid20)
LEFT JOIN stg_block2020 s USING (geoid20)
WHERE (x.ctycsub = '{{boston_mcd}}' OR s.town = '{{boston_town}}')
  AND NOT EXISTS (SELECT 1 FROM origin_block_point o WHERE o.geoid20 = w.geoid20) LIMIT 5;

-- @check origin_residents_match_control
SELECT SUM(pop20) FROM origin_block_point HAVING SUM(pop20) <> {{boston_pop_control}};

-- [D40] Every origin has observed 2020 residents; crosswalk-only blocks have exactly 0.
-- @check no_origin_with_unknown_residents
SELECT geoid20, point_source FROM origin_block_point WHERE pop20 IS NULL LIMIT 5;

-- @check crosswalk_only_blocks_have_zero_residents
SELECT geoid20, pop20 FROM origin_block_point WHERE NOT in_s10 AND pop20 <> 0 LIMIT 5;

-- @check n02_boston_blocks_match_control
SELECT SUM(pop20) FROM stg_pl_block
WHERE county = substr('{{boston_mcd}}', 3, 3) AND cousub = substr('{{boston_mcd}}', 6, 5)
HAVING SUM(pop20) IS DISTINCT FROM {{boston_pop_control}};

-- @check s10_matches_n02_per_block
SELECT o.geoid20, o.pop20, p.pop20 FROM origin_block_point o JOIN stg_pl_block p USING (geoid20)
WHERE o.in_s10 AND (o.pop20 <> p.pop20 OR o.housing20 <> p.housing20) LIMIT 5;
