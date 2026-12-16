"""Tests for cleaning, validation and quarantine.

Two independent sources of truth are used:
1. A small hand-written fixture where each record's expected treatment is
   written out below.
2. The generator's defect manifest, which the cleaning/validation code never
   reads, compared against what validation actually caught.
"""
from __future__ import annotations

import hashlib

import pandas as pd
import pytest

from src.clean_data import derive_fields, read_raw, remove_exact_duplicates, standardise
from src.prepare_geography import load_official_wards
from src.validate_data import validate

from tests.conftest import FIXTURES

# Expected primary rule for each quarantined fixture record (worked out by hand).
EXPECTED_FIXTURE_QUARANTINE = {
    "CI25-900003": "DQ02",  # same ID twice, different ward -> both copies
    "CI25-900004": "DQ01",  # blank ward_code
    "CI25-900005": "DQ09",  # closed 1 May, received 10 May
    "CI25-900006": "DQ03",  # 30 February does not exist
    "CI25-900007": "DQ06",  # ward code not in ONS reference
    "CI25-900008": "DQ04",  # service not in catalogue
    "CI25-900009": "DQ05",  # Fly-tipping is not an Environmental Protection case type
    "CI25-900010": "DQ10",  # Closed with no closed_date
    "CI25-900011": "DQ11",  # received after the snapshot
    "CI25-900012": "DQ11",  # closed after the snapshot
    "CI25-900013": "DQ08",  # target_days = 0
    "CI25-900014": "DQ07",  # priority 'Urgent' not allowed
    "CI25-900016": "DQ01",  # blank ward AND 'Urgent': primary = lowest rule ID
}
EXPECTED_FIXTURE_ACCEPTED = {"CI25-900001", "CI25-900002", "CI25-900015"}

# Which rule each injected defect type must trigger first (independent of the validator code).
EXPECTED_RULE_FOR_DEFECT = {
    "missing_mandatory": "DQ01",
    "conflicting_duplicate": "DQ02",
    "invalid_date": "DQ03",
    "invalid_service_category": "DQ04",
    "invalid_case_type": "DQ05",
    "invalid_ward": "DQ06",
    "invalid_target_days": "DQ08",
    "closure_before_receipt": "DQ09",
    "inconsistent_status": "DQ10",
    "date_outside_period": "DQ11",
}


@pytest.fixture(scope="module")
def fixture_result(settings):
    raw = read_raw(FIXTURES / "validation_fixture_raw.csv")
    standardised, corrections = standardise(raw, settings)
    deduplicated, duplicates = remove_exact_duplicates(standardised)
    wards = {w["ward_code"] for w in load_official_wards(settings)}
    accepted, quarantined, failures = validate(deduplicated, settings, wards)
    return dict(raw=raw, corrections=corrections, duplicates=duplicates,
                accepted=accepted, quarantined=quarantined, failures=failures)


# ------------------------------------------------------------ fixture checks
def test_fixture_counts_reconcile(fixture_result):
    r = fixture_result
    assert len(r["raw"]) == 18
    assert len(r["duplicates"]) == 1
    assert len(r["quarantined"]) == 14
    assert len(r["accepted"]) == 3
    assert len(r["raw"]) == len(r["accepted"]) + len(r["quarantined"]) + len(r["duplicates"])


def test_fixture_exact_duplicate_removed_once(fixture_result):
    assert list(fixture_result["duplicates"]["case_id"]) == ["CI25-900001"]
    assert (fixture_result["accepted"]["case_id"] == "CI25-900001").sum() == 1


def test_fixture_accepted_records(fixture_result):
    assert set(fixture_result["accepted"]["case_id"]) == EXPECTED_FIXTURE_ACCEPTED


@pytest.mark.parametrize("case_id,rule_id", EXPECTED_FIXTURE_QUARANTINE.items())
def test_fixture_primary_quarantine_reason(fixture_result, case_id, rule_id):
    rows = fixture_result["quarantined"][fixture_result["quarantined"]["case_id"] == case_id]
    assert len(rows) >= 1
    assert set(rows["primary_rule_id"]) == {rule_id}


def test_conflicting_duplicates_quarantine_both_copies(fixture_result):
    q = fixture_result["quarantined"]
    assert (q["case_id"] == "CI25-900003").sum() == 2


def test_record_with_several_problems_lists_all_reasons(fixture_result):
    q = fixture_result["quarantined"].set_index("case_id")
    assert q.at["CI25-900016", "failed_rule_ids"] == "DQ01|DQ07"


def test_formatting_is_corrected_and_logged(fixture_result):
    accepted = fixture_result["accepted"].set_index("case_id")
    assert accepted.at["CI25-900002", "ward_code"] == "E05011361"
    assert accepted.at["CI25-900002", "priority"] == "Medium"
    log = fixture_result["corrections"]
    logged = log[log["case_id"] == "CI25-900002"].set_index("field")
    assert logged.at["ward_code", "original_value"] == " e05011361 "
    assert logged.at["ward_code", "correction"] == "trimmed whitespace and standardised letter case"
    assert logged.at["priority", "correction"] == "standardised letter case"


def test_unknown_values_are_not_silently_corrected(fixture_result):
    """'Urgent' has no valid equivalent, so it must be quarantined, not mapped."""
    log = fixture_result["corrections"]
    assert "Urgent" not in set(log["original_value"])


def test_derived_fields_from_dates(fixture_result):
    derived = derive_fields(fixture_result["accepted"]).set_index("case_id")
    # CI25-900001: 1 March -> 5 March = 4 days, target 3 -> late
    assert derived.at["CI25-900001", "resolution_days"] == 4
    assert derived.at["CI25-900001", "within_target"] == 0
    # CI25-900002: 2 April -> 9 April = 7 days, target 10 -> within target
    assert derived.at["CI25-900002", "resolution_days"] == 7
    assert derived.at["CI25-900002", "within_target"] == 1
    # CI25-900015: still open -> both unavailable (not zero)
    assert pd.isna(derived.at["CI25-900015", "resolution_days"])
    assert pd.isna(derived.at["CI25-900015", "within_target"])


# -------------------------------------------- full dataset vs generator manifest
def test_quarantine_matches_injected_defects_exactly(pipeline_run, manifest):
    quarantined = pd.read_csv(pipeline_run["paths"].quarantine, dtype=str, keep_default_na=False)
    expected_rows = set(manifest.loc[manifest["expected_treatment"] == "quarantine", "source_row"])
    assert set(quarantined["source_row"].astype(int)) == expected_rows


def test_each_injected_defect_triggers_the_expected_rule(pipeline_run, manifest):
    quarantined = pd.read_csv(pipeline_run["paths"].quarantine, dtype=str, keep_default_na=False)
    rule_by_row = dict(zip(quarantined["source_row"].astype(int), quarantined["primary_rule_id"]))
    for row in manifest[manifest["expected_treatment"] == "quarantine"].itertuples():
        assert rule_by_row[row.source_row] == EXPECTED_RULE_FOR_DEFECT[row.defect_type], row


def test_exact_duplicates_removed_match_manifest(pipeline_run, manifest):
    removed = pd.read_csv(pipeline_run["paths"].duplicates_removed, dtype=str)
    expected = manifest.loc[manifest["defect_type"] == "exact_duplicate", ["source_row", "case_id"]]
    # Codex CX-03: compare the exact rows, not just the case IDs.
    assert set(zip(removed["source_row"].astype(int), removed["case_id"])) == \
        set(zip(expected["source_row"].astype(int), expected["case_id"]))


def test_format_variants_corrected_not_quarantined(pipeline_run, manifest):
    corrections = pd.read_csv(pipeline_run["paths"].corrections)
    expected_rows = set(manifest.loc[manifest["defect_type"] == "format_variant", "source_row"])
    assert set(corrections["source_row"]) == expected_rows
    clean = pd.read_csv(pipeline_run["paths"].clean_cases)
    assert expected_rows <= set(clean["source_row"])


def test_raw_extract_is_never_modified(pipeline_run, settings):
    paths = pipeline_run["paths"]
    before = hashlib.sha256(paths.raw_cases.read_bytes()).hexdigest()
    raw = read_raw(paths.raw_cases)
    standardised, _ = standardise(raw, settings)
    remove_exact_duplicates(standardised)
    assert hashlib.sha256(paths.raw_cases.read_bytes()).hexdigest() == before


# --------------------------------------------- Codex CX-02: ID format and catalogue target
def test_malformed_ids_and_wrong_catalogue_targets_are_quarantined(settings, tmp_path):
    # Environmental Crime / Medium has a catalogue target of 7 days (docs/DATA_DICTIONARY.md).
    header = "case_id,received_date,closed_date,service_category,case_type,ward_code,priority,case_status,intervention_type,outcome,target_days"
    base = "2025-03-01,2025-03-05,Environmental Crime,Fly-tipping,E05011368,Medium,Closed,Advice,Compliance achieved"
    rows = {
        "CI25-950001": (f"CI25-950001,{base},7", None),         # valid control
        "BAD":         (f"BAD,{base},7", "DQ12"),               # malformed reference
        "CI25-95002":  (f"CI25-95002,{base},7", "DQ12"),        # five digits, not six
        "CI25-950003": (f"CI25-950003,{base},999", "DQ13"),     # positive but not the catalogue target
        "CI25-950004": (f"CI25-950004,{base},14", "DQ13"),      # another service's target
        "CI25-950005": (f"CI25-950005,{base},0", "DQ08"),       # invalid number stays DQ08, not DQ13
    }
    path = tmp_path / "cx02.csv"
    path.write_text(header + "\n" + "\n".join(r for r, _ in rows.values()) + "\n")
    wards = {w["ward_code"] for w in load_official_wards(settings)}
    accepted, quarantined, failures = validate(read_raw(path), settings, wards)
    assert set(accepted["case_id"]) == {"CI25-950001"}
    primary = dict(zip(quarantined["case_id"], quarantined["primary_rule_id"]))
    assert primary == {cid: rule for cid, (_, rule) in rows.items() if rule}
    assert "DQ13" not in set(failures.loc[failures["case_id"] == "CI25-950005", "rule_id"])
