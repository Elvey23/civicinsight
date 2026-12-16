# Concepts explained (Phases 0–2)

Plain-language explanations of the ideas behind the Phase 1–2 build, using this project's own
files and numbers. These are explanations written by Claude. Reading them is not the same as
being able to do the work: the exercises in `docs/USER_EXERCISES.md` are where you prove that.
Where an exercise asks you to work something out, this page stops short and points you to it.

All figures are **synthetic** and describe the simulation only.

---

## 1. ETL architecture

**ETL = Extract, Transform, Load.** You take data out of a source system, make it trustworthy,
and put it somewhere designed for analysis.

| Step | In this project | File |
| --- | --- | --- |
| Extract | A simulated case-management export: 5,082 rows, deliberately including bad records | `src/generate_data.py` → `data/raw/cases_raw.csv` |
| Transform | Tidy formatting, remove exact duplicates, check 13 rules, quarantine failures, derive resolution days | `src/clean_data.py`, `src/validate_data.py` |
| Load | Write accepted cases into a SQLite star schema | `src/build_database.py` |
| (then) Analyse and export | Run the SQL, compare it with Python, write CSVs for Excel, Power BI and QGIS | `src/export_data.py`, `src/metrics.py` |

`src/run_pipeline.py` runs these in order. Each step does one job, so when a number looks wrong
you know which file to open.

**Key rule:** the raw extract is never edited. Every later row keeps a `source_row` number that
points back to the raw line it came from. This is *lineage*, and it means any figure in a report
can be traced to its source.

## 2. Data validation and quarantine

**Validation** means checking every record against written rules (the 13 rules are listed in
`dq_rule_catalogue`, for example DQ06 "ward code not in the official ONS list"). Each record
then gets one of three treatments:

1. **Corrected** (25 rows): only changes that cannot alter meaning, such as `" housing "` →
   `Housing` when that exact value is on the allowed list. Every correction is logged in
   `dq_corrections.csv`.
2. **Removed** (15 rows): exact duplicates, identical in every field. Keeping one copy loses
   nothing.
3. **Quarantined** (67 rows): anything that would need a *guess*, such as a closure before
   receipt or an unknown ward. The rows are set aside with every rule they failed, not deleted
   and not "fixed".

**Why quarantine rather than fix or delete?** Fixing means inventing data. Deleting silently
hides a problem in the source system. Quarantine keeps the totals honest
(5,082 = 5,000 accepted + 67 quarantined + 15 removed) and gives the source-system owner a
list to correct.

**How we know it works:** the generator writes a separate *defect manifest* listing exactly
which rows were broken deliberately. The tests check that the quarantine holds those rows and
no others. That check is independent of the validation code itself.

## 3. Relational database design

A relational database stores data in **tables** with fixed columns and typed values, and
links tables through shared keys. The goal is that each fact is stored **once**. For example,
the service name "Housing Compliance and Enforcement" lives in one row of `dim_service`, not
5,000 times in the case table. Change it once and every report agrees.

The database can also **enforce rules**. `sql/schema.sql` contains `CHECK` constraints, so
SQLite itself refuses a row where `closed_date` is before `received_date`, or where the status
is `Closed` but there is no closure date. The test `test_database_rejects_invalid_rows` proves
this with eight bad rows.

## 4. Primary and foreign keys

- A **primary key (PK)** uniquely identifies one row in a table. `case_id` is the PK of
  `fact_cases`, so two rows cannot share an ID. `ward_code` is the PK of `dim_ward`.
- A **foreign key (FK)** is a column that must match a PK in another table.
  `fact_cases.ward_code REFERENCES dim_ward(ward_code)` means a case cannot point to a ward
  that doesn't exist.
- **Referential integrity** is the guarantee that every FK points at something real. SQLite
  only enforces this when `PRAGMA foreign_keys = ON` is set, which `build_database.py` does on
  every connection. A common SQLite trap is that the setting is **off by default**.

## 5. Fact and dimension tables (the star schema)

- The **fact table** holds the events you count and measure. `fact_cases` has one row per case.
  That is its **grain**, and every KPI starts by counting rows at that grain.
- **Dimension tables** hold descriptions you group and filter by: `dim_service` (7 services),
  `dim_ward` (32 official Manchester wards), and `dim_date` (one row per calendar day, with
  month, quarter and weekday already worked out).
- Drawn out, the fact table sits in the middle with dimensions around it, hence "star". The
  diagram is in `docs/DATA_DICTIONARY.md` §4.
- A case has **two** dates, so `dim_date` is joined twice: once on `received_date_key` and once
  on `closed_date_key`. Power BI calls this a *role-playing* dimension. You will meet it again
  in Phase 4.

Power BI and Excel's Data Model are built around this exact shape, which is why it was chosen.

## 6. SQL joins and aggregations

**Joins** combine tables using a key.

- `INNER JOIN` keeps only rows that match on both sides.
- `LEFT JOIN` keeps **every** row from the left table, and fills the right side with `NULL`
  where there is no match.

```sql
-- Every ward, even one with no cases, with its case count
SELECT w.ward_name, COUNT(f.case_id) AS cases_received
FROM dim_ward AS w
LEFT JOIN fact_cases AS f ON f.ward_code = w.ward_code
GROUP BY w.ward_name;
```

`COUNT(f.case_id)` counts only non-NULL values, so a ward with no cases shows 0 rather than 1.
With an `INNER JOIN` that ward would disappear from the report altogether, which is a quiet way
to mislead.

**Aggregations** collapse many rows into one per group: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`
with `GROUP BY`. `WHERE` filters rows *before* grouping, and `HAVING` filters groups *after*.
Exercises E1–E3 practise each of these. Work them out there rather than copying from here.

## 7. KPI calculations

A KPI is only useful if everyone calculates it the same way, so each one is **defined in
writing first** (`docs/KPI_DEFINITIONS.md`): meaning, formula, which date it uses, and what is
excluded. The three things that most often go wrong:

1. **Using the wrong date.** "Received in March" uses `received_date`, and "resolved in March"
   uses `closed_date`. A case received in March and closed in April counts as resolved in April.
2. **Dividing by zero.** If nothing was resolved in a period, target attainment is
   *unavailable*, not 0%. 0% would claim every case was late. The SQL uses `NULLIF(x, 0)` and
   Python checks the denominator first.
3. **Events after the snapshot.** The extract was taken on 31 Dec 2025, so nothing after that is
   known. A case closed *after* a given date still counts as outstanding *at* that date. That is
   why "outstanding" is calculated from the dates, not from `case_status`.

**Independent checking:** the KPIs are calculated twice, once in Python (`src/metrics.py`) and
once in SQL (`sql/reporting_queries.sql`), and the pipeline fails if any of the 182 comparisons
disagree. Agreement alone could hide a shared mistake, so both are also tested against ten
fixture cases whose answers were worked out by hand (`tests/test_metrics.py`).

## 8. Backlog reconciliation

The **backlog** is the number of cases still open at a point in time. It can be calculated in
two independent ways:

- **Flow method:** opening backlog + cases received − cases resolved.
- **Case method:** look at every case and count those received on or before the date and not
  closed by it.

This is the same idea as a bank reconciliation: the running balance must match the statement.
When the two methods agree, you have evidence that no cases were lost, double-counted or given
impossible dates. In this run they agree for every month, and at year end both give 241.

*Why* they must agree, what kind of data problem would break the agreement, and why January
looks low are for you to explain in exercise **P2-3**.

## 9. Why SQLite was selected

| Need | SQLite |
| --- | --- |
| £0 budget, no installs or admin rights | Built into Python (`import sqlite3`). Nothing to install or license. |
| Reproducible | The whole database is one file, rebuilt from scratch on every run in under 2 seconds |
| Real relational features | Primary and foreign keys, `CHECK` constraints, indexes, CTEs, window functions |
| Portable | The same file works on macOS and Windows, and the CSV exports feed Excel, Power BI and QGIS |

**Honest trade-offs:** SQLite is a single-user file, not a server, with no user permissions and
limited date types (dates are stored as `YYYY-MM-DD` text). A council would normally use SQL
Server or a similar server database. The SQL you write here (joins, grouping, CTEs, window
functions) carries over almost unchanged. The main differences are the date functions
(`julianday()` here, `DATEDIFF()` in SQL Server) and the median. Neither database has a
`MEDIAN()` function: SQLite needs the `ROW_NUMBER()` approach used here, and SQL Server has
`PERCENTILE_CONT(0.5)`. In an interview, say exactly that.

## 10. How this relates to the Regulatory Performance Analyst role

The vacancy (MCC ref 8664) asks for Excel, SQL, GIS and Power BI, accurate high-quality data,
compliance with reporting specifications, and analysis that supports decisions. Phases 0–2
give you material to talk about:

| Role requirement | What you can point to (once you have done the exercises) |
| --- | --- |
| Extracting and analysing complex performance data | The ETL and the 13 analytical queries |
| Data quality and reporting compliance | 11 written rules, quarantine, the completeness KPI, the data quality report |
| Accurate, consistent reporting | Written KPI definitions, Python vs SQL reconciliation, the backlog identity |
| Identifying services needing investigation | `q11` flags, read with care about small samples and configured patterns (P2-4) |
| SQL | The star schema and your own E1–E5 answers |

**What this does not give you:** experience of real regulatory data, real case-management
systems or statutory returns. The simulated return is explicitly labelled as not statutory.
Describe the project as an independent, synthetic portfolio project. The data reveals nothing
about real Manchester services. It is evidence that you understand the methods, not of
professional regulatory reporting.

**Who did what:** the code was written by AI (Claude). Your contribution is whatever you
complete and record in `docs/LEARNING_LOG.md`. Be ready to explain any file you mention, which
is the purpose of the exercises.
