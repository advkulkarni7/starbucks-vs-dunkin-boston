-- 04_origins.sql, Phase 1 part: the 2020 block spine, the resident control and the job control.
-- Phase 4 extends this file with weighted origins. Parameters: {{blocks_src}}, {{xwalk_path}},
-- {{wac_path}}, {{wac_year}}, {{boston_town}}, {{boston_mcd}}, {{boston_pop_control}}.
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
CREATE OR REPLACE TABLE control_boston_assignment AS
SELECT
    coalesce(b.geoid20, x.geoid20) AS geoid20,
    b.town, x.ctycsubname, b.pop20, b.awater_m2, b.aland_m2,
    coalesce(w.c000, 0) AS jobs,
    b.geoid20 IS NOT NULL AS in_s10
FROM (SELECT * FROM stg_block2020 WHERE town = '{{boston_town}}') b
FULL OUTER JOIN (SELECT * FROM stg_lodes_xwalk WHERE ctycsub = '{{boston_mcd}}') x USING (geoid20)
LEFT JOIN stg_lodes_wac w ON w.geoid20 = coalesce(b.geoid20, x.geoid20)
WHERE b.geoid20 IS NULL OR x.geoid20 IS NULL;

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
