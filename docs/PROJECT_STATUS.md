# Project status

**Last updated:** 15 December 2026 (second session: independent re-verification of Phases 0–2)
**Current phase:** Phase 2 complete (AI implementation). Candidate exercises for Phases 1–2 not yet started. Phase 3 (Excel) is next.
**Target completion:** before 27 December 2026. **Application deadline:** 3 January 2027, 23:59.

## Phase summary

| Phase | Status | Notes |
| --- | --- | --- |
| 0. Discovery & architecture | **COMPLETE** | Environment verified (below). Directory isolated. Scope and assumptions recorded in DECISION_LOG. |
| 1. Data engineering foundation | **COMPLETE (AI implementation)** · candidate tasks **PENDING** | Generator, cleaning, validation, quarantine, pipeline and tests are all working. Candidate exercises P1-1 to P1-4 not started. |
| 2. SQLite / SQL | **COMPLETE (AI implementation)** · candidate tasks **PENDING** | Schema, 13 analytical + 7 reporting queries, KPI reconciliation, 5 candidate exercises with a checker. Exercises P2-1 to P2-4 not started. |
| 3. Excel | PENDING | Inputs exist (`data/processed/model/*.csv`, `outputs/tables/*.csv`). Excel for Mac 16.114.1 is available. Workbook and build guide are next. |
| 4. Power BI | **BLOCKED** (environment) | Power BI Desktop is Windows-only and not available on this Mac. See Blockers. Model, DAX and build guide can still be prepared. |
| 5. GIS | PARTIAL: data ready, QGIS installed, map work **PENDING** | Official ONS boundaries verified and join keys tested. QGIS 3.44.16 LTR installed 15 Dec 2026 (B2 resolved). The QGIS build guide and your import, join and map work are still to do. |
| 6. Reporting / portfolio | PENDING | Data quality report is generated automatically. Management insight report needs candidate interpretation. |
| 7. Independent review | PENDING | Codex handover after the core build. |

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
| Python vs SQL KPI comparisons | 160 / 160 match |
| Source reconciliation checks | 9 / 9 PASS |
| Received / resolved / outstanding at 31 Dec 2025 | 5,000 / 4,759 / 241 (51 overdue) |
| Resolved within target | 77.3% (3,677 / 4,759) |
| Mean / median resolution | 12.6 / 7 calendar days |
| Raw mandatory-field completeness | 99.98% |
| Pipeline run time | about 1.3 s |

These figures are **synthetic** and describe the simulation only.

## Tests

Command: `.venv/bin/python -m src.run_pipeline` (pipeline, then pytest)
Result: **79 passed, 0 failed, 0 warnings** (about 3.3 s). Re-run on 15 Dec 2026 (second session) with the same result.

**Clean-clone reproduction (15 Dec 2026):** `git clone` of the local repository into a temporary folder,
new venv, `pip install -r requirements.txt`, `python -m src.run_pipeline`. Result: 79 passed, 0 failed, and
`git status` showed no changes, so the regenerated outputs are byte-identical to the committed
ones. A repeat run in the working copy was also byte-identical. Windows has not been tested.
Files: `test_generation.py` (16), `test_validation.py` (26), `test_metrics.py` (15), `test_pipeline.py` (22).
One test failed during development (`test_model_exports_match_database`). The test was wrong:
pandas' default CSV reading turned blanks into floats. The test was corrected to inspect the
raw text, and the code was not changed. Coverage percentage has not been measured.

## Blockers

| # | Blocker | Impact | Options (your decision, no cost incurred) |
| --- | --- | --- | --- |
| B1 | **Power BI Desktop has no macOS version.** | A genuine Power BI report cannot be built on this Mac. | (a) A Windows PC you already have access to (home, family, library). (b) Power BI Service (web) through an account you already hold. Report editing in the browser is limited. (c) A free Windows trial VM would need your approval. On Apple Silicon this means Windows 11 ARM under UTM or Parallels, and the Power BI Desktop ARM build or emulation must be checked first. |
| B2 | ~~QGIS not installed.~~ **Resolved 15 Dec 2026.** | None. QGIS 3.44.16 LTR is installed (see Environment and D27). | — |

## Candidate participation so far

None yet. All work so far is AI implementation and is labelled as such. Your exercises are in
`docs/USER_EXERCISES.md`. Plain-language concept explanations are in `docs/CONCEPTS_EXPLAINED.md`
(reading material only, so no learning objective is marked complete).

## Next actions

1. **Elvis (about 45 min):** Session 1 in `docs/USER_EXERCISES.md` (P1-1 run the pipeline, P1-2 trace a record).
2. **Elvis (decision):** tell Claude which Power BI option (B1) is available to you. (B2 QGIS is resolved.)
3. **Codex:** independent review of the core Python/SQL pipeline (Phases 0–2 are ready for it).
4. **Claude (next session):** Phase 3. Generate the Excel workbook inputs and formatted workbook, and write `excel/BUILD_GUIDE.md` (pivot tables, XLOOKUP, COUNTIFS/SUMIFS, conditional formatting, reconciliation). Prepare the Power BI model specification, DAX measures and build guide in parallel, so they're ready when B1 is resolved.
