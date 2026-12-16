# Interview and assessment preparation

**Status:** DRAFT by Claude. Personalise it in your own words before you use it. Anything you
can't explain without notes, leave out. Only say you did what `docs/LEARNING_LOG.md` shows you did.

Always describe CivicInsight as an **independent, synthetic portfolio project**. It is not
commissioned by or affiliated with Manchester City Council or the NHS, and its figures say
nothing about real services. The simulated return is not statutory reporting experience.

## 30-second pitch (draft)

> "CivicInsight is an independent portfolio project I built to practise regulatory performance
> analysis. It simulates a year of casework across seven enforcement services, including
> deliberately bad records. A Python pipeline validates the extract and quarantines what can't be
> trusted. It then loads a SQLite star schema, and KPIs are calculated in both SQL and Python
> and reconciled against each other. The outputs feed an Excel workbook and a QGIS ward map.
> The data is synthetic, so the point is the method: accurate, traceable reporting."

*Edit before use:* add what **you** did (for example "I wrote the SQL analysis for…", "I built
the ward map…") once it is true. Power BI is deferred, so don't mention it as done.

## Two-minute technical explanation (outline)

Speak to each point in a sentence or two. The source is in brackets.

1. **Problem:** managers need trusted figures on demand, backlog and timeliness (`README.md`).
2. **Architecture:** extract, then validate and quarantine, then the star schema, then SQL KPIs, then exports (`docs/CONCEPTS_EXPLAINED.md` §1).
3. **Why SQLite:** free, reproducible, real constraints. The trade-off is that it is single-user (CONCEPTS §9).
4. **Data quality:** 11 rules; correct, remove or quarantine; 5,082 = 5,000 + 67 + 15 (CONCEPTS §2).
5. **KPIs:** defined first; received date vs closed date; unavailable rather than zero; outstanding at the snapshot (`docs/KPI_DEFINITIONS.md`).
6. **Reconciliation:** Python vs SQL (160 checks); backlog flow vs case method; the Reconciliation sheet in the Excel workbook.
7. **GIS:** official ONS December 2025 ward codes; counts are raw and not risk (`gis/GEOGRAPHY_SOURCES.md`).
8. **Findings and recommendations:** your management report. Separate observation from hypothesis.
9. **Limitations and production improvements:** synthetic data, right-censoring, no population adjustment. In production: a server database, scheduled refresh, Power BI Service.
10. **Your contribution:** honestly, from the learning log.

## Practice questions

Answer aloud without notes, then check the pointer.

| # | Question | Where to check |
| --- | --- | --- |
| 1 | What is the difference between cases resolved in a period and the closing backlog? | KPI_DEFINITIONS §2, §5 |
| 2 | Why can't you use `case_status` to count cases outstanding on 30 June? | KPI_DEFINITIONS §3 |
| 3 | A month shows 0% within target. What would you check first? | KPI_DEFINITIONS conventions (unavailable vs zero) |
| 4 | Why might December's target attainment look better than it really is? | KPI_DEFINITIONS §7 |
| 5 | A ward has three times the cases of another. Does it have worse compliance? | KPI_DEFINITIONS §9, E6 |
| 6 | Cases given advice more often reach compliance. Does advice work better than enforcement? | E7, LEARNING_LOG Phase 2 point 8 |
| 7 | Two records share a case ID but differ. What do you do, and why? | CONCEPTS §2, rule DQ02 |
| 8 | How would you prove your report's totals are correct? | KPI_DEFINITIONS "Reconciliation in practice" |
| 9 | Explain a LEFT JOIN to a non-technical manager. | CONCEPTS §6 |
| 10 | A manager wants the dashboard to show "the worst-performing wards". How do you respond? | E6 caveat, spec §13 |
| 11 | Tell me about a time you found a data-quality problem. *(Use a real NHS admin example, without patient details.)* | Your own experience |
| 12 | How do you handle two managers asking for different urgent reports? | Your own experience |

## Preparing for a 90-minute data analysis assessment

The council's actual assessment content is not known, so don't rely on guessing it. Practise
the general skills a timed analysis task usually tests:

1. **Timed run (90 min):** take a copy of the raw extract `data/raw/cases_raw.csv`. Without opening this project's outputs, produce three
   KPIs, one chart, one data-quality note and a half-page summary in Excel. Compare your
   results with `outputs/tables/` afterwards and log the differences.
2. **Habits to rehearse:** read the brief twice; state your definitions; check row counts
   before and after every filter; reconcile totals; label assumptions; leave 15 minutes to
   write up.
3. **Excel under time pressure:** PivotTables, COUNTIFS/SUMIFS, XLOOKUP and a clean chart
   (`excel/BUILD_GUIDE.md`).

## CV project description

Not drafted yet. Spec §25 says to draft it only after genuine completion is verified.
