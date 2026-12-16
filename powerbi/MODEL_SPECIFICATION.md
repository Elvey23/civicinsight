# Power BI model specification (Phase 4: prepared, build deferred)

**Status: DEFERRED.** Power BI Desktop has no macOS version, and Elvis doesn't have a Windows PC
at the moment (16 Dec 2026, blocker B1). This specification, `DAX_MEASURES.md` and
`BUILD_GUIDE.md` were written so the build can start as soon as one is available.
**None of it has been run in Power BI.** No PBIX file, report page or screenshot exists.

All data is synthetic.

## 1. Design before visuals

The model is the star schema already built in SQLite (`sql/schema.sql`) and exported as CSV by
the pipeline. Power BI imports the CSVs. It never connects to anything real.

```text
                 dim_date (365 rows, one per day of 2025)
                 ▲ 1                    ▲ 1
   active        │                      │  inactive (USERELATIONSHIP)
   received_date_key                    closed_date_key
                 │ *                    │ *
dim_service 1 ──► fact_cases (5,000 rows, one per case) ◄── 1 dim_ward
(service_code)                                            (ward_code)

Disconnected data-quality tables: etl_stage_counts, dq_rule_catalogue,
dq_rule_failures, dq_quarantine_detail, field_completeness
```

**Grain:** one row of `fact_cases` = one accepted case. Every measure starts from that.

## 2. Tables to import

All paths are relative to the repository. Use **Get data > Text/CSV** for each one.

| Table | File | Purpose |
| --- | --- | --- |
| `fact_cases` | `data/processed/model/fact_cases.csv` | Fact table |
| `dim_date` | `data/processed/model/dim_date.csv` | Date dimension |
| `dim_service` | `data/processed/model/dim_service.csv` | Service names |
| `dim_ward` | `data/processed/model/dim_ward.csv` | Official ONS ward codes and names |
| `etl_stage_counts` | `data/processed/model/etl_stage_counts.csv` | Accepted, quarantined and duplicate counts |
| `dq_rule_catalogue` | `data/processed/model/dq_rule_catalogue.csv` | The 11 validation rules |
| `dq_rule_failures` | `data/processed/model/dq_rule_failures.csv` | One row per rule failure |
| `dq_quarantine_detail` | `data/processed/model/dq_quarantine_detail.csv` | Quarantined rows with their primary rule |
| `field_completeness` | `outputs/tables/rpt_field_completeness.csv` | Raw-extract completeness by field |

## 3. Power Query data types (set these explicitly; don't trust auto-detection)

| Table | Column | Type | Note |
| --- | --- | --- | --- |
| fact_cases | `case_id`, `service_code`, `case_type`, `ward_code`, `priority`, `case_status`, `intervention_type`, `outcome` | Text | |
| fact_cases | `source_row`, `target_days` | Whole number | |
| fact_cases | `received_date_key` | Whole number | Never blank |
| fact_cases | `closed_date_key` | Whole number | **Blank for the 241 open cases.** Must stay null, not 0 |
| fact_cases | `received_date`, `closed_date` | Date | `closed_date` blank while open |
| fact_cases | `resolution_days`, `within_target` | Whole number | Blank while open |
| dim_date | `date_key`, `year`, `quarter`, `month_number`, `iso_week`, `day_of_week`, `is_weekend` | Whole number | |
| dim_date | `full_date`, `month_start`, `month_end` | Date | |
| dim_ward | `ward_code`, `ward_name` | Text | `bng_easting`, `bng_northing` whole number; `latitude`, `longitude` decimal |
| field_completeness | `populated`, `total_rows` | Whole number | `completeness_pct` decimal |

Remove the row `ALL MANDATORY FIELDS` from `field_completeness` in Power Query, and recalculate
the overall figure as a measure, so the visual doesn't double-count.

## 4. Relationships

| From (many) | To (one) | Cardinality | Cross-filter | Active |
| --- | --- | --- | --- | --- |
| `fact_cases[received_date_key]` | `dim_date[date_key]` | Many-to-one | Single | **Yes** |
| `fact_cases[closed_date_key]` | `dim_date[date_key]` | Many-to-one | Single | **No** (used by `USERELATIONSHIP` in resolved measures) |
| `fact_cases[service_code]` | `dim_service[service_code]` | Many-to-one | Single | Yes |
| `fact_cases[ward_code]` | `dim_ward[ward_code]` | Many-to-one | Single | Yes |

Power BI may auto-create relationships on load. Delete any it guesses and create exactly these.
The data-quality tables have no relationships. They describe the extract, not cases in a date
range, so a date slicer must not filter them. Say so in a note on page 4.

**Mark `dim_date` as a date table** (Table tools > Mark as date table, column `full_date`).
Turn off **Auto date/time** (File > Options > Current file > Data load), so Power BI doesn't
create hidden date tables.

## 5. Why two date relationships

A case is received on one date and closed on another. *Received* must be counted by
`received_date`, and *resolved* by `closed_date` (KPI_DEFINITIONS §1–2). A model can only have
one active relationship between two tables, so received uses the active one and resolved
switches to the inactive one inside its measure with `USERELATIONSHIP`. This lets one month
slicer show "received in March" and "resolved in March" side by side correctly. A case
received in March and closed in April appears in March's received and April's resolved.

## 6. Snapshot logic

Outstanding and overdue are **point-in-time** measures. They ask whether a case was open at a
date, using the dates rather than `case_status` (KPI_DEFINITIONS §3). They remove the date
filter and then test `received_date <= d` and (`closed_date` blank or `> d`), where `d` is the
last date in the current filter context, capped at the snapshot (31 Dec 2025). The snapshot is
a measure, `[Snapshot Date]`, that must match `snapshot_date` in `config/settings.json`.

## 7. Concepts to be able to explain

| Concept | One-line explanation |
| --- | --- |
| Power Query | The step-by-step, repeatable data preparation layer (types, filters, renames) applied every time you refresh |
| Fact vs dimension | Facts are events you count (cases); dimensions describe them (date, service, ward) and are what you slice by |
| Cardinality | How many rows on each side match: here, many cases to one date, service or ward |
| Filter direction | Filters flow from the one side (dimension) to the many side (fact). Single direction avoids ambiguous paths |
| Filter context | The set of filters (slicers, rows of a visual, page filters) a measure is evaluated in. The same measure gives different numbers in different cells |
| Measure vs calculated column | A measure is calculated at query time in the current filter context (KPIs). A calculated column is calculated once per row at refresh (row attributes). KPIs here are all measures |
| Date table | A complete, continuous calendar marked as the date table, so time intelligence and month axes behave |
| `CALCULATE` | Evaluates an expression in a modified filter context. It is how every snapshot and resolved measure works |

## 8. Validation (acceptance in spec §16)

When the report is built, a table visual with no slicers must reproduce the SQL results:

| Check | Expected source |
| --- | --- |
| Headline KPIs (received, resolved, outstanding, overdue, mean and median resolution, within target) | `outputs/tables/rpt_kpi_summary.csv` |
| By service | `outputs/tables/rpt_service_kpis.csv` |
| By month (received, resolved, backlog at month end, within target %) | `outputs/tables/rpt_monthly_summary.csv` |
| By ward | `outputs/tables/rpt_ward_summary.csv` |
| Data quality counts | `outputs/tables/rpt_etl_stage_counts.csv`, `rpt_data_quality_rules.csv` |

Record each comparison (expected, Power BI, match) in `powerbi/VALIDATION.md` when it's done,
with real screenshots in `outputs/visuals/`. Don't create either file before the work happens.
