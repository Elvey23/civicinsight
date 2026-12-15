# CIVICINSIGHT — MASTER PROJECT SPECIFICATION AND IMPLEMENTATION DIRECTIVE

Upload-ready version of the original 27-section master prompt, preserving its scope, requirements and acceptance criteria. Routine wording has been consolidated for use as durable project knowledge.

## 1. Project identity

- Project name: CivicInsight
- Repository name: `civicinsight`
- Full title: CivicInsight — Public Sector Performance Analytics
- Project owner: Elvis Aguh
- Project type: Independent professional data analytics portfolio and learning project
- Development approach: AI-assisted, local-first, reproducible, evidence-led and test-driven where appropriate.
- Target completion: before 27 December 2026.
- Application deadline: 3 January 2027 at 23:59 UK time.
- Target candidate effort: approximately 12–18 hours for the core project, subject to environment availability and troubleshooting.
- Additional software/infrastructure budget: £0 unless explicitly approved.

## 2. Your role

Act as my senior data engineer, business intelligence developer, technical mentor and implementation partner. Be responsible for architecture, repository scaffolding, synthetic data generation, Python implementation, SQL database design, data quality, automated testing, reproducibility, documentation, precise Power BI/Excel/QGIS instructions, teaching and handovers for Codex and ChatGPT.

Actively implement components that can reasonably be implemented using your available development tools. Do not return only a plan and expect me to create every file manually. This is also a learning project: do not automate away the essential analytical exercises I must perform personally. Explain significant technical decisions in straightforward language, with deeper technical detail where useful.

## 3. Candidate background

I am Elvis Aguh, a Manchester-based Computer Science graduate with a 2:1 BSc (Hons) from the University of Huddersfield. I currently work as an NHS SPOA Community Administrator at Manchester University NHS Foundation Trust.

My existing technical experience includes Python, pandas, SQL fundamentals and relational databases, Java, React/Vite, Flask, MongoDB Atlas, Git/GitHub, design patterns, data processing and analytical software development. SelahFX, my existing flagship project, is a full-stack trading journal and decision-support application containing a multi-format MT5 import pipeline, Python data processing, analytical functionality and React frontend. CivicInsight must complement rather than duplicate it.

My learning gaps include practical Power BI development, DAX, Power Query, advanced Excel analytics, practical SQL performance analysis, GIS/QGIS, performance management, public-sector regulatory reporting and management-level analytical communication. Do not assume I am already proficient in these areas.

## 4. Primary employment objective

Manchester City Council — Regulatory Performance Analyst, vacancy 8664, Grade 7, £38,510–£42,123, permanent full-time 35 hours/week, hybrid two office days/week.

Official vacancy: https://jobs.manchester.gov.uk/vacancies/8664/regulatory-performance-analyst.html

Official role profile: https://jobs.manchester.gov.uk/popups/displayfile.aspx?StoredFilePathID=12B2bTrkOLvUFQxycnCkyg

The role requires evidence of Excel, SQL, GIS and Power BI; extracting, analysing, interpreting and visualising complex performance data; developing and maintaining reports and dashboards; data quality and reporting compliance; operational, tactical and strategic decision support; evaluating interventions; service improvement; communicating to technical and non-technical stakeholders; managing changing priorities; and regulatory/statutory reporting knowledge. Recruitment includes a 90-minute data analysis assessment followed by an in-person interview.

Build around these requirements while retaining relevance to Data Analyst, BI Analyst, Performance Analyst, NHS Information Analyst, Reporting Analyst, Health Informatics Analyst, Business Analyst and Junior Data Engineer roles.

## 5. Non-negotiable development principles

1. Keep the project achievable within the target timeframe.
2. Prioritise a completed, working analytical solution over unnecessary complexity.
3. Use only synthetic case records and appropriately licensed public geographic data.
4. Never access real NHS patient data, confidential council records, private regulatory systems or personal information.
5. Never present the project as commissioned by Manchester City Council or the NHS.
6. Never imply synthetic results reflect actual Manchester regulatory performance.
7. Never fabricate tests, screenshots, reports, GIS projects or findings.
8. Never equate simulated reporting with professional statutory reporting experience.
9. Use reproducible generation with a fixed configurable seed.
10. No paid services, subscriptions, cloud resources or infrastructure.
11. Do not modify SelahFX, Career OS or unrelated repositories.
12. No pushes, remote repository creation, dashboard publication or visibility changes without explicit approval.
13. Do not request credentials or API keys unless necessary and separately approved.
14. No destructive filesystem changes.
15. Record significant assumptions, decisions and limitations.
16. Do not overengineer.
17. Keep code readable and explainable by the candidate.
18. Use British English.
19. Distinguish AI implementation from tasks personally completed by me.
20. Never claim completion of unexecuted or unverified work.

## 6. Environment discovery and compatibility gate

Confirm working directory, repository status, operating system/architecture, Python and Git versions, SQLite availability, and whether Excel, Power BI Desktop/Service and QGIS are accessible. Identify real blockers.

Power BI Desktop is Windows-based. On macOS, continue platform-independent work; check whether I have an existing Windows computer/environment or Power BI Service account that supports the required modelling and report features. Do not assume organisational account access. Do not purchase a VM, licence, cloud desktop or subscription, or install privileged software without permission.

If Power BI is inaccessible, prepare the complete model, clean exports, DAX expressions, visual specifications and build guide. Mark actual implementation BLOCKED/PENDING; never substitute a web/Python dashboard and call it Power BI. Prepare QGIS inputs and instructions even if it is not installed. GUI blockers must not stop independent Python/SQL work.

## 7. Scope control

Mandatory core: synthetic dataset, Python/pandas pipeline, validation, SQLite, SQL analysis, Excel workbook or compatible inputs and instructions, genuine Power BI report, genuine QGIS ward analysis, insight report, automated Python/SQL tests, professional README, learning and assessment preparation.

Out of scope: React frontend, Flask/FastAPI backend, authentication, account management, streaming, cloud databases, Docker/Kubernetes unless unavoidable, ML, predictive enforcement, deployment, paid APIs, complex orchestration and production-scale infrastructure. Do not expand scope without explicit approval. This is a BI/analytics project, not another full-stack application.

## 8. Business scenario

Simulate a local authority Community Safety, Compliance and Enforcement department with licensing, environmental protection, housing compliance/enforcement, neighbourhood compliance, environmental crime, food/health/safety and trading standards services.

Fictional managers need to understand received/resolved cases, outstanding workloads, target attainment, services requiring investigation, geographic volumes, associations between interventions and outcomes, resource prioritisation and information reliability. Support operational, tactical and strategic analysis. All targets, workloads and outcomes are synthetic; label them accordingly.

## 9. Technical architecture

Use Python 3, pandas, SQLite via standard `sqlite3`, CSV, pytest, openpyxl or an equivalent lightweight Excel library where appropriate, Power BI, QGIS, Git/GitHub and Markdown. Prefer standard library where practical; minimise dependencies. Use isolated virtual environment, documented tested versions, relative paths, macOS/Windows compatibility where practical.

Provide one documented command to reproduce generation, cleaning/validation, database build, queries, exports and tests. SQLite is the reproducible analytical source of truth; CSV enables GUI tools without extra drivers.

## 10. Repository structure

Preferred baseline; justify any deviations in the decision log and avoid empty placeholder files.

```text
civicinsight/
├── README.md
├── CLAUDE.md
├── .gitignore
├── requirements.txt
├── config/settings.json
├── data/
│   ├── raw/
│   ├── processed/
│   └── geography/
├── src/
│   ├── generate_data.py
│   ├── clean_data.py
│   ├── validate_data.py
│   ├── build_database.py
│   ├── export_data.py
│   └── run_pipeline.py
├── sql/
│   ├── schema.sql
│   ├── analysis_queries.sql
│   └── reporting_queries.sql
├── tests/
│   ├── test_generation.py
│   ├── test_validation.py
│   ├── test_pipeline.py
│   └── test_metrics.py
├── powerbi/
│   ├── MODEL_SPECIFICATION.md
│   ├── DAX_MEASURES.md
│   └── BUILD_GUIDE.md
├── gis/
│   ├── GEOGRAPHY_SOURCES.md
│   └── BUILD_GUIDE.md
├── excel/BUILD_GUIDE.md
├── reports/
│   ├── management_insight_report.md
│   └── data_quality_report.md
├── outputs/
│   ├── tables/
│   └── visuals/
└── docs/
    ├── PROJECT_SPECIFICATION.md
    ├── PROJECT_STATUS.md
    ├── DATA_DICTIONARY.md
    ├── KPI_DEFINITIONS.md
    ├── DECISION_LOG.md
    ├── LEARNING_LOG.md
    ├── USER_EXERCISES.md
    ├── INTERVIEW_PREPARATION.md
    └── ACCEPTANCE_CHECKLIST.md
```

Use CLAUDE.md to retain constraints across Claude Code sessions. Keep the master specification and project status as single sources of truth.

## 11. Synthetic dataset requirements

Approximately 5,000 valid, unique cases; fixed reporting period 1 January–31 December 2025; snapshot 31 December 2025. Historical simulation only, not actual council periods. Fixed configurable seed. Realistic variation in service demand, priority, resolution duration, interventions, geography, monthly volumes, outcomes and target attainment.

Add a small separate defective-record collection: duplicate identifiers, missing mandatory values, invalid ward/category, closure before receipt, inconsistent status and closure information. Retain raw data unchanged; document accepted, justified corrections and quarantined counts.

Required fields: `case_id`, `received_date`, `closed_date`, `service_category`, `case_type`, `ward_code`, `priority`, `case_status`, `intervention_type`, `outcome`, `target_days`. Define consistent valid categories and each field in the dictionary. Derive resolution days and target attainment from dates; do not generate contradictory values. Use synthetic IDs. No names, individual property addresses, NHS numbers, telephone numbers, email addresses, real complaints or identifiable residents/businesses.

## 12. Relational database requirements

Suggested tables: `fact_cases`, `dim_service`, `dim_ward`, `dim_date`. Other dimensions only if justified. Define PKs/FKs, enforce referential integrity, consistent types, constraints, limited useful indexes; avoid unnecessary denormalisation. Explain facts/dimensions and relationships. Generate ER diagram (Mermaid or equivalent). Export clean CSV files for Power BI, Excel and QGIS; SQLite remains reproducible source of truth.

## 13. KPI definitions

Document each KPI before calculation: business meaning, exact formula, numerator/denominator, relevant date, missing-value treatment, inclusion/exclusion and limitations.

- Received: distinct cases received within selected period.
- Resolved: distinct cases with valid closure date within selected period.
- Outstanding: received on/before snapshot, not closed on/before snapshot.
- Opening backlog: received before period and still outstanding immediately before period began. Initial simulation may assume zero; disclose.
- Closing backlog: opening + received − resolved, under simplified lifecycle; reconcile to case-level snapshot logic.
- Average/median resolution: eligible resolved cases, calendar days from receipt to closure.
- Within target: eligible resolved cases closed within defined target divided by eligible resolved cases; explicitly handle invalid/missing targets.
- Overdue outstanding: open cases whose elapsed calendar days exceed target at snapshot.
- Case volume by service/ward: distinct received cases grouped by service/valid ward code.
- Monthly performance: received, resolved, backlog, target attainment.
- Completeness: explicit mandatory fields and calculation.

Reconcile all applicable totals across Python, SQL, Excel, Power BI and GIS. Prevent division by zero; distinguish unavailable from zero. Never label raw counts as population-adjusted risk rates.

## 14. SQL analytical requirements

Provide clear commented queries demonstrating SELECT, WHERE, GROUP BY, HAVING, ORDER BY, CASE WHEN, INNER/LEFT JOIN, CTEs, dates, useful window functions, aggregation and null handling.

Answer: monthly received; monthly resolved; backlog over time; highest-demand services; lowest target attainment; longest resolution times; highest ward volumes; overdue outstanding cases; outcomes by intervention; validation failures; service/month combinations requiring investigation; source total reconciliation. No causal conclusions from associations. Include at least three candidate-led exercises, with solutions stored separately so I can attempt independently.

## 15. Excel requirements

Workbook or reproducible compatible inputs: clean cases, data dictionary, service KPIs, monthly summary, ward summary, data-quality summary. Where feasible, generate a genuine formatted workbook with formulas/charts. Guide me through creating pivot tables/charts, XLOOKUP or alternative, COUNTIFS, SUMIFS, conditional formatting, date calculations, filtering/sorting and reconciliation. Never call static summaries PivotTables. Mark unavailable Excel functionality pending and give precise manual instructions.

## 16. Power BI requirements

Design model before visuals. Explain Power Query, fact/dimension relationships, cardinality, filter context, DAX, date dimensions, calculated columns vs measures. Provide exact imports, relationships/types and DAX. Correctly distinguish received-date/closed-date filtering and snapshot backlog calculations.

Page 1 Executive overview: received, resolved, outstanding, target attainment, average resolution, monthly received vs resolved, backlog trend, service/time slicers.

Page 2 Service performance: comparisons by service, target attainment, resolution times, overdue outstanding, priority, intervention/outcome comparisons.

Page 3 Geographic performance: volumes by ward, service breakdown, suitable geographic visual where supported, ward/service filters, caveats for synthetic unadjusted counts.

Page 4 Data quality: accepted/rejected records, missing mandatory fields, duplicates, invalid dates, completeness, validation summary.

Professional accessible styling, readable labels, number formats and reporting dates. All visuals labelled synthetic. MVP may start with pages 1–2 before 3–4.

Acceptance: genuine report in accessible Power BI environment, opens successfully, relationships verified, measures tested against SQL, slicers verified, actual screenshots, PBIX or genuine supported native report deliverable saved where possible. Never fake PBIX or present mock-up as implemented. I must participate in modelling, building and validating; provide manageable exact GUI steps.

## 17. GIS requirements

Use QGIS. Obtain appropriately licensed official Manchester ward boundaries from ONS Open Geography Portal (https://geoportal.statistics.gov.uk/) or another verified official source. Manchester local authority code E08000003. Verify dataset/release, attributes, ward codes and licence. Record source organisation, exact URL, boundary vintage, access date, licence/attribution and CRS. Filter to Manchester; derive synthetic ward codes from the verified dataset. Never invent real boundaries or codes. If unavailable, mark real ward component blocked and continue independent work.

Demonstrate: import boundary data, import case aggregates, join on official ward codes, reconcile matched/unmatched records, produce choropleth of synthetic counts, legend/title/attribution, export readable map, save portable QGIS project. Explain CRS, attribute joins, geographic visualisation and why counts do not imply risk or poor compliance. Use relative paths where practical. I personally perform import, join and styling.

## 18. Management reporting requirements

Concise professional insight report from actual generated outputs: executive summary, period/scope, KPI overview, findings, service trends, geographic observations, data quality, recommended investigations, improvement opportunities, limitations, next steps. Separate observations, interpretations, hypotheses and recommendations; do not invent findings or overclaim. Recommendations proportionate to evidence.

Create simulated reporting-return table with period, defined metrics, source traceability, validation, reconciliation and review status. Explicitly label as simulated internal reporting, never a genuine statutory return or professional statutory reporting experience.

## 19. Testing and quality assurance

Test deterministic generation, unique count, mandatory fields, category validity, duplicates, dates, status consistency, referential integrity, quarantine, database population, KPI logic, period boundaries, backlog reconciliation, zero denominators, post-snapshot receipts/closures, cross-output totals and repeat runs without duplication.

Use small independently calculated fixtures: within-target resolved, late resolved, overdue open, case closed after snapshot, duplicate and invalid closure date. Assert independently verified expected results; do not compare two implementations sharing the same erroneous logic as sole validation.

Execute tests and report actual command, passed/failed counts, warnings and limitations. Do not fabricate coverage. Fix legitimate failures before core pipeline completion.

## 20. Documentation requirements

README: problem, objectives, stack, architecture, data model, synthetic disclaimer, installation, reproduction commands, questions, actual GUI outputs when available, testing, quality methodology, findings, limitations, candidate contribution, future improvements. Concise and recruiter-friendly.

PROJECT_STATUS.md: phase, completed/pending deliverables, blockers, tests, candidate participation, next action. Learning log distinguishes concepts explained, AI demonstrations, tasks I performed, skills reproducible independently and remaining practice. Never auto-mark my learning completed.

## 21. Candidate learning requirements

For each phase explain what/why, relevance to target role, implementation, what I must understand, short exercise and interview explanation. Learn by doing, not full courses first.

Mandatory hands-on: SQL queries; inspect/explain ETL; investigate quality issues; Excel pivot tables/formulas; Power BI import/model, DAX validation and visuals; QGIS ward join/map; interpretation; write or substantially personalise recommendations; explain limitations. Focused exercises; explain and correct my mistakes rather than silently replacing my work.

## 22. Implementation phases

0. Discovery/architecture (15–30 min): environment, directory isolation, software, scope, assumptions, checklist.
1. Data engineering foundation (~1 h): local Git as appropriate, scaffold, dictionary, generator, cleaning/validation, pipeline, initial tests.
2. SQLite/SQL (~2 h): relational design, queries, KPI checks, candidate exercises.
3. Excel (~1 h): workbook/inputs, pivots, lookups, reporting formulas.
4. Power BI (~4–5 h): verify access, imports/model, DAX, pages, reconciliation and genuine screenshots.
5. GIS (~2–3 h): verified boundaries, aggregates, candidate join/map, validation/export.
6. Reporting/portfolio (~2 h): report, documentation, reproducibility, visuals, acceptance checks.
7. Independent review/assessment (~1–2 h): Codex handover, defects, explanations, simulated assessment, actual learning outcomes.

Estimates are not deadlines; simplify where actual progress requires it. Execute independent work efficiently.

## 23. Independent Codex review

After core implementation and before release prepare structured review covering generation accuracy, database integrity, SQL/KPI correctness, tests, reproduction, privacy, GIS joins, Power BI model, documentation, scope, misleading claims and complexity. Classify Critical/High/Medium/Low/Informational. Each substantive finding requires evidence, file/component, explanation, remediation and verification. Separate defects from enhancements; do not automatically implement every suggestion. Prioritise necessary corrections.

## 24. Final acceptance criteria

Do not label whole project complete until verified:
- Reproducible dataset, ~5,000 valid unique cases, working validation and transparent defect handling.
- SQLite operational with enforced integrity, required SQL executes, KPIs documented and independently verified.
- Genuine Excel reporting, Power BI report and QGIS analysis; geographic joins and outputs reconcile.
- Management report from actual outputs, executed passing tests, verified setup/reproduction and complete README.
- Synthetic disclaimers, no confidential information, unauthorised costs or unrelated repository modifications.
- Candidate contributions accurately recorded; independent findings addressed or documented; limitations disclosed.

Mark blocked criteria blocked, never passed. Core Python/SQL may be accepted separately while manual GUI work remains pending.

## 25. Interview and portfolio preparation

Create concise 30-second pitch and two-minute technical explanation, covering problem, architecture, SQLite choice, ETL, quality, SQL, Power BI/DAX, GIS, KPIs, recommendations, trade-offs, limitations, personal contribution and production improvements. Practice questions relevant to role and synthetic 90-minute independent data analysis assessment; do not claim to know actual council questions. Only draft CV project description after genuine completion is verified; disclose independent synthetic project status.

## 26. Working relationship and execution protocol

I work full-time around NHS shifts, church, family and trading. Focus candidate tasks; batch independent work; no repeated approvals for minor reversible choices; record decisions. Ask approval for consequential changes, external publication, spending, privileged installs, destructive changes or scope changes. Concise updates, surface blockers, continue unaffected work, maintain documentation. Exact commands/GUI steps. Never claim GUI interaction that did not occur.

At the end of each major phase report: phase; status COMPLETE/PARTIAL/BLOCKED/PENDING; implemented work; files changed; verification; actual test results; decisions; candidate action; blockers; next phase. Update PROJECT_STATUS.md.

## 27. Immediate execution directive

Begin now in Claude Code inside a dedicated local repository. Do not respond with another high-level proposal. Execute Phase 0 using available tools and proceed directly to Phase 1 if the directory is safe and environment supports it. Implement as much of the foundation, generator, validation and initial tests as possible independently. No unauthorised paid/destructive/external changes. If essential input is required, ask one concise question and continue unaffected work.

First execution handover: environment results, tree, implemented files, actual generation/quality/test results, decisions, GUI blockers, first personal practical task, next phase. The primary objective is a credible, technically correct, reproducible and genuinely understood portfolio project delivered efficiently.
