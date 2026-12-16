"""Tests for the Phase 3 Excel workbook (src/build_workbook.py).

openpyxl cannot calculate formulas, so these tests check structure, inputs and
determinism. The formula results were checked by recalculating the workbook in
Excel for Mac (see docs/DECISION_LOG.md, D29); that check is not automated.
"""
from __future__ import annotations

import datetime as dt

import openpyxl
import pandas as pd
import pytest

from src.build_workbook import SYNTHETIC_BANNER, build_workbook

EXPECTED_SHEETS = ["About", "Parameters", "Cases", "Services", "Wards", "Service_KPIs", "Monthly",
                   "Ward_Summary", "Data_Quality", "Reconciliation", "Data_Dictionary"]


@pytest.fixture(scope="module")
def workbook(pipeline_run):
    return openpyxl.load_workbook(pipeline_run["paths"].workbook)


def test_workbook_has_expected_sheets(workbook):
    assert workbook.sheetnames == EXPECTED_SHEETS


def test_cases_sheet_holds_exactly_the_accepted_cases(workbook, pipeline_run, settings):
    ws = workbook["Cases"]
    ids = [row[0] for row in ws.iter_rows(min_row=2, values_only=True)]
    # Expected count comes from the configuration, not from the code under test.
    assert len(ids) == settings["n_valid_cases"]
    assert len(set(ids)) == len(ids)
    clean = pd.read_csv(pipeline_run["paths"].clean_cases)
    assert set(ids) == set(clean["case_id"])
    assert ws.tables["tblCases"].ref == f"A1:N{settings['n_valid_cases'] + 1}"


def test_dates_are_real_excel_dates_and_open_cases_have_blank_closure(workbook):
    ws = workbook["Cases"]
    header = [c.value for c in ws[1]]
    received, closed, status = (header.index(n) for n in ("received_date", "closed_date", "case_status"))
    for row in ws.iter_rows(min_row=2, values_only=True):
        assert isinstance(row[received], dt.datetime)
        if row[status] == "Closed":
            assert isinstance(row[closed], dt.datetime)
        else:
            assert row[closed] is None


def test_named_parameters_match_settings(workbook, settings):
    for name, key in (("PeriodStart", "period_start"), ("PeriodEnd", "period_end"), ("Snapshot", "snapshot_date")):
        sheet, cell = next(workbook.defined_names[name].destinations)
        assert workbook[sheet][cell.replace("$", "")].value.date() == dt.date.fromisoformat(settings[key])


def test_lookup_tables_cover_every_service_and_all_32_wards(workbook, settings):
    assert workbook["Services"].tables["tblServices"].ref == f"A1:B{len(settings['services']) + 1}"
    assert workbook["Wards"].tables["tblWards"].ref == f"A1:C{settings['geography']['expected_ward_count'] + 1}"


def test_kpi_sheets_use_live_formulas_not_pasted_values(workbook):
    for sheet, cell in (("Service_KPIs", "C6"), ("Monthly", "C6"), ("Ward_Summary", "C6"),
                        ("Reconciliation", "C6")):
        value = workbook[sheet][cell].value
        assert isinstance(value, str) and value.startswith("="), (sheet, cell, value)
    assert "COUNTIFS(tblCases[service_code]" in workbook["Service_KPIs"]["C6"].value


def test_reconciliation_pipeline_values_come_from_sql_summary(workbook, pipeline_run):
    kpi = pd.read_csv(pipeline_run["paths"].tables_dir / "rpt_kpi_summary.csv").iloc[0]
    rows = {r[0]: r[3] for r in workbook["Reconciliation"].iter_rows(min_row=6, values_only=True) if r[0]}
    assert rows["Cases received"] == kpi["received"]
    assert rows["Cases resolved"] == kpi["resolved"]
    assert rows["Overdue outstanding at snapshot"] == kpi["overdue_outstanding_at_snapshot"]
    assert rows["Within target rate"] == pytest.approx(kpi["within_target_rate"])


def test_every_report_sheet_carries_the_synthetic_banner(workbook):
    for sheet in ("About", "Parameters", "Service_KPIs", "Monthly", "Ward_Summary", "Data_Quality",
                  "Reconciliation", "Data_Dictionary"):
        assert workbook[sheet]["A2"].value == SYNTHETIC_BANNER


def test_no_pivot_tables_are_claimed_or_present(workbook):
    # PivotTables are Elvis's exercise. The generated file must not contain or imply any.
    assert all(not ws._pivots for ws in workbook.worksheets)


def test_workbook_build_is_deterministic(pipeline_run, settings):
    path = pipeline_run["paths"].workbook
    first = path.read_bytes()
    build_workbook(pipeline_run["paths"], settings)
    assert path.read_bytes() == first
