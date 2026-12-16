# Excel build guide (Phase 3)

**All data in the workbook is synthetic.** It describes a simulation, not Manchester City
Council or any real service. Simulated reporting is not statutory reporting experience.

## What already exists, and what is yours to do

| Part | Who | Status |
| --- | --- | --- |
| `excel/civicinsight_workbook.xlsx`: Cases table, lookup tables, named parameters, KPI sheets built from live formulas (COUNTIFS, SUMIFS, AVERAGEIFS, SUMPRODUCT, EOMONTH), 3 native charts, conditional formatting, Data_Quality and Reconciliation sheets | Built by `src/build_workbook.py` (AI implementation) | Done. Excel for Mac recalculated it on 16 Dec 2026 and all 15 reconciliation rows showed MATCH. |
| XLOOKUP columns, PivotTables, PivotChart, your own COUNTIFS/SUMIFS, date calculations, conditional formatting, filtering and sorting, pivot reconciliation | **Elvis** | **PENDING** (P3-1 to P3-6 below) |

The generated file contains **no PivotTables and no XLOOKUPs**. Python's openpyxl library can't
create PivotTables, and building them yourself is the point of this phase. Don't describe the
generated file as containing PivotTables.

## Before you start: work on your own copy

The pipeline rebuilds `civicinsight_workbook.xlsx` every time it runs, so anything you add to
that file would be overwritten.

1. Open `excel/civicinsight_workbook.xlsx` in Excel.
2. **File > Save As**, name it `civicinsight_workbook_elvis.xlsx`, and save it in the same
   `excel` folder. Do all of your exercises in this copy.
3. If Excel shows a yellow *Protected View* or *Enable Editing* bar, click **Enable Editing**.

How the workbook is laid out: **white cells hold formulas and grey cells hold fixed values**
copied from the pipeline. Click any white KPI cell and read its formula in the formula bar.
`tblCases[received_date]` is a *structured reference*, meaning "the received_date column of the
table called tblCases". It reads better than `Cases!C2:C5001` and grows with the table.

---

## Session 5 (about 60 minutes): P3-1, P3-2 and P3-3

### P3-1: Explore and predict (10 min)

1. Open **Reconciliation**. Every row should say MATCH, apart from two PENDING rows that wait
   for your PivotTables.
2. Open **Service_KPIs** and click `C6`. In one sentence, say what each criteria pair in the
   formula does.
3. **Predict, then test.** On **Parameters**, change `PeriodEnd` (`B7`) to `2025-06-30`.
   Before you press Return, write down what you expect to happen to Received on
   Service_KPIs, and to the Reconciliation statuses. Press Return and check.
   - Why does *Outstanding at snapshot* not change?
   - Why do several Reconciliation rows now say CHECK? Is that an error in the workbook?
4. Put `PeriodEnd` back to `2025-12-31` and confirm everything says MATCH again.

### P3-2: Lookups with XLOOKUP (20 min)

The Cases table holds `service_code` and `ward_code`. Readers want names.

1. Go to **Cases**. Click the first empty header cell to the right of the table (`O1`), type
   `service_category` and press Return. The table expands to include the new column.
2. In `O2`, write an XLOOKUP that finds `[@service_code]` in `tblServices[service_code]` and
   returns `tblServices[service_category]`. Give it a fourth argument of `"Not found"`.
   The pattern is:
   `=XLOOKUP(what_to_find, where_to_look, what_to_return, "Not found")`.
   `[@service_code]` means "the service_code on this row". Press Return and the formula fills
   down the whole column by itself.
3. Add a second column, `ward_name`, using the same pattern with `tblWards`. Write this one
   without copying the first.
4. Check: filter the new column (click the arrow in its header). Does any row say "Not found"?
   What would it mean in a real extract if one did?
5. Older Excel versions don't have XLOOKUP. Find out how `INDEX` and `MATCH` together do the
   same job, and write the equivalent formula for `service_category` in the learning log.

### P3-3: PivotTables and a PivotChart (30 min)

**Pivot 1: cases received by service and month**

1. Click any cell inside the Cases table.
2. **Insert > PivotTable**. The range should read `tblCases`. Choose **New Worksheet** and
   click **OK**.
3. In the PivotTable Fields pane, drag:
   - `service_category` (your new column) to **Rows**
   - `received_date` to **Columns**. Excel may group it into Years, Quarters and Months
     automatically. If it doesn't, right-click any date in the PivotTable, choose **Group…**,
     select **Months** and click **OK**.
   - `case_id` to **Values**. Check it says *Count of case_id*. If it says Sum, click it,
     choose **Value Field Settings…** and pick **Count**.
4. Rename the sheet `Pivot_Received` (double-click the tab).
5. Type the PivotTable's grand total into **Reconciliation**, column C, on the row *Your
   PivotTable: grand total received*. The status should change from PENDING to MATCH.

**Pivot 2: cases resolved by month**

6. Make a second PivotTable from `tblCases` on a new sheet `Pivot_Resolved`, with `closed_date`
   (grouped by Months) in **Rows** and Count of `case_id` in **Values**.
7. You'll see a `(blank)` row. Which cases are these, and why must they be excluded from
   *resolved*? Exclude them with the filter arrow on Row Labels.
8. Type the grand total into the *grand total resolved* row on Reconciliation. Does it MATCH?
   If not, what did you include that you shouldn't have?
9. Compare one month of your resolved pivot with the **Monthly** sheet. They should agree.

**PivotChart**

10. Click inside `Pivot_Received`. Choose **PivotTable Analyze > PivotChart** (on some Mac
    versions, **Insert > PivotChart**) and choose a clustered column chart.
11. Give it the title `Cases received by service and month (SYNTHETIC)`. Every chart in this
    project carries the word SYNTHETIC.

---

## Session 6 (about 50 minutes): P3-4, P3-5 and P3-6

### P3-4: Write your own COUNTIFS and SUMIFS (20 min)

Add a new sheet called `My_Workings`. Build a small table **by priority** (High, Medium, Low)
with these columns, all written by you:

| Column | Function to use | Hint |
| --- | --- | --- |
| Received in period | `COUNTIFS` | priority, plus the two received_date criteria from Service_KPIs |
| Resolved in period | `COUNTIFS` | closed_date criteria, not received_date |
| Total resolution days | `SUMIFS` | sum `tblCases[resolution_days]` with the same criteria as resolved |
| Mean resolution (days) | division | total days ÷ resolved; show blank if resolved is 0 (use `IF`) |
| Within target rate | `COUNTIFS` ÷ `COUNTIFS` | see Service_KPIs columns H to J |

Checks you can do yourself:
- The three *Received* values must add up to Reconciliation's *Cases received*.
- Build a quick PivotTable with `priority` in Rows and **Average of resolution_days** in Values,
  filtered to `case_status = Closed`. It should equal your mean column. Why are open cases
  excluded from a mean resolution time? (KPI_DEFINITIONS §6.)

### P3-5: Date calculations (15 min)

On the Cases table add two more columns:

1. `days_open_at_snapshot`: for cases with no `closed_date`, the number of calendar days from
   `received_date` to `Snapshot`; blank for closed cases. You need `IF`, a test for a blank
   `[@closed_date]`, and subtraction of two dates. Excel stores dates as day numbers, so
   subtracting them gives days. Format the column as a whole number, not a date.
2. `overdue_flag`: `1` when `days_open_at_snapshot` is greater than `target_days`, otherwise
   `0`. Note that equal to the target is **not** overdue (KPI_DEFINITIONS §8).
3. Add up `overdue_flag` with `SUM`. Does it equal *Overdue outstanding at snapshot* on
   Reconciliation? If it doesn't, check how your formula treats closed cases.

### P3-6: Conditional formatting, filtering and sorting (15 min)

1. Select the `days_open_at_snapshot` column. **Home > Conditional Formatting > New Rule… >
   Use a formula to determine which cells to format.** Write a formula that turns the cell red
   when that row's `overdue_flag` is 1. Watch the `$` signs: the column must be fixed and the
   row must not be.
2. Use the table filter arrows to show only **Housing Compliance and Enforcement**, **High**
   priority and `case_status` **not** Closed. How many cases are left? (The count is shown in
   the status bar at the bottom of the window.)
3. Sort those rows by `received_date`, oldest first. Which case has waited longest, and how
   many days was it open at the snapshot?
4. Clear all filters (**Data > Clear**) before saving.

---

## Interview explanation (practise saying it in about 45 seconds)

Write this in your own words in the learning log. Cover: why KPIs are formulas over a
structured table rather than typed-in numbers; how the Parameters sheet changes the reporting
period; why received and resolved use different dates; how the Reconciliation sheet proves the
Excel figures match the SQL pipeline; and what a PivotTable is good for (fast exploration) and
not good for (a controlled, repeatable KPI definition).

## When you've finished

1. Save `civicinsight_workbook_elvis.xlsx`. Reconciliation should show MATCH on every row,
   including your two PivotTable rows.
2. Update the P3 rows in `docs/USER_EXERCISES.md` and add your entries to
   `docs/LEARNING_LOG.md`.
3. Tell Claude when you're done. It can check your file and explain any mistakes, without
   rewriting your work.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| A formula shows `#NAME?` | A typo in a table or column name, or XLOOKUP on an Excel version older than 2021 / Microsoft 365. |
| A COUNTIFS returns 0 | The date criteria were written as text. Use `">="&PeriodStart`, not `">=PeriodStart"`. |
| Pivot dates don't group | The column holds text, not dates. In this workbook they are real dates, so check you used `tblCases`. |
| PivotTable doesn't show new columns | Right-click the PivotTable and choose **Refresh**. |
| Reconciliation says CHECK after a change | Look at column E (Difference), then trace both numbers back to their source. That is the point of the sheet. |
