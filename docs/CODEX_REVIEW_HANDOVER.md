# Independent review handover (Codex)

Brief for the Phase 7 independent review (spec §23). Ground rules for working in this
repository are in `AGENTS.md`. Read it first. **Review only: don't change files unless Elvis asks.**

## 1. What to review

The AI-implemented core: Python pipeline, SQLite schema, SQL, KPI logic, tests, workbook builder,
evidence pack and documentation. The state is current as of the last commit on `main` (local only).

**Not reviewable yet:** the Power BI report (deferred, no Windows PC, D28), the QGIS map and
Elvis's written report and exercises (not started). Don't treat their absence as a defect.
Do flag any document that claims they exist.

## 2. How to run

```bash
cd ~/Projects/civicinsight
.venv/bin/python -m src.run_pipeline      # pipeline, then the full test suite
```

Expected at handover: 122 passed, 0 failed (25 of these are documentation link checks). Reconciliation shows 160/160 Python–SQL matches and
9/9 source checks. Committed outputs are deterministic, so `git status` should be clean after a
run. Any diff is itself a finding.

## 3. Review areas and where to look

| Area | Files | Questions worth asking |
| --- | --- | --- |
| Generation accuracy | `src/generate_data.py`, `config/settings.json` | Exactly 5,000 valid unique cases? Do defects match the manifest? Any contradictory derived values? |
| Validation and quarantine | `src/clean_data.py`, `src/validate_data.py` | Could a valid case be quarantined, or a defect slip through? Are "safe" corrections really meaning-preserving? |
| Database integrity | `sql/schema.sql`, `src/build_database.py` | Are FKs enforced on every connection? Do the CHECK constraints match the data dictionary? |
| SQL and KPI correctness | `sql/reporting_queries.sql`, `sql/analysis_queries.sql`, `src/metrics.py`, `docs/KPI_DEFINITIONS.md` | Period boundaries, snapshot logic, zero denominators, median with ties or even counts, received vs closed date |
| Tests | `tests/` | Are expected values truly independent of the code? Is anything tested only against itself? |
| Reproduction | `requirements.txt`, `README.md` | Do the documented steps work from a clean clone? |
| Privacy | generator, `.gitignore` | Any personal-data patterns? Is `private/` excluded? Is `docs/reference/` (third-party contact details) excluded? |
| GIS joins | `gis/GEOGRAPHY_SOURCES.md`, `src/prepare_geography.py`, `data/processed/gis/` | Do all 32 ward codes match the ONS file? Are the attribution and licence correct? |
| Power BI model (on paper) | `powerbi/*.md` | Is the DAX consistent with KPI_DEFINITIONS? (It has **not** been executed.) |
| Excel workbook | `src/build_workbook.py`, `excel/` | Formulas match the KPI definitions? (Recalculated once in Excel, D29. Tests can't evaluate formulas.) |
| Documentation and claims | `README.md`, `docs/`, `reports/` | Any overclaim: GUI work, statutory experience, real-world findings, candidate work not evidenced in LEARNING_LOG? |
| Scope and complexity | whole repo | Anything over-engineered, or outside spec §7? |

## 4. Known limitations (already disclosed, so not new findings unless they are wrong)

- Determinism is tested on one Python version only (D08). Windows is untested.
- Opening backlog is zero by design (D13). Non-zero backlog and post-snapshot logic are tested on fixtures only.
- Patterns in the data are configured (D14). Ward demand is random.
- Test coverage percentage has not been measured.
- Workbook formulas were verified in Excel once, not on every run (D29).

## 5. How to report findings

Classify each one as **Critical / High / Medium / Low / Informational**, and keep **defects**
separate from **enhancements**. For each substantive finding give:

| Field | Content |
| --- | --- |
| ID | e.g. CX-01 |
| Severity, and defect or enhancement | |
| File / component | path and line if possible |
| Evidence | command run, output, or the exact code |
| Explanation | why it is wrong or risky |
| Remediation | the smallest fix |
| Verification | how to show it is fixed (preferably a test) |

Elvis decides which findings to act on. Not every suggestion will be implemented. Outcomes are
recorded against acceptance criterion 22 in `docs/ACCEPTANCE_CHECKLIST.md`.
