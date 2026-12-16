# Codex review: findings and resolutions

Independent review by Codex on 16 Dec 2026, using `docs/CODEX_REVIEW_HANDOVER.md`. It found 0
critical, 5 major and 6 minor issues. Its verdict: core Python/SQL **conditional pass**, release
readiness **partial**. Codex ran 122 tests at the time, with 160/160 Python–SQL matches.

All 11 findings were fixed by Claude Code on 16–17 Dec 2026, each with a test that fails
without the fix. Afterwards the suite showed 140 passed, 0 failed. CX-05 and CX-08 are DAX
documentation only, and they stay **unverified** until Power BI is available.

| ID | Severity | Finding | Fix | Verification |
| --- | --- | --- | --- | --- |
| CX-01 | Major | SQLite accepted NULL IDs, invalid dates, mismatched date keys, non-integer targets and reversed derived values | `fact_cases` is now `STRICT`. It checks the ID format, uses `IS date()` checks (a NULL result can no longer pass), checks that date keys match their dates, and checks that `resolution_days` and `within_target` match the dates and target | 8 new rejection cases in `test_database_rejects_invalid_rows` |
| CX-02 | Major | Validation accepted a malformed `case_id` and a positive but wrong target | New rules **DQ12** `invalid_case_id_format` and **DQ13** `target_not_in_catalogue` | `test_malformed_ids_and_wrong_catalogue_targets_are_quarantined` (with a valid control) |
| CX-03 | Major | The manifest named the wrong row of 7 of the 15 duplicate pairs | The generator labels whichever copy comes second as the duplicate. The raw extract is byte-identical, and only the manifest changed | `test_exact_duplicates_removed_match_manifest` compares `source_row` and `case_id` |
| CX-04 | Major | Return line CI-08 defaulted to "reconciled", and the completeness percentage itself was never compared | The reconciliation now compares populated, total and percentage for every field (182 comparisons, was 160). A missing entry counts as not reconciled | Tampered-percentage and missing-entry tests in `test_metrics.py` |
| CX-05 | Major | DAX: a count with no rows returns blank, so a true 0% could show as blank | `COALESCE(…, 0)` on the count measures; `DIVIDE` still gives blank when the denominator is 0 | Pending Power BI: Environmental Crime, 19 Aug 2025 (4 resolved, 0 within target) must show 0% |
| CX-06 | Minor | A `--seed` override wasn't recorded in the quality report | `run()` sets the seed once and passes it to both the generator and the reports | `test_seed_override_is_recorded_in_the_report` |
| CX-07 | Minor | Python's `strip()` and SQLite's `TRIM()` treated tabs and line breaks differently | One policy, set in `src/config.WHITESPACE` (space, tab, LF, CR), used by cleaning, Python completeness and SQL `TRIM(x, chars)` | `test_python_and_sql_agree_on_whitespace_only_values` |
| CX-08 | Minor | DAX roll-forward was wrong for non-continuous selections (189 instead of 188) | `[Is Continuous Period]` guard; Backlog Check says "Select a continuous period" | Pending Power BI: Jan–Mar as a range vs Jan + Mar only |
| CX-09 | Minor | Evidence pack said interventions were not randomly assigned | E7 now says interventions and outcomes come from configured probabilities, and keeps the warning against reading them as causes | `test_intervention_section_describes_the_simulation_accurately` |
| CX-10 | Minor (enhancement) | A duplicated boundary feature would be hidden by a set | Feature count and code uniqueness are checked before the set comparison | `test_duplicated_boundary_feature_is_rejected` |
| CX-11 | Minor | The return would raise an error if mean or median resolution was unavailable | Unavailable values stay blank | `test_return_shows_blank_resolution_times_when_nothing_resolved` |

Effect on the published figures: none. The data still gives 5,000 accepted, 67 quarantined
and 15 duplicates removed, and the KPIs are unchanged. The rule catalogue now lists 13 rules,
and the two new rules have no failures in the main dataset.
