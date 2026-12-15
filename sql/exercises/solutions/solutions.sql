-- =====================================================================
-- SOLUTIONS: attempt sql/exercises/EXERCISES.md yourself first.
-- Used by src/check_exercise.py and by the automated tests.
-- =====================================================================

-- name: e1
SELECT service_code,
       COUNT(*) AS received
FROM fact_cases
WHERE received_date BETWEEN '2025-07-01' AND '2025-09-30'
GROUP BY service_code
ORDER BY received DESC;

-- name: e2
SELECT w.ward_name,
       COUNT(*) AS high_priority_cases
FROM fact_cases f
INNER JOIN dim_ward w ON w.ward_code = f.ward_code
WHERE f.priority = 'High'
  AND f.received_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY w.ward_name
HAVING COUNT(*) > 40
ORDER BY high_priority_cases DESC, w.ward_name;

-- name: e3
WITH resolved AS (
    SELECT priority,
           CASE WHEN julianday(closed_date) - julianday(received_date) <= target_days
                THEN 1 ELSE 0 END AS met_target
    FROM fact_cases
    WHERE closed_date BETWEEN '2025-01-01' AND '2025-12-31'
)
SELECT priority,
       COUNT(*) AS resolved,
       SUM(met_target) AS within_target,
       ROUND(100.0 * SUM(met_target) / NULLIF(COUNT(*), 0), 1) AS within_target_pct
FROM resolved
GROUP BY priority
ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- name: e4
SELECT d.month_label,
       COUNT(*) AS received,
       COUNT(*) - LAG(COUNT(*)) OVER (ORDER BY d.month_label) AS change_on_previous_month
FROM fact_cases f
INNER JOIN dim_date d ON d.date_key = f.received_date_key
WHERE f.service_code = 'ECR'
GROUP BY d.month_label
ORDER BY d.month_label;
-- Largest increase: read it from the change column (the first month is NULL:
-- there is no previous month, which is different from "no change").

-- name: e5
SELECT primary_rule_name,
       COUNT(*) AS quarantined_records,
       MIN(case_id) AS example_case_id
FROM vw_quarantine_detail
GROUP BY primary_rule_name
ORDER BY quarantined_records DESC, primary_rule_name;
