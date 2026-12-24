-- 01_sources.sql: license staging and the raw brand-name audit (Phase 1, task 5).
-- Parameters: {{licenses_path}}, {{snapshot_id}}, {{source_rows}}.
-- Staging keeps business attributes only. The phone column (dayphn_cleaned) stays in the
-- restricted raw file and never enters staging or public outputs.
-- Search rule (playbook Example A): case-insensitive substring of businessname, one search per
-- brand, results kept separate (a row matching both brands appears in both lists).

CREATE OR REPLACE TEMP TABLE raw_license AS
SELECT * FROM read_csv('{{licenses_path}}', all_varchar = true, header = true);

CREATE OR REPLACE TABLE stg_license AS
SELECT
    '{{snapshot_id}}' AS snapshot_id,
    CAST(rowid + 1 AS BIGINT) AS row_number,
    businessname AS businessname_raw,
    dbaname AS dbaname_raw,
    address AS address_raw,
    city AS city_raw,
    state AS state_raw,
    zip AS zip_raw,
    licstatus,
    licensecat,
    descript,
    license_add_dt_tm AS license_added_raw,
    property_id,
    latitude AS latitude_raw,
    longitude AS longitude_raw,
    lower(trim(coalesce(businessname, ''))) AS businessname_search,
    lower(trim(coalesce(dbaname, ''))) AS dbaname_search,
    upper(regexp_replace(trim(coalesce(address, '')), '\s+', ' ', 'g')) AS address_key,
    TRY_CAST(nullif(trim(latitude), '') AS DOUBLE) AS latitude,
    TRY_CAST(nullif(trim(longitude), '') AS DOUBLE) AS longitude,
    nullif(trim(latitude), '') IS NULL AS lat_blank,
    nullif(trim(longitude), '') IS NULL AS lon_blank,
    (nullif(trim(latitude), '') IS NOT NULL AND TRY_CAST(latitude AS DOUBLE) IS NULL)
      OR (nullif(trim(longitude), '') IS NOT NULL AND TRY_CAST(longitude AS DOUBLE) IS NULL)
      AS coord_malformed,
    -- Plausibility box around Boston plus buffer; outside it a point is flagged, never moved.
    TRY_CAST(nullif(trim(latitude), '') AS DOUBLE) NOT BETWEEN 42.15 AND 42.50
      OR TRY_CAST(nullif(trim(longitude), '') AS DOUBLE) NOT BETWEEN -71.30 AND -70.85
      AS coord_out_of_area
FROM raw_license;

CREATE OR REPLACE TABLE audit_license_hits AS
SELECT 'Dunkin' AS brand, *,
       address_raw ILIKE '%terminal%' OR address_raw ILIKE '%logan airport%' AS is_logan
FROM stg_license WHERE businessname_search LIKE '%dunkin%'
UNION ALL
SELECT 'Starbucks' AS brand, *,
       address_raw ILIKE '%terminal%' OR address_raw ILIKE '%logan airport%' AS is_logan
FROM stg_license WHERE businessname_search LIKE '%starbucks%';

CREATE OR REPLACE TABLE audit_license_summary AS
SELECT
    coalesce(brand, 'Both') AS brand,
    COUNT(*) AS matched_rows,
    SUM(CASE WHEN lat_blank AND lon_blank THEN 1 ELSE 0 END) AS missing_both,
    SUM(CASE WHEN lat_blank OR lon_blank THEN 1 ELSE 0 END) AS missing_either,
    SUM(CASE WHEN NOT lat_blank AND NOT lon_blank THEN 1 ELSE 0 END) AS pairs_present,
    SUM(CASE WHEN coord_malformed THEN 1 ELSE 0 END) AS malformed,
    SUM(CASE WHEN coord_out_of_area THEN 1 ELSE 0 END) AS out_of_area,
    CASE WHEN brand IS NULL THEN NULL ELSE COUNT(DISTINCT address_raw) END AS distinct_addresses,
    SUM(CASE WHEN is_logan THEN 1 ELSE 0 END) AS logan_rows,
    SUM(CASE WHEN is_logan AND lat_blank AND lon_blank THEN 1 ELSE 0 END) AS logan_missing_both
FROM audit_license_hits
GROUP BY GROUPING SETS ((brand), ())
ORDER BY brand = 'Both', brand;

-- Leads for Phase 2: brand names that appear only in dbaname.
CREATE OR REPLACE TABLE audit_license_dba_only AS
SELECT * FROM stg_license
WHERE (dbaname_search LIKE '%dunkin%' OR dbaname_search LIKE '%starbucks%')
  AND NOT (businessname_search LIKE '%dunkin%' OR businessname_search LIKE '%starbucks%');

-- Rows sharing one address string: input to the Phase 2 row-disposition plan.
CREATE OR REPLACE TABLE audit_license_shared_address AS
SELECT address_key, any_value(city_raw) AS city, COUNT(*) AS rows,
       COUNT(DISTINCT brand) AS brands, bool_or(is_logan) AS is_logan,
       string_agg(brand || ': ' || businessname_raw, ' | ' ORDER BY brand, businessname_raw)
         AS names,
       SUM(CASE WHEN lat_blank AND lon_blank THEN 1 ELSE 0 END) AS missing_both
FROM audit_license_hits
GROUP BY address_key
HAVING COUNT(*) > 1
ORDER BY rows DESC, address_key;

-- @check stg_row_count_matches_source
SELECT (SELECT COUNT(*) FROM stg_license) AS staged, {{source_rows}} AS source_rows
WHERE (SELECT COUNT(*) FROM stg_license) <> {{source_rows}};

-- @check stg_key_unique
SELECT snapshot_id, row_number, COUNT(*) FROM stg_license GROUP BY 1, 2 HAVING COUNT(*) > 1;

-- @check pairs_plus_missing_equal_matches
SELECT brand FROM audit_license_summary WHERE pairs_present + missing_either <> matched_rows;

-- @check both_equals_sum_of_brands
SELECT 'matched_rows' AS field FROM audit_license_summary
HAVING SUM(CASE WHEN brand = 'Both' THEN matched_rows ELSE 0 END)
    <> SUM(CASE WHEN brand <> 'Both' THEN matched_rows ELSE 0 END);

-- @check logan_subsets
SELECT brand FROM audit_license_summary
WHERE logan_missing_both > logan_rows OR logan_missing_both > missing_both;

-- @check no_phone_column_in_staging
SELECT column_name FROM information_schema.columns
WHERE table_name = 'stg_license' AND (column_name ILIKE '%phn%' OR column_name ILIKE '%phone%');
