# SQL exercises for the candidate

**Do these yourself.** The solutions are in `solutions/solutions.sql`. Don't open that file until
you've made a genuine attempt and run the checker.

## How to work

1. Build the database once: `python -m src.run_pipeline --skip-tests`
2. Open it with the SQLite command line:
   `sqlite3 data/processed/civicinsight.sqlite`
   Type `.headers on` and `.mode column` first so the results are readable. Use `.tables` and
   `.schema fact_cases` to explore.
3. Write each answer in its own file: `sql/exercises/my_answers/e1.sql`, `e2.sql` and so on.
   Use literal dates. The exercises don't use parameters.
4. Check your answer against the solution's results. The checker does not show you the solution:
   `python -m src.check_exercise e1 sql/exercises/my_answers/e1.sql`
5. If it doesn't match, read the hint, fix your query and re-run. Record what you learned in
   `docs/LEARNING_LOG.md`.

Tables you need: `fact_cases`, `dim_service`, `dim_ward`, `dim_date`, `vw_quarantine_detail`.
See `docs/DATA_DICTIONARY.md` for what each column means.

---

## E1: Quarter 3 demand by service (SELECT, WHERE, GROUP BY, ORDER BY)

How many cases did each service receive between **1 July and 30 September 2025** (inclusive)?
Return `service_code` and the number of cases, highest first.

*Hint:* dates are stored as `YYYY-MM-DD` text, so `BETWEEN '2025-07-01' AND '2025-09-30'` works.
Ask yourself: is it the received date or the closed date that matters for "received"?

## E2: Wards with many high-priority cases (INNER JOIN, HAVING)

List the **ward names** with **more than 40 High priority cases received in 2025**. Return
`ward_name` and the count, highest first. Where two wards have the same count, order them by
ward name.

*Hint:* the ward name is not in `fact_cases`. Which table has it, and which column joins the two?
`WHERE` filters rows before grouping, and `HAVING` filters groups after grouping. Which one does
"more than 40" need?

## E3: Target attainment by priority (CTE, CASE WHEN, NULLIF)

For cases **resolved (closed) in 2025**, what percentage of each priority level was closed
within its target? Return `priority`, resolved count, within-target count and the percentage
rounded to 1 decimal place, in the order High, Medium, Low.
Use a CTE (`WITH ...`). Calculate "within target" yourself from the dates with `julianday()`
and a `CASE WHEN`. Don't use the stored `within_target` column. Protect the division with `NULLIF`.

*Hint:* a case is within target when `julianday(closed_date) - julianday(received_date) <= target_days`.
Multiply by `100.0`, not `100`, so SQLite doesn't do integer division.

## E4: Month-on-month change for Environmental Crime (window function LAG). Stretch exercise.

For service `ECR` only, show each month's received count (`month_label` from `dim_date`) and
the change compared with the previous month. Order the months chronologically. Which month
had the largest increase? Write the answer as a comment in your file.

*Hint:* `LAG(COUNT(*)) OVER (ORDER BY month_label)`. The first month has no previous month,
so what should its change be?

## E5: Investigate the quarantine (data quality)

Using `vw_quarantine_detail`, count the quarantined records for each `primary_rule_name`, and
show one example `case_id` for each (use `MIN(case_id)`). Order by count, highest first, then by
rule name.
Then pick **two** of the example records and look at their raw values. In
`docs/LEARNING_LOG.md`, explain in your own words why each one was rejected, and what you would
ask the source-system owner to do about it.
