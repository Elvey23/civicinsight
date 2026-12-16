"""Validation rules for the standardised extract.

Each rule is a small, separately testable check. A record that fails one or
more rules is quarantined (kept aside with its reasons, never silently
dropped or "fixed"). The primary reason is the failed rule with the lowest
rule ID, so rule IDs are ordered from most to least fundamental.
"""
from __future__ import annotations

import re

import pandas as pd

from src.config import MANDATORY_COLUMNS
from src.clean_data import canonical_values

RULES = [
    ("DQ01", "missing_mandatory_value", "A mandatory field is blank."),
    ("DQ02", "conflicting_duplicate_id", "The same case_id appears on records with different content."),
    ("DQ03", "invalid_date", "A date is not a real calendar date in YYYY-MM-DD format."),
    ("DQ04", "invalid_service_category", "service_category is not in the service catalogue."),
    ("DQ05", "invalid_case_type", "case_type does not belong to the recorded service."),
    ("DQ06", "invalid_ward_code", "ward_code is not in the verified ONS ward reference."),
    ("DQ07", "invalid_category_value", "priority, case_status, intervention_type or outcome is not an allowed value."),
    ("DQ08", "invalid_target_days", "target_days is not a whole number greater than zero."),
    ("DQ09", "closure_before_receipt", "closed_date is earlier than received_date."),
    ("DQ10", "status_closure_inconsistent", "case_status, closed_date and outcome contradict each other."),
    ("DQ11", "date_outside_extract", "received_date is outside the reporting period, or a date is after the snapshot."),
    ("DQ12", "invalid_case_id_format", "case_id is not the configured prefix followed by six digits."),
    ("DQ13", "target_not_in_catalogue", "target_days is a valid number but not the catalogue target for the service and priority."),
]
RULE_NAMES = {rule_id: name for rule_id, name, _ in RULES}
FAILURE_COLUMNS = ["source_row", "case_id", "rule_id", "rule_name", "field", "value"]
ISO_DATE = r"\d{4}-\d{2}-\d{2}"


def parse_iso_dates(values: pd.Series) -> pd.Series:
    """Strict YYYY-MM-DD parsing; anything else (including blanks) becomes NaT."""
    strict = values.where(values.str.fullmatch(ISO_DATE), None)
    return pd.to_datetime(strict, format="%Y-%m-%d", errors="coerce")


def evaluate_rules(df: pd.DataFrame, settings: dict, ward_codes: set[str]) -> pd.DataFrame:
    """Return one row per (record, rule, field) failure."""
    failures: list[pd.DataFrame] = []

    def record(rule_id: str, mask: pd.Series, field: str) -> None:
        hit = df.loc[mask]
        failures.append(pd.DataFrame({
            "source_row": hit["source_row"], "case_id": hit["case_id"], "rule_id": rule_id,
            "rule_name": RULE_NAMES[rule_id], "field": field, "value": hit[field],
        }, columns=FAILURE_COLUMNS))

    blank = {c: df[c] == "" for c in df.columns}
    canonical = canonical_values(settings)
    services = {s["name"]: set(s["case_types"]) for s in settings["services"]}
    received = parse_iso_dates(df["received_date"])
    closed = parse_iso_dates(df["closed_date"])
    period_start = pd.Timestamp(settings["period_start"])
    snapshot = pd.Timestamp(settings["snapshot_date"])

    for column in MANDATORY_COLUMNS:
        record("DQ01", blank[column], column)

    record("DQ02", ~blank["case_id"] & df["case_id"].duplicated(keep=False), "case_id")

    record("DQ03", ~blank["received_date"] & received.isna(), "received_date")
    record("DQ03", ~blank["closed_date"] & closed.isna(), "closed_date")

    service_valid = df["service_category"].isin(services)
    record("DQ04", ~blank["service_category"] & ~service_valid, "service_category")

    type_matches = pd.Series([t in services.get(s, set()) for s, t in zip(df["service_category"], df["case_type"])],
                             index=df.index)
    record("DQ05", service_valid & ~blank["case_type"] & ~type_matches, "case_type")

    record("DQ06", ~blank["ward_code"] & ~df["ward_code"].isin(ward_codes), "ward_code")

    for column in ("priority", "case_status", "intervention_type", "outcome"):
        record("DQ07", ~blank[column] & ~df[column].isin(canonical[column]), column)

    whole_number = df["target_days"].str.fullmatch(r"\d+")
    positive = pd.to_numeric(df["target_days"].where(whole_number), errors="coerce") > 0
    record("DQ08", ~blank["target_days"] & ~(whole_number & positive), "target_days")

    record("DQ09", received.notna() & closed.notna() & (closed < received), "closed_date")

    status = df["case_status"]
    is_closed = status == "Closed"
    is_open = status.isin(settings["domains"]["open_statuses"])
    pending = df["outcome"] == "Pending"
    inconsistent = (is_closed & (blank["closed_date"] | pending)) | \
                   (is_open & (~blank["closed_date"] | (~blank["outcome"] & ~pending)))
    record("DQ10", inconsistent, "case_status")

    record("DQ11", received.notna() & ((received < period_start) | (received > snapshot)), "received_date")
    record("DQ11", closed.notna() & (closed > snapshot), "closed_date")

    id_pattern = re.escape(settings["case_id_prefix"]) + r"\d{6}"
    record("DQ12", ~blank["case_id"] & ~df["case_id"].str.fullmatch(id_pattern), "case_id")

    # Only checked when service, priority and target are otherwise valid, so each record's
    # earlier, more fundamental failure stays its primary reason.
    targets = {(s["name"], p): str(days) for s in settings["services"] for p, days in s["target_days"].items()}
    expected = pd.Series([targets.get((s, p)) for s, p in zip(df["service_category"], df["priority"])],
                         index=df.index)
    comparable = expected.notna() & whole_number & positive
    record("DQ13", comparable & (df["target_days"].str.lstrip("0") != expected), "target_days")

    result = pd.concat(failures, ignore_index=True)
    return result.sort_values(["source_row", "rule_id", "field"], ignore_index=True)


def split_records(df: pd.DataFrame, failures: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (accepted, quarantined). Quarantined rows carry their reasons."""
    failed_rows = set(failures["source_row"])
    accepted = df[~df["source_row"].isin(failed_rows)].copy()
    reasons = failures.groupby("source_row").agg(
        primary_rule_id=("rule_id", "min"),
        failed_rule_ids=("rule_id", lambda ids: "|".join(sorted(set(ids)))),
    ).reset_index()
    quarantined = df[df["source_row"].isin(failed_rows)].merge(reasons, on="source_row", how="left")
    quarantined["primary_rule_name"] = quarantined["primary_rule_id"].map(RULE_NAMES)
    return accepted, quarantined


def validate(df: pd.DataFrame, settings: dict, ward_codes: set[str]):
    """Run all rules. Returns (accepted, quarantined, failures)."""
    failures = evaluate_rules(df, settings, ward_codes)
    accepted, quarantined = split_records(df, failures)
    return accepted, quarantined, failures
