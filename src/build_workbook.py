"""Build the Phase 3 Excel workbook from the pipeline's own outputs.

    excel/civicinsight_workbook.xlsx

What this file is, honestly:
- The KPI sheets use **live Excel formulas** (COUNTIFS, SUMIFS, AVERAGEIFS,
  SUMPRODUCT, EOMONTH) over the Cases table, so Excel recalculates them itself.
  The pipeline's SQL results are written alongside as fixed values, and the
  Reconciliation sheet compares the two.
- The charts are native Excel charts. Conditional formatting is native too.
- There are **no PivotTables and no XLOOKUPs**. openpyxl cannot create
  PivotTables, and building them (and the lookup column) is Elvis's own
  exercise in excel/BUILD_GUIDE.md. Nothing in here is called a PivotTable.

The file is written deterministically (fixed document dates and zip
timestamps), so re-running the pipeline does not change it unless the data does.
"""
from __future__ import annotations

import datetime as dt
import re
import zipfile
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.table import Table, TableStyleInfo

from src.config import Paths

SYNTHETIC_BANNER = ("SYNTHETIC DATA. Simulated cases for a portfolio project. Not Manchester City "
                    "Council data, not commissioned by any council, not a statutory return.")
FIXED_TIMESTAMP = dt.datetime(2025, 12, 31, 0, 0, 0)

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
BANNER_FONT = Font(bold=True, color="9C0006")
TITLE_FONT = Font(bold=True, size=14)
FIXED_VALUE_FILL = PatternFill("solid", fgColor="F2F2F2")  # grey = value copied from the pipeline
RED_FILL = PatternFill("solid", fgColor="FFC7CE")
AMBER_FILL = PatternFill("solid", fgColor="FFEB9C")
GREEN_FILL = PatternFill("solid", fgColor="C6EFCE")
DATE_FORMAT = "yyyy-mm-dd"
PCT_FORMAT = "0.0%"
DAYS_FORMAT = "0.0"

CASE_COLUMNS = [
    ("case_id", "Synthetic case reference (unique)"),
    ("source_row", "Row number in data/raw/cases_raw.csv, for tracing back to the raw extract"),
    ("received_date", "Date received. Drives 'received' counts"),
    ("closed_date", "Date closed; blank while the case is open. Drives 'resolved' counts"),
    ("service_code", "Service code. Look up the name in the Services table"),
    ("case_type", "Type of case, belonging to the service"),
    ("ward_code", "Official ONS ward code (December 2025). Look up the name in the Wards table"),
    ("priority", "High, Medium or Low"),
    ("case_status", "Open, In progress or Closed, as at the snapshot"),
    ("intervention_type", "Main intervention used"),
    ("outcome", "Result; Pending while open"),
    ("target_days", "Calendar-day target for this service and priority"),
    ("resolution_days", "closed_date minus received_date in calendar days; blank while open"),
    ("within_target", "1 if resolution_days <= target_days, 0 if late; blank while open"),
]

# Criteria re-used in many formulas. PeriodStart, PeriodEnd and Snapshot are
# workbook-level names defined on the Parameters sheet.
RECEIVED_IN_PERIOD = 'tblCases[received_date],">="&PeriodStart,tblCases[received_date],"<="&PeriodEnd'
CLOSED_IN_PERIOD = 'tblCases[closed_date],">="&PeriodStart,tblCases[closed_date],"<="&PeriodEnd'


def _to_date(value):
    if pd.isna(value) or value == "":
        return None
    return dt.date.fromisoformat(str(value))


def _to_int(value):
    return None if pd.isna(value) else int(value)


def _header(ws, row: int, labels: list[str]) -> None:
    for col, label in enumerate(labels, start=1):
        cell = ws.cell(row=row, column=col, value=label)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="top")


def _title(ws, title: str, note: str | None = None) -> None:
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A2"] = SYNTHETIC_BANNER
    ws["A2"].font = BANNER_FONT
    if note:
        ws["A3"] = note
        ws["A3"].font = Font(italic=True)


def _widths(ws, widths: dict[str, float]) -> None:
    for column, width in widths.items():
        ws.column_dimensions[column].width = width


def _add_table(ws, name: str, ref: str) -> None:
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(table)


def _sheet_about(wb, settings: dict) -> None:
    ws = wb.active
    ws.title = "About"
    _title(ws, "CivicInsight: regulatory case performance workbook")
    rows = [
        ("Reporting period", f"{settings['period_start']} to {settings['period_end']}"),
        ("Snapshot date", settings["snapshot_date"]),
        ("Source", "Built by src/build_workbook.py from the pipeline outputs (python -m src.run_pipeline)."),
        ("", ""),
        ("Sheet", "What it holds"),
        ("Parameters", "Period start, period end and snapshot. Every formula uses these names."),
        ("Cases", "The 5,000 accepted synthetic cases as an Excel Table (tblCases). Quarantined rows are excluded."),
        ("Services / Wards", "Lookup tables (tblServices, tblWards) for your XLOOKUP exercise."),
        ("Service_KPIs", "Live formulas (COUNTIFS, SUMIFS, AVERAGEIFS, SUMPRODUCT) by service, plus a chart."),
        ("Monthly", "Live formulas by month, with a backlog roll-forward check and two charts."),
        ("Ward_Summary", "Live formulas by ward. Raw, unadjusted counts: not risk or compliance rates."),
        ("Data_Quality", "ETL stage counts, rule failures and completeness from the pipeline (grey = fixed values)."),
        ("Reconciliation", "Excel formula results vs the pipeline's SQL results. Every row should say MATCH."),
        ("Data_Dictionary", "Meaning of each Cases column. Full detail: docs/DATA_DICTIONARY.md."),
        ("", ""),
        ("Not included", "PivotTables and the XLOOKUP column are deliberately left for you to build "
                         "(excel/BUILD_GUIDE.md). Nothing in this file is a PivotTable."),
        ("Cell colours", "Grey cells hold fixed values copied from the pipeline. White cells hold formulas."),
        ("Formulas", "Needs Excel 2010 or later. Excel recalculates every formula when the file opens."),
    ]
    for offset, (label, text) in enumerate(rows, start=4):
        ws.cell(row=offset, column=1, value=label).font = Font(bold=True)
        ws.cell(row=offset, column=2, value=text)
    _widths(ws, {"A": 22, "B": 110})


def _sheet_parameters(wb, settings: dict) -> None:
    ws = wb.create_sheet("Parameters")
    _title(ws, "Parameters", "Change these to report a different period. Every KPI formula follows them.")
    params = [
        ("PeriodStart", _to_date(settings["period_start"]), "First day of the reporting period (inclusive)"),
        ("PeriodEnd", _to_date(settings["period_end"]), "Last day of the reporting period (inclusive)"),
        ("Snapshot", _to_date(settings["snapshot_date"]), "Date the extract was taken. Nothing later is known."),
    ]
    _header(ws, 5, ["Name", "Value", "Meaning"])
    for row, (name, value, meaning) in enumerate(params, start=6):
        ws.cell(row=row, column=1, value=name)
        ws.cell(row=row, column=2, value=value).number_format = DATE_FORMAT
        ws.cell(row=row, column=3, value=meaning)
        wb.defined_names[name] = DefinedName(name, attr_text=f"Parameters!$B${row}")
    # Opening backlog (KPI definition 4), as a formula so it follows PeriodStart.
    ws["A9"] = "OpeningBacklog"
    ws["B9"] = ('=COUNTIFS(tblCases[received_date],"<"&PeriodStart,tblCases[closed_date],"")'
                '+COUNTIFS(tblCases[received_date],"<"&PeriodStart,tblCases[closed_date],">="&PeriodStart)')
    ws["C9"] = "Cases received before the period and still open when it began (0 for the full year: disclosed assumption)"
    wb.defined_names["OpeningBacklog"] = DefinedName("OpeningBacklog", attr_text="Parameters!$B$9")
    _widths(ws, {"A": 18, "B": 14, "C": 95})


def _sheet_cases(wb, fact: pd.DataFrame) -> int:
    ws = wb.create_sheet("Cases")
    names = [name for name, _ in CASE_COLUMNS]
    ws.append(names)
    for record in fact[names].itertuples(index=False):
        values = record._asdict()
        ws.append([
            values["case_id"], int(values["source_row"]),
            _to_date(values["received_date"]), _to_date(values["closed_date"]),
            values["service_code"], values["case_type"], values["ward_code"], values["priority"],
            values["case_status"], values["intervention_type"], values["outcome"],
            int(values["target_days"]), _to_int(values["resolution_days"]), _to_int(values["within_target"]),
        ])
    last_row = len(fact) + 1
    for column in ("C", "D"):
        for cell in ws[f"{column}2:{column}{last_row}"]:
            cell[0].number_format = DATE_FORMAT
    _add_table(ws, "tblCases", f"A1:N{last_row}")
    ws.freeze_panes = "B2"
    _widths(ws, {"A": 14, "B": 11, "C": 14, "D": 14, "E": 13, "F": 28, "G": 12, "H": 10, "I": 12,
                 "J": 22, "K": 28, "L": 12, "M": 15, "N": 13})
    return last_row


def _sheet_lookups(wb, services: pd.DataFrame, wards: pd.DataFrame) -> None:
    ws = wb.create_sheet("Services")
    ws.append(["service_code", "service_category"])
    for row in services.itertuples(index=False):
        ws.append([row.service_code, row.service_category])
    _add_table(ws, "tblServices", f"A1:B{len(services) + 1}")
    _widths(ws, {"A": 14, "B": 38})

    ws = wb.create_sheet("Wards")
    ws.append(["ward_code", "ward_name", "boundary_vintage"])
    for row in wards.itertuples(index=False):
        ws.append([row.ward_code, row.ward_name, row.boundary_vintage])
    _add_table(ws, "tblWards", f"A1:C{len(wards) + 1}")
    _widths(ws, {"A": 14, "B": 36, "C": 18})


def _service_formulas(row: int, criterion: str) -> list[str]:
    """Formulas for one row of Service_KPIs. criterion filters the service ('' = all services)."""
    svc = f"tblCases[service_code],{criterion}," if criterion else ""
    svc_eq = f"(tblCases[service_code]={criterion})*" if criterion else ""
    return [
        f"=COUNTIFS({svc}{RECEIVED_IN_PERIOD})",
        f"=COUNTIFS({svc}{CLOSED_IN_PERIOD})",
        f'=COUNTIFS({svc}tblCases[received_date],"<="&Snapshot,tblCases[closed_date],"")'
        f'+COUNTIFS({svc}tblCases[received_date],"<="&Snapshot,tblCases[closed_date],">"&Snapshot)',
        f"=SUMPRODUCT({svc_eq}(tblCases[received_date]<=Snapshot)"
        f'*(((tblCases[closed_date]="")+(tblCases[closed_date]>Snapshot))>0)'
        f"*((Snapshot-tblCases[received_date])>tblCases[target_days]))",
        # Mean = SUMIFS / COUNTIFS. Blank (unavailable) when nothing was resolved.
        f'=IF(D{row}=0,"",SUMIFS(tblCases[resolution_days],{svc}{CLOSED_IN_PERIOD})/D{row})',
        f"=COUNTIFS({svc}{CLOSED_IN_PERIOD},tblCases[within_target],1)",
        f'=COUNTIFS({svc}{CLOSED_IN_PERIOD},tblCases[target_days],">0")',
        f'=IF(I{row}=0,"",H{row}/I{row})',
    ]


def _sheet_service_kpis(wb, services: pd.DataFrame, service_sql: pd.DataFrame) -> int:
    ws = wb.create_sheet("Service_KPIs")
    _title(ws, "Performance by service", "Live formulas over tblCases. Column K is the pipeline's SQL "
           "result (grey) for comparison.")
    _header(ws, 5, ["Service code", "Service", "Received", "Resolved", "Outstanding at snapshot",
                    "Overdue outstanding", "Mean resolution (days)", "Resolved within target",
                    "Resolved with valid target", "Within target rate", "SQL within target rate"])
    sql_rate = service_sql.set_index("service_code")["within_target_rate"]
    first = 6
    for offset, svc in enumerate(services.itertuples(index=False)):
        row = first + offset
        ws.cell(row=row, column=1, value=svc.service_code)
        ws.cell(row=row, column=2, value=svc.service_category)
        for col, formula in enumerate(_service_formulas(row, f"$A{row}"), start=3):
            ws.cell(row=row, column=col, value=formula)
        sql_cell = ws.cell(row=row, column=11, value=float(sql_rate[svc.service_code]))
        sql_cell.fill = FIXED_VALUE_FILL
    total = first + len(services)
    ws.cell(row=total, column=1, value="ALL")
    ws.cell(row=total, column=2, value="All services (calculated directly, not summed)")
    for col, formula in enumerate(_service_formulas(total, ""), start=3):
        ws.cell(row=total, column=col, value=formula)
    for col in range(1, 12):
        ws.cell(row=total, column=col).font = Font(bold=True)
    for row in range(first, total + 1):
        ws[f"G{row}"].number_format = DAYS_FORMAT
        ws[f"J{row}"].number_format = PCT_FORMAT
        ws[f"K{row}"].number_format = PCT_FORMAT
    # Conditional formatting: flag attainment below 75% and any overdue cases.
    ws.conditional_formatting.add(f"J{first}:J{total}", CellIsRule(operator="lessThan", formula=["0.75"],
                                                                  fill=RED_FILL))
    ws.conditional_formatting.add(f"F{first}:F{total - 1}", CellIsRule(operator="greaterThan",
                                                                      formula=["0"], fill=AMBER_FILL))
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Cases received by service (SYNTHETIC)"
    chart.y_axis.title = "Cases received"
    chart.add_data(Reference(ws, min_col=3, min_row=5, max_row=total - 1), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=first, max_row=total - 1))
    chart.legend = None
    chart.height, chart.width = 8, 16
    ws.add_chart(chart, f"A{total + 3}")
    ws.freeze_panes = "C6"
    _widths(ws, {"A": 12, "B": 38, "C": 10, "D": 10, "E": 13, "F": 11, "G": 13, "H": 12, "I": 13,
                 "J": 11, "K": 12})
    return total


def _sheet_monthly(wb, settings: dict) -> int:
    ws = wb.create_sheet("Monthly")
    _title(ws, "Monthly performance", "Received by received_date, resolved by closed_date, backlog at "
           "each month end. Column I rolls the backlog forward as a check.")
    _header(ws, 5, ["Month start", "Month end", "Received", "Resolved", "Backlog at month end",
                    "Resolved within target", "Within target rate", "Mean resolution (days)",
                    "Backlog roll-forward", "Check"])
    start = _to_date(settings["period_start"])
    end = _to_date(settings["period_end"])
    first, row = 6, 6
    month = start.replace(day=1)
    while month <= end:
        ws.cell(row=row, column=1, value=month).number_format = DATE_FORMAT
        ws.cell(row=row, column=2, value=f"=EOMONTH(A{row},0)").number_format = DATE_FORMAT
        in_month_rcv = f'tblCases[received_date],">="&A{row},tblCases[received_date],"<="&B{row}'
        in_month_cls = f'tblCases[closed_date],">="&A{row},tblCases[closed_date],"<="&B{row}'
        ws.cell(row=row, column=3, value=f"=COUNTIFS({in_month_rcv})")
        ws.cell(row=row, column=4, value=f"=COUNTIFS({in_month_cls})")
        ws.cell(row=row, column=5, value=(
            f'=COUNTIFS(tblCases[received_date],"<="&B{row},tblCases[closed_date],"")'
            f'+COUNTIFS(tblCases[received_date],"<="&B{row},tblCases[closed_date],">"&B{row})'))
        ws.cell(row=row, column=6, value=f"=COUNTIFS({in_month_cls},tblCases[within_target],1)")
        ws.cell(row=row, column=7, value=(
            f'=IFERROR(F{row}/COUNTIFS({in_month_cls},tblCases[target_days],">0"),"")'
        )).number_format = PCT_FORMAT
        ws.cell(row=row, column=8, value=(
            f'=IFERROR(AVERAGEIFS(tblCases[resolution_days],{in_month_cls}),"")')).number_format = DAYS_FORMAT
        previous = "OpeningBacklog" if row == first else f"I{row - 1}"
        ws.cell(row=row, column=9, value=f"={previous}+C{row}-D{row}")
        ws.cell(row=row, column=10, value=f'=IF(I{row}=E{row},"OK","CHECK")')
        row += 1
        month = (month + dt.timedelta(days=32)).replace(day=1)
    last = row - 1
    ws.conditional_formatting.add(f"J{first}:J{last}", FormulaRule(formula=[f'J{first}="CHECK"'],
                                                                  fill=RED_FILL))
    ws.conditional_formatting.add(f"G{first}:G{last}", CellIsRule(operator="lessThan", formula=["0.75"],
                                                                 fill=RED_FILL))

    months = Reference(ws, min_col=1, min_row=first, max_row=last)
    flow = LineChart()
    flow.title = "Cases received vs resolved by month (SYNTHETIC)"
    flow.y_axis.title = "Cases"
    flow.add_data(Reference(ws, min_col=3, max_col=4, min_row=5, max_row=last), titles_from_data=True)
    flow.set_categories(months)
    flow.x_axis.number_format = "mmm yy"
    flow.height, flow.width = 8, 18
    ws.add_chart(flow, f"A{last + 3}")

    backlog = LineChart()
    backlog.title = "Backlog at month end (SYNTHETIC)"
    backlog.y_axis.title = "Open cases"
    backlog.add_data(Reference(ws, min_col=5, min_row=5, max_row=last), titles_from_data=True)
    backlog.set_categories(months)
    backlog.x_axis.number_format = "mmm yy"
    backlog.legend = None
    backlog.height, backlog.width = 8, 18
    ws.add_chart(backlog, f"G{last + 3}")
    ws.freeze_panes = "C6"
    _widths(ws, {"A": 12, "B": 12, "C": 10, "D": 10, "E": 12, "F": 12, "G": 11, "H": 13, "I": 12, "J": 8})
    return last


def _sheet_wards(wb, wards: pd.DataFrame) -> int:
    ws = wb.create_sheet("Ward_Summary")
    _title(ws, "Cases by ward", "Raw, unadjusted counts of SYNTHETIC cases. Ward size and population differ, "
           "so a high count does not mean higher risk or poorer compliance.")
    _header(ws, 5, ["Ward code", "Ward name", "Received", "Resolved", "Outstanding at snapshot",
                    "Overdue outstanding", "Within target rate"])
    first = 6
    for offset, ward in enumerate(wards.itertuples(index=False)):
        row = first + offset
        ws.cell(row=row, column=1, value=ward.ward_code)
        ws.cell(row=row, column=2, value=ward.ward_name)
        wc = f"tblCases[ward_code],$A{row},"
        ws.cell(row=row, column=3, value=f"=COUNTIFS({wc}{RECEIVED_IN_PERIOD})")
        ws.cell(row=row, column=4, value=f"=COUNTIFS({wc}{CLOSED_IN_PERIOD})")
        ws.cell(row=row, column=5, value=(
            f'=COUNTIFS({wc}tblCases[received_date],"<="&Snapshot,tblCases[closed_date],"")'
            f'+COUNTIFS({wc}tblCases[received_date],"<="&Snapshot,tblCases[closed_date],">"&Snapshot)'))
        ws.cell(row=row, column=6, value=(
            f"=SUMPRODUCT((tblCases[ward_code]=$A{row})*(tblCases[received_date]<=Snapshot)"
            f'*(((tblCases[closed_date]="")+(tblCases[closed_date]>Snapshot))>0)'
            f"*((Snapshot-tblCases[received_date])>tblCases[target_days]))"))
        ws.cell(row=row, column=7, value=(
            f'=IFERROR(COUNTIFS({wc}{CLOSED_IN_PERIOD},tblCases[within_target],1)'
            f'/COUNTIFS({wc}{CLOSED_IN_PERIOD},tblCases[target_days],">0"),"")')).number_format = PCT_FORMAT
    last = first + len(wards) - 1
    total = last + 1
    ws.cell(row=total, column=2, value="Total (sum of wards)").font = Font(bold=True)
    for col in "CDEF":
        ws[f"{col}{total}"] = f"=SUM({col}{first}:{col}{last})"
        ws[f"{col}{total}"].font = Font(bold=True)
    ws.conditional_formatting.add(f"C{first}:C{last}", ColorScaleRule(
        start_type="min", start_color="FFFFFF", end_type="max", end_color="5B9BD5"))
    ws.freeze_panes = "C6"
    _widths(ws, {"A": 12, "B": 36, "C": 10, "D": 10, "E": 13, "F": 11, "G": 11})
    return total


def _sheet_data_quality(wb, stages: pd.DataFrame, rules: pd.DataFrame, completeness: pd.DataFrame,
                        cases_last_row: int) -> None:
    ws = wb.create_sheet("Data_Quality")
    _title(ws, "Data quality summary", "Grey cells are fixed values from the pipeline's output files, "
           "not formulas. The checks in column F are formulas.")
    _header(ws, 5, ["Stage", "Records", "Description"])
    row = 6
    stage_rows = {}
    for stage in stages.itertuples(index=False):
        ws.cell(row=row, column=1, value=stage.stage)
        ws.cell(row=row, column=2, value=int(stage.records)).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=3, value=stage.description)
        stage_rows[stage.stage] = row
        row += 1
    raw, acc = stage_rows["raw_rows"], stage_rows["accepted"]
    quar, dup = stage_rows["quarantined"], stage_rows["exact_duplicates_removed"]
    ws["E6"], ws["E7"] = "Raw = accepted + quarantined + duplicates?", "Cases sheet rows = accepted?"
    ws["F6"] = f'=IF(B{raw}=B{acc}+B{quar}+B{dup},"PASS","FAIL")'
    ws["F7"] = f'=IF(ROWS(tblCases[case_id])=B{acc},"PASS","FAIL")'

    row += 2
    _header(ws, row, ["Rule", "Rule name", "Records failing rule", "Records with rule as primary reason"])
    for rule in rules.itertuples(index=False):
        row += 1
        ws.cell(row=row, column=1, value=rule.rule_id)
        ws.cell(row=row, column=2, value=rule.rule_name)
        ws.cell(row=row, column=3, value=int(rule.records_failing_rule)).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=4, value=int(rule.records_with_rule_as_primary_reason)).fill = FIXED_VALUE_FILL

    row += 3
    _header(ws, row, ["Field (raw extract)", "Populated", "Total rows", "Completeness"])
    start = row + 1
    for field in completeness.itertuples(index=False):
        row += 1
        ws.cell(row=row, column=1, value=field.field)
        ws.cell(row=row, column=2, value=int(field.populated)).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=3, value=int(field.total_rows)).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=4, value=f"=B{row}/C{row}").number_format = "0.00%"
    ws.conditional_formatting.add(f"D{start}:D{row}", CellIsRule(operator="lessThan", formula=["1"],
                                                                fill=AMBER_FILL))
    ws.conditional_formatting.add("F6:F7", CellIsRule(operator="equal", formula=['"PASS"'], fill=GREEN_FILL))
    ws.conditional_formatting.add("F6:F7", CellIsRule(operator="equal", formula=['"FAIL"'], fill=RED_FILL))
    _widths(ws, {"A": 26, "B": 30, "C": 60, "D": 18, "E": 42, "F": 8})


def _sheet_reconciliation(wb, kpi: pd.Series, service_total_row: int, monthly_last_row: int,
                          ward_total_row: int) -> None:
    ws = wb.create_sheet("Reconciliation")
    _title(ws, "Reconciliation: Excel formulas vs pipeline (SQL)",
           "Column C is calculated by Excel. Column D is the pipeline's result (grey, from "
           "outputs/tables/rpt_kpi_summary.csv). Every row should say MATCH.")
    _header(ws, 5, ["Check", "Excel source", "Excel value", "Pipeline value", "Difference", "Status"])
    t = service_total_row
    checks = [
        ("Cases received", f"Service_KPIs!C{t}", f"=Service_KPIs!C{t}", kpi["received"]),
        ("Cases resolved", f"Service_KPIs!D{t}", f"=Service_KPIs!D{t}", kpi["resolved"]),
        ("Outstanding at snapshot", f"Service_KPIs!E{t}", f"=Service_KPIs!E{t}", kpi["outstanding_at_snapshot"]),
        ("Overdue outstanding at snapshot", f"Service_KPIs!F{t}", f"=Service_KPIs!F{t}",
         kpi["overdue_outstanding_at_snapshot"]),
        ("Mean resolution (days)", f"Service_KPIs!G{t}", f"=Service_KPIs!G{t}", kpi["avg_resolution_days"]),
        ("Resolved within target (numerator)", f"Service_KPIs!H{t}", f"=Service_KPIs!H{t}",
         kpi["within_target_numerator"]),
        ("Within target denominator", f"Service_KPIs!I{t}", f"=Service_KPIs!I{t}", kpi["within_target_denominator"]),
        ("Within target rate", f"Service_KPIs!J{t}", f"=Service_KPIs!J{t}", kpi["within_target_rate"]),
        ("Opening backlog", "Parameters!B9", "=OpeningBacklog", kpi["opening_backlog"]),
        ("Closing backlog (Monthly, last month end)", f"Monthly!E{monthly_last_row}",
         f"=Monthly!E{monthly_last_row}", kpi["outstanding_at_period_end"]),
        ("Closing backlog (roll-forward)", f"Monthly!I{monthly_last_row}", f"=Monthly!I{monthly_last_row}",
         kpi["closing_backlog_calculated"]),
        ("Received: sum of services", f"SUM(Service_KPIs!C6:C{t - 1})", f"=SUM(Service_KPIs!C6:C{t - 1})",
         kpi["received"]),
        ("Received: sum of months", f"SUM(Monthly!C6:C{monthly_last_row})",
         f"=SUM(Monthly!C6:C{monthly_last_row})", kpi["received"]),
        ("Received: sum of wards", f"Ward_Summary!C{ward_total_row}", f"=Ward_Summary!C{ward_total_row}",
         kpi["received"]),
        ("Cases sheet rows", "ROWS(tblCases[case_id])", "=ROWS(tblCases[case_id])", kpi["received"]),
    ]
    row = 6
    for label, source, formula, pipeline_value in checks:
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=source)
        ws.cell(row=row, column=3, value=formula)
        ws.cell(row=row, column=4, value=float(pipeline_value)).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=5, value=f"=C{row}-D{row}")
        ws.cell(row=row, column=6, value=f'=IF(ABS(C{row}-D{row})<0.000001,"MATCH","CHECK")')
        row += 1
    # Rows for Elvis's own PivotTable totals (excel/BUILD_GUIDE.md, P3-4). Left blank on purpose.
    for label in ("Your PivotTable: grand total received", "Your PivotTable: grand total resolved"):
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value="Type your PivotTable's grand total in column C")
        ws.cell(row=row, column=4, value=float(kpi["received"] if "received" in label else kpi["resolved"])
                ).fill = FIXED_VALUE_FILL
        ws.cell(row=row, column=5, value=f'=IF(C{row}="","",C{row}-D{row})')
        ws.cell(row=row, column=6, value=f'=IF(C{row}="","PENDING",IF(ABS(C{row}-D{row})<0.000001,"MATCH","CHECK"))')
        row += 1
    last = row - 1
    for r in range(6, last + 1):
        for col in "CDE":
            ws[f"{col}{r}"].number_format = "#,##0.000000"
    ws.conditional_formatting.add(f"F6:F{last}", CellIsRule(operator="equal", formula=['"MATCH"'], fill=GREEN_FILL))
    ws.conditional_formatting.add(f"F6:F{last}", CellIsRule(operator="equal", formula=['"CHECK"'], fill=RED_FILL))
    ws.conditional_formatting.add(f"F6:F{last}", CellIsRule(operator="equal", formula=['"PENDING"'], fill=AMBER_FILL))
    _widths(ws, {"A": 42, "B": 40, "C": 16, "D": 16, "E": 14, "F": 10})


def _sheet_dictionary(wb) -> None:
    ws = wb.create_sheet("Data_Dictionary")
    _title(ws, "Data dictionary: Cases sheet", "Full definitions: docs/DATA_DICTIONARY.md and "
           "docs/KPI_DEFINITIONS.md.")
    _header(ws, 5, ["Column", "Meaning"])
    for row, (name, meaning) in enumerate(CASE_COLUMNS, start=6):
        ws.cell(row=row, column=1, value=name)
        ws.cell(row=row, column=2, value=meaning)
    _widths(ws, {"A": 18, "B": 90})


def _save_deterministic(wb: Workbook, path: Path) -> None:
    """Save, then rewrite the zip with fixed timestamps so identical data gives identical bytes."""
    wb.properties.creator = "CivicInsight pipeline (src/build_workbook.py)"
    wb.properties.created = FIXED_TIMESTAMP
    wb.properties.modified = FIXED_TIMESTAMP
    temporary = path.with_suffix(".tmp.xlsx")
    wb.save(temporary)
    with zipfile.ZipFile(temporary) as source, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            info = zipfile.ZipInfo(item.filename, date_time=FIXED_TIMESTAMP.timetuple()[:6])
            info.compress_type = zipfile.ZIP_DEFLATED
            data = source.read(item.filename)
            if item.filename == "docProps/core.xml":
                # openpyxl stamps the save time as 'modified'; pin it so the bytes are repeatable.
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", rb"\g<1>2025-12-31T00:00:00Z", data)
            target.writestr(info, data)
    temporary.unlink()


def build_workbook(paths: Paths, settings: dict) -> Path:
    model, tables = paths.model_dir, paths.tables_dir
    fact = pd.read_csv(model / "fact_cases.csv", dtype={"closed_date": str})
    services = pd.read_csv(model / "dim_service.csv")
    wards = pd.read_csv(model / "dim_ward.csv")
    kpi = pd.read_csv(tables / "rpt_kpi_summary.csv").iloc[0]

    wb = Workbook()
    wb.calculation.fullCalcOnLoad = True
    _sheet_about(wb, settings)
    _sheet_parameters(wb, settings)
    cases_last_row = _sheet_cases(wb, fact)
    _sheet_lookups(wb, services, wards)
    service_total = _sheet_service_kpis(wb, services, pd.read_csv(tables / "rpt_service_kpis.csv"))
    monthly_last = _sheet_monthly(wb, settings)
    ward_total = _sheet_wards(wb, wards)
    _sheet_data_quality(wb, pd.read_csv(tables / "rpt_etl_stage_counts.csv"),
                        pd.read_csv(tables / "rpt_data_quality_rules.csv"),
                        pd.read_csv(tables / "rpt_field_completeness.csv"), cases_last_row)
    _sheet_reconciliation(wb, kpi, service_total, monthly_last, ward_total)
    _sheet_dictionary(wb)

    paths.workbook.parent.mkdir(parents=True, exist_ok=True)
    _save_deterministic(wb, paths.workbook)
    return paths.workbook
