# KPI definitions

Each KPI was defined before it was calculated. Two separate implementations calculate them:
Python (`src/metrics.py`) and SQL (`sql/reporting_queries.sql`). The pipeline fails if the two
disagree, and tests check both against hand-calculated fixtures (`tests/test_metrics.py`).

**All targets, volumes and outcomes are synthetic.** They describe a simulation, not any real
council service.

## General conventions

| Convention | Rule |
| --- | --- |
| Period bounds | Inclusive calendar dates: `period_start <= date <= period_end`. |
| Snapshot | The date the extract was taken (31 Dec 2025). Nothing after it is known. `period_end` must not be after the snapshot. Python raises an error if it is. |
| Day counts | Calendar days, `closed_date - received_date`. A case closed on the day it arrived = 0 days. |
| Distinct cases | Counts use distinct `case_id`. Accepted data is already unique. Quarantined records are excluded from every KPI. |
| Unavailable vs zero | When a rate or average has no eligible cases, the result is **unavailable** (Python `None`, SQL `NULL`, shown blank), never 0. |
| Division by zero | SQL uses `NULLIF(denominator, 0)`. Python checks the denominator first. |
| Raw counts | Ward and service counts are raw volumes. They are **not** population-adjusted rates and must not be presented as risk or compliance measures. |

## Definitions

### 1. Cases received
- **Meaning:** demand entering the service in the period.
- **Formula:** count of distinct `case_id` where `received_date` is within the period.
- **Date used:** `received_date`.
- **Excludes:** quarantined records, and cases received after the snapshot.

### 2. Cases resolved
- **Meaning:** cases completed in the period.
- **Formula:** count of distinct `case_id` where `closed_date` is not blank and is within the period.
- **Date used:** `closed_date`. A case received in one period and closed in the next counts as resolved in the **later** period.

### 3. Outstanding (open) cases at a date *d*
- **Formula:** `received_date <= d` AND (`closed_date` is blank OR `closed_date > d`).
- A case closed **after** *d* still counts as outstanding **at** *d*. That is why the logic uses dates rather than `case_status`, which describes the case at extract time.
- Reported at the period end and at the snapshot.

### 4. Opening backlog
- **Formula:** `received_date < period_start` AND (`closed_date` is blank OR `closed_date >= period_start`).
- **Disclosed assumption:** the simulation starts empty on 1 Jan 2025, so for the full-year period the opening backlog is **0**. As a result, January's backlog is artificially low, because it builds from zero. Sub-periods (for example Q2) do have a non-zero opening backlog.

### 5. Closing backlog
- **Simplified lifecycle formula:** `opening backlog + received - resolved`.
- **Reconciliation:** this must equal the case-level count of cases outstanding at `period_end` (definition 3). The pipeline checks this (`q12_source_reconciliation`, check 5). Query `q03_backlog_over_time` also checks it for every month using two independent methods. The identity holds because every accepted case has `closed_date >= received_date`.

### 6. Average and median resolution time
- **Eligible cases:** cases resolved in the period (definition 2).
- **Formula:** mean and median of `closed_date - received_date` in calendar days.
- **Median:** the middle value of the sorted list. With an even count, it is the average of the two middle values. SQLite has no `MEDIAN()`, so the SQL ranks the values with `ROW_NUMBER()`.
- **Unavailable** when no cases were resolved.
- **Limitation:** cases still open are excluded, so these figures understate the time taken by the hardest cases (see definition 7).

### 7. Resolved within target (target attainment)
- **Numerator:** eligible resolved cases with `resolution_days <= target_days`. A case closed exactly on its target day **is** within target.
- **Denominator:** cases resolved in the period that have a valid target (a whole number > 0).
- **Rate:** numerator ÷ denominator. **Unavailable** when the denominator is 0.
- **Invalid or missing targets:** quarantined by rule DQ08 and blocked by a database `CHECK`, so the accepted data contains none. Both implementations still exclude them defensively, and the denominator is reported so the exclusion is visible.
- **Limitation (right-censoring):** late cases that are still open don't appear in the denominator. Months near the snapshot can therefore look better than they will once those cases close. Read December figures with this in mind.

### 8. Overdue outstanding cases
- **Formula:** cases outstanding at the snapshot (definition 3) where `snapshot_date - received_date > target_days`.
- Elapsed time **equal** to the target is not yet overdue.

### 9. Case volume by service or ward
- Definition 1, grouped by `service_code` or by `ward_code`. Every accepted case has a ward code verified against the ONS December 2025 reference.
- The ward summary lists all 32 wards (`LEFT JOIN`), so a ward with no cases would show 0 rather than disappear.

### 10. Monthly performance
- For each calendar month in the period: received (by `received_date`), resolved (by `closed_date`), backlog at month end (definition 3 with *d* = month end) and within target for cases resolved in that month (definition 7).
- A month with nothing resolved shows target attainment as unavailable.

### 11. Completeness of mandatory fields
- **Mandatory fields (10):** `case_id`, `received_date`, `service_category`, `case_type`, `ward_code`, `priority`, `case_status`, `intervention_type`, `outcome`, `target_days`.
- `closed_date` is **conditionally** mandatory, because it is required only when `case_status = Closed`. It is excluded from completeness and checked by rule DQ10.
- **Per-field formula:** non-blank values ÷ rows in the **raw** extract × 100. Whitespace-only counts as blank.
- **Overall:** total non-blank mandatory values ÷ (rows × 10) × 100.
- Measured on the raw extract **before** cleaning, because that shows the quality of the source.

## Reconciliation in practice

| Check | Where |
| --- | --- |
| Python vs SQL: overall, per service, per month, per ward, completeness numerator, denominator and percentage (182 comparisons) | `outputs/tables/kpi_reconciliation.csv` |
| Raw rows = accepted + quarantined + duplicates removed; every raw row accounted for once | `q12_source_reconciliation` |
| Opening + received − resolved = case-level outstanding | `q12` check 5, `q03` every month |
| Service, ward and month totals = overall total | `q12` checks 6–7, `tests/test_pipeline.py` |
| Excel formulas vs SQL (15 checks, headline KPIs and service, month and ward totals) | `excel/civicinsight_workbook.xlsx`, Reconciliation sheet. All MATCH when recalculated in Excel for Mac (16 Dec 2026, D29). |
| Power BI and QGIS totals | **Pending.** Power BI is deferred (B1). The QGIS join total is checked by hand in Phase 5. |
