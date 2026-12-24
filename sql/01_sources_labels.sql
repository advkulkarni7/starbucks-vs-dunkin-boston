-- 01_sources_labels.sql: Phase 1 feasibility of the ML label sources (task 9).
-- Parameters: {{inspections_path}}, {{counts_path}}, {{locations_path}}.
-- Personal columns in the inspection history (legalowner, namelast, namefirst) and the violation
-- text never enter staging. Coffee-first matching here is a provisional lead list only; Phase 2
-- builds the real store history (renewals, name changes and relocations joined into lives).

CREATE OR REPLACE TABLE stg_inspection AS
SELECT
    licenseno, businessname, dbaname, licstatus, licensecat, descript, result,
    TRY_CAST(issdttm AS TIMESTAMPTZ) AS issued_at,
    TRY_CAST(expdttm AS TIMESTAMPTZ) AS expires_at,
    TRY_CAST(resultdttm AS TIMESTAMPTZ) AS result_at,
    address, city, zip, property_id, location
FROM read_csv('{{inspections_path}}', all_varchar = true, header = true);

CREATE OR REPLACE TABLE feas_license AS
SELECT
    licenseno,
    arg_max(businessname, result_at) AS businessname,
    arg_max(dbaname, result_at) AS dbaname,
    arg_max(address, result_at) AS address,
    upper(regexp_replace(trim(coalesce(arg_max(address, result_at), '')), '\s+', ' ', 'g'))
      AS address_key,
    COUNT(DISTINCT licstatus) AS status_values,
    arg_max(licstatus, result_at) AS licstatus,
    MIN(issued_at) AS first_issued,
    MAX(expires_at) AS last_expires,
    MIN(result_at) AS first_inspection,
    MAX(result_at) AS last_inspection,
    COUNT(*) AS records
FROM stg_inspection
GROUP BY licenseno;

CREATE OR REPLACE TABLE feas_license_group AS
SELECT *,
    CASE
        WHEN lower(coalesce(businessname, '') || ' ' || coalesce(dbaname, '')) LIKE '%dunkin%'
          THEN 'Dunkin'
        WHEN lower(coalesce(businessname, '') || ' ' || coalesce(dbaname, '')) LIKE '%starbucks%'
          THEN 'Starbucks'
        WHEN regexp_matches(lower(coalesce(businessname, '') || ' ' || coalesce(dbaname, '')),
             'coffee|espresso|roaster|tatte|caff[eè] nero|blue bottle|flour bakery|peet''?s'
             || '|pavement|gracenote|thinking cup|george howell|jaho')
          THEN 'Other coffee-first lead'
        ELSE NULL
    END AS lead_group
FROM feas_license;

CREATE OR REPLACE TABLE feas_history_bounds AS
SELECT MIN(result_at) AS first_inspection, MAX(result_at) AS last_inspection,
       MIN(issued_at) AS first_issued, MAX(issued_at) AS last_issued
FROM stg_inspection;

-- Closure candidates: an inactive license with no active license of the same group at the
-- same address string. Inactive licenses are an upper bound on closures.
CREATE OR REPLACE TABLE feas_survival AS
WITH g AS (SELECT * FROM feas_license_group WHERE lead_group IS NOT NULL),
active_addr AS (SELECT DISTINCT lead_group, address_key FROM g WHERE licstatus = 'Active'),
bounds AS (SELECT CAST(first_issued AS DATE) AS d0 FROM feas_history_bounds)
SELECT
    g.lead_group,
    COUNT(*) AS licenses,
    SUM(CASE WHEN g.licstatus = 'Active' THEN 1 ELSE 0 END) AS active,
    SUM(CASE WHEN g.licstatus = 'Inactive' THEN 1 ELSE 0 END) AS inactive,
    SUM(CASE WHEN g.licstatus = 'Inactive' AND a.address_key IS NULL THEN 1 ELSE 0 END)
      AS closure_candidates,
    SUM(CASE WHEN CAST(g.first_issued AS DATE) = (SELECT d0 FROM bounds) THEN 1 ELSE 0 END)
      AS issued_on_first_history_date,
    SUM(CASE WHEN g.status_values > 1 THEN 1 ELSE 0 END) AS licenses_with_mixed_status
FROM g
LEFT JOIN active_addr a ON a.lead_group = g.lead_group AND a.address_key = g.address_key
GROUP BY ROLLUP (g.lead_group)
ORDER BY g.lead_group NULLS LAST;

CREATE OR REPLACE TABLE feas_closures_by_year AS
SELECT lead_group, YEAR(last_inspection) AS last_inspection_year, COUNT(*) AS inactive_licenses
FROM feas_license_group
WHERE lead_group IS NOT NULL AND licstatus = 'Inactive'
GROUP BY ALL ORDER BY 1, 2;

-- Pedestrian counts (S27). The count_type codes are undocumented in the file; 'P' is presumed
-- to be pedestrians and is reported beside all codes until the codebook is confirmed.
CREATE OR REPLACE TABLE stg_ped_count AS
SELECT
    id, bp_loc_id, count_id, count_type, town, TRY_CAST(count_date AS DATE) AS count_date,
    count_dow, from_st_name, from_st_dir, to_st_name, to_st_dir,
    TRY_CAST(cnt_0700 AS INTEGER) AS c0700, TRY_CAST(cnt_0715 AS INTEGER) AS c0715,
    TRY_CAST(cnt_0730 AS INTEGER) AS c0730, TRY_CAST(cnt_0745 AS INTEGER) AS c0745,
    TRY_CAST(cnt_0800 AS INTEGER) AS c0800, TRY_CAST(cnt_0815 AS INTEGER) AS c0815,
    TRY_CAST(cnt_0830 AS INTEGER) AS c0830, TRY_CAST(cnt_0845 AS INTEGER) AS c0845,
    TRY_CAST(cnt_total AS INTEGER) AS cnt_total
FROM read_csv('{{counts_path}}', all_varchar = true, header = true);

CREATE OR REPLACE TABLE stg_ped_location AS
SELECT CAST(loc_id AS VARCHAR) AS loc_id, town, description, facility_type, latitude, longitude
FROM ST_Read('{{locations_path}}');

CREATE OR REPLACE TABLE feas_counts AS
SELECT c.*,
       c.count_dow IN ('Mon', 'Tue', 'Wed', 'Thu', 'Fri') AS weekday,
       (c0700 IS NOT NULL AND c0715 IS NOT NULL AND c0730 IS NOT NULL AND c0745 IS NOT NULL
        AND c0800 IS NOT NULL AND c0815 IS NOT NULL AND c0830 IS NOT NULL
        AND c0845 IS NOT NULL) AS covers_7_9,
       YEAR(c.count_date) AS count_year,
       l.loc_id IS NOT NULL AND l.latitude IS NOT NULL AS has_location
FROM stg_ped_count c
LEFT JOIN stg_ped_location l ON l.loc_id = c.bp_loc_id;

CREATE OR REPLACE TABLE feas_counts_by_year AS
SELECT count_year,
       COUNT(DISTINCT CASE WHEN count_type = 'P' THEN bp_loc_id END) AS p_locations,
       COUNT(DISTINCT bp_loc_id) AS any_type_locations,
       COUNT(DISTINCT CASE WHEN count_type = 'P' THEN count_id END) AS p_sessions
FROM feas_counts
WHERE town = 'Boston' AND weekday AND covers_7_9
GROUP BY count_year ORDER BY count_year;

-- @check inspections_have_rows
SELECT 'empty' WHERE (SELECT COUNT(*) FROM stg_inspection) = 0;

-- @check no_personal_columns_in_inspection_staging
SELECT column_name FROM information_schema.columns
WHERE table_name = 'stg_inspection'
  AND column_name IN ('legalowner', 'namelast', 'namefirst', 'violdesc', 'comments');

-- @check survival_rollup_adds_up
SELECT 'mismatch' FROM feas_survival
HAVING SUM(CASE WHEN lead_group IS NULL THEN licenses ELSE 0 END)
    <> SUM(CASE WHEN lead_group IS NOT NULL THEN licenses ELSE 0 END);
