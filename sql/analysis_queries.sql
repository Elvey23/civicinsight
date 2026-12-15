-- =====================================================================
-- CivicInsight analytical queries
-- Each query answers one business question. All data is SYNTHETIC, so
-- results describe the simulation, not real council services.
-- Associations shown here (e.g. intervention vs outcome) are NOT evidence
-- that one thing causes another.
--
-- Parameters: :period_start, :period_end, :snapshot_date,
--             :min_resolved (minimum cases for a reliable rate),
--             :gap_pp (percentage-point gap that triggers investigation)
-- SQL features used, by query:
--   SELECT/WHERE/ORDER BY ...... all          GROUP BY/aggregation ... all
--   INNER JOIN ................. q01 q02 q03 q04 q05 q06 q08 q11 q12
--   LEFT JOIN .................. q07 q10 q12 (keeps rows with no match)
--   HAVING ..................... q06 q11      CASE WHEN ........ q05 q09 q12 q13
--   CTEs (WITH) ................ q03 q05 q09 q11 q12
--   Window functions ........... q01 (LAG) q03 (running SUM) q04 q07 (RANK)
--                                q08 (ROW_NUMBER) q09 q13 (SUM OVER PARTITION)
--   Date handling .............. julianday(), dim_date joins
--   NULL handling .............. COALESCE, NULLIF, IS NULL
-- =====================================================================

-- name: q01_monthly_received
-- Q: How many cases were received each month, and how did that change on the previous month?
SELECT d.month_label,
       d.month_name,
       COUNT(*) AS received,
       COUNT(*) - LAG(COUNT(*)) OVER (ORDER BY d.month_label) AS change_on_previous_month
FROM fact_cases f
INNER JOIN dim_date d ON d.date_key = f.received_date_key
WHERE f.received_date BETWEEN :period_start AND :period_end
GROUP BY d.month_label, d.month_name
ORDER BY d.month_label;

-- name: q02_monthly_resolved
-- Q: How many cases were resolved each month, and what share met their target?
SELECT d.month_label,
       COUNT(*) AS resolved,
       SUM(f.within_target) AS resolved_within_target,
       ROUND(100.0 * SUM(f.within_target) / COUNT(*), 1) AS within_target_pct,
       ROUND(AVG(f.resolution_days), 1) AS avg_resolution_days
FROM fact_cases f
INNER JOIN dim_date d ON d.date_key = f.closed_date_key
WHERE f.closed_date BETWEEN :period_start AND :period_end
GROUP BY d.month_label
ORDER BY d.month_label;

-- name: q03_backlog_over_time
-- Q: How did the open-case backlog change month by month?
-- Two independent methods that must agree:
--   flow method:  opening backlog + cumulative received - cumulative resolved
--   case method:  count cases open at each month end
WITH months AS (
    SELECT month_label, MAX(full_date) AS month_end
    FROM dim_date
    WHERE full_date BETWEEN :period_start AND :period_end
    GROUP BY month_label
),
flows AS (
    SELECT m.month_label,
           m.month_end,
           (SELECT COUNT(*) FROM fact_cases f
             INNER JOIN dim_date d ON d.date_key = f.received_date_key
             WHERE d.month_label = m.month_label
               AND f.received_date BETWEEN :period_start AND :period_end) AS received,
           (SELECT COUNT(*) FROM fact_cases f
             INNER JOIN dim_date d ON d.date_key = f.closed_date_key
             WHERE d.month_label = m.month_label
               AND f.closed_date BETWEEN :period_start AND :period_end) AS resolved
    FROM months m
),
opening AS (
    SELECT COUNT(*) AS opening_backlog
    FROM fact_cases
    WHERE received_date < :period_start
      AND (closed_date IS NULL OR closed_date >= :period_start)
)
SELECT fl.month_label,
       fl.received,
       fl.resolved,
       fl.received - fl.resolved AS net_change,
       o.opening_backlog
         + SUM(fl.received) OVER (ORDER BY fl.month_label)
         - SUM(fl.resolved) OVER (ORDER BY fl.month_label)  AS backlog_flow_method,
       (SELECT COUNT(*) FROM fact_cases f
         WHERE f.received_date <= fl.month_end
           AND (f.closed_date IS NULL OR f.closed_date > fl.month_end)) AS backlog_case_method
FROM flows fl
CROSS JOIN opening o
ORDER BY fl.month_label;

-- name: q04_highest_demand_services
-- Q: Which services received the most cases?
SELECT s.service_category,
       COUNT(*) AS received,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS demand_rank
FROM fact_cases f
INNER JOIN dim_service s ON s.service_code = f.service_code
WHERE f.received_date BETWEEN :period_start AND :period_end
GROUP BY s.service_category
ORDER BY demand_rank;

-- name: q05_lowest_target_attainment
-- Q: Which services have the lowest share of resolved cases closed within target?
WITH resolved AS (
    SELECT service_code,
           CASE WHEN resolution_days <= target_days THEN 1 ELSE 0 END AS met_target
    FROM fact_cases
    WHERE closed_date BETWEEN :period_start AND :period_end
)
SELECT s.service_category,
       COUNT(r.service_code) AS resolved,
       SUM(r.met_target) AS within_target,
       ROUND(100.0 * SUM(r.met_target) / NULLIF(COUNT(r.service_code), 0), 1) AS within_target_pct
FROM dim_service s
INNER JOIN resolved r ON r.service_code = s.service_code
GROUP BY s.service_category
ORDER BY within_target_pct ASC;

-- name: q06_longest_resolution_times
-- Q: Which service / case type combinations take longest to resolve?
-- HAVING excludes small groups whose averages would be unreliable.
SELECT s.service_category,
       f.case_type,
       COUNT(*) AS resolved,
       ROUND(AVG(f.resolution_days), 1) AS avg_resolution_days,
       MAX(f.resolution_days) AS max_resolution_days
FROM fact_cases f
INNER JOIN dim_service s ON s.service_code = f.service_code
WHERE f.closed_date BETWEEN :period_start AND :period_end
GROUP BY s.service_category, f.case_type
HAVING COUNT(*) >= :min_resolved
ORDER BY avg_resolution_days DESC
LIMIT 10;

-- name: q07_highest_ward_volumes
-- Q: Which wards received the most cases? LEFT JOIN keeps every official ward,
-- even one with no cases (COALESCE turns its missing count into 0).
-- Raw synthetic counts only: not adjusted for population, so not a risk measure.
SELECT w.ward_code,
       w.ward_name,
       COALESCE(c.received, 0) AS received,
       RANK() OVER (ORDER BY COALESCE(c.received, 0) DESC) AS volume_rank
FROM dim_ward w
LEFT JOIN (
    SELECT ward_code, COUNT(*) AS received
    FROM fact_cases
    WHERE received_date BETWEEN :period_start AND :period_end
    GROUP BY ward_code
) c ON c.ward_code = w.ward_code
ORDER BY volume_rank, w.ward_name;

-- name: q08_overdue_outstanding_cases
-- Q: Which open cases had exceeded their target at the snapshot, worst first?
SELECT s.service_category,
       f.case_id,
       f.priority,
       f.received_date,
       f.target_days,
       CAST(julianday(:snapshot_date) - julianday(f.received_date) AS INTEGER) AS elapsed_days,
       CAST(julianday(:snapshot_date) - julianday(f.received_date) AS INTEGER) - f.target_days AS days_over_target,
       ROW_NUMBER() OVER (PARTITION BY f.service_code
                          ORDER BY julianday(:snapshot_date) - julianday(f.received_date) - f.target_days DESC,
                                   f.case_id) AS rank_within_service
FROM fact_cases f
INNER JOIN dim_service s ON s.service_code = f.service_code
WHERE f.received_date <= :snapshot_date
  AND (f.closed_date IS NULL OR f.closed_date > :snapshot_date)
  AND julianday(:snapshot_date) - julianday(f.received_date) > f.target_days
ORDER BY days_over_target DESC, f.case_id;

-- name: q09_outcomes_by_intervention
-- Q: How are outcomes distributed for each intervention type (resolved cases)?
-- This shows ASSOCIATION only. Interventions are not randomly assigned, so
-- differences may reflect case mix rather than intervention effectiveness.
WITH counts AS (
    SELECT intervention_type, outcome, COUNT(*) AS cases
    FROM fact_cases
    WHERE closed_date BETWEEN :period_start AND :period_end
    GROUP BY intervention_type, outcome
)
SELECT intervention_type,
       outcome,
       cases,
       SUM(cases) OVER (PARTITION BY intervention_type) AS intervention_total,
       ROUND(100.0 * cases / SUM(cases) OVER (PARTITION BY intervention_type), 1) AS pct_of_intervention,
       CASE WHEN SUM(cases) OVER (PARTITION BY intervention_type) < :min_resolved
            THEN 'Small base - interpret with caution' ELSE '' END AS caution
FROM counts
ORDER BY intervention_type, cases DESC;

-- name: q10_validation_failures
-- Q: Which validation rules failed, and how many raw records did each affect?
SELECT c.rule_id,
       c.rule_name,
       COUNT(DISTINCT f.source_row) AS records_failing,
       COUNT(f.failure_id) AS failure_instances
FROM dq_rule_catalogue c
LEFT JOIN dq_rule_failures f ON f.rule_id = c.rule_id
GROUP BY c.rule_id, c.rule_name
ORDER BY c.rule_id;

-- name: q11_service_months_requiring_investigation
-- Q: Which service/month combinations performed well below that service's own
-- annual target attainment? Flags are prompts for investigation, not conclusions.
WITH monthly AS (
    SELECT f.service_code,
           d.month_label,
           COUNT(*) AS resolved,
           100.0 * SUM(f.within_target) / COUNT(*) AS within_target_pct
    FROM fact_cases f
    INNER JOIN dim_date d ON d.date_key = f.closed_date_key
    WHERE f.closed_date BETWEEN :period_start AND :period_end
    GROUP BY f.service_code, d.month_label
    HAVING COUNT(*) >= :min_resolved
),
annual AS (
    SELECT service_code, 100.0 * SUM(within_target) / COUNT(*) AS annual_within_target_pct
    FROM fact_cases
    WHERE closed_date BETWEEN :period_start AND :period_end
    GROUP BY service_code
)
SELECT s.service_category,
       m.month_label,
       m.resolved,
       ROUND(m.within_target_pct, 1) AS month_within_target_pct,
       ROUND(a.annual_within_target_pct, 1) AS service_annual_within_target_pct,
       ROUND(m.within_target_pct - a.annual_within_target_pct, 1) AS gap_pp
FROM monthly m
INNER JOIN annual a ON a.service_code = m.service_code
INNER JOIN dim_service s ON s.service_code = m.service_code
WHERE m.within_target_pct - a.annual_within_target_pct <= -:gap_pp
ORDER BY gap_pp ASC;

-- name: q12_source_reconciliation
-- Q: Do the totals reconcile from the raw extract through to the reported figures?
WITH counts AS (
    SELECT (SELECT COUNT(*) FROM stg_cases_raw)          AS raw_rows,
           (SELECT COUNT(*) FROM dq_duplicates_removed)  AS duplicates_removed,
           (SELECT COUNT(*) FROM dq_quarantine)          AS quarantined,
           (SELECT COUNT(*) FROM fact_cases)             AS accepted,
           (SELECT COUNT(DISTINCT case_id) FROM fact_cases) AS distinct_accepted_ids,
           (SELECT COUNT(*) FROM fact_cases WHERE received_date BETWEEN :period_start AND :period_end) AS received,
           (SELECT COUNT(*) FROM fact_cases WHERE closed_date BETWEEN :period_start AND :period_end)   AS resolved,
           (SELECT COUNT(*) FROM fact_cases
             WHERE received_date < :period_start
               AND (closed_date IS NULL OR closed_date >= :period_start))                            AS opening_backlog,
           (SELECT COUNT(*) FROM fact_cases
             WHERE received_date <= :period_end
               AND (closed_date IS NULL OR closed_date > :period_end))                               AS outstanding_at_end
),
checks AS (
    SELECT 1 AS check_order, 'Raw rows = accepted + quarantined + duplicates removed' AS check_name,
           raw_rows AS expected, accepted + quarantined + duplicates_removed AS actual FROM counts
    UNION ALL SELECT 2, 'Accepted rows match pipeline stage count',
           (SELECT records FROM etl_stage_counts WHERE stage = 'accepted'), accepted FROM counts
    UNION ALL SELECT 3, 'Quarantined rows match pipeline stage count',
           (SELECT records FROM etl_stage_counts WHERE stage = 'quarantined'), quarantined FROM counts
    UNION ALL SELECT 4, 'Every accepted case_id is unique', accepted, distinct_accepted_ids FROM counts
    UNION ALL SELECT 5, 'Closing backlog: opening + received - resolved = cases open at period end',
           opening_backlog + received - resolved, outstanding_at_end FROM counts
    UNION ALL SELECT 6, 'Sum of ward received = total received', received,
           (SELECT COUNT(*) FROM fact_cases f INNER JOIN dim_ward w ON w.ward_code = f.ward_code
             WHERE f.received_date BETWEEN :period_start AND :period_end) FROM counts
    UNION ALL SELECT 7, 'Sum of service received = total received', received,
           (SELECT COUNT(*) FROM fact_cases f INNER JOIN dim_service s ON s.service_code = f.service_code
             WHERE f.received_date BETWEEN :period_start AND :period_end) FROM counts
    UNION ALL SELECT 8, 'Cases with no matching ward (orphans) = 0', 0,
           (SELECT COUNT(*) FROM fact_cases f LEFT JOIN dim_ward w ON w.ward_code = f.ward_code
             WHERE w.ward_code IS NULL) FROM counts
    UNION ALL SELECT 9, 'Every raw row is accounted for exactly once', raw_rows,
           (SELECT COUNT(*) FROM stg_cases_raw r
             WHERE (r.source_row IN (SELECT source_row FROM fact_cases))
                 + (r.source_row IN (SELECT source_row FROM dq_quarantine))
                 + (r.source_row IN (SELECT source_row FROM dq_duplicates_removed)) = 1) FROM counts
)
SELECT check_order,
       check_name,
       expected,
       actual,
       CASE WHEN expected = actual THEN 'PASS' ELSE 'FAIL' END AS status
FROM checks
ORDER BY check_order;

-- name: q13_resolution_bands_by_priority
-- Q: How quickly are cases of each priority resolved? CASE WHEN groups
-- resolution times into bands.
SELECT f.priority,
       CASE
           WHEN f.resolution_days <= 7  THEN '1. 0-7 days'
           WHEN f.resolution_days <= 28 THEN '2. 8-28 days'
           WHEN f.resolution_days <= 90 THEN '3. 29-90 days'
           ELSE '4. Over 90 days'
       END AS resolution_band,
       COUNT(*) AS resolved,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY f.priority), 1) AS pct_of_priority
FROM fact_cases f
WHERE f.closed_date BETWEEN :period_start AND :period_end
GROUP BY f.priority, resolution_band
ORDER BY CASE f.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, resolution_band;
