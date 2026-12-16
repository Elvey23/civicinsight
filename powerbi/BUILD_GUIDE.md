# Power BI build guide (Phase 4: deferred)

**Status: DEFERRED** until a Windows PC is available (blocker B1, 16 Dec 2026). Nothing in this
guide has been carried out. No PBIX, report page or screenshot exists. When you do the build,
you do it yourself (spec §16), and Claude can check each step with you.

Read `MODEL_SPECIFICATION.md` first, then use `DAX_MEASURES.md` for the measures. All data is
synthetic, and every page must say so.

## Before you start (on the Windows PC)

1. Install **Power BI Desktop** (free) from the Microsoft Store or microsoft.com. Don't buy a
   licence or start a Pro trial: Desktop is all this phase needs.
2. Copy the repository folder (or at least `data/processed/model/` and `outputs/tables/`) onto
   the PC. Run the pipeline first on the Mac, so the CSVs are current.
3. Have `outputs/tables/rpt_kpi_summary.csv`, `rpt_service_kpis.csv` and
   `rpt_monthly_summary.csv` open beside you for validation.

## Session P4-1 (about 75 min): import and model

1. **Get data > Text/CSV** for each file in MODEL_SPECIFICATION §2. Choose **Transform Data**
   rather than Load, so Power Query opens.
2. In Power Query, set every column type as in MODEL_SPECIFICATION §3. Check `closed_date_key`
   shows `null` for open cases. Remove the `ALL MANDATORY FIELDS` row from `field_completeness`.
   Rename steps so each is readable (for example, `Set types`). **Close & Apply**.
3. **File > Options and settings > Options > Current file > Data load**: untick
   **Auto date/time**.
4. **Model view**: delete any auto-created relationships, then create the four in
   MODEL_SPECIFICATION §4. Make the closed-date relationship **inactive** (dashed line).
5. Select `dim_date`, then **Table tools > Mark as date table**, using `full_date`.
6. Sort `dim_date[month_name]` by `month_number` (**Column tools > Sort by column**).
7. Hide the key columns in report view (`received_date_key`, `closed_date_key`, `date_key`),
   so report users slice by the dimensions.
8. Save as `powerbi/civicinsight.pbix`.

Write in the learning log: why one relationship is inactive, and what would go wrong if both
were active.

## Session P4-2 (about 60 min): measures and validation

1. Create the `_Measures` table and every measure in `DAX_MEASURES.md`. Type them rather than
   pasting, at least for the first few, so you understand each part.
2. Format the measures: whole numbers with a thousands separator, rates as percentage with 1
   decimal, days with 1 decimal.
3. Build a **validation page** (it can be hidden later): a table visual with every headline
   measure, then a matrix by `dim_date[month_label]` and another by
   `dim_service[service_category]`.
4. Compare each value with the expected figure in `DAX_MEASURES.md` and the CSVs. Record each
   one in a new `powerbi/VALIDATION.md` (measure, expected, Power BI, match). If something
   doesn't match, work out why before changing anything.
5. Test filter context. Add a month slicer and pick March. Do *Cases Received* and *Cases
   Resolved* match the March row of `rpt_monthly_summary.csv`? Does *Outstanding at Snapshot*
   stay at 241? Explain why in the learning log.

## Session P4-3 (about 90 min): pages 1 and 2 (the MVP)

Every page: a title, a subtitle *Synthetic data: simulated cases, not Manchester City Council
data*, and the reporting period and snapshot date in a text box.

**Page 1: Executive overview**
- Cards: Cases Received, Cases Resolved, Outstanding at Period End, Within Target Rate, Mean
  Resolution Days.
- Line chart: `dim_date[month_label]` on the axis, *Cases Received* and *Cases Resolved* as
  values.
- Line or column chart: *Outstanding at Period End* by month (the backlog trend).
- Slicers: `dim_service[service_category]` and a **date range** slicer on `dim_date[full_date]`
  (Between). A range can't have gaps, so the backlog roll-forward always reconciles. If you also
  offer a month list slicer, add a card showing *Backlog Check*, which warns when the selected
  months aren't continuous (CX-08).

**Page 2: Service performance**
- Clustered bar: Within Target Rate by service, with a constant line at your chosen threshold.
- Table: by service, showing received, resolved, mean and median days, within target, and overdue outstanding.
- Matrix: `fact_cases[priority]` × service, showing Within Target Rate.
- Bar: Cases Resolved by `fact_cases[intervention_type]`, split by `fact_cases[outcome]`.
  Add a text box: *association, not cause*.

## Session P4-4 (about 90 min): pages 3 and 4

**Page 3: Geographic performance**
- Bar chart: Cases Received by `dim_ward[ward_name]`, sorted descending.
- Matrix: ward × service.
- Map: Power BI's *Map* visual can plot `dim_ward[latitude]` and `[longitude]` as points. A
  filled ward-boundary map would need the Shape Map preview visual and a TopoJSON file, so leave
  that out unless it's simple to do. The QGIS map (Phase 5) is the boundary map.
- Caveat text box: *Raw counts of synthetic cases, not adjusted for population. A higher count
  does not indicate higher risk or poorer compliance.*

**Page 4: Data quality**
- Cards: Raw Rows, Accepted Rows, Quarantined Rows, Duplicates Removed, Records Reconcile,
  Overall Completeness.
- Bar: records by `dq_quarantine_detail[primary_rule_name]`.
- Table: `field_completeness`.
- Note: *These figures describe the whole extract and are not filtered by the date slicer.*

## Finishing

1. Accessibility: check contrast, put alt text on each visual (**Format > General > Alt
   text**), and use readable font sizes (at least 10 pt).
2. Take real screenshots of each page (Windows **Snipping Tool**) and save them in
   `outputs/visuals/` as `powerbi_page1_overview.png` and so on.
3. Save the PBIX in `powerbi/`. Copy the PBIX, screenshots and `VALIDATION.md` back to the Mac
   repository.
4. Tell Claude. It can then check the validation record and update PROJECT_STATUS and the
   acceptance checklist on the basis of the files you made.
