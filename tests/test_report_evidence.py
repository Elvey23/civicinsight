"""Tests for the management report evidence pack (src/build_report_evidence.py).

Expected values are recalculated here straight from the case dates in
fact_cases.csv with pandas. They do not use the stored within_target column,
the SQL queries or the report code.
"""
from __future__ import annotations

import pandas as pd
import pytest

from src.build_report_evidence import EVIDENCE_FILE, _pct, build_evidence
from src.config import Paths

SNAPSHOT = pd.Timestamp("2025-12-31")


@pytest.fixture(scope="module")
def evidence(pipeline_run) -> str:
    return (pipeline_run["paths"].reports_dir / EVIDENCE_FILE).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def cases(pipeline_run) -> pd.DataFrame:
    paths: Paths = pipeline_run["paths"]
    df = pd.read_csv(paths.model_dir / "fact_cases.csv", parse_dates=["received_date", "closed_date"])
    services = pd.read_csv(paths.model_dir / "dim_service.csv")
    return df.merge(services, on="service_code")


def _section(text: str, heading: str) -> str:
    start = text.index(f"## {heading}")
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else None]


def _table_rows(section: str) -> list[list[str]]:
    """Data rows of every markdown table in a section (header and divider rows skipped)."""
    lines = [line for line in section.splitlines() if line.startswith("| ")]
    is_divider = [set(line.replace("|", "").split()) == {"---"} for line in lines]
    rows = [line for i, line in enumerate(lines)
            if not is_divider[i] and not (i + 1 < len(lines) and is_divider[i + 1])]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows]


def test_pct_distinguishes_unavailable_from_zero():
    assert _pct(float("nan")) == "unavailable"
    assert _pct(0.0) == "0.0%"
    assert _pct(0.7726) == "77.3%"


def test_evidence_is_labelled_synthetic_and_observational(evidence):
    assert "SYNTHETIC DATA" in evidence
    assert "observations only" in evidence
    assert "management_insight_report.md" in evidence


def test_headline_kpis_match_independent_calculation(evidence, cases):
    resolved = cases[cases.closed_date.notna() & (cases.closed_date <= SNAPSHOT)]
    days = (resolved.closed_date - resolved.received_date).dt.days
    within = int((days <= resolved.target_days).sum())
    open_cases = cases[cases.closed_date.isna() | (cases.closed_date > SNAPSHOT)]
    overdue = int(((SNAPSHOT - open_cases.received_date).dt.days > open_cases.target_days).sum())

    overview = _section(evidence, "E1.")
    assert f"| Cases received | {len(cases):,} |" in overview
    assert f"| Cases resolved | {len(resolved):,} |" in overview
    assert f"| Outstanding at snapshot | {len(open_cases):,} |" in overview
    assert f"| Overdue outstanding at snapshot | {overdue:,} |" in overview
    rate = f"{within / len(resolved) * 100:.1f}%"
    assert f"| Resolved within target | {rate} ({within:,} / {len(resolved):,}) |" in overview
    assert f"{days.mean():.1f} / {days.median():.1f}" in overview


def test_overdue_by_service_matches_independent_calculation(evidence, cases):
    open_cases = cases[cases.closed_date.isna() | (cases.closed_date > SNAPSHOT)].copy()
    open_cases["over"] = (SNAPSHOT - open_cases.received_date).dt.days - open_cases.target_days
    overdue = open_cases[open_cases.over > 0]
    expected = {name: (len(g), int(g.over.max())) for name, g in overdue.groupby("service_category")}

    rows = _table_rows(_section(evidence, "E5."))
    assert {r[0]: (int(r[1]), int(r[2])) for r in rows} == expected


def test_ward_rankings_match_independent_calculation(evidence, cases, pipeline_run):
    wards = pd.read_csv(pipeline_run["paths"].model_dir / "dim_ward.csv")
    counts = cases.groupby("ward_code").size().rename("n").reset_index().merge(wards, on="ward_code")
    ordered = counts.sort_values(["n", "ward_name"], ascending=[False, True])

    rows = _table_rows(_section(evidence, "E6."))
    assert len(rows) == 10
    top, bottom = rows[:5], rows[5:]
    assert [(r[0], int(r[2])) for r in top] == list(zip(ordered.ward_name.head(5), ordered.n.head(5)))
    assert [(r[0], int(r[2])) for r in bottom] == list(zip(ordered.ward_name.tail(5), ordered.n.tail(5)))


def test_service_table_covers_every_service_and_totals_reconcile(evidence, cases):
    rows = _table_rows(_section(evidence, "E2."))
    assert sorted(r[0] for r in rows) == sorted(cases.service_category.unique())
    assert sum(int(r[1]) for r in rows) == len(cases)
    expected = cases.groupby("service_category").size().to_dict()
    assert {r[0]: int(r[1]) for r in rows} == expected


def test_pipeline_never_writes_the_candidate_report(pipeline_run):
    # The temporary pipeline root starts empty, so if the pipeline wrote the
    # candidate's report it would exist here.
    assert not (pipeline_run["paths"].reports_dir / "management_insight_report.md").exists()


def test_evidence_build_is_deterministic(pipeline_run, settings):
    paths: Paths = pipeline_run["paths"]
    path = paths.reports_dir / EVIDENCE_FILE
    before = path.read_bytes()
    build_evidence(paths, settings)
    assert path.read_bytes() == before


def test_intervention_section_describes_the_simulation_accurately(evidence, settings):
    # Codex CX-09: interventions ARE drawn at random (from configured probabilities), so the
    # text must not say otherwise, and it must keep the warning against causal reading.
    e7 = _section(evidence, "E7.")
    assert "not randomly assigned" not in e7
    assert "probabilities" in e7 and "association only" in e7
    assert all("interventions" in service for service in settings["services"])
    assert settings["simulation"]["outcome_weights_by_intervention"]
