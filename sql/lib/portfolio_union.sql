-- Union-first portfolio gain (playbook 10.2, Example B).
-- Inputs: set_member(scenario_id, brand, set_id, candidate_id),
--         mart_candidate_gain(scenario_id, brand, candidate_id, origin_id, existing_flag, new_flag),
--         dim_origin(origin_id, residents, jobs) with exactly one row per origin.
-- Membership is deduplicated before weights are joined; the left joins keep zero-gain sets.
-- Never use SUM(DISTINCT residents): two different origins can have the same population.
WITH portfolios AS (
  SELECT DISTINCT scenario_id, brand, set_id FROM set_member
), reached AS (
  SELECT DISTINCT m.scenario_id, m.brand, m.set_id, g.origin_id
  FROM set_member m
  JOIN mart_candidate_gain g
    ON g.scenario_id = m.scenario_id AND g.brand = m.brand
   AND g.candidate_id = m.candidate_id
  WHERE g.new_flag = 1
)
SELECT p.scenario_id, p.brand, p.set_id,
       COALESCE(SUM(o.residents), 0) AS new_residents,
       COALESCE(SUM(o.jobs), 0) AS new_jobs
FROM portfolios p
LEFT JOIN reached r
  ON p.scenario_id = r.scenario_id AND p.brand = r.brand
 AND p.set_id = r.set_id
LEFT JOIN dim_origin o ON r.origin_id = o.origin_id
GROUP BY p.scenario_id, p.brand, p.set_id
ORDER BY p.set_id;
