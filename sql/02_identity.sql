-- 02_identity.sql, Phase 2: store identity.
-- Part 1 (task 2): checks on stg_license_norm and rst_license_franchisee, which
-- coffee.identity.license_parse builds from audit_license_hits. The parse rules live in Python
-- (coffee/identity/normalize.py) so each one has a unit test; the same rules are registered as
-- the SQL functions norm_text() and address_key(address, zip) for the evidence tables in part 2.
-- Review overrides (config/overrides/license_parse.csv) are applied in Python and logged in
-- ovr_license_parse_applied.
-- Raw strings are never changed. Franchisee labels live only in rst_license_franchisee.

CREATE OR REPLACE VIEW review_license_parse AS
SELECT n.row_number, n.brand, n.name_raw, n.address_raw, n.address_key_norm, n.store_number,
       n.host, n.operator, n.venue_name, n.brand_outlet_rule, n.location_label, n.gate, n.terminal, n.terminal_area, n.security_side,
       n.format_hint, n.has_franchisee_label, n.unclassified, n.in_portal_set, n.parse_rules
FROM stg_license_norm n;

-- @check norm_covers_every_hit
SELECT coalesce(h.row_number, n.row_number) AS row_number
FROM audit_license_hits h
FULL OUTER JOIN stg_license_norm n
  ON n.snapshot_id = h.snapshot_id AND n.row_number = h.row_number AND n.brand = h.brand
WHERE h.row_number IS NULL OR n.row_number IS NULL LIMIT 5;

-- @check norm_keys_unique
SELECT snapshot_id, row_number, brand, COUNT(*) FROM stg_license_norm
GROUP BY ALL HAVING COUNT(*) > 1 LIMIT 5;

-- @check raw_names_preserved
SELECT n.row_number FROM stg_license_norm n
JOIN audit_license_hits h USING (snapshot_id, row_number, brand)
WHERE n.name_raw IS DISTINCT FROM h.businessname_raw
   OR n.address_raw IS DISTINCT FROM h.address_raw LIMIT 5;

-- The Phase 1 finding: the portal's prefix search misses only slash-joined venue names.
-- @check rows_outside_portal_set_are_slash_joined
SELECT row_number, name_raw FROM stg_license_norm
WHERE NOT in_portal_set AND name_raw NOT LIKE '%/%' LIMIT 5;

-- @check every_row_has_an_address_key
SELECT row_number FROM stg_license_norm WHERE address_key_norm IS NULL LIMIT 5;

-- @check logan_fields_only_on_logan_rows
SELECT row_number FROM stg_license_norm
WHERE NOT is_logan AND (gate IS NOT NULL OR terminal IS NOT NULL OR security_side IS NOT NULL
                        OR terminal_area IS NOT NULL) LIMIT 5;

-- @check franchisee_text_stays_restricted
SELECT column_name FROM information_schema.columns
WHERE table_name IN ('stg_license_norm', 'review_license_parse')
  AND column_name ILIKE '%franchisee%' AND column_name <> 'has_franchisee_label' LIMIT 5;

-- @check franchisee_flag_matches_restricted_table
SELECT n.row_number FROM stg_license_norm n
LEFT JOIN rst_license_franchisee r USING (snapshot_id, row_number, brand)
WHERE n.has_franchisee_label <> (r.row_number IS NOT NULL) LIMIT 5;

-- @check sql_and_python_address_keys_agree
SELECT row_number, address_key_norm, address_key(address_raw, zip_raw) FROM stg_license_norm
WHERE address_key(address_raw, zip_raw) IS DISTINCT FROM address_key_norm LIMIT 5;

-- Review 2: the key carries the street type (when given) and the ZIP, so streets that share a
-- base name (Dorchester St, Dorchester Ave) never share a key.
-- @check address_key_carries_type_and_zip
SELECT row_number, address_key_norm FROM stg_license_norm
WHERE (zip5 IS NOT NULL AND NOT ends_with(address_key_norm, '|' || zip5))
   OR (street_type IS NOT NULL AND address_key_norm NOT LIKE '% ' || street_type || '|%'
       AND address_key_norm NOT LIKE '% ' || street_type) LIMIT 5;

-- @check every_override_applies
SELECT override_id, row_number, status FROM ovr_license_parse_applied
WHERE status NOT IN ('applied', 'confirmed') LIMIT 5;

-- @check operators_are_never_hosts
SELECT row_number FROM stg_license_norm WHERE operator IS NOT NULL AND host = operator LIMIT 5;
