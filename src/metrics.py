"""Python implementation of the KPIs defined in docs/KPI_DEFINITIONS.md.

The SQL queries in sql/reporting_queries.sql implement the same definitions
separately. The pipeline compares the two, and tests check both against small
hand-calculated fixtures, so an error in one implementation cannot hide behind
the other.

Conventions
-----------
* All period bounds are inclusive calendar dates.
* A KPI that cannot be calculated (e.g. no resolved cases) is returned as None,
  never as 0, so "unavailable" is distinguishable from "zero".
"""
from __future__ import annotations

import pandas as pd

from src.config import WHITESPACE


def prepare(cases: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with real date and numeric types (accepts text or typed input)."""
    df = cases.copy()
    for column in ("received_date", "closed_date"):
        values = df[column]
        if not pd.api.types.is_datetime64_any_dtype(values):
            values = values.mask(values.astype(str).str.strip().isin(["", "nan", "NaT", "None", "<NA>"]))
        df[column] = pd.to_datetime(values)
    df["target_days"] = pd.to_numeric(df["target_days"], errors="coerce")
    return df


def _bounds(period_start, period_end, snapshot_date):
    start, end, snapshot = (pd.Timestamp(v) for v in (period_start, period_end, snapshot_date))
    if start > end:
        raise ValueError("period_start must not be after period_end")
    if end > snapshot:
        raise ValueError("period_end must not be after the snapshot date: later activity is not yet known")
    return start, end, snapshot


def outstanding_mask(df: pd.DataFrame, at: pd.Timestamp) -> pd.Series:
    """Received on or before `at` and not closed on or before `at`."""
    return (df["received_date"] <= at) & (df["closed_date"].isna() | (df["closed_date"] > at))


def kpi_summary(cases: pd.DataFrame, period_start, period_end, snapshot_date) -> dict:
    df = prepare(cases)
    start, end, snapshot = _bounds(period_start, period_end, snapshot_date)

    received = df.loc[df["received_date"].between(start, end), "case_id"].nunique()

    resolved = df[df["closed_date"].notna() & df["closed_date"].between(start, end)]
    resolution_days = (resolved["closed_date"] - resolved["received_date"]).dt.days
    has_target = resolved["target_days"].notna() & (resolved["target_days"] > 0)
    within_numerator = int((resolution_days[has_target] <= resolved.loc[has_target, "target_days"]).sum())
    within_denominator = int(has_target.sum())

    opening = int(((df["received_date"] < start) &
                   (df["closed_date"].isna() | (df["closed_date"] >= start))).sum())

    outstanding = df[outstanding_mask(df, snapshot)]
    elapsed = (snapshot - outstanding["received_date"]).dt.days
    target_ok = outstanding["target_days"].notna() & (outstanding["target_days"] > 0)
    overdue = int((target_ok & (elapsed > outstanding["target_days"])).sum())

    resolved_count = int(resolved["case_id"].nunique())
    return {
        "received": int(received),
        "resolved": resolved_count,
        "opening_backlog": opening,
        "closing_backlog_calculated": opening + int(received) - resolved_count,
        "outstanding_at_period_end": int(outstanding_mask(df, end).sum()),
        "outstanding_at_snapshot": int(len(outstanding)),
        "overdue_outstanding_at_snapshot": overdue,
        "avg_resolution_days": float(resolution_days.mean()) if len(resolution_days) else None,
        "median_resolution_days": float(resolution_days.median()) if len(resolution_days) else None,
        "within_target_numerator": within_numerator,
        "within_target_denominator": within_denominator,
        "within_target_rate": within_numerator / within_denominator if within_denominator else None,
    }


def kpis_by(cases: pd.DataFrame, column: str, period_start, period_end, snapshot_date) -> pd.DataFrame:
    """kpi_summary for each value of `column` (e.g. service_code or ward_code)."""
    rows = []
    for value, group in cases.groupby(column, sort=True):
        rows.append({column: value, **kpi_summary(group, period_start, period_end, snapshot_date)})
    return pd.DataFrame(rows)


def monthly_summary(cases: pd.DataFrame, period_start, period_end, snapshot_date) -> pd.DataFrame:
    df = prepare(cases)
    start, end, _ = _bounds(period_start, period_end, snapshot_date)
    rows = []
    for month_start in pd.date_range(start.replace(day=1), end, freq="MS"):
        lo = max(month_start, start)
        hi = min(month_start + pd.offsets.MonthEnd(0), end)
        resolved = df[df["closed_date"].notna() & df["closed_date"].between(lo, hi)]
        days = (resolved["closed_date"] - resolved["received_date"]).dt.days
        rows.append({
            "month_label": month_start.strftime("%Y-%m"),
            "received": int(df["received_date"].between(lo, hi).sum()),
            "resolved": int(len(resolved)),
            "backlog_at_month_end": int(outstanding_mask(df, hi).sum()),
            "resolved_within_target": int((days <= resolved["target_days"]).sum()) if len(resolved) else None,
        })
    return pd.DataFrame(rows)


def completeness(raw: pd.DataFrame, mandatory_columns: list[str]) -> pd.DataFrame:
    """Share of populated (non-blank) values per mandatory field in the raw extract."""
    total = len(raw)
    rows = []
    for column in mandatory_columns:
        populated = int((raw[column].astype(str).str.strip(WHITESPACE) != "").sum())
        rows.append({"field": column, "populated": populated, "total_rows": total,
                     "completeness_pct": round(100 * populated / total, 2) if total else None})
    overall_populated = sum(r["populated"] for r in rows)
    overall_total = total * len(mandatory_columns)
    rows.append({"field": "ALL MANDATORY FIELDS", "populated": overall_populated, "total_rows": overall_total,
                 "completeness_pct": round(100 * overall_populated / overall_total, 2) if overall_total else None})
    return pd.DataFrame(rows)
