-- =====================================================================
-- CivicInsight reporting queries
-- KPI definitions: docs/KPI_DEFINITIONS.md. All data is SYNTHETIC.
--
-- Each query starts with a "-- name:" line so src/export_data.py can run
-- it by name. Parameters (supplied by the pipeline):
--   :period_start   first day of the reporting period (inclusive)
--   :period_end     last day of the reporting period (inclusive)
--   :snapshot_date  date the extract was taken (period_end <= snapshot)
-- Dates are stored as ISO text (YYYY-MM-DD), so text comparison and
-- BETWEEN work correctly. Resolution days are calculated from the dates
-- here rather than read from the stored column, so these results are an
-- independent check on the Python derivation.
-- =====================================================================

-- name: rpt_kpi_summary
-- Headline KPIs for the selected period: one row.
WITH resolved AS (
    SELECT case_id,
           target_days,
           CAST(julianday(closed_date) - julianday(received_date) AS INTEGER) AS resolution_days
    FROM fact_cases
    WHERE closed_date BETWEEN :period_start AND :period_end
),
ranked AS (            -- SQLite has no MEDIAN(), so rank the values and take the middle one(s)
    SELECT resolution_days,
           ROW_NUMBER() OVER (ORDER BY resolution_days) AS rn,
           COUNT(*)     OVER ()                         AS n
    FROM resolved
),
outstanding AS (       -- open at the snapshot: received by then and not closed by then
    SELECT case_id,
           target_days,
           CAST(julianday(:snapshot_date) - julianday(received_date) AS INTEGER) AS elapsed_days
    FROM fact_cases
    WHERE received_date <= :snapshot_date
      AND (closed_date IS NULL OR closed_date > :snapshot_date)
),
base AS (
    SELECT
        (SELECT COUNT(DISTINCT case_id) FROM fact_cases
          WHERE received_date BETWEEN :period_start AND :period_end)                   AS received,
        (SELECT COUNT(DISTINCT case_id) FROM resolved)                                  AS resolved,
        (SELECT COUNT(*) FROM fact_cases
          WHERE received_date < :period_start
            AND (closed_date IS NULL OR closed_date >= :period_start))                  AS opening_backlog,
        (SELECT COUNT(*) FROM fact_cases
          WHERE received_date <= :period_end
            AND (closed_date IS NULL OR closed_date > :period_end))                     AS outstanding_at_period_end,
        (SELECT COUNT(*) FROM outstanding)                                              AS outstanding_at_snapshot,
        (SELECT COUNT(*) FROM outstanding
          WHERE target_days > 0 AND elapsed_days > target_days)                         AS overdue_outstanding_at_snapshot,
        (SELECT AVG(resolution_days) FROM resolved)                                     AS avg_resolution_days,
        (SELECT AVG(resolution_days) FROM ranked
          WHERE rn IN ((n + 1) / 2, (n + 2) / 2))                                       AS median_resolution_days,
        (SELECT COALESCE(SUM(CASE WHEN resolution_days <= target_days THEN 1 ELSE 0 END), 0)
           FROM resolved WHERE target_days > 0)                                         AS within_target_numerator,
        (SELECT COUNT(*) FROM resolved WHERE target_days > 0)                           AS within_target_denominator
)
SELECT :period_start  AS period_start,
       :period_end    AS period_end,
       :snapshot_date AS snapshot_date,
       received,
       resolved,
       opening_backlog,
       opening_backlog + received - resolved AS closing_backlog_calculated,
       outstanding_at_period_end,
       outstanding_at_snapshot,
       overdue_outstanding_at_snapshot,
       avg_resolution_days,                                  -- NULL when nothing was resolved
       median_resolution_days,                               -- NULL when nothing was resolved
       within_target_numerator,
       within_target_denominator,
       within_target_numerator * 1.0 / NULLIF(within_target_denominator, 0) AS within_target_rate
FROM base;

-- name: rpt_monthly_summary
-- Received, resolved, month-end backlog and target attainment by month.
WITH months AS (
    SELECT month_label, MIN(full_date) AS month_start, MAX(full_date) AS month_end
    FROM dim_date
    WHERE full_date BETWEEN :period_start AND :period_end
    GROUP BY month_label
),
received AS (
    SELECT d.month_label, COUNT(*) AS received
    FROM fact_cases f
    JOIN dim_date d ON d.date_key = f.received_date_key
    WHERE f.received_date BETWEEN :period_start AND :period_end
    GROUP BY d.month_label
),
resolved AS (
    SELECT d.month_label,
           COUNT(*) AS resolved,
           SUM(CASE WHEN julianday(f.closed_date) - julianday(f.received_date) <= f.target_days
                    THEN 1 ELSE 0 END) AS resolved_within_target,
           AVG(julianday(f.closed_date) - julianday(f.received_date)) AS avg_resolution_days
    FROM fact_cases f
    JOIN dim_date d ON d.date_key = f.closed_date_key
    WHERE f.closed_date BETWEEN :period_start AND :period_end
    GROUP BY d.month_label
)
SELECT m.month_label,
       m.month_start,
       m.month_end,
       COALESCE(r.received, 0) AS received,
       COALESCE(s.resolved, 0) AS resolved,
       (SELECT COUNT(*) FROM fact_cases f
         WHERE f.received_date <= m.month_end
           AND (f.closed_date IS NULL OR f.closed_date > m.month_end)) AS backlog_at_month_end,
       s.resolved_within_target,                                            -- NULL if nothing resolved
       ROUND(100.0 * s.resolved_within_target / NULLIF(s.resolved, 0), 1) AS within_target_pct,
       ROUND(s.avg_resolution_days, 1) AS avg_resolution_days
FROM months m
LEFT JOIN received r ON r.month_label = m.month_label
LEFT JOIN resolved s ON s.month_label = m.month_label
ORDER BY m.month_label;

-- name: rpt_service_kpis
-- KPIs per service for the selected period.
WITH resolved AS (
    SELECT service_code,
           target_days,
           CAST(julianday(closed_date) - julianday(received_date) AS INTEGER) AS resolution_days
    FROM fact_cases
    WHERE closed_date BETWEEN :period_start AND :period_end
),
ranked AS (
    SELECT service_code,
           resolution_days,
           ROW_NUMBER() OVER (PARTITION BY service_code ORDER BY resolution_days) AS rn,
           COUNT(*)     OVER (PARTITION BY service_code)                         AS n
    FROM resolved
),
medians AS (
    SELECT service_code, AVG(resolution_days) AS median_resolution_days
    FROM ranked
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY service_code
),
resolved_stats AS (
    SELECT service_code,
           COUNT(*) AS resolved,
           AVG(resolution_days) AS avg_resolution_days,
           SUM(CASE WHEN resolution_days <= target_days THEN 1 ELSE 0 END) AS within_target_numerator,
           SUM(CASE WHEN target_days > 0 THEN 1 ELSE 0 END) AS within_target_denominator
    FROM resolved
    GROUP BY service_code
),
received AS (
    SELECT service_code, COUNT(*) AS received
    FROM fact_cases
    WHERE received_date BETWEEN :period_start AND :period_end
    GROUP BY service_code
),
outstanding AS (
    SELECT service_code,
           COUNT(*) AS outstanding_at_snapshot,
           SUM(CASE WHEN julianday(:snapshot_date) - julianday(received_date) > target_days
                    THEN 1 ELSE 0 END) AS overdue_outstanding_at_snapshot
    FROM fact_cases
    WHERE received_date <= :snapshot_date
      AND (closed_date IS NULL OR closed_date > :snapshot_date)
    GROUP BY service_code
)
SELECT s.service_code,
       s.service_category,
       COALESCE(r.received, 0)                         AS received,
       ROUND(100.0 * COALESCE(r.received, 0) / NULLIF(SUM(r.received) OVER (), 0), 1) AS share_of_received_pct,
       COALESCE(rs.resolved, 0)                        AS resolved,
       COALESCE(o.outstanding_at_snapshot, 0)          AS outstanding_at_snapshot,
       COALESCE(o.overdue_outstanding_at_snapshot, 0)  AS overdue_outstanding_at_snapshot,
       rs.avg_resolution_days,
       m.median_resolution_days,
       COALESCE(rs.within_target_numerator, 0)         AS within_target_numerator,
       COALESCE(rs.within_target_denominator, 0)       AS within_target_denominator,
       rs.within_target_numerator * 1.0 / NULLIF(rs.within_target_denominator, 0) AS within_target_rate
FROM dim_service s
LEFT JOIN received       r  ON r.service_code  = s.service_code
LEFT JOIN resolved_stats rs ON rs.service_code = s.service_code
LEFT JOIN medians        m  ON m.service_code  = s.service_code
LEFT JOIN outstanding    o  ON o.service_code  = s.service_code
ORDER BY s.service_code;

-- name: rpt_ward_summary
-- One row per official ward (all 32, including any with zero cases), for GIS
-- and Power BI. Counts are raw synthetic volumes: NOT adjusted for population,
-- area or business density, so they must not be read as risk or compliance rates.
SELECT w.ward_code,
       w.ward_name,
       w.lad_code,
       w.boundary_vintage,
       COUNT(CASE WHEN f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received,
       COUNT(CASE WHEN f.closed_date   BETWEEN :period_start AND :period_end THEN 1 END) AS resolved,
       COUNT(CASE WHEN f.received_date <= :snapshot_date
                   AND (f.closed_date IS NULL OR f.closed_date > :snapshot_date) THEN 1 END) AS outstanding_at_snapshot,
       COUNT(CASE WHEN f.received_date <= :snapshot_date
                   AND (f.closed_date IS NULL OR f.closed_date > :snapshot_date)
                   AND julianday(:snapshot_date) - julianday(f.received_date) > f.target_days THEN 1 END)
                                                                                        AS overdue_outstanding_at_snapshot,
       ROUND(100.0 * SUM(CASE WHEN f.closed_date BETWEEN :period_start AND :period_end
                               AND julianday(f.closed_date) - julianday(f.received_date) <= f.target_days
                              THEN 1 ELSE 0 END)
             / NULLIF(COUNT(CASE WHEN f.closed_date BETWEEN :period_start AND :period_end THEN 1 END), 0), 1)
                                                                                        AS within_target_pct,
       COUNT(CASE WHEN f.service_code = 'LIC' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_lic,
       COUNT(CASE WHEN f.service_code = 'ENV' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_env,
       COUNT(CASE WHEN f.service_code = 'HSG' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_hsg,
       COUNT(CASE WHEN f.service_code = 'NBH' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_nbh,
       COUNT(CASE WHEN f.service_code = 'ECR' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_ecr,
       COUNT(CASE WHEN f.service_code = 'FHS' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_fhs,
       COUNT(CASE WHEN f.service_code = 'TST' AND f.received_date BETWEEN :period_start AND :period_end THEN 1 END) AS received_tst,
       'SYNTHETIC - unadjusted counts' AS data_note
FROM dim_ward w
LEFT JOIN fact_cases f ON f.ward_code = w.ward_code
GROUP BY w.ward_code, w.ward_name, w.lad_code, w.boundary_vintage
ORDER BY w.ward_code;

-- name: rpt_data_quality_rules
-- Records failing each validation rule (all rules listed, including those with no failures).
SELECT c.rule_id,
       c.rule_name,
       c.description,
       COUNT(DISTINCT f.source_row)                                   AS records_failing_rule,
       (SELECT COUNT(*) FROM dq_quarantine q WHERE q.primary_rule_id = c.rule_id) AS records_with_rule_as_primary_reason
FROM dq_rule_catalogue c
LEFT JOIN dq_rule_failures f ON f.rule_id = c.rule_id
GROUP BY c.rule_id, c.rule_name, c.description
ORDER BY c.rule_id;

-- name: rpt_field_completeness
-- Completeness of each mandatory field in the raw extract (all rows, before cleaning).
-- A value counts as blank if it is empty after trimming spaces, tabs, line feeds and carriage
-- returns: TRIM(x, chars) with the same four characters Python uses (src/config.WHITESPACE).
WITH fields AS (
    SELECT 'case_id' AS field, SUM(TRIM(COALESCE(case_id, ''), ' ' || char(9) || char(10) || char(13)) <> '') AS populated FROM stg_cases_raw
    UNION ALL SELECT 'received_date',     SUM(TRIM(COALESCE(received_date, ''), ' ' || char(9) || char(10) || char(13)) <> '')     FROM stg_cases_raw
    UNION ALL SELECT 'service_category',  SUM(TRIM(COALESCE(service_category, ''), ' ' || char(9) || char(10) || char(13)) <> '')  FROM stg_cases_raw
    UNION ALL SELECT 'case_type',         SUM(TRIM(COALESCE(case_type, ''), ' ' || char(9) || char(10) || char(13)) <> '')         FROM stg_cases_raw
    UNION ALL SELECT 'ward_code',         SUM(TRIM(COALESCE(ward_code, ''), ' ' || char(9) || char(10) || char(13)) <> '')         FROM stg_cases_raw
    UNION ALL SELECT 'priority',          SUM(TRIM(COALESCE(priority, ''), ' ' || char(9) || char(10) || char(13)) <> '')          FROM stg_cases_raw
    UNION ALL SELECT 'case_status',       SUM(TRIM(COALESCE(case_status, ''), ' ' || char(9) || char(10) || char(13)) <> '')       FROM stg_cases_raw
    UNION ALL SELECT 'intervention_type', SUM(TRIM(COALESCE(intervention_type, ''), ' ' || char(9) || char(10) || char(13)) <> '') FROM stg_cases_raw
    UNION ALL SELECT 'outcome',           SUM(TRIM(COALESCE(outcome, ''), ' ' || char(9) || char(10) || char(13)) <> '')           FROM stg_cases_raw
    UNION ALL SELECT 'target_days',       SUM(TRIM(COALESCE(target_days, ''), ' ' || char(9) || char(10) || char(13)) <> '')       FROM stg_cases_raw
)
SELECT field,
       populated,
       (SELECT COUNT(*) FROM stg_cases_raw) AS total_rows,
       ROUND(100.0 * populated / NULLIF((SELECT COUNT(*) FROM stg_cases_raw), 0), 2) AS completeness_pct
FROM fields
UNION ALL
SELECT 'ALL MANDATORY FIELDS',
       SUM(populated),
       10 * (SELECT COUNT(*) FROM stg_cases_raw),
       ROUND(100.0 * SUM(populated) / NULLIF(10 * (SELECT COUNT(*) FROM stg_cases_raw), 0), 2)
FROM fields;

-- name: rpt_etl_stage_counts
-- Record counts at each pipeline stage (written by the pipeline).
SELECT stage_order, stage, records, description
FROM etl_stage_counts
ORDER BY stage_order;
