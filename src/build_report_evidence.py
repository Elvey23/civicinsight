"""Write the evidence pack for the management insight report.

reports/management_report_evidence.md is rebuilt on every run from the
published output tables (outputs/tables/*.csv), so its numbers can never
drift from the data. It contains OBSERVATIONS ONLY: tables and counts, with
no interpretation, hypotheses or recommendations. Those belong in
reports/management_insight_report.md, which the candidate writes and which
this module never touches.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import Paths
from src.export_data import _markdown_table

EVIDENCE_FILE = "management_report_evidence.md"


def _pct(rate) -> str:
    """0.7726 -> '77.3%'; a missing rate is shown as unavailable, never 0."""
    return "unavailable" if pd.isna(rate) else f"{rate * 100:.1f}%"


def _days(value) -> str:
    return "unavailable" if pd.isna(value) else f"{value:.1f}"


def build_evidence(paths: Paths, settings: dict) -> Path:
    t = paths.tables_dir
    kpi = pd.read_csv(t / "rpt_kpi_summary.csv").iloc[0]
    services = pd.read_csv(t / "rpt_service_kpis.csv")
    monthly = pd.read_csv(t / "rpt_monthly_summary.csv")
    flags = pd.read_csv(t / "q11_service_months_requiring_investigation.csv")
    overdue = pd.read_csv(t / "q08_overdue_outstanding_cases.csv")
    wards = pd.read_csv(t / "rpt_ward_summary.csv")
    interventions = pd.read_csv(t / "q09_outcomes_by_intervention.csv")
    stages = pd.read_csv(t / "rpt_etl_stage_counts.csv")
    analysis = settings["analysis"]

    overview = pd.DataFrame([
        ("Cases received", f"{kpi.received:,}"),
        ("Cases resolved", f"{kpi.resolved:,}"),
        ("Opening backlog", f"{kpi.opening_backlog:,} (simulation starts empty, see KPI_DEFINITIONS §4)"),
        ("Outstanding at snapshot", f"{kpi.outstanding_at_snapshot:,}"),
        ("Overdue outstanding at snapshot", f"{kpi.overdue_outstanding_at_snapshot:,}"),
        ("Resolved within target", f"{_pct(kpi.within_target_rate)} "
                                   f"({kpi.within_target_numerator:,} / {kpi.within_target_denominator:,})"),
        ("Mean / median resolution (calendar days)",
         f"{_days(kpi.avg_resolution_days)} / {_days(kpi.median_resolution_days)}"),
    ], columns=["Measure", "Value"])

    service_table = pd.DataFrame({
        "Service": services.service_category,
        "Received": services.received,
        "Resolved": services.resolved,
        "Within target": [_pct(r) for r in services.within_target_rate],
        "Mean days": [_days(v) for v in services.avg_resolution_days],
        "Median days": [_days(v) for v in services.median_resolution_days],
        "Outstanding": services.outstanding_at_snapshot,
        "Overdue": services.overdue_outstanding_at_snapshot,
    })

    monthly_table = monthly[["month_label", "received", "resolved", "backlog_at_month_end",
                             "within_target_pct", "avg_resolution_days"]].rename(columns={
        "month_label": "Month", "received": "Received", "resolved": "Resolved",
        "backlog_at_month_end": "Backlog at month end", "within_target_pct": "Within target %",
        "avg_resolution_days": "Mean days"})

    overdue_table = (overdue.groupby("service_category")
                     .agg(overdue_cases=("case_id", "count"), max_days_over_target=("days_over_target", "max"))
                     .reset_index()
                     .sort_values(["overdue_cases", "service_category"], ascending=[False, True])
                     .rename(columns={"service_category": "Service", "overdue_cases": "Overdue cases",
                                      "max_days_over_target": "Most days over target"}))

    ward_cols = {"ward_name": "Ward", "ward_code": "Ward code", "received": "Received",
                 "within_target_pct": "Within target %"}
    by_volume = wards.sort_values(["received", "ward_name"], ascending=[False, True])
    top_wards = by_volume.head(5)[list(ward_cols)].rename(columns=ward_cols)
    bottom_wards = by_volume.tail(5)[list(ward_cols)].rename(columns=ward_cols)

    intervention_table = interventions[["intervention_type", "outcome", "cases", "pct_of_intervention",
                                        "caution"]].rename(columns={
        "intervention_type": "Intervention", "outcome": "Outcome", "cases": "Cases",
        "pct_of_intervention": "% of intervention", "caution": "Caution"})

    lines = [
        "# Management report evidence pack",
        "",
        "> **SYNTHETIC DATA.** Generated automatically by `src/build_report_evidence.py` from",
        "> `outputs/tables/*.csv` on every pipeline run. Do not edit: changes are overwritten.",
        "> It describes a simulation, not any real council service, and contains **observations only**.",
        "> Interpretation, hypotheses and recommendations go in `reports/management_insight_report.md`.",
        "",
        f"Reporting period {kpi.period_start} to {kpi.period_end}. Snapshot {kpi.snapshot_date}.",
        "",
        "## E1. KPI overview",
        "",
        _markdown_table(overview),
        "",
        "## E2. Service performance",
        "",
        "Source: `rpt_service_kpis.csv`. Within target = resolved cases closed within their target.",
        "",
        _markdown_table(service_table),
        "",
        "## E3. Monthly performance",
        "",
        "Source: `rpt_monthly_summary.csv`. Received by received date; resolved and within target by closed date.",
        "",
        _markdown_table(monthly_table),
        "",
        "## E4. Service-months flagged by the investigation rule",
        "",
        f"Rule (an analyst threshold, not a standard): month within-target % at least "
        f"{analysis['investigation_gap_percentage_points']} percentage points below the service's annual figure, "
        f"with at least {analysis['investigation_min_resolved']} resolved cases. "
        f"Source: `q11_service_months_requiring_investigation.csv`. {len(flags)} service-months flagged.",
        "",
        _markdown_table(flags.rename(columns={
            "service_category": "Service", "month_label": "Month", "resolved": "Resolved",
            "month_within_target_pct": "Month %", "service_annual_within_target_pct": "Annual %",
            "gap_pp": "Gap (pp)"})),
        "",
        "## E5. Overdue outstanding cases at the snapshot",
        "",
        f"Source: `q08_overdue_outstanding_cases.csv`. {len(overdue)} cases in total.",
        "",
        _markdown_table(overdue_table),
        "",
        "## E6. Ward volumes (raw, unadjusted counts)",
        "",
        "Source: `rpt_ward_summary.csv`. Cases were assigned to wards **at random** in the simulation, and",
        "counts are not adjusted for population, area or businesses. They do not indicate risk or compliance.",
        "",
        "Highest five by cases received:",
        "",
        _markdown_table(top_wards),
        "",
        "Lowest five by cases received:",
        "",
        _markdown_table(bottom_wards),
        "",
        "## E7. Outcomes by intervention (association only)",
        "",
        "Source: `q09_outcomes_by_intervention.csv`. In the simulation, each case's intervention is drawn",
        "from service-specific probabilities, and its outcome is then drawn from intervention-specific",
        "probabilities (`config/settings.json`). These percentages therefore reflect the configured",
        "probabilities. They show association only, and cannot show whether any intervention works.",
        "",
        _markdown_table(intervention_table),
        "",
        "## E8. Data quality",
        "",
        "Source: `rpt_etl_stage_counts.csv`. Full detail in `reports/data_quality_report.md`.",
        "",
        _markdown_table(stages[["stage", "records", "description"]].rename(columns={
            "stage": "Stage", "records": "Records", "description": "Description"})),
        "",
        "## E9. Simulated reporting return",
        "",
        "`outputs/tables/simulated_reporting_return.csv`: SIMULATED INTERNAL RETURN, SYNTHETIC DATA,",
        "NOT A STATUTORY RETURN. Status \"Draft - awaiting analyst review\"; `reviewed_by` is left for you.",
        "",
    ]
    path = paths.reports_dir / EVIDENCE_FILE
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
