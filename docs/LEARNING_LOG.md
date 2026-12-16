# Learning log

This log keeps separate **what Claude explained or demonstrated** and **what Elvis personally
did**. Claude never fills in the "Elvis" columns. Only Elvis records his own work and
self-assessment.

## Summary

| Area | Concepts explained (Claude) | Demonstrated by AI implementation | Tasks performed by Elvis | Elvis can reproduce independently? | Remaining practice |
| --- | --- | --- | --- | --- | --- |
| Synthetic data & reproducibility | Seeds, determinism, why defects are injected deliberately | `src/generate_data.py` | | | P1-4 |
| ETL: clean / validate / quarantine | Standardise vs quarantine, lineage (`source_row`), exact vs conflicting duplicates | `src/clean_data.py`, `src/validate_data.py` | | | P1-2, P1-3 |
| Data quality metrics | Completeness, rule catalogue, reconciliation | `reports/data_quality_report.md` | | | P1-3, E5 |
| Relational design | Star schema, grain, PK/FK, CHECK constraints, indexes | `sql/schema.sql` | | | P2-3 |
| SQL analysis | JOINs, HAVING, CASE, CTEs, window functions, NULL handling | `sql/analysis_queries.sql` | | | E1–E5 |
| KPI definition & reconciliation | Received vs resolved dates, snapshot logic, unavailable vs zero, right-censoring | `docs/KPI_DEFINITIONS.md`, `src/metrics.py` | | | P2-3, P2-4 |
| Testing | Independent fixtures vs comparing two implementations | `tests/` | | | P1-4 |
| Excel reporting | Structured references, named parameters, COUNTIFS/SUMIFS/AVERAGEIFS, SUMPRODUCT, formula vs fixed value, reconciliation sheet | `excel/civicinsight_workbook.xlsx` (`src/build_workbook.py`) | | | P3-1 to P3-6 |
| Power BI / QGIS | — | — | | | Phase 4 deferred; Phase 5 |

Plain-language explanations of the Phase 0–2 concepts (ETL, quarantine, keys, star schema,
joins, KPIs, backlog reconciliation, why SQLite, role relevance) are in
`docs/CONCEPTS_EXPLAINED.md`. Reading them does not count as completing anything.

## Phase 1: Data engineering foundation

**What and why.** The pipeline turns a messy system extract into trusted, analysable data, and
records every decision it makes along the way. Analysts in regulatory services spend much of
their time doing exactly this with case-management extracts, whether from Arcus-type or
Verint-type systems.

**Relevance to the role.** The vacancy asks for "accurate, high-quality data and compliance with
reporting specifications". Validation, quarantine and reconciliation are how you demonstrate
that accuracy.

**What you must understand (you should be able to explain each without notes):**
1. Why the raw file is never edited, and how `source_row` lets you trace any number back to it.
2. The difference between a *safe correction* (whitespace, letter case), a *removed duplicate* (identical row) and a *quarantine* (anything where you'd have to guess).
3. Why conflicting duplicates quarantine *both* copies.
4. Why `resolution_days` and `within_target` are *derived from dates*, never stored independently.
5. Why the tests compare against a hand-calculated fixture and an independent defect manifest, not just "Python agrees with SQL".

**Interview explanation (about 30 seconds).** "I treated the extract as read-only and gave every
row a source reference. Formatting issues that couldn't change meaning were corrected and
logged. Exact duplicates were removed. Anything else that failed one of thirteen validation rules
was quarantined with its reasons, not deleted or guessed. Every run reconciles: raw rows equal
accepted plus quarantined plus duplicates removed."

## Phase 2: SQLite and SQL

**What and why.** A star schema (one fact table of cases with date, service and ward dimensions)
is the standard shape for BI tools such as Power BI. SQLite gives a real relational database
with zero cost and zero setup.

**What you must understand:**
1. Grain: one row in `fact_cases` = one case. Every count starts from that.
2. Why a case has *two* date relationships (received and closed), and which date each KPI uses.
3. Outstanding at a date uses the dates, not `case_status`. Why? (KPI_DEFINITIONS §3.)
4. `LEFT JOIN` + `COALESCE` keeps wards with no cases. `INNER JOIN` would drop them.
5. `WHERE` filters rows, `HAVING` filters groups.
6. `NULLIF(x, 0)` prevents divide-by-zero and returns "unavailable" rather than a false 0.
7. Window functions (`LAG`, `RANK`, `SUM() OVER`) calculate across rows without collapsing them.
8. The difference between an *association* (q09) and a *cause*.

**Interview explanation (about 30 seconds).** "I designed a star schema in SQLite with enforced
foreign keys and check constraints, so the database itself rejects an unknown ward or a closure
before receipt. KPIs are defined in writing first, then calculated separately in Python and
SQL. The pipeline fails if any of 160 comparisons disagree, and both are tested against a
fixture I can calculate by hand."

## Phase 3: Excel

**What and why.** Most council performance reporting still lands in Excel. Building KPIs as
formulas over a structured table, rather than typing numbers in, makes a workbook auditable:
anyone can click a cell and see how the figure was produced.

**Relevance to the role.** The vacancy asks for reporting that complies with specifications and
for accurate, high-quality data. A reconciliation sheet that proves the spreadsheet agrees with
the source system is the kind of control a performance analyst is expected to build.

**What you must understand:**
1. A structured reference (`tblCases[received_date]`) and why it is safer than `C2:C5001`.
2. Why Received uses `received_date` and Resolved uses `closed_date`, in Excel just as in SQL.
3. How the named parameters (`PeriodStart`, `PeriodEnd`, `Snapshot`) let one workbook report any period.
4. Why the overdue count needs `SUMPRODUCT`: `COUNTIFS` can't compare two columns on the same row.
5. Why a mean is `SUMIFS ÷ COUNTIFS` over the eligible cases, not an average of service averages.
6. What a PivotTable is good for (fast exploration) and why the controlled KPI definitions live in formulas and SQL instead.
7. The difference between a grey fixed value and a white formula, and why the Reconciliation sheet compares them.

**Interview explanation.** Write your own in the learning-log table below after P3-6 (see the
prompt at the end of `excel/BUILD_GUIDE.md`).

## Elvis's entries

*(Add dated entries here as you complete exercises: what you did, what went wrong, what you
learned, and whether you could now do it without help.)*

| Date | Exercise | What I did | Mistakes / what I learned | Confidence (1–5) |
| --- | --- | --- | --- | --- |
| | | | | |
