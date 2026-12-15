"""Build the SQLite analytical database from the pipeline outputs.

The database file is deleted and rebuilt on every run, so re-running the
pipeline can never duplicate rows. Foreign keys are switched on, so the
database itself refuses a case with an unknown ward, service or date.
"""
from __future__ import annotations

import calendar
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import RAW_COLUMNS, SQL_DIR
from src.validate_data import RULES

FACT_COLUMNS = [
    "case_id", "source_row", "received_date", "received_date_key", "closed_date", "closed_date_key",
    "service_code", "case_type", "ward_code", "priority", "case_status", "intervention_type", "outcome",
    "target_days", "resolution_days", "within_target",
]


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))


def date_key(iso: str | None) -> int | None:
    return int(iso.replace("-", "")) if iso else None


def date_dimension_rows(start: date, end: date) -> list[tuple]:
    rows, day = [], start
    while day <= end:
        quarter = (day.month - 1) // 3 + 1
        last = calendar.monthrange(day.year, day.month)[1]
        rows.append((
            date_key(day.isoformat()), day.isoformat(), day.year, quarter, f"{day.year}-Q{quarter}",
            day.month, calendar.month_name[day.month], day.strftime("%Y-%m"),
            day.replace(day=1).isoformat(), day.replace(day=last).isoformat(),
            day.isocalendar()[1], day.isoweekday(), calendar.day_name[day.weekday()],
            int(day.isoweekday() >= 6),
        ))
        day += timedelta(days=1)
    return rows


def _optional_int(value) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()) or pd.isna(value):
        return None
    return int(value)


def _optional_text(value) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def fact_rows(clean: pd.DataFrame, service_codes: dict[str, str]) -> list[tuple]:
    rows = []
    for record in clean.to_dict("records"):
        closed = _optional_text(record["closed_date"])
        rows.append((
            record["case_id"], int(record["source_row"]), record["received_date"],
            date_key(record["received_date"]), closed, date_key(closed),
            service_codes[record["service_category"]], record["case_type"], record["ward_code"],
            record["priority"], record["case_status"], record["intervention_type"], record["outcome"],
            int(record["target_days"]), _optional_int(record["resolution_days"]),
            _optional_int(record["within_target"]),
        ))
    return rows


def load_reference_data(conn, settings: dict, wards: list[dict], date_range: tuple[date, date]) -> None:
    conn.executemany("INSERT INTO dim_date VALUES (" + ",".join("?" * 14) + ")", date_dimension_rows(*date_range))
    conn.executemany("INSERT INTO dim_service VALUES (?, ?)",
                     [(s["code"], s["name"]) for s in settings["services"]])
    conn.executemany(
        "INSERT INTO dim_ward VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(w["ward_code"], w["ward_name"], w["lad_code"], w["lad_name"], int(w["bng_easting"]),
          int(w["bng_northing"]), float(w["latitude"]), float(w["longitude"]), w["boundary_vintage"])
         for w in wards])
    conn.executemany("INSERT INTO dq_rule_catalogue VALUES (?, ?, ?)", RULES)


def load_cases(conn, settings: dict, raw: pd.DataFrame, clean: pd.DataFrame) -> None:
    """Load the raw staging copy and the accepted cases into the fact table."""
    conn.executemany(
        f"INSERT INTO stg_cases_raw (source_row, {', '.join(RAW_COLUMNS)}) VALUES ({','.join('?' * 12)})",
        raw[["source_row", *RAW_COLUMNS]].astype(object).itertuples(index=False, name=None))
    service_codes = {s["name"]: s["code"] for s in settings["services"]}
    conn.executemany(f"INSERT INTO fact_cases ({', '.join(FACT_COLUMNS)}) VALUES ({','.join('?' * 16)})",
                     fact_rows(clean, service_codes))


def load_quality_tables(conn, quarantined, failures, corrections, duplicates, stage_counts) -> None:
    conn.executemany("INSERT INTO dq_quarantine VALUES (?, ?, ?, ?)",
                     quarantined[["source_row", "case_id", "primary_rule_id", "failed_rule_ids"]]
                     .astype(object).itertuples(index=False, name=None))
    conn.executemany("INSERT INTO dq_rule_failures (source_row, case_id, rule_id, field, value) VALUES (?, ?, ?, ?, ?)",
                     failures[["source_row", "case_id", "rule_id", "field", "value"]]
                     .astype(object).itertuples(index=False, name=None))
    conn.executemany(
        "INSERT INTO dq_corrections (source_row, case_id, field, original_value, corrected_value, correction) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        corrections[["source_row", "case_id", "field", "original_value", "corrected_value", "correction"]]
        .astype(object).itertuples(index=False, name=None))
    conn.executemany("INSERT INTO dq_duplicates_removed VALUES (?, ?)",
                     duplicates[["source_row", "case_id"]].astype(object).itertuples(index=False, name=None))
    conn.executemany("INSERT INTO etl_stage_counts VALUES (?, ?, ?, ?)", stage_counts)


def build(db_path: Path, settings: dict, wards: list[dict], raw, clean, quarantined, failures,
          corrections, duplicates, stage_counts) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # build artefact only: always regenerated from source files
    period = (date.fromisoformat(settings["period_start"]), date.fromisoformat(settings["period_end"]))
    conn = connect(db_path)
    try:
        with conn:
            create_schema(conn)
            load_reference_data(conn, settings, wards, period)
            load_cases(conn, settings, raw, clean)
            load_quality_tables(conn, quarantined, failures, corrections, duplicates, stage_counts)
        problems = conn.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            raise RuntimeError(f"Foreign key check failed: {problems[:5]}")
    finally:
        conn.close()
