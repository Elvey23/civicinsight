"""KPI tests against a small hand-calculated fixture (tests/fixtures/kpi_fixture_cases.csv).

Every expected value below was worked out by hand from the ten fixture cases,
NOT by running the code. Both the Python and the SQL implementation must
produce these values, so a shared logic error cannot pass unnoticed.

Fixture cases (target in brackets):
  800001  rec 2025-01-10  closed 2025-01-15  ( 10)  5 days  -> within target
  800002  rec 2025-02-01  closed 2025-03-03  ( 20) 30 days  -> late
  800003  rec 2025-03-01  open               ( 30) 121 days open at 30 Jun -> overdue
  800004  rec 2025-06-20  open               ( 30) 10 days open at 30 Jun  -> not overdue
  800005  rec 2025-05-10  closed 2025-07-10  ( 14) closed AFTER snapshot -> open at 30 Jun, 51 days -> overdue
  800006  rec 2024-12-20  closed 2025-01-05  ( 10) received before period -> opening backlog; 16 days -> late
  800007  rec 2025-07-02  open               (  7) received AFTER snapshot -> excluded everywhere
  800008  rec 2025-06-30  closed 2025-06-30  (  5) last day of period, 0 days -> within target
  800009  rec 2025-01-01  closed 2025-01-11  ( 10) first day of period, 10 days = target -> within target
  800010  rec 2024-11-01  closed 2024-12-15  ( 28) entirely before period -> excluded
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from src import metrics
from src.build_database import connect, create_schema, load_cases, load_reference_data
from src.clean_data import derive_fields, read_raw
from src.config import MANDATORY_COLUMNS
from src.export_data import SQL_DIR, parse_named_queries, run_query
from src.prepare_geography import load_official_wards

from tests.conftest import FIXTURES

SNAPSHOT = "2025-06-30"

EXPECTED = {
    # Period 1 Jan - 30 Jun 2025
    ("2025-01-01", "2025-06-30"): {
        "received": 7,                    # 800001,02,03,04,05,08,09
        "resolved": 5,                    # 800001,02,06,08,09
        "opening_backlog": 1,             # 800006
        "closing_backlog_calculated": 3,  # 1 + 7 - 5
        "outstanding_at_period_end": 3,   # 800003, 800004, 800005
        "outstanding_at_snapshot": 3,
        "overdue_outstanding_at_snapshot": 2,  # 800003, 800005
        "avg_resolution_days": 12.2,      # (5 + 30 + 16 + 0 + 10) / 5
        "median_resolution_days": 10.0,   # sorted 0, 5, 10, 16, 30
        "within_target_numerator": 3,     # 800001, 800008, 800009
        "within_target_denominator": 5,
        "within_target_rate": 0.6,
    },
    # Q2 only: 1 Apr - 30 Jun 2025
    ("2025-04-01", "2025-06-30"): {
        "received": 3,                    # 800004, 800005, 800008
        "resolved": 1,                    # 800008
        "opening_backlog": 1,             # 800003 (received March, still open)
        "closing_backlog_calculated": 3,  # 1 + 3 - 1
        "outstanding_at_period_end": 3,
        "outstanding_at_snapshot": 3,
        "overdue_outstanding_at_snapshot": 2,
        "avg_resolution_days": 0.0,
        "median_resolution_days": 0.0,
        "within_target_numerator": 1,
        "within_target_denominator": 1,
        "within_target_rate": 1.0,
    },
    # A period with no activity: every rate must be unavailable (None), not zero
    ("2025-02-02", "2025-02-28"): {
        "received": 0,
        "resolved": 0,
        "opening_backlog": 1,             # 800002 (received 1 Feb, closed 3 Mar)
        "closing_backlog_calculated": 1,
        "outstanding_at_period_end": 1,
        "outstanding_at_snapshot": 3,
        "overdue_outstanding_at_snapshot": 2,
        "avg_resolution_days": None,
        "median_resolution_days": None,
        "within_target_numerator": 0,
        "within_target_denominator": 0,
        "within_target_rate": None,
    },
}

EXPECTED_MONTHLY = pd.DataFrame(
    [  # month,   received, resolved, backlog at month end, resolved within target
        ("2025-01", 2, 3, 0, 2),       # rec 800001, 800009; res 800001, 800006, 800009 (800006 late)
        ("2025-02", 1, 0, 1, None),    # rec 800002; nothing resolved -> unavailable
        ("2025-03", 1, 1, 1, 0),       # rec 800003; res 800002 (late); open: 800003
        ("2025-04", 0, 0, 1, None),    # open: 800003
        ("2025-05", 1, 0, 2, None),    # rec 800005; open: 800003, 800005
        ("2025-06", 2, 1, 3, 1),       # rec 800004, 800008; res 800008; open: 800003/04/05
    ],
    columns=["month_label", "received", "resolved", "backlog_at_month_end", "resolved_within_target"],
)


@pytest.fixture(scope="module")
def fixture_cases():
    raw = read_raw(FIXTURES / "kpi_fixture_cases.csv")
    return raw, derive_fields(raw)


@pytest.fixture(scope="module")
def fixture_db(settings, fixture_cases):
    raw, clean = fixture_cases
    conn = connect(":memory:")
    with conn:
        create_schema(conn)
        load_reference_data(conn, settings, load_official_wards(settings), (date(2024, 1, 1), date(2025, 12, 31)))
        load_cases(conn, settings, raw, clean)
    yield conn
    conn.close()


def _check(actual: dict, expected: dict):
    for key, value in expected.items():
        got = actual[key]
        if value is None:
            assert got is None or pd.isna(got), f"{key}: expected unavailable, got {got}"
        else:
            assert got == pytest.approx(value), f"{key}: expected {value}, got {got}"


@pytest.mark.parametrize("period", EXPECTED.keys())
def test_python_kpis_match_hand_calculation(fixture_cases, period):
    _, clean = fixture_cases
    _check(metrics.kpi_summary(clean, *period, SNAPSHOT), EXPECTED[period])


@pytest.mark.parametrize("period", EXPECTED.keys())
def test_sql_kpis_match_hand_calculation(fixture_db, period):
    sql = parse_named_queries(SQL_DIR / "reporting_queries.sql")["rpt_kpi_summary"]
    params = {"period_start": period[0], "period_end": period[1], "snapshot_date": SNAPSHOT}
    row = run_query(fixture_db, sql, params).to_dict("records")[0]
    _check(row, EXPECTED[period])


def _check_monthly(actual: pd.DataFrame):
    assert len(actual) == len(EXPECTED_MONTHLY)
    for column in EXPECTED_MONTHLY.columns:
        for got, want in zip(actual[column], EXPECTED_MONTHLY[column].astype(object)):
            if want is None or (isinstance(want, float) and pd.isna(want)):
                assert got is None or pd.isna(got), (column, got, "unavailable")
            else:
                assert got == want, (column, got, want)


def test_python_monthly_matches_hand_calculation(fixture_cases):
    _, clean = fixture_cases
    _check_monthly(metrics.monthly_summary(clean, "2025-01-01", "2025-06-30", SNAPSHOT))


def test_sql_monthly_matches_hand_calculation(fixture_db):
    sql = parse_named_queries(SQL_DIR / "reporting_queries.sql")["rpt_monthly_summary"]
    params = {"period_start": "2025-01-01", "period_end": "2025-06-30", "snapshot_date": SNAPSHOT}
    _check_monthly(run_query(fixture_db, sql, params))


def test_sql_backlog_methods_agree_on_fixture(fixture_db):
    sql = parse_named_queries(SQL_DIR / "analysis_queries.sql")["q03_backlog_over_time"]
    params = {"period_start": "2025-01-01", "period_end": "2025-06-30", "snapshot_date": SNAPSHOT}
    result = run_query(fixture_db, sql, params)
    assert list(result["backlog_case_method"]) == [0, 1, 1, 1, 2, 3]
    assert list(result["backlog_flow_method"]) == [0, 1, 1, 1, 2, 3]


def test_period_after_snapshot_is_rejected(fixture_cases):
    _, clean = fixture_cases
    with pytest.raises(ValueError):
        metrics.kpi_summary(clean, "2025-01-01", "2025-12-31", SNAPSHOT)


def test_completeness_calculation():
    raw = pd.DataFrame({c: ["x", "x", "x", "x"] for c in MANDATORY_COLUMNS})
    raw.loc[0, "ward_code"] = ""
    raw.loc[1, "ward_code"] = "  "     # whitespace only counts as missing
    result = metrics.completeness(raw, MANDATORY_COLUMNS).set_index("field")
    assert result.at["ward_code", "populated"] == 2
    assert result.at["ward_code", "completeness_pct"] == 50.0
    assert result.at["ALL MANDATORY FIELDS", "populated"] == 4 * 10 - 2
    assert result.at["ALL MANDATORY FIELDS", "completeness_pct"] == 95.0


def test_completeness_of_empty_extract_is_unavailable():
    empty = pd.DataFrame({c: [] for c in MANDATORY_COLUMNS}, dtype=str)
    result = metrics.completeness(empty, MANDATORY_COLUMNS)
    assert result["completeness_pct"].isna().all()


# ------------------------------------------------------------ full dataset
def test_full_dataset_python_and_sql_reconcile(pipeline_run):
    reconciliation = pd.read_csv(pipeline_run["paths"].tables_dir / "kpi_reconciliation.csv")
    assert len(reconciliation) > 100
    assert reconciliation["match"].all(), reconciliation[~reconciliation["match"]]


def test_full_dataset_lifecycle_identity(pipeline_run):
    """With a zero opening backlog: received = resolved + outstanding at snapshot."""
    kpi = pd.read_csv(pipeline_run["paths"].tables_dir / "rpt_kpi_summary.csv").iloc[0]
    assert kpi["opening_backlog"] == 0
    assert kpi["received"] == kpi["resolved"] + kpi["outstanding_at_snapshot"]
    assert kpi["closing_backlog_calculated"] == kpi["outstanding_at_period_end"]


def test_stored_derived_fields_match_dates(pipeline_run):
    conn = connect(pipeline_run["paths"].database)
    try:
        bad = conn.execute("""
            SELECT COUNT(*) FROM fact_cases
            WHERE closed_date IS NOT NULL
              AND (resolution_days <> CAST(julianday(closed_date) - julianday(received_date) AS INTEGER)
                   OR within_target <> (resolution_days <= target_days))
        """).fetchone()[0]
    finally:
        conn.close()
    assert bad == 0
