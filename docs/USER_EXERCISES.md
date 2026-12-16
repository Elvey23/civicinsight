# Candidate exercises (mandatory hands-on work)

These are **your** tasks. Claude does not complete them or mark them done. When you finish one,
change its status, note the date and record what you did in `docs/LEARNING_LOG.md`. If you get
stuck, ask Claude to explain or to check your work. It should point out the mistake, not
silently rewrite your answer.

Each session is 30–90 minutes. Do them in order.

| ID | Task | Phase | Time | Status |
| --- | --- | --- | --- | --- |
| P1-1 | Run the pipeline and tests yourself | 1 | 15 min | Not started |
| P1-2 | Trace one record through the ETL | 1 | 30 min | Not started |
| P1-3 | Investigate three quarantined records | 1 | 30 min | Not started |
| P1-4 | Predict-then-test: change the seed | 1 | 15 min | Not started |
| P2-1 | SQL exercises E1–E3 | 2 | 60 min | Not started |
| P2-2 | SQL exercises E4–E5 (stretch + data quality) | 2 | 45 min | Not started |
| P2-3 | Explain the backlog reconciliation in your own words | 2 | 20 min | Not started |
| P2-4 | Interpret the investigation flags | 2 | 30 min | Not started |
| P3-1 | Excel: explore the workbook and predict a period change | 3 | 10 min | Not started |
| P3-2 | Excel: XLOOKUP service and ward names | 3 | 20 min | Not started |
| P3-3 | Excel: PivotTables, PivotChart, pivot reconciliation | 3 | 30 min | Not started |
| P3-4 | Excel: your own COUNTIFS / SUMIFS by priority | 3 | 20 min | Not started |
| P3-5 | Excel: date calculations (days open, overdue flag) | 3 | 15 min | Not started |
| P3-6 | Excel: conditional formatting, filtering, sorting | 3 | 15 min | Not started |
| P4 | Power BI | 4 | — | **Deferred** (no Windows PC yet; see PROJECT_STATUS B1) |
| P5–P6 | QGIS map, management report | 5–6 | — | Guides follow in later phases |

---

## Session 1 (about 45 minutes): P1-1 and P1-2. **This is your first practical task.**

### P1-1: Run it yourself (15 min)

Open Terminal and run:

```bash
cd ~/Projects/civicinsight
source .venv/bin/activate          # the prompt shows (.venv)
python -m src.run_pipeline         # generates, cleans, builds, queries, exports, tests
```

Write down:
1. How many raw rows, quarantined, duplicates removed and accepted?
2. Do raw = accepted + quarantined + duplicates? Show the sum.
3. How many tests passed?

### P1-2: Trace one record through the ETL (30 min)

Follow case **`CI25-000131`** (raw row 131) from extract to database.

1. Raw: `sed -n '132p' data/raw/cases_raw.csv` prints line 132, which is data row 131 because line 1 is the header. Look closely at `ward_code`. What's unusual?
2. Correction: find the row for `source_row` 131 in `data/processed/dq_corrections.csv`. What was changed, and why is that a *safe* correction?
3. Open `src/clean_data.py` and find the line that made the change.
4. Database:
   ```bash
   sqlite3 -header -column data/processed/civicinsight.sqlite \
     "SELECT * FROM fact_cases WHERE case_id = 'CI25-000131';"
   ```
   Check `resolution_days` by hand from the two dates. Is `within_target` right for a target of 5?
5. In 3–4 sentences, explain the journey from raw extract to fact table as you would to a
   non-technical manager. Put it in the learning log.

### P1-3: Investigate three quarantined records (30 min)

Open `data/processed/cases_quarantine.csv` in Excel (or `data/processed/model/dq_quarantine_detail.csv`).

1. Filter `primary_rule_id` to **DQ02**. Look at `CI25-001845`. Why were *both* copies rejected rather than one kept?
2. Pick one **DQ09** record and one **DQ10** record. For each, write: what is wrong, which rule caught it, and what you would ask the source-system owner to fix.
3. Rule **DQ07** has zero failures in the main dataset. Is that a problem with the rule? (Hint: look at `tests/fixtures/validation_fixture_raw.csv` and `tests/test_validation.py`.)

### P1-4: Predict, then test (15 min)

Before running anything, predict what happens to the number of accepted cases and to the test
results if you change the seed:

```bash
python -m src.run_pipeline --seed 123 --skip-tests
python -m pytest -q
python -m src.run_pipeline          # put the standard data back (seed 20251231)
```

Were you right? Why do the tests still pass when the numbers change?

---

## Session 2 (about 60 minutes): P2-1

Follow `sql/exercises/EXERCISES.md`, exercises **E1–E3**. Check each answer with
`python -m src.check_exercise e1 sql/exercises/my_answers/e1.sql`.
**Don't open `sql/exercises/solutions/` until the checker says MATCH, or you have made three
genuine attempts.**

## Session 3 (about 45 minutes): P2-2

Exercises **E4** (window function) and **E5** (data-quality investigation, with the written
explanation in the learning log).

## Session 4 (about 50 minutes): P2-3 and P2-4

### P2-3: Backlog reconciliation

Open `outputs/tables/q03_backlog_over_time.csv` and the query `q03_backlog_over_time` in
`sql/analysis_queries.sql`.
1. Explain the *flow method* and the *case method* in your own words.
2. Why must they agree? Name a data problem that would make them disagree. (Think about rule DQ09.)
3. Why is January's backlog lower than other months? (See D13 in `docs/DECISION_LOG.md`.)

### P2-4: Interpret the investigation flags

Open `outputs/tables/q11_service_months_requiring_investigation.csv`.
1. Seven service/months are flagged. Which ones match patterns that were *configured* in the
   simulation? (See D14 in the decision log and `monthly_on_time_override` in `config/settings.json`.)
2. Neighbourhood Compliance in April and Trading Standards in July are also flagged, but no
   pattern was configured for them. What does that tell you about flags based on small monthly
   samples? (Trading Standards July has only 27 resolved cases.)
3. Housing's configured pressure applies to cases **received** in Oct–Dec, but the flags appear
   in **closure** months Nov–Dec. Why the shift?
4. Write two sentences you would put in a management report about these flags. Separate
   *observation* from *hypothesis*.

---

## Sessions 5 and 6 (Excel): P3-1 to P3-6

The full steps are in **`excel/BUILD_GUIDE.md`**. Work in your own copy,
`excel/civicinsight_workbook_elvis.xlsx`, because the pipeline rebuilds the generated workbook
on every run.
