"""End-to-end pipeline, database integrity, exports and repeat-run tests."""
from __future__ import annotations

import json
import sqlite3

import pandas as pd
import pytest

from src.build_database import connect
from src.config import PROJECT_ROOT, Paths
from src.export_data import parse_named_queries, query_params, run_query
from src.run_pipeline import run


@pytest.fixture()
def db(pipeline_run):
    conn = connect(pipeline_run["paths"].database)
    yield conn
    conn.close()


def _count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# --------------------------------------------------------------- record flow
def test_pipeline_summary(pipeline_run, settings):
    s = pipeline_run["summary"]
    assert s["accepted"] == settings["n_valid_cases"] == 5000
    assert s["raw_rows"] == s["accepted"] + s["quarantined"] + s["duplicates_removed"]
    assert s["quarantined"] == s["defective_rows"]


def test_database_population(db, settings):
    assert _count(db, "fact_cases") == 5000
    assert _count(db, "dim_ward") == 32
    assert _count(db, "dim_service") == len(settings["services"])
    assert _count(db, "dim_date") == 365
    assert _count(db, "stg_cases_raw") == 5082


# ------------------------------------------------------------------ integrity
def test_referential_integrity(db):
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def _valid_fact(**overrides):
    row = dict(case_id="CI25-999999", source_row=1, received_date="2025-03-01", received_date_key=20250301,
               closed_date=None, closed_date_key=None, service_code="ECR", case_type="Littering",
               ward_code="E05011368", priority="Low", case_status="Open",
               intervention_type="Awaiting assessment", outcome="Pending", target_days=14,
               resolution_days=None, within_target=None)
    row.update(overrides)
    return row


def _insert(conn, row):
    columns = ", ".join(row)
    conn.execute(f"INSERT INTO fact_cases ({columns}) VALUES ({', '.join('?' * len(row))})", list(row.values()))


@pytest.mark.parametrize("overrides", [
    {"ward_code": "E99999999"},                                     # unknown ward (FK)
    {"service_code": "XXX"},                                        # unknown service (FK)
    {"received_date": "2030-01-01", "received_date_key": 20300101},  # date not in dim_date (FK)
    {"case_id": "CI25-000001"},                                     # duplicate primary key
    {"priority": "Urgent"},                                         # CHECK domain
    {"target_days": 0},                                             # CHECK target > 0
    {"case_status": "Closed", "closed_date": "2025-02-01", "closed_date_key": 20250201,
     "outcome": "Compliance achieved", "resolution_days": 0, "within_target": 1},  # closed before received
    {"case_status": "Closed"},                                      # closed with no closed_date
    # Codex CX-01: each of these was accepted before the schema was tightened.
    {"case_id": None},                                              # NULL primary key
    {"case_id": "BAD"},                                             # malformed case reference
    {"received_date": "0000-bad"},                                  # not a real date
    {"received_date_key": 20250302},                                # key disagrees with received_date
    {"target_days": 1.5},                                           # not a whole number (STRICT)
    {"target_days": "bad"},                                         # text in an INTEGER column (STRICT)
    {"case_status": "Closed", "closed_date": "2025-03-11", "closed_date_key": 20250311,
     "outcome": "Compliance achieved", "resolution_days": 10, "within_target": 0},  # within_target reversed
    {"case_status": "Closed", "closed_date": "2025-03-11", "closed_date_key": 20250311,
     "outcome": "Compliance achieved", "resolution_days": 3, "within_target": 1},   # wrong resolution_days
])
def test_database_rejects_invalid_rows(pipeline_run, overrides):
    conn = connect(pipeline_run["paths"].database)
    try:
        free_row = conn.execute("SELECT source_row FROM dq_quarantine LIMIT 1").fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            _insert(conn, _valid_fact(source_row=free_row, **overrides))
    finally:
        conn.rollback()
        conn.close()


def test_a_valid_row_is_accepted_by_the_constraints(pipeline_run):
    """Guards the test above: the base row itself must be valid."""
    conn = connect(pipeline_run["paths"].database)
    try:
        free_row = conn.execute("SELECT source_row FROM dq_quarantine LIMIT 1").fetchone()[0]
        _insert(conn, _valid_fact(source_row=free_row))
    finally:
        conn.rollback()
        conn.close()


# ---------------------------------------------------------------- SQL / exports
def test_every_named_query_executes(db, settings):
    for file_name in ("analysis_queries.sql", "reporting_queries.sql"):
        queries = parse_named_queries(PROJECT_ROOT / "sql" / file_name)
        assert queries, file_name
        for name, sql in queries.items():
            result = run_query(db, sql, query_params(settings))
            assert len(result.columns) > 0, name


def test_source_reconciliation_all_pass(pipeline_run):
    checks = pd.read_csv(pipeline_run["paths"].tables_dir / "q12_source_reconciliation.csv")
    assert len(checks) == 9
    assert (checks["status"] == "PASS").all(), checks


def test_backlog_two_methods_agree(pipeline_run):
    backlog = pd.read_csv(pipeline_run["paths"].tables_dir / "q03_backlog_over_time.csv")
    assert len(backlog) == 12
    assert (backlog["backlog_flow_method"] == backlog["backlog_case_method"]).all()


def test_model_exports_match_database(pipeline_run, db):
    model = pipeline_run["paths"].model_dir
    fact = pd.read_csv(model / "fact_cases.csv")
    assert len(fact) == _count(db, "fact_cases")
    assert fact["case_id"].is_unique
    assert len(pd.read_csv(model / "dim_ward.csv")) == 32
    assert len(pd.read_csv(model / "dq_quarantine_detail.csv")) == _count(db, "dq_quarantine")
    # whole numbers are written as whole numbers (e.g. "12", not "12.0") even where some are blank
    as_text = pd.read_csv(model / "fact_cases.csv", dtype=str, keep_default_na=False)
    assert as_text["resolution_days"].str.fullmatch(r"\d*").all()
    assert (as_text["resolution_days"] == "").sum() == (as_text["closed_date"] == "").sum()


def test_gis_export_covers_every_ward_and_reconciles(pipeline_run, settings):
    gis = pd.read_csv(pipeline_run["paths"].gis_dir / "ward_case_summary.csv")
    with open(PROJECT_ROOT / settings["geography"]["source_boundaries"], encoding="utf-8") as handle:
        boundary_codes = {f["properties"]["WD25CD"] for f in json.load(handle)["features"]}
    assert set(gis["ward_code"]) == boundary_codes                 # every row joins to a boundary
    assert gis["received"].sum() == 5000
    service_columns = [c for c in gis.columns if c.startswith("received_")]
    assert (gis[service_columns].sum(axis=1) == gis["received"]).all()


def test_cross_output_totals_agree(pipeline_run):
    tables = pipeline_run["paths"].tables_dir
    total = pd.read_csv(tables / "rpt_kpi_summary.csv").at[0, "received"]
    assert pd.read_csv(tables / "rpt_service_kpis.csv")["received"].sum() == total
    assert pd.read_csv(tables / "rpt_monthly_summary.csv")["received"].sum() == total
    assert pd.read_csv(tables / "rpt_ward_summary.csv")["received"].sum() == total
    assert pd.read_csv(tables / "q01_monthly_received.csv")["received"].sum() == total
    assert len(pd.read_csv(pipeline_run["paths"].clean_cases)) == total


def test_simulated_return_is_clearly_labelled(pipeline_run):
    ret = pd.read_csv(pipeline_run["paths"].tables_dir / "simulated_reporting_return.csv")
    assert ret["return_label"].str.contains("SIMULATED").all()
    assert ret["return_label"].str.contains("NOT A STATUTORY RETURN").all()
    assert (ret["review_status"] == "Draft - awaiting analyst review").all()
    assert (ret["python_sql_reconciled"] == "Yes").all()


def test_data_quality_report_generated_from_results(pipeline_run):
    text = (pipeline_run["paths"].reports_dir / "data_quality_report.md").read_text(encoding="utf-8")
    assert "Generated automatically" in text
    assert "SYNTHETIC" in text
    assert "| quarantined | 67 |" in text


# ---------------------------------------------------------------- repeat runs
def test_repeat_run_does_not_duplicate_and_is_identical(pipeline_run, settings):
    paths: Paths = pipeline_run["paths"]
    clean_before = paths.clean_cases.read_bytes()
    tables_before = {p.name: p.read_bytes() for p in paths.tables_dir.glob("*.csv")}
    run(settings, output_root=pipeline_run["root"], verbose=False)
    conn = connect(paths.database)
    try:
        assert _count(conn, "fact_cases") == 5000
        assert _count(conn, "stg_cases_raw") == 5082
    finally:
        conn.close()
    assert paths.clean_cases.read_bytes() == clean_before
    assert {p.name: p.read_bytes() for p in paths.tables_dir.glob("*.csv")} == tables_before


def test_sql_exercise_solutions_execute(db, settings):
    solutions = parse_named_queries(PROJECT_ROOT / "sql" / "exercises" / "solutions" / "solutions.sql")
    assert len(solutions) >= 3
    for name, sql in solutions.items():
        assert len(run_query(db, sql, query_params(settings))) > 0, name


def test_seed_override_is_recorded_in_the_report(tmp_path, settings):
    # Codex CX-06: the report must show the seed actually used, not the configured one.
    from src.run_pipeline import run
    run(settings, output_root=tmp_path, seed=123, verbose=False)
    report = (tmp_path / "reports" / "data_quality_report.md").read_text(encoding="utf-8")
    assert "Generator seed: 123" in report
    assert f"Generator seed: {settings['seed']}" not in report
    assert settings["seed"] != 123
