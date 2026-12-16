"""Run the SQL queries, export clean CSVs and reconcile Python against SQL.

Exports
-------
outputs/tables/<query>.csv        one file per named query in sql/*.sql
data/processed/model/*.csv        star-schema tables for Power BI / Excel
data/processed/gis/ward_case_summary.csv   ward aggregates for the QGIS join
outputs/tables/kpi_reconciliation.csv      Python vs SQL KPI comparison
outputs/tables/simulated_reporting_return.csv   SIMULATED internal return
reports/data_quality_report.md    generated from the actual results
"""
from __future__ import annotations

import math
import re
import sqlite3
from pathlib import Path

import pandas as pd

from src import metrics
from src.config import MANDATORY_COLUMNS, SQL_DIR, Paths

MODEL_TABLES = {
    "dim_date": "SELECT * FROM dim_date ORDER BY date_key",
    "dim_service": "SELECT * FROM dim_service ORDER BY service_code",
    "dim_ward": "SELECT * FROM dim_ward ORDER BY ward_code",
    "fact_cases": "SELECT * FROM fact_cases ORDER BY case_id",
    "dq_quarantine_detail": "SELECT * FROM vw_quarantine_detail ORDER BY source_row",
    "dq_rule_failures": "SELECT * FROM dq_rule_failures ORDER BY failure_id",
    "dq_corrections": "SELECT * FROM dq_corrections ORDER BY correction_id",
    "dq_rule_catalogue": "SELECT * FROM dq_rule_catalogue ORDER BY rule_id",
    "etl_stage_counts": "SELECT * FROM etl_stage_counts ORDER BY stage_order",
}
SIMULATED_LABEL = "SIMULATED INTERNAL RETURN - SYNTHETIC DATA - NOT A STATUTORY RETURN"


def parse_named_queries(path: Path) -> dict[str, str]:
    """Split a .sql file into {name: sql} using '-- name: <name>' markers."""
    queries: dict[str, str] = {}
    name, lines = None, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        marker = re.match(r"--\s*name:\s*(\w+)", line)
        if marker:
            if name:
                queries[name] = "\n".join(lines).strip()
            name, lines = marker.group(1), []
        elif name:
            lines.append(line)
    if name:
        queries[name] = "\n".join(lines).strip()
    return queries


def query_params(settings: dict) -> dict:
    return {
        "period_start": settings["period_start"],
        "period_end": settings["period_end"],
        "snapshot_date": settings["snapshot_date"],
        "min_resolved": settings["analysis"]["investigation_min_resolved"],
        "gap_pp": settings["analysis"]["investigation_gap_percentage_points"],
    }


def run_query(conn: sqlite3.Connection, sql: str, params: dict) -> pd.DataFrame:
    # numpy_nullable keeps whole numbers as integers even when some are NULL.
    return pd.read_sql_query(sql, conn, params=params, dtype_backend="numpy_nullable")


def run_all_queries(conn, settings: dict) -> dict[str, pd.DataFrame]:
    params = query_params(settings)
    results = {}
    for file_name in ("analysis_queries.sql", "reporting_queries.sql"):
        for name, sql in parse_named_queries(SQL_DIR / file_name).items():
            results[name] = run_query(conn, sql, params)
    return results


def _same(a, b, tolerance=1e-9) -> bool:
    a_missing = a is None or (isinstance(a, float) and math.isnan(a)) or a is pd.NA
    b_missing = b is None or (isinstance(b, float) and math.isnan(b)) or b is pd.NA
    if a_missing or b_missing:
        return a_missing and b_missing
    return abs(float(a) - float(b)) <= tolerance


def reconcile_kpis(results: dict[str, pd.DataFrame], clean: pd.DataFrame, raw: pd.DataFrame,
                   settings: dict) -> pd.DataFrame:
    """Compare every KPI calculated in Python with the same KPI calculated in SQL."""
    period = (settings["period_start"], settings["period_end"], settings["snapshot_date"])
    rows = []

    def add(scope, metric, python_value, sql_value):
        rows.append({"scope": scope, "metric": metric, "python_value": python_value, "sql_value": sql_value,
                     "match": _same(python_value, sql_value)})

    python_summary = metrics.kpi_summary(clean, *period)
    sql_summary = results["rpt_kpi_summary"].iloc[0]
    for metric, value in python_summary.items():
        add("overall", metric, value, sql_summary[metric])

    codes = {s["name"]: s["code"] for s in settings["services"]}
    by_service = metrics.kpis_by(clean.assign(service_code=clean["service_category"].map(codes)),
                                 "service_code", *period).set_index("service_code")
    sql_service = results["rpt_service_kpis"].set_index("service_code")
    for code in sql_service.index:
        for metric in ("received", "resolved", "outstanding_at_snapshot", "overdue_outstanding_at_snapshot",
                       "within_target_numerator", "within_target_denominator", "avg_resolution_days",
                       "median_resolution_days"):
            add(f"service {code}", metric, by_service.at[code, metric], sql_service.at[code, metric])

    python_monthly = metrics.monthly_summary(clean, *period).set_index("month_label")
    sql_monthly = results["rpt_monthly_summary"].set_index("month_label")
    for month in sql_monthly.index:
        for metric in ("received", "resolved", "backlog_at_month_end", "resolved_within_target"):
            add(f"month {month}", metric, python_monthly.at[month, metric], sql_monthly.at[month, metric])

    by_ward = metrics.kpis_by(clean, "ward_code", *period).set_index("ward_code")
    sql_ward = results["rpt_ward_summary"].set_index("ward_code")
    add("wards", "sum of ward received", int(by_ward["received"].sum()), int(sql_ward["received"].sum()))
    for ward in sql_ward.index:
        python_received = int(by_ward.at[ward, "received"]) if ward in by_ward.index else 0
        add(f"ward {ward}", "received", python_received, sql_ward.at[ward, "received"])

    python_completeness = metrics.completeness(raw, MANDATORY_COLUMNS).set_index("field")
    sql_completeness = results["rpt_field_completeness"].set_index("field")
    # Numerator, denominator AND the reported percentage, so a wrong percentage can't be
    # labelled reconciled just because the counts agree (Codex CX-04).
    for field in python_completeness.index:
        for column in ("populated", "total_rows", "completeness_pct"):
            add("completeness", f"{field} {column}", python_completeness.at[field, column],
                sql_completeness.at[field, column])

    return pd.DataFrame(rows)


def simulated_reporting_return(results: dict[str, pd.DataFrame], reconciliation: pd.DataFrame,
                               settings: dict) -> pd.DataFrame:
    """A SIMULATED internal reporting return showing traceability and sign-off fields."""
    kpi = results["rpt_kpi_summary"].to_dict("records")[0]   # keeps integers as integers
    matches = {(r.scope, r.metric): bool(r.match) for r in reconciliation.itertuples(index=False)}

    def rounded(value, digits):
        # Unavailable (no eligible cases) stays blank rather than raising or becoming 0 (CX-11).
        return None if value is None or pd.isna(value) else round(float(value), digits)

    completeness = results["rpt_field_completeness"].set_index("field")
    checks = results["q12_source_reconciliation"]
    source_ok = bool((checks["status"] == "PASS").all())
    rate = kpi["within_target_rate"]
    lines = [
        ("CI-01", "Cases received", kpi["received"], "count", "received", "rpt_kpi_summary"),
        ("CI-02", "Cases resolved", kpi["resolved"], "count", "resolved", "rpt_kpi_summary"),
        ("CI-03", "Outstanding cases at snapshot", kpi["outstanding_at_snapshot"], "count",
         "outstanding_at_snapshot", "rpt_kpi_summary"),
        ("CI-04", "Overdue outstanding cases at snapshot", kpi["overdue_outstanding_at_snapshot"], "count",
         "overdue_outstanding_at_snapshot", "rpt_kpi_summary"),
        ("CI-05", "Resolved within target", None if pd.isna(rate) else round(100 * rate, 1), "%",
         "within_target_rate", "rpt_kpi_summary"),
        ("CI-06", "Average resolution time", rounded(kpi["avg_resolution_days"], 1), "calendar days",
         "avg_resolution_days", "rpt_kpi_summary"),
        ("CI-07", "Median resolution time", rounded(kpi["median_resolution_days"], 1), "calendar days",
         "median_resolution_days", "rpt_kpi_summary"),
        ("CI-08", "Mandatory field completeness (raw extract)",
         rounded(completeness.at["ALL MANDATORY FIELDS", "completeness_pct"], 2), "%",
         [("completeness", f"ALL MANDATORY FIELDS {c}") for c in ("populated", "total_rows", "completeness_pct")],
         "rpt_field_completeness"),
    ]
    rows = []
    for code, name, value, unit, metric_key, source in lines:
        keys = metric_key if isinstance(metric_key, list) else [("overall", metric_key)]
        # A metric with no reconciliation entry counts as NOT reconciled (CX-04).
        reconciled = all(matches.get(key, False) for key in keys) and source_ok
        rows.append({
            "return_label": SIMULATED_LABEL,
            "reporting_period": f"{settings['period_start']} to {settings['period_end']}",
            "snapshot_date": settings["snapshot_date"],
            "metric_code": code,
            "metric_name": name,
            "value": value,
            "unit": unit,
            "definition_reference": "docs/KPI_DEFINITIONS.md",
            "source_query": f"sql/reporting_queries.sql :: {source}",
            "python_sql_reconciled": "Yes" if reconciled else "NO - investigate",
            "source_totals_reconciled": "Yes" if source_ok else "NO - investigate",
            "review_status": "Draft - awaiting analyst review",
            "prepared_by": "Automated pipeline",
            "reviewed_by": "",
        })
    return pd.DataFrame(rows)


def _markdown_table(df: pd.DataFrame) -> str:
    def cell(value):
        return "" if value is None or value is pd.NA or (isinstance(value, float) and math.isnan(value)) \
            else str(value).replace("|", "\\|")
    header = "| " + " | ".join(df.columns) + " |"
    divider = "| " + " | ".join("---" for _ in df.columns) + " |"
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([header, divider, *body])


def write_data_quality_report(path: Path, results: dict[str, pd.DataFrame], corrections: pd.DataFrame,
                              settings: dict) -> None:
    stages = results["rpt_etl_stage_counts"][["stage", "records", "description"]]
    rules = results["rpt_data_quality_rules"][["rule_id", "rule_name", "records_failing_rule",
                                               "records_with_rule_as_primary_reason"]]
    completeness = results["rpt_field_completeness"]
    reconciliation = results["q12_source_reconciliation"][["check_name", "expected", "actual", "status"]]
    correction_summary = (corrections.groupby(["field", "correction"]).size().reset_index(name="values_corrected")
                          if len(corrections) else pd.DataFrame(columns=["field", "correction", "values_corrected"]))
    text = f"""# Data quality report

> **Generated automatically by `src/export_data.py` from the actual pipeline results. Do not edit by hand.**
> All records are SYNTHETIC. The defects were injected on purpose by `src/generate_data.py` to
> demonstrate validation. They are not findings about any real system.

- Reporting period: {settings['period_start']} to {settings['period_end']}
- Extract snapshot: {settings['snapshot_date']}
- Generator seed: {settings['seed']} (the same seed always reproduces this report exactly)

## 1. Record flow through the pipeline

{_markdown_table(stages)}

## 2. Corrections applied (record kept)

Only changes that cannot alter meaning were applied: trimming whitespace and standardising
letter case to a known valid value. Each change is logged in `dq_corrections`.

{_markdown_table(correction_summary)}

## 3. Validation rules and quarantine

A record failing any rule is quarantined, not deleted or guessed. Its primary reason is the
failed rule with the lowest ID. A record can fail more than one rule.

{_markdown_table(rules)}

## 4. Completeness of mandatory fields (raw extract, before cleaning)

`completeness_pct = populated values / total rows x 100`. `closed_date` is excluded because it is
only required for closed cases (rule DQ10 checks that).

{_markdown_table(completeness)}

## 5. Source reconciliation

{_markdown_table(reconciliation)}

## 6. Limitations

- The defect types and their frequencies are configured in `config/settings.json`. Real extracts
  would contain different, less predictable problems.
- Exact duplicates were removed automatically because they are identical in every field.
  Records that share a `case_id` but differ in content were quarantined, because the correct
  version cannot be determined from the data alone.
- Quarantined records would normally go back to the source system owner for correction. That
  is simulated here, not performed.
"""
    path.write_text(text, encoding="utf-8")


def export_all(conn, paths: Paths, settings: dict, clean, raw, corrections) -> dict:
    results = run_all_queries(conn, settings)
    for name, frame in results.items():
        frame.to_csv(paths.tables_dir / f"{name}.csv", index=False)

    for name, sql in MODEL_TABLES.items():
        run_query(conn, sql, {}).to_csv(paths.model_dir / f"{name}.csv", index=False)
    results["rpt_ward_summary"].to_csv(paths.gis_dir / "ward_case_summary.csv", index=False)

    reconciliation = reconcile_kpis(results, clean, raw, settings)
    reconciliation.to_csv(paths.tables_dir / "kpi_reconciliation.csv", index=False)
    simulated_reporting_return(results, reconciliation, settings).to_csv(
        paths.tables_dir / "simulated_reporting_return.csv", index=False)
    write_data_quality_report(paths.reports_dir / "data_quality_report.md", results, corrections, settings)
    return {"results": results, "reconciliation": reconciliation}
