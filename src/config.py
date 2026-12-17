"""Shared configuration, paths and field definitions.

Inputs (settings, SQL files, official geography sources) always come from the
project folder. Outputs are written under an output root, which is the project
folder for normal runs and a temporary folder during automated tests.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.json"
SQL_DIR = PROJECT_ROOT / "sql"

# The eleven fields required by the specification, in extract order.
RAW_COLUMNS = [
    "case_id",
    "received_date",
    "closed_date",
    "service_category",
    "case_type",
    "ward_code",
    "priority",
    "case_status",
    "intervention_type",
    "outcome",
    "target_days",
]

# Characters treated as whitespace when trimming values and measuring completeness: space,
# tab, line feed and carriage return. SQL uses the same four characters (Codex CX-07).
WHITESPACE = " \t\n\r"

# Every field except closed_date must always be populated. closed_date is
# conditionally mandatory: required when, and only when, case_status is Closed.
MANDATORY_COLUMNS = [c for c in RAW_COLUMNS if c != "closed_date"]


def load_settings(path: Path | None = None) -> dict:
    with open(path or SETTINGS_PATH, encoding="utf-8") as handle:
        return json.load(handle)


@dataclass(frozen=True)
class Paths:
    """Every output location, derived from one output root."""

    root: Path

    @property
    def raw_dir(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def raw_cases(self) -> Path:
        return self.raw_dir / "cases_raw.csv"

    @property
    def defect_manifest(self) -> Path:
        return self.raw_dir / "defect_manifest.csv"

    @property
    def processed_dir(self) -> Path:
        return self.root / "data" / "processed"

    @property
    def clean_cases(self) -> Path:
        return self.processed_dir / "cases_clean.csv"

    @property
    def quarantine(self) -> Path:
        return self.processed_dir / "cases_quarantine.csv"

    @property
    def rule_failures(self) -> Path:
        return self.processed_dir / "dq_rule_failures.csv"

    @property
    def corrections(self) -> Path:
        return self.processed_dir / "dq_corrections.csv"

    @property
    def duplicates_removed(self) -> Path:
        return self.processed_dir / "dq_duplicates_removed.csv"

    @property
    def stage_counts(self) -> Path:
        return self.processed_dir / "etl_stage_counts.csv"

    @property
    def database(self) -> Path:
        return self.processed_dir / "civicinsight.sqlite"

    @property
    def model_dir(self) -> Path:
        return self.processed_dir / "model"

    @property
    def gis_dir(self) -> Path:
        return self.processed_dir / "gis"

    @property
    def ward_reference(self) -> Path:
        return self.root / "data" / "geography" / "manchester_wards_dec2025.csv"

    @property
    def tables_dir(self) -> Path:
        return self.root / "outputs" / "tables"

    @property
    def workbook(self) -> Path:
        return self.root / "excel" / "civicinsight_workbook.xlsx"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    @property
    def images_dir(self) -> Path:
        return self.root / "docs" / "images"

    def ensure(self) -> None:
        for folder in (self.raw_dir, self.processed_dir, self.model_dir, self.gis_dir,
                       self.ward_reference.parent, self.tables_dir, self.reports_dir):
            folder.mkdir(parents=True, exist_ok=True)


def service_lookup(settings: dict) -> dict[str, dict]:
    """Map service name (the value used in service_category) to its settings."""
    return {service["name"]: service for service in settings["services"]}
