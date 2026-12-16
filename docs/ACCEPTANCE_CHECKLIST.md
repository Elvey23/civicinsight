# Acceptance checklist (specification §24)

Statuses: **PASS** (verified by an executed check) · **PENDING** (not yet done) · **BLOCKED**
(cannot proceed without a decision or software) · **PARTIAL**. Nothing is marked PASS without
evidence.

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Reproducible dataset with a fixed, configurable seed | PASS | `test_same_seed_gives_identical_files`, `test_different_seed_gives_different_data` |
| 2 | About 5,000 valid unique cases | PASS | 5,000 accepted. `test_pipeline_summary`, `test_valid_case_count_and_unique_ids` |
| 3 | Working validation and transparent defect handling | PASS | 13 rules. Quarantine matches the injected defects exactly (`test_quarantine_matches_injected_defects_exactly`). `reports/data_quality_report.md` |
| 4 | Raw data retained unchanged | PASS | `test_raw_extract_is_never_modified`. `stg_cases_raw` holds the raw values. |
| 5 | SQLite operational with enforced integrity | PASS | `test_referential_integrity`, `test_database_rejects_invalid_rows` (8 cases) |
| 6 | Required SQL executes | PASS | `test_every_named_query_executes` (20 queries), `test_sql_exercise_solutions_execute` |
| 7 | KPIs documented and independently verified | PASS | `docs/KPI_DEFINITIONS.md`. Hand-calculated fixtures for Python and SQL (`test_metrics.py`). 182/182 Python-SQL comparisons match (160 before the Codex fix CX-04 added completeness totals and percentages). |
| 8 | Repeat runs without duplication | PASS | `test_repeat_run_does_not_duplicate_and_is_identical` |
| 9 | Cross-output totals reconcile (Python/SQL) | PASS | `q12_source_reconciliation` 9/9, `test_cross_output_totals_agree` |
| 10 | Cross-output totals reconcile (Excel, Power BI, GIS) | PARTIAL | Excel: 15/15 MATCH after recalculation in Excel for Mac (D29). GIS input reconciles (`test_gis_export_covers_every_ward_and_reconciles`); QGIS join not built yet. Power BI deferred. |
| 11 | Genuine Excel reporting | PARTIAL | Generated workbook with live formulas, native charts and conditional formatting, recalculated in Excel (D29). Elvis's PivotTables, XLOOKUPs and own formulas (P3-1 to P3-6) are PENDING. |
| 12 | Genuine Power BI report | BLOCKED (deferred) | B1: no Power BI Desktop on macOS and no Windows PC yet. Deferred at Elvis's request (D28). Model, DAX and guide prepared but not executed. |
| 13 | Genuine QGIS analysis; geographic joins reconcile | PARTIAL | Official boundaries verified. Join keys tested. QGIS 3.44.16 LTR installed 15 Dec 2026, and its GDAL reads the 32 boundary polygons. The QGIS import, join and map have **not** been done yet (Phase 5, candidate-led). |
| 14 | Management report from actual outputs | PENDING | Phase 6 (needs candidate interpretation) |
| 15 | Executed passing tests | PASS | 89 passed, 0 failed (see PROJECT_STATUS) |
| 16 | Verified setup and reproduction instructions | PASS (macOS) · Windows untested | 15 Dec 2026: fresh `git clone` into a temporary folder, new venv, `pip install -r requirements.txt`, `python -m src.run_pipeline`. Result: 79 passed, and the regenerated outputs were byte-identical to the committed ones (`git status` clean). Not yet tried on Windows. |
| 17 | Complete README | PARTIAL | Pipeline, data model, QA, limitations, future improvements, contributions and documentation map done (16 Dec 2026). Links checked by `tests/test_docs.py`. Real GUI outputs and findings are pending. |
| 18 | Synthetic disclaimers present | PASS | README, data dictionary, ward summary `data_note`, simulated return label, DQ report |
| 19 | No confidential information | PASS | Only specified fields generated. `test_no_personal_data_patterns`. CV git-ignored. |
| 20 | No unauthorised costs or unrelated repository changes | PASS | No purchases or installs beyond the project venv. Only `~/Projects/civicinsight` changed. |
| 21 | Candidate contributions accurately recorded | PASS (so far) | LEARNING_LOG separates AI and candidate work. No candidate work claimed yet. |
| 22 | Independent (Codex) findings addressed or documented | PASS (Python/SQL) · DAX pending | Review run 16 Dec 2026: 0 critical, 5 major, 6 minor. All 11 fixed, each with a test: `docs/CODEX_REVIEW_FINDINGS.md`. CX-05 and CX-08 (DAX) are unverified until Power BI is available. |
| 23 | Limitations disclosed | PARTIAL | KPI_DEFINITIONS, DECISION_LOG, DQ report. To be consolidated in README and the management report. |

**Core Python/SQL acceptance (criteria 1–9, 15):** all PASS, with automated evidence.
**Whole project:** NOT complete. GUI deliverables and candidate work remain.
