# DAX measures (Phase 4: prepared, not yet executed)

**Status: written, not run.** These measures follow `docs/KPI_DEFINITIONS.md` and the model in
`MODEL_SPECIFICATION.md`, but they haven't been executed in Power BI, because no Windows PC is
available yet (B1). Treat them as a draft to be validated: each one must reproduce the SQL
figure listed in the last section before it's trusted. If one doesn't, fix the measure; don't
adjust the expectation.

**Revised 16 Dec 2026 after the Codex review (CX-05, CX-08).** Count measures now return 0
rather than blank, and the backlog roll-forward refuses a non-continuous date selection. Both
changes are still **unverified** until Power BI is available.

Create a table called `_Measures` to hold them (**Home > Enter data**, one dummy column, then
hide the column). Every measure below goes in that table.

## Parameters

```DAX
Snapshot Date = DATE ( 2025, 12, 31 )   -- must match snapshot_date in config/settings.json
```

## Volume

```DAX
Cases Received =
-- KPI 1. Uses the ACTIVE relationship on received_date_key.
-- COALESCE turns "no rows" into a real 0 (CX-05). Rates still use DIVIDE, which returns
-- blank (unavailable) only when the DENOMINATOR is 0.
COALESCE ( DISTINCTCOUNT ( fact_cases[case_id] ), 0 )

Cases Resolved =
-- KPI 2. Switches to the inactive closed_date relationship. The ISBLANK filter keeps
-- open cases out even when no date filter is applied (e.g. a grand total).
COALESCE (
    CALCULATE (
        DISTINCTCOUNT ( fact_cases[case_id] ),
        USERELATIONSHIP ( fact_cases[closed_date_key], dim_date[date_key] ),
        NOT ISBLANK ( fact_cases[closed_date] )
    ),
    0
)
```

## Point-in-time (snapshot) measures

```DAX
Outstanding at Period End =
-- KPI 3. Open at the last date in the current filter context, capped at the snapshot.
-- REMOVEFILTERS(dim_date) is essential: otherwise only cases RECEIVED in the period are tested.
VAR d = MIN ( MAX ( dim_date[full_date] ), [Snapshot Date] )
RETURN
    CALCULATE (
        DISTINCTCOUNT ( fact_cases[case_id] ),
        REMOVEFILTERS ( dim_date ),
        fact_cases[received_date] <= d,
        ISBLANK ( fact_cases[closed_date] ) || fact_cases[closed_date] > d
    )

Outstanding at Snapshot =
VAR s = [Snapshot Date]
RETURN
    CALCULATE (
        DISTINCTCOUNT ( fact_cases[case_id] ),
        REMOVEFILTERS ( dim_date ),
        fact_cases[received_date] <= s,
        ISBLANK ( fact_cases[closed_date] ) || fact_cases[closed_date] > s
    )

Overdue Outstanding at Snapshot =
-- KPI 8. Elapsed days strictly greater than the target. Equal to target is not overdue.
VAR s = [Snapshot Date]
RETURN
    CALCULATE (
        COUNTROWS (
            FILTER (
                fact_cases,
                fact_cases[received_date] <= s
                    && ( ISBLANK ( fact_cases[closed_date] ) || fact_cases[closed_date] > s )
                    && DATEDIFF ( fact_cases[received_date], s, DAY ) > fact_cases[target_days]
            )
        ),
        REMOVEFILTERS ( dim_date )
    ) + 0   -- show 0, not blank: a count of zero is a real zero

Opening Backlog =
-- KPI 4. Received before the first date in context and still open at its start.
VAR s = MIN ( dim_date[full_date] )
RETURN
    CALCULATE (
        DISTINCTCOUNT ( fact_cases[case_id] ),
        REMOVEFILTERS ( dim_date ),
        fact_cases[received_date] < s,
        ISBLANK ( fact_cases[closed_date] ) || fact_cases[closed_date] >= s
    ) + 0

Is Continuous Period =
-- TRUE when the selected dates have no gaps. Selecting January and March but not February
-- would leave February's movements out of the roll-forward (CX-08).
VAR first_day = MIN ( dim_date[full_date] )
VAR last_day = MAX ( dim_date[full_date] )
RETURN COUNTROWS ( dim_date ) = DATEDIFF ( first_day, last_day, DAY ) + 1

Closing Backlog (Roll-forward) =
-- KPI 5. Must equal [Outstanding at Period End] for any CONTINUOUS period ending on or before
-- the snapshot. Blank for a selection with gaps, because the identity doesn't hold there.
IF (
    [Is Continuous Period],
    [Opening Backlog] + [Cases Received] - [Cases Resolved]
)

Backlog Check =
IF (
    NOT [Is Continuous Period],
    "Select a continuous period",
    IF ( [Closing Backlog (Roll-forward)] = [Outstanding at Period End], "OK", "CHECK" )
)
```

## Resolution time and target attainment

```DAX
Mean Resolution Days =
-- KPI 6. Blank (unavailable) when nothing was resolved: AVERAGE of no rows is blank.
CALCULATE (
    AVERAGE ( fact_cases[resolution_days] ),
    USERELATIONSHIP ( fact_cases[closed_date_key], dim_date[date_key] ),
    NOT ISBLANK ( fact_cases[closed_date] )
)

Median Resolution Days =
CALCULATE (
    MEDIAN ( fact_cases[resolution_days] ),
    USERELATIONSHIP ( fact_cases[closed_date_key], dim_date[date_key] ),
    NOT ISBLANK ( fact_cases[closed_date] )
)

Resolved Within Target =
-- [Cases Resolved] already returns 0 for no rows, so a selection with resolved cases but none
-- within target shows a genuine 0%, not blank (CX-05).
CALCULATE ( [Cases Resolved], fact_cases[within_target] = 1 )

Resolved With Valid Target =
-- KPI 7 denominator. Accepted data has no invalid targets (DQ08), but the filter keeps the
-- definition explicit.
CALCULATE ( [Cases Resolved], fact_cases[target_days] > 0 )

Within Target Rate =
-- DIVIDE returns blank (unavailable), not 0, when the denominator is 0.
DIVIDE ( [Resolved Within Target], [Resolved With Valid Target] )
```

## Data quality (disconnected tables)

```DAX
Raw Rows        = CALCULATE ( SUM ( etl_stage_counts[records] ), etl_stage_counts[stage] = "raw_rows" )
Accepted Rows   = CALCULATE ( SUM ( etl_stage_counts[records] ), etl_stage_counts[stage] = "accepted" )
Quarantined Rows = CALCULATE ( SUM ( etl_stage_counts[records] ), etl_stage_counts[stage] = "quarantined" )
Duplicates Removed = CALCULATE ( SUM ( etl_stage_counts[records] ), etl_stage_counts[stage] = "exact_duplicates_removed" )

Records Reconcile =
IF ( [Raw Rows] = [Accepted Rows] + [Quarantined Rows] + [Duplicates Removed], "PASS", "FAIL" )

Rule Failures = COUNTROWS ( dq_rule_failures ) + 0

Overall Completeness =
-- KPI 11. Ratio of totals, not an average of the per-field percentages.
DIVIDE ( SUM ( field_completeness[populated] ), SUM ( field_completeness[total_rows] ) )
```

## Validation targets

With no slicers applied, the measures must match these pipeline outputs (seed 20251231):

| Measure | Expected | Source |
| --- | --- | --- |
| Cases Received | 5,000 | `rpt_kpi_summary.csv` `received` |
| Cases Resolved | 4,759 | `resolved` |
| Outstanding at Snapshot | 241 | `outstanding_at_snapshot` |
| Overdue Outstanding at Snapshot | 51 | `overdue_outstanding_at_snapshot` |
| Mean Resolution Days | 12.55 | `avg_resolution_days` |
| Median Resolution Days | 7 | `median_resolution_days` |
| Within Target Rate | 77.3% (3,677 / 4,759) | `within_target_*` |
| Opening Backlog | 0 | `opening_backlog` |
| Closing Backlog (Roll-forward) | 241 | `closing_backlog_calculated` |
| Accepted / Quarantined / Duplicates / Raw | 5,000 / 67 / 15 / 5,082 | `rpt_etl_stage_counts.csv` |
| Overall Completeness | 99.98% | `rpt_field_completeness.csv` |

Then check **by month** with a table of `dim_date[month_label]` against
`rpt_monthly_summary.csv`. January must show Received 398 and Resolved 240. The backlog at the
end of January must be 158. If Resolved shows 398 for January, the `USERELATIONSHIP` isn't
working. Also check **by service** against `rpt_service_kpis.csv`.

**Edge cases from the Codex review (check these too):**
- **Zero, not blank (CX-05).** Filter to Environmental Crime and the single day 19 August 2025.
  It has 4 resolved cases and none within target, so Within Target Rate must show **0%**, not
  blank. Then pick a day with no resolutions: the rate must be **blank** (unavailable).
- **Continuous periods (CX-08).** Select January to March as one range: Closing Backlog
  (Roll-forward) must equal Outstanding at Period End (188) and Backlog Check must say OK.
  Then select January and March only: Backlog Check must say *Select a continuous period*.
  Without that guard, the roll-forward would give 189, not 188.
