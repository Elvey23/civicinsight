# Data quality report

> **Generated automatically by `src/export_data.py` from the actual pipeline results. Do not edit by hand.**
> All records are SYNTHETIC. The defects were injected on purpose by `src/generate_data.py` to
> demonstrate validation. They are not findings about any real system.

- Reporting period: 2025-01-01 to 2025-12-31
- Extract snapshot: 2025-12-31
- Generator seed: 20251231 (the same seed always reproduces this report exactly)

## 1. Record flow through the pipeline

| stage | records | description |
| --- | --- | --- |
| raw_rows | 5082 | Rows in the raw extract as received |
| rows_with_corrections | 25 | Rows with at least one whitespace/letter-case correction (kept if otherwise valid) |
| exact_duplicates_removed | 15 | Rows identical in every field to an earlier row |
| rows_validated | 5067 | Rows checked against the validation rules |
| quarantined | 67 | Rows failing at least one rule, held for investigation |
| accepted | 5000 | Valid, unique cases loaded to fact_cases |

## 2. Corrections applied (record kept)

Only changes that cannot alter meaning were applied: trimming whitespace and standardising
letter case to a known valid value. Each change is logged in `dq_corrections`.

| field | correction | values_corrected |
| --- | --- | --- |
| case_status | standardised letter case | 5 |
| priority | standardised letter case | 5 |
| service_category | trimmed whitespace and standardised letter case | 5 |
| ward_code | standardised letter case | 5 |
| ward_code | trimmed whitespace | 5 |

## 3. Validation rules and quarantine

A record failing any rule is quarantined, not deleted or guessed. Its primary reason is the
failed rule with the lowest ID. A record can fail more than one rule.

| rule_id | rule_name | records_failing_rule | records_with_rule_as_primary_reason |
| --- | --- | --- | --- |
| DQ01 | missing_mandatory_value | 12 | 12 |
| DQ02 | conflicting_duplicate_id | 10 | 10 |
| DQ03 | invalid_date | 6 | 6 |
| DQ04 | invalid_service_category | 3 | 3 |
| DQ05 | invalid_case_type | 3 | 3 |
| DQ06 | invalid_ward_code | 8 | 8 |
| DQ07 | invalid_category_value | 0 | 0 |
| DQ08 | invalid_target_days | 4 | 4 |
| DQ09 | closure_before_receipt | 8 | 8 |
| DQ10 | status_closure_inconsistent | 9 | 9 |
| DQ11 | date_outside_extract | 4 | 4 |
| DQ12 | invalid_case_id_format | 0 | 0 |
| DQ13 | target_not_in_catalogue | 0 | 0 |

## 4. Completeness of mandatory fields (raw extract, before cleaning)

`completeness_pct = populated values / total rows x 100`. `closed_date` is excluded because it is
only required for closed cases (rule DQ10 checks that).

| field | populated | total_rows | completeness_pct |
| --- | --- | --- | --- |
| case_id | 5082 | 5082 | 100.0 |
| received_date | 5080 | 5082 | 99.96 |
| service_category | 5080 | 5082 | 99.96 |
| case_type | 5080 | 5082 | 99.96 |
| ward_code | 5081 | 5082 | 99.98 |
| priority | 5081 | 5082 | 99.98 |
| case_status | 5081 | 5082 | 99.98 |
| intervention_type | 5081 | 5082 | 99.98 |
| outcome | 5081 | 5082 | 99.98 |
| target_days | 5081 | 5082 | 99.98 |
| ALL MANDATORY FIELDS | 50808 | 50820 | 99.98 |

## 5. Source reconciliation

| check_name | expected | actual | status |
| --- | --- | --- | --- |
| Raw rows = accepted + quarantined + duplicates removed | 5082 | 5082 | PASS |
| Accepted rows match pipeline stage count | 5000 | 5000 | PASS |
| Quarantined rows match pipeline stage count | 67 | 67 | PASS |
| Every accepted case_id is unique | 5000 | 5000 | PASS |
| Closing backlog: opening + received - resolved = cases open at period end | 241 | 241 | PASS |
| Sum of ward received = total received | 5000 | 5000 | PASS |
| Sum of service received = total received | 5000 | 5000 | PASS |
| Cases with no matching ward (orphans) = 0 | 0 | 0 | PASS |
| Every raw row is accounted for exactly once | 5082 | 5082 | PASS |

## 6. Limitations

- The defect types and their frequencies are configured in `config/settings.json`. Real extracts
  would contain different, less predictable problems.
- Exact duplicates were removed automatically because they are identical in every field.
  Records that share a `case_id` but differ in content were quarantined, because the correct
  version cannot be determined from the data alone.
- Quarantined records would normally go back to the source system owner for correction. That
  is simulated here, not performed.
