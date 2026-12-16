"""Tests for the synthetic data generator and the verified ward reference."""
from __future__ import annotations

import json
import re
from datetime import date

import pandas as pd
import pytest

from src.config import MANDATORY_COLUMNS, PROJECT_ROOT, RAW_COLUMNS, Paths
from src.generate_data import generate
from src.prepare_geography import load_official_wards


def _valid_rows(paths: Paths) -> pd.DataFrame:
    """Rows the generator did NOT mark as defective or reformatted."""
    raw = pd.read_csv(paths.raw_cases, dtype=str, keep_default_na=False)
    raw.insert(0, "source_row", range(1, len(raw) + 1))
    manifest = pd.read_csv(paths.defect_manifest)
    return raw[~raw["source_row"].isin(manifest["source_row"])]


# ----------------------------------------------------------------- determinism
def test_same_seed_gives_identical_files(tmp_path, settings):
    first, second = Paths(tmp_path / "a"), Paths(tmp_path / "b")
    generate(settings, first)
    generate(settings, second)
    assert first.raw_cases.read_bytes() == second.raw_cases.read_bytes()
    assert first.defect_manifest.read_bytes() == second.defect_manifest.read_bytes()


def test_different_seed_gives_different_data(tmp_path, settings):
    first, second = Paths(tmp_path / "a"), Paths(tmp_path / "b")
    generate(settings, first, seed=1)
    generate(settings, second, seed=2)
    assert first.raw_cases.read_bytes() != second.raw_cases.read_bytes()


# ------------------------------------------------------------- valid records
def test_valid_case_count_and_unique_ids(pipeline_run, settings):
    valid = _valid_rows(pipeline_run["paths"])
    manifest = pd.read_csv(pipeline_run["paths"].defect_manifest)
    format_variants = (manifest["defect_type"] == "format_variant").sum()
    assert len(valid) + format_variants == settings["n_valid_cases"]
    assert valid["case_id"].is_unique


def test_valid_records_have_all_mandatory_values(pipeline_run):
    valid = _valid_rows(pipeline_run["paths"])
    for column in MANDATORY_COLUMNS:
        assert (valid[column] != "").all(), f"blank values in {column}"


def test_valid_records_use_only_allowed_categories(pipeline_run, settings):
    valid = _valid_rows(pipeline_run["paths"])
    services = {s["name"]: s for s in settings["services"]}
    assert set(valid["service_category"]) <= set(services)
    for service_name, group in valid.groupby("service_category"):
        assert set(group["case_type"]) <= set(services[service_name]["case_types"])
    for column in ("priority", "case_status", "intervention_type", "outcome"):
        assert set(valid[column]) <= set(settings["domains"][column])


def test_valid_records_use_only_verified_ward_codes(pipeline_run, settings):
    valid = _valid_rows(pipeline_run["paths"])
    official = {w["ward_code"] for w in load_official_wards(settings)}
    assert set(valid["ward_code"]) <= official


def test_valid_dates_are_consistent_and_within_period(pipeline_run, settings):
    valid = _valid_rows(pipeline_run["paths"])
    start, snapshot = settings["period_start"], settings["snapshot_date"]
    assert valid["received_date"].between(start, snapshot).all()
    closed = valid[valid["closed_date"] != ""]
    assert (closed["closed_date"] >= closed["received_date"]).all()
    assert (closed["closed_date"] <= snapshot).all()


def test_valid_status_closure_and_outcome_agree(pipeline_run, settings):
    valid = _valid_rows(pipeline_run["paths"])
    is_closed = valid["case_status"] == "Closed"
    assert (valid.loc[is_closed, "closed_date"] != "").all()
    assert (valid.loc[~is_closed, "closed_date"] == "").all()
    assert (valid.loc[is_closed, "outcome"] != "Pending").all()
    assert (valid.loc[~is_closed, "outcome"] == "Pending").all()
    assert (valid.loc[valid["case_status"] == "Open", "intervention_type"] == "Awaiting assessment").all()


def test_target_days_follow_the_service_target_table(pipeline_run, settings):
    """target_days must come from the configured table, never be random."""
    valid = _valid_rows(pipeline_run["paths"])
    services = {s["name"]: s for s in settings["services"]}
    expected = [str(services[s]["target_days"][p]) for s, p in zip(valid["service_category"], valid["priority"])]
    assert list(valid["target_days"]) == expected


def test_case_volumes_vary_realistically(pipeline_run):
    valid = _valid_rows(pipeline_run["paths"])
    months = valid["received_date"].str[:7].value_counts()
    assert len(months) == 12
    assert months.max() / months.min() > 1.2           # seasonality exists
    assert 0.02 < (valid["case_status"] != "Closed").mean() < 0.15  # some open backlog, not too much


# -------------------------------------------------------------------- defects
def test_defect_counts_match_configuration(manifest, settings):
    d = settings["defects"]
    counts = manifest["defect_type"].value_counts()
    assert counts["exact_duplicate"] == d["exact_duplicate"]
    assert counts["conflicting_duplicate"] == 2 * d["conflicting_duplicate_pairs"]
    assert counts["missing_mandatory"] == d["missing_mandatory"]
    assert counts["invalid_ward"] == d["invalid_ward"]
    assert counts["invalid_service_category"] + counts["invalid_case_type"] == d["invalid_category"]
    assert counts["closure_before_receipt"] == d["closure_before_receipt"]
    assert counts["inconsistent_status"] == d["inconsistent_status"]
    assert counts["invalid_date"] == d["invalid_date"]
    assert counts["date_outside_period"] == d["date_outside_period"]
    assert counts["invalid_target_days"] == d["invalid_target_days"]
    assert counts["format_variant"] == d["format_variants"]


# ------------------------------------------------------------------- privacy
def test_extract_contains_only_the_specified_fields(pipeline_run):
    header = pipeline_run["paths"].raw_cases.read_text(encoding="utf-8").splitlines()[0]
    assert header.split(",") == RAW_COLUMNS


def test_no_personal_data_patterns(pipeline_run):
    text = pipeline_run["paths"].raw_cases.read_text(encoding="utf-8")
    assert "@" not in text                                         # email addresses
    assert not re.search(r"\b0\d{9,10}\b|\+44", text)              # UK phone numbers
    assert not re.search(r"\b\d{3}\s?\d{3}\s?\d{4}\b", text)       # NHS-number-like
    assert not re.search(r"\b[A-Z]{1,2}\d[A-Z\d]?\s+\d[A-Z]{2}\b", text)  # postcodes
    raw = pd.read_csv(pipeline_run["paths"].raw_cases, dtype=str, keep_default_na=False)
    assert raw["case_id"].str.fullmatch(r"CI25-\d{6}").all()


# ----------------------------------------------------------------- geography
def test_ward_reference_matches_official_source(settings):
    wards = load_official_wards(settings)
    codes = [w["ward_code"] for w in wards]
    assert len(codes) == settings["geography"]["expected_ward_count"] == 32
    assert len(set(codes)) == len(codes)
    assert all(re.fullmatch(r"E05\d{6}", c) for c in codes)
    assert {w["lad_code"] for w in wards} == {"E08000003"}
    with open(PROJECT_ROOT / settings["geography"]["source_boundaries"], encoding="utf-8") as handle:
        geojson_codes = {f["properties"]["WD25CD"] for f in json.load(handle)["features"]}
    assert set(codes) == geojson_codes


def test_simulator_rejects_unsupported_period(tmp_path, settings):
    bad = {**settings, "period_start": "2025-02-01"}
    with pytest.raises(ValueError):
        generate(bad, Paths(tmp_path))


def test_dates_are_real_calendar_dates(pipeline_run):
    valid = _valid_rows(pipeline_run["paths"])
    for value in pd.concat([valid["received_date"], valid.loc[valid["closed_date"] != "", "closed_date"]]):
        date.fromisoformat(value)


def test_duplicated_boundary_feature_is_rejected(settings, tmp_path):
    # Codex CX-10: an isolated copy of the official boundaries with one polygon repeated.
    import copy
    import json

    from src.config import PROJECT_ROOT
    from src.prepare_geography import load_official_wards
    geo = settings["geography"]
    boundaries = json.loads((PROJECT_ROOT / geo["source_boundaries"]).read_text(encoding="utf-8"))
    boundaries["features"].append(copy.deepcopy(boundaries["features"][0]))
    path = tmp_path / "duplicated.geojson"
    path.write_text(json.dumps(boundaries), encoding="utf-8")
    broken = {**settings, "geography": {**geo, "source_boundaries": str(path)}}
    with pytest.raises(ValueError, match="duplicate ward codes in boundary file"):
        load_official_wards(broken)
    assert len(load_official_wards(settings)) == geo["expected_ward_count"]   # control
