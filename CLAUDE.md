# CivicInsight: instructions for Claude Code sessions

Read `docs/PROJECT_SPECIFICATION.md` (the master spec, the source of truth) and
`docs/PROJECT_STATUS.md` (current state) before doing anything.

## Non-negotiables (summary of spec §5)
- **Synthetic data only.** Never access real NHS, council or personal data. Never imply results describe real Manchester services, or that the project is council- or NHS-commissioned.
- **Never fabricate** tests, screenshots, reports, GIS projects, PBIX files or findings. Never claim GUI work (Excel, Power BI, QGIS) that did not actually happen. Mark it BLOCKED or PENDING.
- Simulated reporting is **not** statutory reporting experience.
- £0 budget. No paid services, VMs, licences or privileged installs without explicit approval.
- No pushes, remotes, publication or visibility changes without approval. Local Git only.
- Do not modify SelahFX, Career OS or any other repository.
- Do not commit `private/` (contains the CV).
- British English. Readable code that Elvis can explain. Don't overengineer.
- **Preserve Elvis's learning exercises** (`docs/USER_EXERCISES.md`, `sql/exercises/`). Don't solve them for him, don't mark them complete, and never fill in the "Elvis" columns of `docs/LEARNING_LOG.md`. When he asks for help, explain and correct. Don't silently replace his work.

## How to work here
- One command: `.venv/bin/python -m src.run_pipeline` (pipeline and tests). Tests only: `.venv/bin/python -m pytest -q`.
- Report actual test commands and counts. Fix legitimate failures. Don't weaken tests to pass.
- Record significant decisions in `docs/DECISION_LOG.md`. Update `docs/PROJECT_STATUS.md` at the end of each phase, using the format in spec §26.
- KPI changes: update `docs/KPI_DEFINITIONS.md` first, then **both** `src/metrics.py` and `sql/reporting_queries.sql`. The pipeline fails if they disagree.
- Expected values in tests must be calculated independently (fixtures and the defect manifest), never copied from code output.
- Geography: only verified ONS data (`gis/GEOGRAPHY_SOURCES.md`). Never invent ward codes or boundaries.

## Layout
`src/` pipeline · `sql/` schema, queries and exercises · `tests/` pytest · `config/settings.json` all simulation parameters · `data/raw` generated extract · `data/processed` clean data, model and GIS exports · `outputs/tables` query results · `reports/` · `docs/` · `powerbi/`, `excel/`, `gis/` build guides.
