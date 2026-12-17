# Project status

**Last updated:** 17 December 2026 (CI workflow, README charts and ward map preview, Project at a glance; 148 tests pass)
**Current phase:** Phase 3 AI implementation complete; your Excel exercises are next. Phase 4 (Power BI) is **deferred** until a Windows PC is available. Phase 5 (QGIS) is ready for you to start.
**Target completion:** before 27 December 2026. **Application deadline:** 3 January 2027, 23:59.

## Phase summary

| Phase | Status | Notes |
| --- | --- | --- |
| 0. Discovery & architecture | **COMPLETE** | Environment verified (below). Directory isolated. Scope and assumptions recorded in DECISION_LOG. |
| 1. Data engineering foundation | **COMPLETE (AI implementation)** · candidate tasks **PENDING** | Generator, cleaning, validation, quarantine, pipeline and tests are all working. Candidate exercises P1-1 to P1-4 not started. |
| 2. SQLite / SQL | **COMPLETE (AI implementation)** · candidate tasks **PENDING** | Schema, 13 analytical + 7 reporting queries, KPI reconciliation, 5 candidate exercises with a checker. Exercises P2-1 to P2-4 not started. |
| 3. Excel | **COMPLETE (AI implementation)** · candidate tasks **PENDING** | `excel/civicinsight_workbook.xlsx` (built by `src/build_workbook.py` on every run): Cases table, lookups, named parameters, live COUNTIFS/SUMIFS/AVERAGEIFS/SUMPRODUCT KPIs by service, month and ward, 3 native charts, conditional formatting, data quality and a Reconciliation sheet. Recalculated in Excel for Mac 16 Dec 2026: 15/15 MATCH (D29). No PivotTables: those are your exercises P3-1 to P3-6 in `excel/BUILD_GUIDE.md`. |
| 4. Power BI | **DEFERRED** (B1) | You have no Windows PC at present and chose to come back to it later (16 Dec 2026, D28). `powerbi/MODEL_SPECIFICATION.md`, `DAX_MEASURES.md` and `BUILD_GUIDE.md` are ready but **not executed**. No PBIX or screenshots exist. |
| 5. GIS | PARTIAL: data ready, guide written, map work **PENDING** | Official ONS boundaries verified and join keys tested. QGIS 3.44.16 LTR installed (B2 resolved). `gis/BUILD_GUIDE.md` written (P5-1 to P5-5). Your import, join, reconciliation and map are still to do. |
| 6. Reporting / portfolio | PARTIAL: groundwork done (AI) · your writing **PENDING** | `reports/management_report_evidence.md` is regenerated every run (observations only, E1–E9). `reports/management_insight_report.md` is a template the pipeline never touches; every interpretation is yours. `docs/INTERVIEW_PREPARATION.md` is a draft for you to personalise (D31). |
| 7. Independent review | **Findings fixed** · assessment PENDING | Codex review 16 Dec 2026: 0 critical, 5 major, 6 minor. All 11 fixed with tests (`docs/CODEX_REVIEW_FINDINGS.md`, D32). DAX fixes CX-05 and CX-08 unverified until Power BI. Simulated assessment still to do. |

## Environment (verified 14 December 2026)

| Item | Result |
| --- | --- |
| Working directory | `/Users/elvis/Projects/civicinsight` (dedicated, local Git on `main`, no remote) |
| OS / architecture | macOS 26.5.1 (build 25F80), Apple Silicon arm64 |
| Python | 3.14.4 (Homebrew) in `.venv`. System Python 3.9.6 is not used. |
| Packages | pandas 3.1.2, numpy 2.5.5, openpyxl 3.1.5, pytest 9.2.0 |
| SQLite | Library 3.53.0 (Python `sqlite3`). CLI 3.51.0 at `/usr/bin/sqlite3`. |
| Git | 2.54.0 |
| Excel | Microsoft Excel for Mac 16.114.1: **available** |
| Power BI Desktop | **Not available.** No macOS version exists. |
| Power BI Service | Unknown. Not checked, and no organisational account assumed. |
| QGIS | **3.44.16 LTR 'Solothurn'** installed 15 Dec 2026 in `/Applications/QGIS.app` (official qgis.org installer, notarised, signed by the Open Source Geospatial Foundation). Bundles GDAL 3.13.3 and PROJ 9.8.1. Only checked from the command line so far. The QGIS window has not been opened. |
| Network access to ONS | Available. Boundaries downloaded 14 Dec 2026. |

## Verified results (actual run, seed 20251231)

| Measure | Value |
| --- | --- |
| Raw extract rows | 5,082 |
| Exact duplicates removed | 15 |
| Quarantined | 67 (each one matches an injected defect, with the expected rule) |
| Accepted valid unique cases | 5,000 |
| Rows corrected (whitespace/case) | 25 |
| Python vs SQL KPI comparisons | 182 / 182 match (160 before CX-04 added completeness totals and percentages) |
| Source reconciliation checks | 9 / 9 PASS |
| Received / resolved / outstanding at 31 Dec 2025 | 5,000 / 4,759 / 241 (51 overdue) |
| Resolved within target | 77.3% (3,677 / 4,759) |
| Mean / median resolution | 12.6 / 7 calendar days |
| Raw mandatory-field completeness | 99.98% |
| Pipeline run time | about 1.3 s |

These figures are **synthetic** and describe the simulation only.

## Tests

Command: `.venv/bin/python -m src.run_pipeline` (pipeline, then pytest)
Result: **148 passed, 0 failed** (about 11 s), 17 Dec 2026, after adding `tests/test_visuals.py` (+8). GitHub Actions (`.github/workflows/tests.yml`) runs pytest on every push; first run passed on ubuntu-latest with Python 3.14 (run 49951012915, commit ed7740d, 17 Dec 2026), so the suite also passes on Linux. README visuals in `docs/images/` are drawn by `src/build_visuals.py` (D33). The ward map is a Python preview, not the Phase 5 QGIS deliverable. Earlier on 17 Dec: 140.
(15 Dec 2026, before Phase 3: 79 passed.)

**Clean-clone reproduction (15 Dec 2026):** `git clone` of the local repository into a temporary folder,
new venv, `pip install -r requirements.txt`, `python -m src.run_pipeline`. Result: 79 passed, 0 failed, and
`git status` showed no changes, so the regenerated outputs are byte-identical to the committed
ones. A repeat run in the working copy was also byte-identical. Windows has not been tested.
Files: `test_generation.py` (16), `test_validation.py` (26), `test_metrics.py` (15), `test_pipeline.py` (22), `test_workbook.py` (10).
The workbook tests check structure, inputs and determinism. They cannot calculate formulas; that was checked once in Excel itself (D29).
One workbook test failed during development (`test_workbook_build_is_deterministic`): openpyxl stamps the save time into the file. The code was fixed to pin that date; the test was not changed.
One test failed during development (`test_model_exports_match_database`). The test was wrong:
pandas' default CSV reading turned blanks into floats. The test was corrected to inspect the
raw text, and the code was not changed. Coverage percentage has not been measured.

## Blockers

| # | Blocker | Impact | Options (your decision, no cost incurred) |
| --- | --- | --- | --- |
| B1 | **Power BI Desktop has no macOS version, and no Windows PC is available yet.** Deferred at your request on 16 Dec 2026. | A genuine Power BI report cannot be built until then. Acceptance criterion 12 stays BLOCKED. | (a) A Windows PC you already have access to (home, family, library). (b) Power BI Service (web) through an account you already hold. Report editing in the browser is limited. (c) A free Windows trial VM would need your approval. On Apple Silicon this means Windows 11 ARM under UTM or Parallels, and the Power BI Desktop ARM build or emulation must be checked first. |
| B2 | ~~QGIS not installed.~~ **Resolved 15 Dec 2026.** | None. QGIS 3.44.16 LTR is installed (see Environment and D27). | — |

## Candidate participation so far

None yet. All work so far is AI implementation and is labelled as such. Your exercises are in
`docs/USER_EXERCISES.md`. Plain-language concept explanations are in `docs/CONCEPTS_EXPLAINED.md`
(reading material only, so no learning objective is marked complete).

## Next actions

1. **Elvis (about 45 min):** Session 1 in `docs/USER_EXERCISES.md` (P1-1 run the pipeline, P1-2 trace a record).
2. **Elvis:** Excel Sessions 5–6 (`excel/BUILD_GUIDE.md`, about 2 h in total), then QGIS Sessions 7–8 (`gis/BUILD_GUIDE.md`, about 2¼ h). Both can be done in any order after Session 1.
3. **Elvis (when possible):** tell Claude when you can use a Windows PC, to restart Phase 4.
4. **Claude (next):** Phase 4 when a Windows PC is available, including checking the CX-05 and CX-08 DAX edge cases. Claude's other independent work is done, so your exercises and report come next.
