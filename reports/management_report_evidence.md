# Management report evidence pack

> **SYNTHETIC DATA.** Generated automatically by `src/build_report_evidence.py` from
> `outputs/tables/*.csv` on every pipeline run. Do not edit: changes are overwritten.
> It describes a simulation, not any real council service, and contains **observations only**.
> Interpretation, hypotheses and recommendations go in `reports/management_insight_report.md`.

Reporting period 2025-01-01 to 2025-12-31. Snapshot 2025-12-31.

## E1. KPI overview

| Measure | Value |
| --- | --- |
| Cases received | 5,000 |
| Cases resolved | 4,759 |
| Opening backlog | 0 (simulation starts empty, see KPI_DEFINITIONS §4) |
| Outstanding at snapshot | 241 |
| Overdue outstanding at snapshot | 51 |
| Resolved within target | 77.3% (3,677 / 4,759) |
| Mean / median resolution (calendar days) | 12.6 / 7.0 |

## E2. Service performance

Source: `rpt_service_kpis.csv`. Within target = resolved cases closed within their target.

| Service | Received | Resolved | Within target | Mean days | Median days | Outstanding | Overdue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Environmental Crime | 995 | 975 | 72.9% | 7.3 | 5.0 | 20 | 5 |
| Environmental Protection | 960 | 932 | 77.9% | 11.1 | 7.0 | 28 | 7 |
| Food, Health and Safety | 404 | 392 | 86.7% | 7.8 | 4.0 | 12 | 4 |
| Housing Compliance and Enforcement | 934 | 826 | 68.4% | 22.6 | 14.0 | 108 | 22 |
| Licensing and Out of Hours | 528 | 503 | 86.1% | 12.0 | 8.0 | 25 | 4 |
| Neighbourhood Compliance | 808 | 790 | 82.2% | 9.6 | 6.0 | 18 | 3 |
| Trading Standards | 371 | 341 | 74.2% | 20.0 | 15.0 | 30 | 6 |

## E3. Monthly performance

Source: `rpt_monthly_summary.csv`. Received by received date; resolved and within target by closed date.

| Month | Received | Resolved | Backlog at month end | Within target % | Mean days |
| --- | --- | --- | --- | --- | --- |
| 2025-01 | 398 | 240 | 158 | 90.4 | 5.5 |
| 2025-02 | 312 | 313 | 157 | 81.8 | 11.4 |
| 2025-03 | 417 | 386 | 188 | 82.9 | 11.5 |
| 2025-04 | 355 | 388 | 155 | 76.3 | 13.6 |
| 2025-05 | 399 | 402 | 152 | 79.1 | 12.8 |
| 2025-06 | 473 | 424 | 201 | 79.0 | 11.5 |
| 2025-07 | 474 | 480 | 195 | 76.0 | 13.1 |
| 2025-08 | 479 | 472 | 202 | 74.2 | 12.1 |
| 2025-09 | 410 | 440 | 172 | 71.1 | 13.4 |
| 2025-10 | 434 | 387 | 219 | 74.7 | 12.8 |
| 2025-11 | 377 | 404 | 192 | 74.0 | 16.2 |
| 2025-12 | 472 | 423 | 241 | 75.4 | 13.6 |

## E4. Service-months flagged by the investigation rule

Rule (an analyst threshold, not a standard): month within-target % at least 10 percentage points below the service's annual figure, with at least 20 resolved cases. Source: `q11_service_months_requiring_investigation.csv`. 7 service-months flagged.

| Service | Month | Resolved | Month % | Annual % | Gap (pp) |
| --- | --- | --- | --- | --- | --- |
| Environmental Crime | 2025-09 | 94 | 54.3 | 72.9 | -18.7 |
| Neighbourhood Compliance | 2025-04 | 65 | 64.6 | 82.2 | -17.5 |
| Trading Standards | 2025-07 | 27 | 59.3 | 74.2 | -14.9 |
| Housing Compliance and Enforcement | 2025-11 | 77 | 54.5 | 68.4 | -13.9 |
| Housing Compliance and Enforcement | 2025-12 | 86 | 57.0 | 68.4 | -11.4 |
| Environmental Crime | 2025-08 | 133 | 62.4 | 72.9 | -10.5 |
| Environmental Protection | 2025-09 | 93 | 67.7 | 77.9 | -10.2 |

## E5. Overdue outstanding cases at the snapshot

Source: `q08_overdue_outstanding_cases.csv`. 51 cases in total.

| Service | Overdue cases | Most days over target |
| --- | --- | --- |
| Housing Compliance and Enforcement | 22 | 299 |
| Environmental Protection | 7 | 118 |
| Trading Standards | 6 | 136 |
| Environmental Crime | 5 | 64 |
| Food, Health and Safety | 4 | 72 |
| Licensing and Out of Hours | 4 | 136 |
| Neighbourhood Compliance | 3 | 15 |

## E6. Ward volumes (raw, unadjusted counts)

Source: `rpt_ward_summary.csv`. Cases were assigned to wards **at random** in the simulation, and
counts are not adjusted for population, area or businesses. They do not indicate risk or compliance.

Highest five by cases received:

| Ward | Ward code | Received | Within target % |
| --- | --- | --- | --- |
| Chorlton | E05011357 | 440 | 79.9 |
| Deansgate | E05011361 | 405 | 74.2 |
| Fallowfield | E05011364 | 324 | 79.4 |
| Moss Side | E05011372 | 307 | 77.6 |
| Clayton & Openshaw | E05011359 | 283 | 72.9 |

Lowest five by cases received:

| Ward | Ward code | Received | Within target % |
| --- | --- | --- | --- |
| Baguley | E05011352 | 68 | 75.0 |
| Hulme | E05011368 | 53 | 73.1 |
| Gorton & Abbey Hey | E05011365 | 52 | 76.5 |
| Whalley Range | E05011379 | 47 | 73.3 |
| Higher Blackley | E05011367 | 39 | 65.8 |

## E7. Outcomes by intervention (association only)

Source: `q09_outcomes_by_intervention.csv`. In the simulation, each case's intervention is drawn
from service-specific probabilities, and its outcome is then drawn from intervention-specific
probabilities (`config/settings.json`). These percentages therefore reflect the configured
probabilities. They show association only, and cannot show whether any intervention works.

| Intervention | Outcome | Cases | % of intervention | Caution |
| --- | --- | --- | --- | --- |
| Advice | Compliance achieved | 807 | 71.2 |  |
| Advice | Closed without resolution | 171 | 15.1 |  |
| Advice | No breach found | 155 | 13.7 |  |
| Fixed penalty notice | Enforcement action completed | 469 | 86.2 |  |
| Fixed penalty notice | Closed without resolution | 75 | 13.8 |  |
| Formal notice | Compliance achieved | 355 | 58.4 |  |
| Formal notice | Enforcement action completed | 194 | 31.9 |  |
| Formal notice | Closed without resolution | 59 | 9.7 |  |
| Inspection | Compliance achieved | 417 | 52.6 |  |
| Inspection | No breach found | 197 | 24.8 |  |
| Inspection | Closed without resolution | 100 | 12.6 |  |
| Inspection | Enforcement action completed | 79 | 10.0 |  |
| No action required | No breach found | 654 | 84.1 |  |
| No action required | Compliance achieved | 124 | 15.9 |  |
| Prosecution referral | Enforcement action completed | 141 | 68.8 |  |
| Prosecution referral | Closed without resolution | 64 | 31.2 |  |
| Warning letter | Compliance achieved | 434 | 62.2 |  |
| Warning letter | Closed without resolution | 139 | 19.9 |  |
| Warning letter | Enforcement action completed | 125 | 17.9 |  |

## E8. Data quality

Source: `rpt_etl_stage_counts.csv`. Full detail in `reports/data_quality_report.md`.

| Stage | Records | Description |
| --- | --- | --- |
| raw_rows | 5082 | Rows in the raw extract as received |
| rows_with_corrections | 25 | Rows with at least one whitespace/letter-case correction (kept if otherwise valid) |
| exact_duplicates_removed | 15 | Rows identical in every field to an earlier row |
| rows_validated | 5067 | Rows checked against the validation rules |
| quarantined | 67 | Rows failing at least one rule, held for investigation |
| accepted | 5000 | Valid, unique cases loaded to fact_cases |

## E9. Simulated reporting return

`outputs/tables/simulated_reporting_return.csv`: SIMULATED INTERNAL RETURN, SYNTHETIC DATA,
NOT A STATUTORY RETURN. Status "Draft - awaiting analyst review"; `reviewed_by` is left for you.
