"""Run the whole CivicInsight pipeline with one command.

    python -m src.run_pipeline              # everything, then the automated tests
    python -m src.run_pipeline --skip-tests # pipeline only

Stages: geography reference -> synthetic generation -> cleaning ->
validation/quarantine -> SQLite build -> SQL queries and exports ->
Python-vs-SQL reconciliation -> Excel workbook -> tests.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

from src.build_database import build, connect
from src.build_report_evidence import build_evidence as build_report_evidence
from src.build_workbook import build_workbook
from src.build_visuals import build_visuals
from src.clean_data import derive_fields, read_raw, remove_exact_duplicates, standardise
from src.config import PROJECT_ROOT, Paths, load_settings
from src.export_data import export_all
from src.generate_data import generate
from src.prepare_geography import read_ward_reference
from src.validate_data import validate


def run(settings: dict | None = None, output_root: Path = PROJECT_ROOT, seed: int | None = None,
        verbose: bool = True) -> dict:
    settings = dict(settings or load_settings())
    if seed is not None:
        # Resolve the effective seed once, so the generator and every report record the same
        # value (Codex CX-06).
        settings["seed"] = seed
    paths = Paths(Path(output_root))
    paths.ensure()

    def log(message):
        if verbose:
            print(message)

    log("[1/9] Verifying geography and generating the synthetic extract")
    generated = generate(settings, paths)
    wards = read_ward_reference(paths)

    log("[2/9] Standardising and removing exact duplicates")
    raw = read_raw(paths.raw_cases)
    standardised, corrections = standardise(raw, settings)
    deduplicated, duplicates = remove_exact_duplicates(standardised)

    log("[3/9] Validating and quarantining")
    accepted, quarantined, failures = validate(deduplicated, settings, {w["ward_code"] for w in wards})
    clean = derive_fields(accepted)

    stage_counts = [
        (1, "raw_rows", len(raw), "Rows in the raw extract as received"),
        (2, "rows_with_corrections", int(corrections["source_row"].nunique()),
         "Rows with at least one whitespace/letter-case correction (kept if otherwise valid)"),
        (3, "exact_duplicates_removed", len(duplicates), "Rows identical in every field to an earlier row"),
        (4, "rows_validated", len(deduplicated), "Rows checked against the validation rules"),
        (5, "quarantined", len(quarantined), "Rows failing at least one rule, held for investigation"),
        (6, "accepted", len(clean), "Valid, unique cases loaded to fact_cases"),
    ]
    if len(raw) != len(clean) + len(quarantined) + len(duplicates):
        raise RuntimeError("Record counts do not reconcile: raw != accepted + quarantined + duplicates")

    clean.to_csv(paths.clean_cases, index=False)
    quarantined.to_csv(paths.quarantine, index=False)
    failures.to_csv(paths.rule_failures, index=False)
    corrections.to_csv(paths.corrections, index=False)
    duplicates[["source_row", "case_id"]].to_csv(paths.duplicates_removed, index=False)
    pd.DataFrame(stage_counts, columns=["stage_order", "stage", "records", "description"]).to_csv(
        paths.stage_counts, index=False)

    log("[4/9] Building the SQLite database")
    build(paths.database, settings, wards, raw, clean, quarantined, failures, corrections, duplicates,
          stage_counts)

    log("[5/9] Running SQL queries, exporting and reconciling")
    conn = connect(paths.database)
    try:
        exported = export_all(conn, paths, settings, clean, raw, corrections)
    finally:
        conn.close()

    reconciliation = exported["reconciliation"]
    source_checks = exported["results"]["q12_source_reconciliation"]
    mismatches = reconciliation[~reconciliation["match"]]
    failed_checks = source_checks[source_checks["status"] != "PASS"]
    if len(mismatches) or len(failed_checks):
        raise RuntimeError(f"Reconciliation failed:\n{mismatches}\n{failed_checks}")

    log("[6/9] Building the Excel workbook (excel/civicinsight_workbook.xlsx)")
    build_workbook(paths, settings)

    log("[7/9] Writing the management report evidence pack (reports/management_report_evidence.md)")
    build_report_evidence(paths, settings)

    log("[8/9] Drawing README charts and the ward map preview (docs/images/)")
    visuals = build_visuals(paths, settings)

    summary = {
        **generated,
        "corrected_rows": stage_counts[1][2],
        "duplicates_removed": len(duplicates),
        "quarantined": len(quarantined),
        "accepted": len(clean),
        "kpi_checks_reconciled": int(reconciliation["match"].sum()),
        "source_checks_passed": int((source_checks["status"] == "PASS").sum()),
        "wards_mapped": visuals["wards_mapped"],
    }
    log("[9/9] Pipeline complete: " + ", ".join(f"{k}={v}" for k, v in summary.items()))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the CivicInsight pipeline.")
    parser.add_argument("--seed", type=int, help="override the seed in config/settings.json")
    parser.add_argument("--skip-tests", action="store_true", help="do not run pytest afterwards")
    args = parser.parse_args()
    run(seed=args.seed)
    if not args.skip_tests:
        print("\nRunning automated tests (pytest)")
        sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q"], cwd=PROJECT_ROOT))


if __name__ == "__main__":
    main()
