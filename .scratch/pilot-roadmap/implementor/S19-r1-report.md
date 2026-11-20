# S19 round 1 implementation report

Contract: `.scratch/pilot-roadmap/contracts/S19-contract.md` (13 ACs, rows R1–R91). Constraints: `.scratch/pilot-roadmap/reviews/S19-constraints.md` (31). Base `b1f744d27dc1ad14905acaeede913fd83a0e022c`. Implementation head `94e2ad94f7f4268d241c3dcf62acaeb93c4efa47`.

**W02 is open.** No product path selects a live-page method version: no configuration key, environment variable, CLI flag, HTTP parameter or form field does. Every owner construction under `src/` omits `method_version`. No live provider call was made. Source I/O was simulated HTTPS and model I/O was the counted local simulation. No live alert, live readiness or product enablement is claimed.

## Commits

| SHA | Subject |
|---|---|
| 3d59366 | test(S19): failing tests for live window projections, sample rule and live-page methods |
| 178323e | test(S19): advance the trusted clock past the shared source cooldown and fix fixture times |
| 1277770 | feat(S19): project live receipt saturation and receipt time; add the shared live-page sample rule |
| 96c128e | feat(S19): add distinct-post-volume-live-page-v1 behind a trusted constructor argument |
| 4c71848 | feat(S19): add bounded-quality-controversy-live-page-v1 behind a trusted constructor argument |
| 94e2ad9 | docs(S19): document receipt projections, the sample rule and the unenabled live-page versions; draft the W02 amendment |

At `3d59366` the new modules fail at collection (`ImportError: cannot import name 'live_page_sample'`; run `implementor-20261120093942-4386`). The commit after `94e2ad9` adds this report and the neutral summary.

## Files

- **Product:**
  - `src/smi_monitoring/recent/sample.py` (new)
  - `recent/store.py`
  - `recent/__init__.py`
  - `alerts/store.py`
  - `semantic/method.py`
  - `semantic/store.py`
- **Docs:**
  - `docs/monitoring.md`
  - `docs/costs.md`
  - `implementation-roadmap/decisions/002-x-metric-measurement-time.md`
  - the `recent`, `alerts` and `semantic` AGENTS.md files; CLAUDE.md symlinks unchanged
- **Tests (new files only):**
  - `tests/live_x_support.py`
  - `tests/test_s19_live_windows.py`
  - `tests/test_s19_live_volume.py`
  - `tests/test_s19_live_semantic.py`
  - `tests/test_s19_regression_docs.py`

No test, helper or fixture file that exists at the base under `tests/` was edited. `tools/`, `conftest.py`, CI and agent configuration are unchanged.

## Per-AC evidence (test names)

- **AC1 — saturation projection:**
  - `test_r46_r47_live_window_projects_stored_receipt_without_capture_time`
  - `test_r48_offline_windows_report_all_three_projections_unrecorded`
  - `test_r21_r79_non_boolean_pagination_is_unrecorded_and_incomplete` (7 values)
  - `test_r80_null_next_token_is_not_saturation`
  - `test_r41_window_reads_gain_only_the_three_projection_keys`
  - `test_r84_v1_on_saturated_live_window_never_lists_saturation` (nested field)
- **AC2 — receipt-time projection:**
  - `test_r46_r47_…`
  - `test_r48_…`
  - `test_r16_r17_r78_out_of_range_or_wrong_type_bounds_are_unrecorded` (11 values)
  - `test_r78_bounds_from_zero_to_twenty_inclusive_are_kept` (6 values)
  - `test_r78_builder_elapsed_boundaries_come_from_the_real_route`
  - `test_r22_r79_receipt_time_is_normalized_or_unrecorded` (13 values)
  - `test_r20_legacy_live_window_without_receipt_is_never_assigned_a_time`
  - `test_projection_route_must_be_the_live_route`
  - Doc sentences: `test_r26_r27_r28_r32_r72_r73_monitoring_doc_states_the_installed_contract`, plus review reading.
- **AC3 — no capture time, no schema change:**
  - `test_r3_r45_reads_write_nothing_and_schema_is_unchanged`
  - `test_r46_r47_…`
  - `test_r20_…`
- **AC4 — sample rule:**
  - `test_r23_empty_unsaturated_page_is_a_complete_sample`
  - `test_r4_records_outside_the_window_are_not_members_and_keep_the_class`
  - `test_r67_records_without_the_literal_query_are_not_members_and_keep_the_class`
  - `test_r77_publication_window_is_half_open`
  - `test_r3_r76_record_limit_needs_strictly_more_members_than_the_cap`
  - `test_r49_withdrawal_before_save_is_counted_and_incomplete`
  - `test_r89_r82_withdrawal_after_save_keeps_the_stored_class`
  - `test_r50_unassessable_records_make_the_page_incomplete`
  - `test_r51_withheld_records_make_the_page_incomplete`
  - `test_r75_saturated_page_with_a_withheld_record_is_incomplete`
  - `test_ac4_each_acquisition_condition_is_required` (6 cases)
  - `test_ac4_each_coverage_condition_is_required` (8 cases)
  - `test_ac4_class_ignores_read_time_permission_changes`
- **AC5 — live-page volume, unsaturated:**
  - `test_r6_r88_complete_live_pairs_use_the_installed_threshold_rule` (5 cases)
  - `test_r88_empty_complete_baseline_is_below_minimum`
  - `test_r7_offline_pair_matches_v1_with_exact_bound_and_synthetic_wording`
  - `test_offline_incomplete_pair_under_live_version_equals_v1` (2 cases)
  - `test_r2_live_detection_over_offline_baseline_is_incomparable`
  - `test_r36_r37_r38_volume_notification_strings`
  - `test_r68_real_poll_path_for_complete_and_saturated_samples`
- **AC6 — v1 unchanged:**
  - `test_r1_v1_owner_keeps_live_windows_not_assessable`
  - `test_r84_…`
  - `test_r38_v1_notification_message_is_unchanged`
  - `test_r43_r44_v1_method_literal_retries_and_cross_version_request_conflict`
  - `test_r42_r43_v1_model_input_keys_and_method_literal`
  - `test_r59_r84_v1_owner_makes_no_call_for_any_live_window`
  - `test_r85_*` (both owners)
  - The full existing suite passes unmodified.
- **AC7 — saturated volume:**
  - `test_r5_r52_r53_saturated_detection_crosses_only_as_a_lower_bound` (4 cases, with the metamorphic check)
  - `test_r9_r74_r87_saturated_baseline_is_rejected_before_the_minimum_check` (4 cases)
  - `test_r10_exact_low_baseline_under_saturated_detection`
  - `test_r54_missing_baseline_with_saturated_detection`
  - `test_r81_saturated_window_without_members`
  - `test_r75_incomplete_saturated_detection_lists_only_collection_incomplete`
  - `test_r3_truncated_live_window_is_collection_incomplete`
  - `test_r82_r89_withdrawal_after_save_gives_source_support_unavailable`
  - `test_r13_changed_query_revision_is_incomparable`
  - `test_r36_r37_r38_…`
  - `test_r86_installed_views_render_a_live_page_assessment`
- **AC8 — live-page controversy:**
  - `test_r55_r56_complete_live_window_is_assessed` (5 cases)
  - `test_r57_r66_saturated_crossing_is_a_lower_bound_signal` (3 cases)
  - `test_r58_r71_saturated_non_crossing_is_not_assessable_and_retains_judgments` (4 cases)
  - `test_r55_r66_unsaturated_live_and_v1_messages_are_unchanged`
  - `test_r60_r75_incomplete_live_window_is_a_no_call_assessment`
  - `test_r23_r81_windows_without_members_make_no_call`
  - `test_r82_r89_withdrawn_member_after_save_has_source_support_precedence`
  - `test_r25_route_maximum_page_has_no_capture_limit`
  - `test_r12_r83_failure_outcomes_keep_installed_status_and_reason` (saturated and complete)
  - `test_r70_offline_windows_under_live_version_use_v1_eligibility`
  - `test_live_version_model_input_has_the_same_keys`
  - `test_r33_semantic_consumers_show_collection_saturated` (semantic view and quality packet)
- **AC9 — selection and pinning:**
  - `test_r14_r18_r91_unsupported_volume_versions_raise_in_the_constructor` (13 values)
  - `test_r91_unsupported_controversy_versions_raise_in_the_constructor` (12 values)
  - `test_r91_omitted_and_exact_versions_construct_without_a_connection`
  - `test_r91_semantic_default_and_exact_versions_open_no_connection`
  - `test_r11_live_owner_without_threshold_is_unconfigured`
  - `test_r43_r44_…`
  - `test_r34_r44_cost_operation_records_version_and_requests_conflict_across_versions`
  - `test_r85_v1_owner_reads_live_rows_by_their_stored_version` (volume and semantic)
  - `test_r39_r90_unknown_stored_version_reads_with_fallback_and_writes_nothing`
  - `test_r39_non_string_stored_version_reads_without_exception` (3 cases)
  - `test_r40_r90_unknown_stored_version_uses_fallback_and_clears_nothing`
  - `test_r69_no_source_construction_passes_method_version` (AST scan of `src/`)
  - `test_r69_review_application_constructs_v1_owners_and_rejects_method_version_fields`
  - `test_r86_…`
  - `test_r15_r19_no_cli_flag_or_path_input_selects_a_method_version`
- **AC10 — builder:**
  - `test_r61_builder_receipt_matches_run_due_except_operation_id` (unsaturated and saturated)
  - `test_r8_builder_rejects_more_than_one_page_of_records`
  - `test_r68_…`
  - The builder is used throughout.
- **AC11 — one page per window:**
  - `test_r47_r62_saturated_poll_sends_one_request_and_never_keeps_the_token`
  - `test_r62_token_is_absent_from_volume_assessment_rows_and_reads`
  - `test_r62_token_is_absent_from_semantic_rows_and_reads`
- **AC12 — regression:**
  - `test_r63_misaligned_window_end_is_refused`
  - `test_r64_topic_edit_requires_explicit_reactivation_and_keeps_revision`
  - `test_r65_uncertain_response_is_never_redispatched`
  - The full existing suite (below).
- **AC13 — documentation:**
  - `test_r26_r27_r28_r32_r72_r73_monitoring_doc_states_the_installed_contract`
  - `test_r30_decision_file_holds_the_draft_and_keeps_its_status`
  - `test_r31_adr_0019_and_0023_are_unchanged`
  - `test_r29_module_instructions_name_the_new_interfaces`
  - The `tools/check_docs.py` stage passed.

Each of R1–R91 has at least one named test above. R19 and R24 are fact checks (no path input is added; JSON keeps one value per key).

## Verification

- **Product recorder:** `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base b1f744d27dc1ad14905acaeede913fd83a0e022c --label S19-r1`
  - Record: `.scratch/pilot-roadmap/harness/check-records/94e2ad94f7f4-1795135655156173000-43e9a5ee64f5475d84e61f3301e00fc9.json` (control checkout). It has `valid: true`, `source_unchanged: true` and `exit_code: 1` (`check_record: CHECK_FAILED`); the wrapper also exited 1.
  - The only diagnostics are three `PROTECTED_CHANGE` lines, one for each of `src/smi_monitoring/{alerts,recent,semantic}/AGENTS.md`. These are the expected protected-path changes for sign-off at close.
  - The guard stops `tools/check.py` there, so the record's Python and Node stages are `not_run`.
- **Full Python suite through the managed wrapper:** `dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`
  - Run `implementor-20261120094805-15398`, source `94e2ad9`: **3307 passed in 3113.10 s**, child exit code 0 (`result.json`).
  - The local shell that started it reported -1 only because the session ended before the wrapper returned.
- **Lint and docs:** `ruff check src tests tools` and `tools/check_docs.py` passed. The `check.py --static` guard stage printed the same three `PROTECTED_CHANGE` lines.
- **Focused run:** the new modules plus the existing recent, live, quantitative, semantic, investigation and promotion suites gave 330 passed (run `implementor-20261120094344-12788`).

## Known limits

- **No test stage in the record.** The check record contains no test stage until the three AGENTS.md changes are approved. The full suite evidence comes from the direct managed pytest run above, not from `tools/check.py`. The Node stage was not run; S19 changes no JavaScript.
- **No product live alert.** W02 is open. The live-page versions are reachable only by trusted construction in tests, so no live alert can fire in the product.
- **HTML labels.** HTML views are unchanged. They show live-page limitations and the pinned method JSON (R86), but no lower-bound label; that belongs to S20.
- **Review reading needed.** The writing rule for the changed doc sentences, and the AC2 negatives about those sentences, need review reading. The automated doc test checks facts and the absence of "no earlier than".
- **Test clock.** Tests on the real `run_due` path move the trusted test clock 3 seconds for each poll, because of the installed shared 2-second source cooldown.
- **Process skill.** The request named `/poteto-mode`. It is not an available skill in this session, so the work followed the request and repository rules directly.
