"""Read the raw extract, apply safe standardisations and remove exact duplicates.

Only corrections that cannot change the meaning of a record are applied:
trimming whitespace and standardising letter case to a known valid value.
Every correction is logged. Anything else that is wrong is left for
validation to quarantine. The raw file itself is never modified.
"""
from __future__ import annotations

import pandas as pd

from src.config import RAW_COLUMNS, WHITESPACE

UPPER_CASE_CODES = ["case_id", "ward_code"]
CORRECTION_COLUMNS = ["source_row", "case_id", "field", "original_value", "corrected_value", "correction"]


def read_raw(path) -> pd.DataFrame:
    """Read every field as text so nothing is silently converted on load."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in RAW_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Raw extract is missing columns: {missing}")
    df = df[RAW_COLUMNS].copy()
    # source_row = data row number in the raw file (header excluded). It gives
    # every downstream record a traceable link back to the original extract.
    df.insert(0, "source_row", range(1, len(df) + 1))
    return df


def canonical_values(settings: dict) -> dict[str, list[str]]:
    domains = settings["domains"]
    return {
        "service_category": [s["name"] for s in settings["services"]],
        "case_type": [t for s in settings["services"] for t in s["case_types"]],
        "priority": domains["priority"],
        "case_status": domains["case_status"],
        "intervention_type": domains["intervention_type"],
        "outcome": domains["outcome"],
    }


def standardise(df: pd.DataFrame, settings: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Trim whitespace and fix letter case. Returns (standardised data, corrections log)."""
    out = df.copy()
    corrections = []
    canonical = canonical_values(settings)
    for column in RAW_COLUMNS:
        original = out[column]
        value = original.str.strip(WHITESPACE)
        if column in UPPER_CASE_CODES:
            value = value.str.upper()
        if column in canonical:
            by_lower = {v.casefold(): v for v in canonical[column]}
            value = value.map(lambda v, lookup=by_lower: lookup.get(v.casefold(), v))
        for index in out.index[value != original]:
            steps = []
            if original[index].strip(WHITESPACE) != original[index]:
                steps.append("trimmed whitespace")
            if original[index].strip(WHITESPACE) != value[index]:
                steps.append("standardised letter case")
            # case_id is standardised first (it is the first column), so the
            # logged case_id is always the corrected one.
            corrections.append({
                "source_row": out.at[index, "source_row"],
                "case_id": value[index] if column == "case_id" else out.at[index, "case_id"],
                "field": column,
                "original_value": original[index], "corrected_value": value[index],
                "correction": " and ".join(steps),
            })
        out[column] = value
    return out, pd.DataFrame(corrections, columns=CORRECTION_COLUMNS)


def remove_exact_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop rows identical in every field to an earlier row. Returns (kept, removed).

    Identical copies carry no conflicting information, so keeping one copy is a
    safe, justified correction. Rows that share a case_id but differ in content
    are NOT removed here: validation quarantines them because we cannot know
    which version is correct.
    """
    is_copy = df.duplicated(subset=RAW_COLUMNS, keep="first")
    return df[~is_copy].copy(), df[is_copy].copy()


def derive_fields(accepted: pd.DataFrame) -> pd.DataFrame:
    """Add analysis fields calculated from the validated dates and target.

    resolution_days : calendar days from receipt to closure (0 = same day);
                      empty for cases without a closure date.
    within_target   : 1 if resolution_days <= target_days, 0 if later;
                      empty for cases without a closure date.
    """
    out = accepted.copy()
    received = pd.to_datetime(out["received_date"], format="%Y-%m-%d")
    closed = pd.to_datetime(out["closed_date"].mask(out["closed_date"] == ""), format="%Y-%m-%d")
    target = out["target_days"].astype(int)
    out["target_days"] = target
    out["resolution_days"] = (closed - received).dt.days.astype("Int64")
    out["within_target"] = (out["resolution_days"] <= target).astype("Int64")
    return out
