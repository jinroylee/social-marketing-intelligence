# S24-r1 implementor report: provisional semantic shift with a baseline

## Identity

- Writer: `implementor2`.
- Worktree: `/Users/makinarocks/smi-b`.
- Branch: `integration/pilot-roadmap-b`.
- Ticket base: `b552ca933045fb33e94901b95754d109acc3104d` (branch `integration/m1`; S19 to S23, S26, S27, S30 and S22).
- Code head: `b34af4d7b002` (`b34af4d7`). The report and the summary come after this head.
- Python: 3.13.9 (uv locked). The worktree was not pushed and was not merged.
- Tickets: S24-r1, S24-r1b (S24-D4), S24-r1c (S24-D5), S24-r1d (S24-D6).

## Commits

The branch has 31 commits after the base. Each phase puts the failing test commit before its product commit. The commit "fails at its own commit" in the list means that the test fails until the next product commit.

### Phase 1: AC17 base record, shared controversy rules, pure package

- `dd89bbb2` test: records the installed M1, M2 and inbox answers at the base (AC17, E86).
- `133f5057` refactor: makes the window, readiness and refusal rules of the controversy owner shared public functions.
- `9b376d8b` test: pure tests of the shift definition, summary, decision, request and validator (fails at its own commit).
- `958a4506` feat: pure `codes`, `method` and `validator` modules of `semantic/shift/`.

### Phase 2: the owner `SemanticShift`

- `1d57d1d3` test: owner tests of the assessment, the model outcomes, the reads and the history points (fails at its own commit).
- `a1a6aad2` feat: `SemanticShift` with its three tables, the model call, the reads and the history points.
- `033a5564` test: the newer pair of E139a gets a newer recorded time (a test-order defect; no product change).

### Phase 3: configuration, M1, MR10, inbox, shell, context owner, M2

- `c2257a46` test: configuration, MC8 and the M1 reads, inbox, history series, context owner and M2 (fails at its own commit). It holds T1, T2 (route parts), T3, T7 and T16.
- `e65163f8` feat: wires the owner into configuration, M1, MR10, the inbox, the shell and M2.

### S24-D4: MR1 methods pins

- `d9cea9e0` test: the two MR1 `methods` pins gain `semantic_shift` (T18, T19).

### Phase 4: the client

- `90ded7b5` test: the M1 form checker gains `assessSemanticShift` and S-M1 to S-M5; the M2 checker gains the profile `semantic_shift` and S-M6 (T12, T13).
- `2746819d` feat: the M1 form reducer offers `assessSemanticShift`; the M2 key grammar accepts `alert:semantic_shift`.
- `0f1a6b80` test: the recorded M1 answers gain the shift envelopes of MR1, MR2, MR7, MR8 and MC8 (T11).
- `8a9b9497` test: the profile and S-M6 tests move to the new file `tests/client/investigation-form-shift.test.mjs`. `tests/client/investigation-form-check.test.mjs` returns to its base text.
- `eff93c39` test: the shift screen tests, the recorded MR8, MR10 and IR1 answers, and the code maps (T4, T8).
- `52c29ad3` test: corrections of the new screen test (the recorded not-found error, the E1 window row of the chart, the key count 60).
- `710abeb9` test: a topic with no definition shows no shift panel. S24-D5 replaced this rule in phase 5.
- `586f7073` feat: the shift screen of M1 and M2.

### Phase 5: S24-D5 panel rule, documents, AGENTS files, S24-D6

- `e0492fa3` test: with no definition the topic view shows the shift panel with only the configuration text (T20; fails at its own commit).
- `11835b4a` feat: with no definition the shift panel shows only the configuration text.
- `e1252775` test: the documents state the installed shift method; the count pins name the S24 set (T2 document parts, T5, T9, T10, T14, T15, T17, S24-D3).
- `15f5dd75` docs: monitoring, M1 and M2, ERD, costs, evaluation, ADR 0029, checklist and trace.
- `c0bb33c0` docs: the shift guidance and the changed AGENTS files.
- `e05a6a3b` test: the S22 pins take the S24 paragraph of `src/smi_monitoring/semantic/AGENTS.md` and the shift insertion of `docs/development.md` (T21, T22). It also changes `test_e101_the_development_guide_keeps_the_fixture_route_sentence` in the new file `tests/test_s24_docs.py`: the strict `git diff` check becomes the fixture-route sentence (once) plus the S24-D6 insertion.
- `fa31e7c7` docs: the semantic AGENTS file names the shift sibling; the development guide lists the `semantic_shift` table.

### Phase 6: coverage pass

- `ffe55429` test: the new file `tests/test_s24_coverage.py` (E32, E87, E114, E132, E145, E154, gate lesson 1).
- `b3b6ca4c` test: owner tests pin exact lengths and the missing row parts (E21, E30, E37, E91, E125, E134, E140, E142, E143).
- `a116fc90` test: route and application tests add the limits, damage, statement and fixture rows (E52, E55, E63, E64, E71, E85, E92, E100, E129, E142).
- `b209e47f` test: the document tests check each AC16 statement, the every/never/both sentences and the touched sections (E101, E102, E103, E106, E133).
- `150be487` test: the client tests add old responses, focus, stored reasons and the other shift texts (E62, E111, E117, gate lesson 5).
- `abee71cc` docs: `src/smi_monitoring/semantic/shift/AGENTS.md` names `model_ready` as a property (it said `model_ready()`).

Phase 6 found no product defect. It has no feat commit.

### After the full run

- `b34af4d7` test: the S12 route set of `tests/test_decisions_commands.py` gains MC8 (S24-D3 M1 route count pin; S23-D7 made the same edit for MC7 in `32efa64f`). The full run found this pin.

## Files

`git diff --stat b552ca93 HEAD`: 100 files, 15037 insertions, 410 deletions.

### Product files added

- `src/smi_monitoring/semantic/shift/__init__.py`, `codes.py`, `method.py`, `validator.py`, `store.py`, `schema.sql`.

### Product files changed

- `src/smi_monitoring/semantic/method.py` (`window_limitations`; `eligible` calls it).
- `src/smi_monitoring/semantic/store.py` (`model_refusal`, `refusal_status`; `SemanticAlerts` calls them).
- `src/smi_monitoring/semantic/codes.py` (`SHIFT_METHOD_VERSION`, `SHIFT_LIVE_PAGE_VERSION`).
- `src/smi_monitoring/store.py` (the monitoring migration calls `SemanticShift(...).migrate()`).
- `src/smi_monitoring/context/store.py`, `src/smi_monitoring/context/schema.sql` (alert kind `semantic_shift`; the CHECK replacement is idempotent).
- `src/smi_review/configuration/settings.py`, `src/smi_review/configuration/composition.py` (`[monitoring.semantic_shift]`).
- `src/smi_review/app.py`, `src/smi_review/monitoring_reads.py`, `src/smi_review/investigation_reads.py`, `src/smi_review/inbox_views.py`.
- Client: `src/smi_review/static/client/monitoring.mjs`, `monitoring-display.mjs`, `monitoring-form.mjs`, `investigation-form.mjs`, `investigation.mjs`, `monitoring-history-view.mjs`, `catalogs.mjs`.

### New test files

- Python: `tests/s24_support.py`, `tests/test_s24_app.py`, `tests/test_s24_client_values.py`, `tests/test_s24_configuration.py`, `tests/test_s24_coverage.py`, `tests/test_s24_docs.py`, `tests/test_s24_eligibility.py`, `tests/test_s24_execution.py`, `tests/test_s24_investigations.py`, `tests/test_s24_m1_routes.py`, `tests/test_s24_method.py`, `tests/test_s24_reads.py`, `tests/test_s24_results.py`, `tests/test_s24_runtime.py`, `tests/test_s24_validator.py`.
- Node: `tests/client/monitoring-shift.test.mjs`, `tests/client/monitoring-shift-values.mjs`, `tests/client/investigation-form-shift.test.mjs`.

### Changed existing test files

25 files. The section "Existing-test edits" lists each hunk.

### Documents

- New: `docs/adr/0029-jointly-coded-semantic-shift.md`.
- Changed: `GLOSSARY.md`, `docs/README.md`, `docs/adr/0004-lightweight-monitoring-evidence.md`, `docs/adr/0020-bounded-semantic-positions-full-input-policy.md`, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/evaluation.md`, `docs/functional-requirements.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/roadmap.md`, `docs/source-integrations.md`, `docs/user-guide.md`.
- Roadmap: `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, `implementation-roadmap/source/plan_source.json`, `implementation-roadmap/source/gap-analysis.md.tmpl`, `implementation-roadmap/gap-analysis.md`, `implementation-roadmap/traceability.json`, `implementation-roadmap/traceability.md`.
- AGENTS: new pair `src/smi_monitoring/semantic/shift/AGENTS.md` and `CLAUDE.md` (relative symlink). Changed: `src/smi_monitoring/AGENTS.md`, `src/smi_monitoring/context/AGENTS.md`, `src/smi_monitoring/history/AGENTS.md`, `src/smi_monitoring/semantic/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.

### Scratch files

- `.scratch/pilot-roadmap/implementor/S24-record.py` (the AC17 record and compare script).
- `.scratch/pilot-roadmap/implementor/S24-record-base.json` (the record at the base).

## Per-AC evidence

Source: the phase 6 coverage map (`/private/tmp/claude-501/s/852982993132/scratchpad/s24/coverage-map.md`). Node test titles are cut at 80 characters in the map.

- Contract rows with a test: 152 of 155.
- Process rows (3), each with its reason:
  - E86: the AC17 compare with `.scratch/pilot-roadmap/implementor/S24-record.py`. The result is in the section "AC17 compare".
  - E99: the meta rule for list walks. Each walk of judgments, inputs or points in the new S24 test files asserts its exact length.
  - E107: the static guard `tools/check_test_integrity.py` of `tools/check.py`. The result is in the section "Record".
- AC clauses with a test: 18 of 18.
- Clause lines (IMPLEM-017): each status (succeeded, not_assessable, blocked, failed, invalid, stale, transport_uncertain, in_progress), each route (MR1, MR2, MR7, MR8, MR10, MC8, IR1, IR2, IC1, `/inbox`), each view (topic, list, detail, alert, chart), each read (assessment, page, points, newest_for_windows, notifications, read_alert) and each call kind (pair, snapshot, duplicate replay, refusal) has two or more tests.

### AC1

- Rows (6): E67, E68, E69, E129, E149, E154.
- Tests that name AC1 or one of its rows: 35. The coverage map names these first:
  - `test_s24_app.py::test_ac1_ac10_review_app_passes_its_shift_owner`
  - `test_s24_app.py::test_e129_a_a_review_app_with_the_fixture_transport_gives_transport_uncertain_for_both_semantic_methods`
  - `test_s24_app.py::test_e129_b_the_composed_simulated_pilot_has_no_model_route`
  - `test_s24_app.py::test_e149_a_definition_with_the_model_off_keeps_the_series_and_refuses_mc8`
  - `test_s24_configuration.py::test_ac1_compose_passes_the_definition_to_review_app`
  - `test_s24_configuration.py::test_ac1_review_app_gives_the_shift_owner_the_model_of_the_controversy_owner`
  - `test_s24_configuration.py::test_ac1_review_app_imports_no_configuration_parser`
  - `test_s24_configuration.py::test_ac1_the_effective_configuration_has_the_key_only_with_the_table`
  - `test_s24_configuration.py::test_ac1_the_table_enters_the_digest_with_its_fields`
  - `test_s24_configuration.py::test_ac1_the_table_loads_definition_d`
  - `test_s24_configuration.py::test_ac1_without_the_table_the_owner_is_unconfigured`
  - `test_s24_configuration.py::test_e67_a_bool_or_other_type_names_the_key`

### AC2

- Rows (3): E56, E57, E58.
- Tests that name AC2 or one of its rows: 14. The coverage map names these first:
  - `test_s24_app.py::test_e58_reads_pages_and_the_inbox_make_no_call_and_no_operation`
  - `test_s24_configuration.py::test_e57_the_runtime_has_no_shift_component_or_owner`
  - `test_s24_m1_routes.py::test_e56_a_reader_gets_the_operator_reason`
  - `test_s24_reads.py::test_e113_each_refusal_keeps_every_table`
  - `test_s24_reads.py::test_e51_request_conflicts`
  - `test_s24_reads.py::test_e52_a_new_request_for_a_saved_pair_runs_after_the_model_is_gone`
  - `test_s24_reads.py::test_e52_a_repeated_request_returns_the_saved_assessment`
  - `test_s24_reads.py::test_e55_the_assessment_limit`
  - `test_s24_reads.py::test_e55_the_request_limit`
  - `test_s24_reads.py::test_e55_the_rows_of_the_controversy_owner_do_not_count`
  - `test_s24_reads.py::test_e56_only_an_operator_assesses`
  - `test_s24_reads.py::test_e57_the_runtime_components_are_the_base_components`

### AC3

- Rows (14): E50, E51, E52, E54, E55, E66, E72, E77, E113, E124, E130, E131, E134, E146.
- Tests that name AC3 or one of its rows: 41. The coverage map names these first:
  - `test_s24_app.py::test_e77_the_application_without_the_shift_tables`
  - `test_s24_eligibility.py::test_e130_readiness_comes_before_the_limitations`
  - `test_s24_eligibility.py::test_e134_a_long_query_is_a_string_and_incomparable`
  - `test_s24_eligibility.py::test_e134_a_query_that_is_not_a_string`
  - `test_s24_eligibility.py::test_e134_damaged_window_values`
  - `test_s24_eligibility.py::test_e134_the_controversy_owner_keeps_its_rule`
  - `test_s24_eligibility.py::test_e134_variant_the_controversy_owner_keeps_its_installed_rule_for_each_damaged_value`
  - `test_s24_execution.py::test_e131_requests_during_the_call_are_duplicates_in_progress`
  - `test_s24_execution.py::test_e50_two_concurrent_requests_make_one_assessment`
  - `test_s24_investigations.py::test_e134_a_damaged_window_value_refuses_ic1`
  - `test_s24_investigations.py::test_e134_variant_the_context_owner_uses_the_shift_rule_only_for_this_kind`
  - `test_s24_investigations.py::test_e77_ir1_without_the_shift_tables_is_404_and_creates_no_table`

### AC4

- Rows (18): E14, E15, E16, E17, E18, E19, E20, E21, E22, E23, E24, E87, E91, E133, E135, E138, E150, E151.
- Tests that name AC4 or one of its rows: 32. The coverage map names these first:
  - `monitoring-form.test.mjs::"AC15, E87: the default profile explores each order of events to depth 8 with no "`
  - `test_s24_app.py::test_e83_the_points_of_e11_e8_and_e14`
  - `test_s24_coverage.py::test_e87_the_installed_controversy_tests_have_no_change_since_the_base`
  - `test_s24_docs.py::test_e133_each_changed_guidance_names_s24`
  - `test_s24_docs.py::test_e133_the_shift_guidance_states_the_exact_string_rule`
  - `test_s24_eligibility.py::test_e133_posts_are_exact_native_id_strings`
  - `test_s24_eligibility.py::test_e135_exact_comparison_of_each_field`
  - `test_s24_eligibility.py::test_e138_each_denied_purpose_revoked_or_expired_policy`
  - `test_s24_eligibility.py::test_e14_a_snapshot_with_a_result_limitation_stays_a_snapshot`
  - `test_s24_eligibility.py::test_e14_no_baseline_is_a_snapshot_with_one_call`
  - `test_s24_eligibility.py::test_e150_an_incomplete_live_window_is_not_saturated`
  - `test_s24_eligibility.py::test_e151_the_controversy_and_shift_owners_share_readiness_and_window_rules`

### AC5

- Rows (27): E25, E34, E36, E37, E38, E40, E41, E42, E43, E44, E45, E46, E47, E48, E49, E111, E119, E125, E126, E127, E128, E129, E131, E132, E145, E147, E151.
- Tests that name AC5 or one of its rows: 55. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E111: each stored reason of CONTROVERSY_REASONS shows its text in the detail and"`
  - `test_s24_app.py::test_e129_a_a_review_app_with_the_fixture_transport_gives_transport_uncertain_for_both_semantic_methods`
  - `test_s24_app.py::test_e129_b_the_composed_simulated_pilot_has_no_model_route`
  - `test_s24_coverage.py::test_e132_a_claim_in_progress_counts_for_the_assessment_limit`
  - `test_s24_coverage.py::test_e145_the_policy_expires_during_the_call_with_the_process_clock_beside_the_database_clock`
  - `test_s24_docs.py::test_e126_the_costs_document_states_the_route_bound`
  - `test_s24_eligibility.py::test_e151_the_controversy_and_shift_owners_share_readiness_and_window_rules`
  - `test_s24_execution.py::test_e119b_a_deep_response_envelope_is_transport_uncertain`
  - `test_s24_execution.py::test_e125_hostile_texts_reach_the_model_unchanged_and_are_not_stored`
  - `test_s24_execution.py::test_e126a_a_request_above_the_route_bound_is_blocked_without_an_operation`
  - `test_s24_execution.py::test_e126b_a_response_above_the_route_bound_is_a_meter_failure`
  - `test_s24_execution.py::test_e126cd_the_same_answer_under_a_larger_response_bound`

### AC6

- Rows (20): E26, E27, E28, E29, E30, E31, E32, E33, E34, E35, E37, E39, E93, E119, E120, E121, E122, E123, E125, E136.
- Tests that name AC6 or one of its rows: 44. The coverage map names these first:
  - `test_s24_coverage.py::test_e32_a_negative_code_on_the_empty_text_is_coding_span_invalid_through_assess`
  - `test_s24_coverage.py::test_e32_blank_emoji_only_and_empty_texts_coded_unresolved_pass_through_assess`
  - `test_s24_eligibility.py::test_e136_the_baseline_check_of_result_limitations`
  - `test_s24_eligibility.py::test_e136_the_baseline_check_of_saturated_windows`
  - `test_s24_execution.py::test_e119b_a_deep_response_envelope_is_transport_uncertain`
  - `test_s24_execution.py::test_e125_hostile_texts_reach_the_model_unchanged_and_are_not_stored`
  - `test_s24_execution.py::test_e26_two_captures_of_one_post_count_one_time_and_must_agree`
  - `test_s24_execution.py::test_e27_an_id_of_another_window`
  - `test_s24_execution.py::test_e27_e28_membership_failures`
  - `test_s24_execution.py::test_e29_a_span_of_301_code_points`
  - `test_s24_execution.py::test_e29_e33_e35_judgment_failures`
  - `test_s24_execution.py::test_e30_spans_count_code_points`

### AC7

- Rows (23): E1, E2, E3, E4, E5, E6, E7, E8, E9, E10, E11, E12, E13, E14, E26, E54, E99, E108, E115, E123, E124, E136, E137.
- Tests that name AC7 or one of its rows: 69. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E117: each language count and each judgment language of the detail views of E1 a"`
  - `test_s24_app.py::test_e108_the_coding_of_mr8_and_the_point_of_mr10_agree`
  - `test_s24_app.py::test_e114_the_sentences_of_e1_and_e5`
  - `test_s24_app.py::test_e82_the_series_after_e1`
  - `test_s24_app.py::test_e83_the_points_of_e11_e8_and_e14`
  - `test_s24_docs.py::test_e115_the_limit_names_ambiguous_and_unresolved_posts`
  - `test_s24_eligibility.py::test_e136_the_baseline_check_of_result_limitations`
  - `test_s24_eligibility.py::test_e136_the_baseline_check_of_saturated_windows`
  - `test_s24_eligibility.py::test_e14_a_snapshot_with_a_result_limitation_stays_a_snapshot`
  - `test_s24_eligibility.py::test_e14_no_baseline_is_a_snapshot_with_one_call`
  - `test_s24_execution.py::test_e26_two_captures_of_one_post_count_one_time_and_must_agree`
  - `test_s24_m1_routes.py::test_e14_a_snapshot_with_a_null_baseline`

### AC8

- Rows (11): E59, E60, E61, E63, E64, E65, E66, E134, E142, E143, E147.
- Tests that name AC8 or one of its rows: 33. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E62 (alert view and chart): after E59 the alert view and the chart show the with"`
  - `monitoring-shift.test.mjs::"E62 (old response, alert view and chart): an answer made before E59 that arrives"`
  - `monitoring-shift.test.mjs::"E62 (old response, detail): an MR8 answer made before E59 that arrives after the"`
  - `test_s24_app.py::test_e142_mr7_mr8_ir1_ir2_mr10_and_the_inbox_give_200_after_null_and_far_values`
  - `test_s24_app.py::test_e60_e139_a_withdrawn_baseline_post_withholds_the_newer_point`
  - `test_s24_eligibility.py::test_e134_a_long_query_is_a_string_and_incomparable`
  - `test_s24_eligibility.py::test_e134_a_query_that_is_not_a_string`
  - `test_s24_eligibility.py::test_e134_damaged_window_values`
  - `test_s24_eligibility.py::test_e134_the_controversy_owner_keeps_its_rule`
  - `test_s24_eligibility.py::test_e134_variant_the_controversy_owner_keeps_its_installed_rule_for_each_damaged_value`
  - `test_s24_execution.py::test_e147_policy_mutation_waits_until_semantic_shift_final_alert_commit`
  - `test_s24_investigations.py::test_e134_a_damaged_window_value_refuses_ic1`

### AC9

- Rows (9): E1, E21, E47, E59, E88, E114, E143, E144, E155.
- Tests that name AC9 or one of its rows: 32. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E117: each language count and each judgment language of the detail views of E1 a"`
  - `monitoring-shift.test.mjs::"E62 (alert view and chart): after E59 the alert view and the chart show the with"`
  - `monitoring-shift.test.mjs::"E62 (old response, alert view and chart): an answer made before E59 that arrives"`
  - `monitoring-shift.test.mjs::"E62 (old response, detail): an MR8 answer made before E59 that arrives after the"`
  - `test_s24_app.py::test_e114_the_sentences_of_e1_and_e5`
  - `test_s24_app.py::test_e142_mr7_mr8_ir1_ir2_mr10_and_the_inbox_give_200_after_null_and_far_values`
  - `test_s24_app.py::test_e144_the_inbox_sentence_of_an_alert_that_is_not_usable`
  - `test_s24_app.py::test_e82_the_series_after_e1`
  - `test_s24_app.py::test_e88_e155_the_inbox_lists_the_shift_alert_after_the_other_three`
  - `test_s24_coverage.py::test_e114_the_live_pair_gives_the_decrease_sentence_with_supplied_x_sample`
  - `test_s24_eligibility.py::test_e21_live_pair_under_the_live_page_version`
  - `test_s24_execution.py::test_e47_a_failed_alert_insert_leaves_the_claim_in_progress`

### AC10

- Rows (19): E2, E53, E55, E70, E71, E72, E73, E74, E75, E76, E92, E100, E112, E113, E116, E129, E132, E146, E149.
- Tests that name AC10 or one of its rows: 38. The coverage map names these first:
  - `test_s24_app.py::test_ac1_ac10_review_app_passes_its_shift_owner`
  - `test_s24_app.py::test_e129_a_a_review_app_with_the_fixture_transport_gives_transport_uncertain_for_both_semantic_methods`
  - `test_s24_app.py::test_e129_b_the_composed_simulated_pilot_has_no_model_route`
  - `test_s24_app.py::test_e149_a_definition_with_the_model_off_keeps_the_series_and_refuses_mc8`
  - `test_s24_coverage.py::test_e132_a_claim_in_progress_counts_for_the_assessment_limit`
  - `test_s24_execution.py::test_e53_owner_part_the_operation_request_is_the_shift_prefix_and_the_assessment_id`
  - `test_s24_m1_routes.py::test_ac10_methods_of_mr1_and_mr2`
  - `test_s24_m1_routes.py::test_ac10_no_action_without_a_definition_or_at_the_limit`
  - `test_s24_m1_routes.py::test_ac10_the_receipt_of_each_stored_status`
  - `test_s24_m1_routes.py::test_e100_each_key_of_the_owner_document_in_mr8`
  - `test_s24_m1_routes.py::test_e112_a_malformed_cursor`
  - `test_s24_m1_routes.py::test_e113_a_post_without_the_csrf_token_changes_no_table`

### AC11

- Rows (6): E78, E79, E80, E81, E97, E134.
- Tests that name AC11 or one of its rows: 20. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E109 outcome 5, AC11: the alert view of a shift alert shows the evidence of MR8 "`
  - `monitoring-shift.test.mjs::"E153, E97 (client), AC13: the shift addresses give their views`
  - `a malformed ID o"`
  - `test_s24_app.py::test_e152_posts_to_the_shift_addresses_are_404_and_write_no_row`
  - `test_s24_app.py::test_e77_the_application_without_the_shift_tables`
  - `test_s24_app.py::test_e97_the_shift_addresses_serve_the_monitoring_shell`
  - `test_s24_eligibility.py::test_e134_a_long_query_is_a_string_and_incomparable`
  - `test_s24_eligibility.py::test_e134_a_query_that_is_not_a_string`
  - `test_s24_eligibility.py::test_e134_damaged_window_values`
  - `test_s24_eligibility.py::test_e134_the_controversy_owner_keeps_its_rule`
  - `test_s24_eligibility.py::test_e134_variant_the_controversy_owner_keeps_its_installed_rule_for_each_damaged_value`
  - `test_s24_investigations.py::test_ac11_another_workspace_does_not_see_the_alert`
  - `test_s24_investigations.py::test_ac11_the_context_migration_installs_the_shift_tables`

### AC12

- Rows (14): E2, E46, E60, E65, E82, E83, E84, E85, E108, E139, E140, E141, E143, E149.
- Tests that name AC12 or one of its rows: 31. The coverage map names these first:
  - `monitoring-shift.test.mjs::"AC12, AC13: the history chart offers coded_negative_share with the value, the nu"`
  - `test_s24_app.py::test_e108_the_coding_of_mr8_and_the_point_of_mr10_agree`
  - `test_s24_app.py::test_e140_each_point_comes_from_the_version_of_its_owner`
  - `test_s24_app.py::test_e141_a_damaged_or_other_stored_definition`
  - `test_s24_app.py::test_e149_a_definition_with_the_model_off_keeps_the_series_and_refuses_mc8`
  - `test_s24_app.py::test_e60_e139_a_withdrawn_baseline_post_withholds_the_newer_point`
  - `test_s24_app.py::test_e82_the_series_after_e1`
  - `test_s24_app.py::test_e83_the_points_of_e11_e8_and_e14`
  - `test_s24_app.py::test_e84_equal_recorded_times_name_the_greater_id_then_a_changed_definition`
  - `test_s24_app.py::test_e85_no_definition_leaves_the_series_not_installed`
  - `test_s24_execution.py::test_e46_an_interrupt_leaves_the_claim_in_progress`
  - `test_s24_m1_routes.py::test_e149_a_definition_with_no_model_route`

### AC13

- Rows (7): E62, E97, E98, E115, E117, E152, E153.
- Tests that name AC13 or one of its rows: 23. The coverage map names these first:
  - `monitoring-shift.test.mjs::"AC12, AC13: the history chart offers coded_negative_share with the value, the nu"`
  - `monitoring-shift.test.mjs::"AC13, AC15: the fixed texts, the view texts and the shared semantic texts follow"`
  - `monitoring-shift.test.mjs::"AC13: every named text shows on its view, in EN and KO"`
  - `monitoring-shift.test.mjs::"AC13: the detail view shows its parts in the contract order, each judgment with "`
  - `monitoring-shift.test.mjs::"AC13: the list view shows the MR7 rows with status and reason, each with its lin"`
  - `monitoring-shift.test.mjs::"E109 outcome 1, AC13: the topic view offers the shift form only when the method "`
  - `monitoring-shift.test.mjs::"E109 outcome 4, E62 (detail): a withdrawn unresolved post removes every code and"`
  - `monitoring-shift.test.mjs::"E117: each language count and each judgment language of the detail views of E1 a"`
  - `monitoring-shift.test.mjs::"E153, E97 (client), AC13: the shift addresses give their views`
  - `a malformed ID o"`
  - `monitoring-shift.test.mjs::"E62 (alert view and chart): after E59 the alert view and the chart show the with"`
  - `monitoring-shift.test.mjs::"E62 (focus): a focus event of the window sends a new MR8 read, and the open deta"`
  - `monitoring-shift.test.mjs::"E62 (old response, alert view and chart): an answer made before E59 that arrives"`

### AC14

- Rows (4): E94, E95, E96, E98.
- Tests that name AC14 or one of its rows: 9. The coverage map names these first:
  - `investigation-form-shift.test.mjs::"S24 AC14, E95: the mutation S-M6 (the method removed from the key grammar) break"`
  - `investigation-form-shift.test.mjs::"S24 AC14, E95: the profile semantic_shift is exhausted to depth 8 within 3,000,0"`
  - `monitoring-shift.test.mjs::"AC14 focus rows: the shift form code adds no key listener`
  - `its controls are nati"`
  - `monitoring-shift.test.mjs::"AC14: a lost MC8 response offers the resend, which sends the same request ID and"`
  - `monitoring-shift.test.mjs::"E94 (client part): two tabs with equal window choices send equal payloads`
  - `diffe"`
  - `monitoring-shift.test.mjs::"E96 (alert view): each of the eight lease rows of MR8 and IR1 gives the installe"`
  - `monitoring-shift.test.mjs::"E96 (detail view): each of the seven lease rows of MR8 and MR1 gives the install"`
  - `monitoring-shift.test.mjs::"E98: the stubs of MR1, MR2, MR7, MR8, MR10, IR1 and MC8 are recorded real answer"`
  - `test_s24_client_values.py::test_e98_the_recorded_shift_answers_have_the_real_shape`

### AC15

- Rows (4): E89, E90, E111, E116.
- Tests that name AC15 or one of its rows: 7. The coverage map names these first:
  - `monitoring-form.test.mjs::"AC15, E87: the default profile explores each order of events to depth 8 with no "`
  - `monitoring-shift.test.mjs::"AC13, AC15: the fixed texts, the view texts and the shared semantic texts follow"`
  - `monitoring-shift.test.mjs::"E111: each stored reason of CONTROVERSY_REASONS shows its text in the detail and"`
  - `monitoring-shift.test.mjs::"E89: each code of each shift owner set has an EN and a KO text, and each client "`
  - `monitoring-shift.test.mjs::"E90: an unknown limitation, judgment code and status show the installed fallback"`
  - `test_s24_m1_routes.py::test_e111_each_stored_reason_arrives_unchanged`
  - `test_s24_method.py::test_e116_each_owner_set_exists_with_its_name`

### AC16

- Rows (12): E101, E102, E103, E104, E105, E106, E110, E115, E118, E126, E133, E148.
- Tests that name AC16 or one of its rows: 29. The coverage map names these first:
  - `test_s24_docs.py::test_e101_each_document_states_the_sentence_of_its_row`
  - `test_s24_docs.py::test_e101_the_development_guide_keeps_the_fixture_route_sentence`
  - `test_s24_docs.py::test_e101_the_monitoring_section_states_each_part_of_the_method`
  - `test_s24_docs.py::test_e101_the_named_lines_of_the_monitoring_contract_name_the_shift_method`
  - `test_s24_docs.py::test_e102_each_hit_states_the_installed_method_or_is_a_snapshot`
  - `test_s24_docs.py::test_e103_each_no_baseline_sentence_names_the_controversy_method`
  - `test_s24_docs.py::test_e104_each_count_in_the_documents_names_the_s24_set`
  - `test_s24_docs.py::test_e105_the_documented_example_loads_as_written_and_changes_no_file`
  - `test_s24_docs.py::test_e105_variant_the_example_names_every_key_once`
  - `test_s24_docs.py::test_e106_each_every_never_or_both_sentence_holds_with_four_methods`
  - `test_s24_docs.py::test_e106_no_sentence_counts_two_or_three_alert_methods`
  - `test_s24_docs.py::test_e110_the_erd_has_the_three_tables_with_their_keys_and_the_changed_check`

### AC17

- Rows (4): E86, E87, E107, E154.
- Tests that name AC17 or one of its rows: 6. The coverage map names these first:
  - `monitoring-form.test.mjs::"AC15, E87: the default profile explores each order of events to depth 8 with no "`
  - `test_s24_coverage.py::test_e154_no_module_of_the_shift_package_reads_the_system_time`
  - `test_s24_coverage.py::test_e154_the_package_has_no_per_file_ignore_and_no_clock_binding`
  - `test_s24_coverage.py::test_e154_the_package_holds_exactly_the_named_files`
  - `test_s24_coverage.py::test_e154_the_scan_finds_a_read_of_the_system_time`
  - `test_s24_coverage.py::test_e87_the_installed_controversy_tests_have_no_change_since_the_base`

### AC18

- Rows (2): E109, E155.
- Tests that name AC18 or one of its rows: 6. The coverage map names these first:
  - `monitoring-shift.test.mjs::"E109 outcome 1, AC13: the topic view offers the shift form only when the method "`
  - `monitoring-shift.test.mjs::"E109 outcome 2: a pair sends MC8 with both windows and opens the detail view wit"`
  - `monitoring-shift.test.mjs::"E109 outcome 3: a snapshot sends a null baseline, and its detail view says that "`
  - `monitoring-shift.test.mjs::"E109 outcome 4, E62 (detail): a withdrawn unresolved post removes every code and"`
  - `monitoring-shift.test.mjs::"E109 outcome 5, AC11: the alert view of a shift alert shows the evidence of MR8 "`
  - `test_s24_app.py::test_e88_e155_the_inbox_lists_the_shift_alert_after_the_other_three`

## Decisions applied

- S24-D1: the composed simulated pilot has no model route. MR2 offers no action and MC8 gives 503 `model_route_unavailable`, as the controversy method does. Tests: `test_s24_app.py::test_e129_b_the_composed_simulated_pilot_has_no_model_route`, `test_s24_configuration.py::test_ac1_compose_passes_the_definition_to_review_app`. `docs/monitoring.md` states both cases.
- S24-D2: T14 to T17 are edited as T1 to T13 are. Each edit is in the section "Existing-test edits".
- S24-D3: the base is `b552ca93`. The count pins use the real sums of the base: 104 to 107 tables, 16 to 17 M1 routes, 23 to 24 `/monitoring` patterns, 54 to 55 `M1_REASONS`. The count pins of S23 and S27 and the `method_version` count of S19 change under this rule.
- S24-D4: T18 and T19 add the key `semantic_shift` to the two MR1 `methods` pins (`d9cea9e0`). Class search: at the head, `git grep` finds no other exact pin of the MR1 or MR2 `methods` object or key list in a test file that exists at the base. The other two hits are new S24 files (`tests/test_s24_m1_routes.py:173`, `tests/test_s24_coverage.py:312`). The phase 3 combined run (3160 tests) failed only on these two pins for this cause.
- S24-D5 Q1: with no definition, the topic view shows the shift panel with only `monitoring.shift.configurationRequired` and no form control (`11835b4a`). T20 edits `tests/client/monitoring.test.mjs:62`. Line 141 stays at 4, because the panel adds no operator note.
- S24-D5 Q2: the two one-line map additions in S21 and S22 files. See the section "S21 and S22 one-line map additions".
- S24-D6 Q1: `src/smi_monitoring/semantic/AGENTS.md` gets the one S24 paragraph (`fa31e7c7`). T21 compares the file with the S22 base after it removes that paragraph once. The other four pinned files stay in the strict pin.
- S24-D6 Q2: `docs/development.md` gets one insertion in the `monitoring` row (the optional `semantic_shift` table with its four keys). T22 adds the tuple `S24_DEVELOPMENT_INSERTIONS` in the form of `S23_DEVELOPMENT_INSERTIONS`.

## Existing-test edits

Method: `git diff --name-only b552ca93 HEAD -- tests` gives 43 files. `git cat-file -e b552ca93:<path>` shows that 25 of them exist at the base. Each hunk below gives the base line, then the head line, then before and after, then the entry. "Record" gives the lines that `record.txt` flags for the hunk (the guard gives the base line of the changed statement or function). A hunk with "Record: none" adds only new lines (a comment, an import, a constant or a new test). The guard does not flag those.

Cross-check: the final record (head `b34af4d7`) has 82 test-change lines (53 `TEST_CHANGE`, 29 `ASSERTION_CHANGE`) in 24 files. Each of the 82 lines is in a hunk below. `tests/client/investigation-form.test.mjs` has no flagged line (one added test only). No edit removes an assertion or makes an assertion weaker. Each `==`, `deepEqual` and exact-text check stays.

Notes on line numbers: phases 3 and 5 gave some lines in head numbers and phase 4 gave the client lines in head numbers. This section gives both. The contract table gives the lines of coord `782dbb90`. At the base, T1 is at line 81 (contract: 84), the T2 line of `tests/test_s20_docs.py` is at 130 (contract: 128) and the T2 line of `tests/test_s20_client_display.py` is at 108 (contract: 104). T9 and T14 change 104 to 107 (the contract says 101 to 104; S24-D3 sets the real sum). T6 was not necessary: `tests/test_s20_docs.py::test_e65` passes with the base `TABLES`.

### `tests/client/investigation-form-check.mjs` (T13)

- base 30, head 31-33 (added): the header comment names the profile `semantic_shift` and `SHIFT_MUTATIONS`. Record: none.
- base 45-48, head 48-53: `TARGETS`, `LABEL`, `SIBLING`, `KIND` → new `A3`, `PROFILES` (`default`, `semantic_shift`); `LABEL` and `KIND` gain `A3`; `TARGETS` and `SIBLING` move into `checkInvestigation`. Record: 45, 46, 47, 48.
- base 236, head 241: `ID_TEXT` `alert:(?:volume|controversy):` → `alert:(?:volume|controversy|semantic_shift):`. Record: 236.
- base 334, head 340-344 (added): `SHIFT_MUTATIONS` with S-M6. Record: none.
- base 337, head 347 and 349-350: `checkInvestigation(module, {depth, limit, firstOnly})` → adds `targets = PROFILES.default`; local `TARGETS` and `SIBLING` come from `targets`. Record: 337.
- base 684 and 687, head 696 and 699-700: the command line reads `--profile` and passes `targets`. Record: 683.

### `tests/client/investigation-form.test.mjs` (T13)

- base 356, head 357-370 (added): new test "S24 AC14: the target key grammar accepts alert:semantic_shift with a canonical UUID and nothing near it". Record: none.

### `tests/client/monitoring-form-check.mjs` (T12)

- base 26, head 27-30 (added): header comment for `assessSemanticShift`. Record: none.
- base 40, head 44: `REQUESTING` gains `assessSemanticShift`. Record: 39.
- base 43, head 47: `ALL_CONTROLS` gains `assessSemanticShift`. Record: 42.
- base 60, head 64: `DEEP` gains `assessSemanticShift: 0`. Record: 59.
- base 73, head 77: owner allowed actions of topic `a` gain `assess_semantic_shift`. Record: 66.
- base 137, head 141-142: the offer table gains `assessSemanticShift` only with its action. Record: 116.
- base 283, head 289-292 (added): `ORACLE.assessSemanticShift` with payload `{detection_window_id: 'd', baseline_window_id: null}`. Record: 243.
- base 451, head 460: the topic-b exclusion list gains `assessSemanticShift`. Record: 366.
- base 505, head 514: the first edits gain `shift_detection_window_id`. Record: 366 (same function `checkMonitoring`).

### `tests/client/monitoring-form.test.mjs` (T12)

- base 51, head 51-60: the E-M5 anchor `"for (const kind of ['collect', 'assessVolume', 'assessEngagement', 'assessControversy'])"` → `"'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy']) {"`. The removal of `assessEngagement` stays. New mutations S-M1 to S-M5. Record: 21.
- base 55, head 64-65: the expected mutation names gain `'S-M1'` to `'S-M5'`. Record: 53, 54 (ASSERTION).

### `tests/client/monitoring-values.mjs` (T11)

- The recorded M1 answers. `git diff --histogram`: 1594 lines added, 0 deleted (the default diff shows 1759 added and 165 deleted, because it moves lines). Six installed envelopes gain `methods.semantic_shift` (base 65, 149, 330, 716, 800, 4682); eight envelopes are new. Record: 6.

### `tests/client/monitoring.test.mjs` (T20)

- base 62, head 62: the exact topic panel list `..., 'controversy', 'windows', ...` → `..., 'controversy', 'semantic-shift', 'windows', ...`. The `deepEqual` stays. Line 141 does not change. Record: 56, 62 (ASSERTION).

### `tests/s20_support.py` (T7)

- base 136, head 137 (added): `self.semantic_shift = None`.
- base 142, head 143-144: `engagement=self.engagement)` → `engagement=self.engagement,` and `semantic_shift=self.semantic_shift)`.
- Record: 126, 137, 139.

### `tests/test_decisions_commands.py` (S24-D3)

- base 414, head 414-415: the set `S20_ROUTES` (the 16 M1 routes) gains `('POST', '/monitoring/assessments/semantic_shift')` (17). Both assertions stay: the route count equals the sum of the sets, and the route set equals the union of the sets. Record: 408 (TEST).

### `tests/test_conversation_docs.py` (T14)

- base 41, head 41: `len(installed) == 104` → `== 107`. Record: 36, 41 (ASSERTION).

### `tests/test_graph_pages.py` (T14, T9)

- base 1268, head 1268: `'all 104 installed tables'` → `'all 107 installed tables'` (T14). Record: 1264, 1268 (ASSERTION).
- base 1836, head 1836: `len(installed) == 104` → `== 107` (T9). Record: 1825, 1836 (ASSERTION).

### `tests/test_s19_regression_docs.py` (T17, S24-D3)

- base 28, head 28: `MONITORING_HEADINGS` gains `'## Provisional semantic shift with a baseline'` after `'## Matched-age native engagement'` (T17). Record: 25.
- base 85-86, head 85-86: `text.count('method_version') == 3` → `== 4`; owners `('alerts', 'semantic', 'engagement')` → `(..., 'shift')` (S24-D3; `app.py` passes `method_version=shift.PRODUCT_METHOD_VERSION`). Record: 79, 85 (ASSERTION).

### `tests/test_s20_client_display.py` (T4, T2)

- base 24, head 25 (added): import `shift_codes` (T4). Record: none.
- base 34, head 35-36: `limitation` gains `SHIFT_LIMITATIONS` (T4).
- base 58, head 60: `outcome` gains `SHIFT_OUTCOMES` (T4).
- base 63-65, head 65-67: `methodName`, `methodVersion`, `schemaVersion` gain the shift values (T4).
- base 76, head 79-87 (added): eight new sets `attitudeCode`, `postLanguage`, `validationCheck`, `checkState`, `shiftState`, `shiftDirection`, `windowRole`, `definitionVersion` (T4).
- The four hunks above: Record 32 (`OWNER_SETS`).
- base 79-80, head 90-91: `decision` gains `SHIFT_OUTCOMES`; `population` gains `distinct_x_posts_coded` (T4).
- base 85-86, head 96-98: `evidence` gains `coded_counts`; `uncertainty` gains `provisional_coding_not_public_opinion` (T4).
- The two hunks above: Record 78 (`STATEMENT_CODES`).
- base 108, head 120: `== 54` → `== 55` (T2). Record: 107, 108 (ASSERTION).

### `tests/test_s20_client_values.py` (T11)

- base 17 and 19, head 18 and 21 (added): imports of `s24_support` and the shift package.
- base 33, head 36-40 (added): `SHIFT` definition and `SHIFT_PLAN`.
- base 115, head 123-132 (added): MR1, MR2, MC8 (pair and snapshot), MR7 and MR8 with a configured shift owner.
- base 123, head 141 (added): `semanticShiftLost` after the withdrawal.
- Record: 43 (`def record`), 124.

### `tests/test_s20_docs.py` (T5, T15, T2, T14)

- base 41, head 41: `COMMANDS` gains `'MC8': 'POST /api/v1/monitoring/assessments/semantic_shift'` (T5). Record: 38.
- base 76, head 76-77: the M1 screen list gains `'GET /monitoring/semantic-shift-assessments'` and `'GET /monitoring/semantic-shift-assessments/{id}'` (T5). Record: 68, 73 (ASSERTION).
- base 129, head 130: `len(routes) == 16` → `== 17` (T15). Record: 125, 129 (ASSERTION).
- base 130, head 131: `len(M1_REASONS) == 54` → `== 55` (T2). Record: 130 (ASSERTION).
- base 140, head 141: `len(installed) == 104` → `== 107` (T14). Record: 140 (ASSERTION).

### `tests/test_s20_monitoring_limits.py` (T16, T3)

- base 190, head 190: `[6, 19, 19, 9]` → `[6, 19, 19, 10]` (T16). Record: 178, 190 (ASSERTION).
- base 203, head 203: `== 23` → `== 24` (T3). Record: 195, 203 (ASSERTION).

### `tests/test_s20_monitoring_reads.py` (T18)

- base 50, head 50-51: the exact `methods` object gains `'semantic_shift': {'version': 'coded-negative-share-shift-live-page-v1', 'definition': None, 'model_ready': False}` after `engagement`. Record: 36, 42 (ASSERTION).

### `tests/test_s20_monitoring_routes.py` (T1, T2)

- base 81, head 81-82: the route list gains `('POST', '/monitoring/assessments/semantic_shift')` (T1). Record: 72, 75 (ASSERTION).
- base 100, head 101: `== 54` → `== 55` (T2). Record: 99, 100 (ASSERTION).

### `tests/test_s21_client_display.py` (T8)

- base 13, head 14 (added): import `PRODUCT_METHOD_VERSION as SHIFT_VERSION`. Record: none.
- base 30, head 31: the expected versions gain `SHIFT_VERSION`.
- base 35, head 36: `len(versions) == 3` → `== 4`.
- Record: 28, 35 (ASSERTION).

### `tests/test_s21_docs.py` (T14, T2)

- base 96, head 96: `'all 104 installed tables'` → `'all 107 installed tables'` (T14). Record: 87, 96 (ASSERTION).
- base 101, head 101: `(50, 12, 200, 54)` → `(50, 12, 200, 55)` (T2). Record: 99, 101 (ASSERTION).

### `tests/test_s21_history_read.py` (T2)

- base 117, head 117: `len(M1_REASONS) == 54` → `== 55`. Record: 116, 117 (ASSERTION).

### `tests/test_s21_history_routes.py` (T3)

- base 19, head 19: `== 23` → `== 24`. Record: 12, 19 (ASSERTION).

### `tests/test_s22_docs.py` (T10, T14, T21, T22)

- base 34, head 34: `ADDRESSES` gains `'GET /monitoring/semantic-shift-alerts/{id}'` after the semantic alert address (T10). Record: 33.
- base 103, head 103: `104` and `'all 104 installed tables'` → `107` and `'all 107 installed tables'` (T14). Record: 79, 103 (ASSERTION).
- base 233, head 234-246 (added): `S24_DEVELOPMENT_INSERTIONS` (T22) and `S24_SEMANTIC_AGENTS_PARAGRAPH` (T21). Record: none.
- base 262, head 275: the strict `pinned` tuple drops `src/smi_monitoring/semantic/AGENTS.md` (T21).
- base 263, head 277-280 (added): the paragraph occurs once, and the file without it equals the S22 base text (T21).
- base 267, head 284: the development compare loop gains `*S24_DEVELOPMENT_INSERTIONS` (T22).
- The three hunks above: Record 241 (`test_ac16_each_document_names_m2_and_the_pinned_files_stay`).

### `tests/test_s23_engagement_docs.py` (S24-D3)

- base 122-124, head 122-124: `'54'` → `'55'`, `'16'` → `'17'`, `'104'` → `'107'`.
- base 128, head 128: `'all 104 installed tables'` → `'all 107 installed tables'`.
- The two hunks above: Record 116, 122, 123, 124, 128 (ASSERTION).
- base 164, head 164: `'— 17 tables'` → `'— 20 tables'`. Record: 153, 164 (ASSERTION).
- base 192-193, head 192-193: `'`M1_REASONS` (54 codes)'` → `(55 codes)`; `'serves the 16 routes below'` → `'serves the 17 routes below'`.
- base 204, head 204: `'`M1_REASONS` (54 codes)'` → `(55 codes)`.
- The two hunks above: Record 189.

### `tests/test_s23_m1_routes.py` (T19)

- base 202, head 202: `['volume', 'controversy', 'engagement']` → `['volume', 'controversy', 'engagement', 'semantic_shift']`. Record: 194, 202 (ASSERTION).

### `tests/test_s27_docs.py` (S24-D3)

- base 102, head 102: `'all 104 installed tables'` → `'all 107 installed tables'`. Record: 100, 102 (ASSERTION).

### Files that changed and returned to the base text

- `tests/client/investigation-form-check.test.mjs`: `90ded7b5` changed it, and `8a9b9497` moved the new tests to `tests/client/investigation-form-shift.test.mjs`. It has no diff from the base.

### Count per entry

T1 1 hunk; T2 5 hunks; T3 2; T4 8; T5 2; T6 none; T7 2; T8 3; T9 1; T10 1; T11 1 file plus 5 hunks; T12 11; T13 7; T14 6; T15 1; T16 1; T17 1; T18 1; T19 1; T20 1; T21 4; T22 3 (the constants hunk counts for T21 and T22); S24-D3 8 hunks in 5 files.

## Protected paths changed

`record.txt` has 8 `PROTECTED_CHANGE` lines:

- `src/smi_monitoring/AGENTS.md`
- `src/smi_monitoring/context/AGENTS.md`
- `src/smi_monitoring/history/AGENTS.md`
- `src/smi_monitoring/semantic/AGENTS.md` (S24-D6)
- `src/smi_monitoring/semantic/shift/AGENTS.md` (new)
- `src/smi_monitoring/semantic/shift/CLAUDE.md` (new relative symlink to `AGENTS.md`)
- `src/smi_review/AGENTS.md` (S24 text; `M1_REASONS` (54 codes) → (55 codes), S24-D3)
- `src/smi_review/static/client/AGENTS.md` (the reducer interface of `assessSemanticShift`)

Each change adds text. `tools/check.py`, `conftest.py`, `pyproject.toml` and CI have no change.

## S21 and S22 one-line map additions (S24-D5 Q2)

- `src/smi_review/static/client/investigation.mjs:30-32`: `ALERT_KINDS` gains `'semantic-shift-alerts': 'semantic_shift'`; `ALERT_PATHS` gains `semantic_shift: 'semantic-shift-alerts'`. The file also gains one comment line above the two maps ("S24: the alert view of a semantic shift alert has its own address segment."). Nothing else in the file changes.
- `src/smi_review/static/client/monitoring-history-view.mjs:19`: `ASSESSED` gains `coded_negative_share: 'semantic_shift'`. Nothing else in the file changes.

## Record

- Command: `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base b552ca933045fb33e94901b95754d109acc3104d --label S24-r1`.
- Final record, at code head `b34af4d7`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b34af4d7b002-1798393383924830000-7fb7137e7ab74ef2ac3b924d1dbc8300.json`.
- Exit code: 1 (`CHECK_FAILED`). The recorder stops at the protected-change guard, as the ticket expects.
- Diagnostic kinds: 8 `PROTECTED_CHANGE`, 53 `TEST_CHANGE`, 29 `ASSERTION_CHANGE`. The record has no other diagnostic.
- An earlier record at `abee71cc` (`abee71cc5607-1798381178942592000-8cc68cf2345f499aa216e158a572d1fe.json`, exit 1) had 52 `TEST_CHANGE` lines. The added line in the final record is `tests/test_decisions_commands.py:408`.

## Static stages after the guard

The guard stops the recorder, so these stages ran alone at the code head:

- `ruff`: passed.
- `mypy` on the 16 changed Python files under `src/` and `tools/`: no issues.
- Import contracts: 11 kept, 0 broken.
- `tools/check_docs.py`: passed.
- Client catalogs (`node tools/check_client.mjs`): 4668 keys in EN and KO; 1731 references checked.

## AC17 compare

- Base record: `.scratch/pilot-roadmap/implementor/S24-record-base.json` (written at `b552ca93`).
- The record script ran again at the head. `compare` gives "equal by the compare rule of AC17 (17 answers)".
- The compare rule ignores each `correlation_id`, `checked_at`, `display_valid_until`, the frontier times, `methods.semantic_shift`, the configured `coded_negative_share` metric entry and the UUID values (labelled in order). Phase 1 proved the rule with mutation controls: a changed outcome and a changed inbox count give exit 1.

## Model checker costs (phase 4, AC14)

| Profile (limit) | Before (`d9cea9e0`) | After |
| --- | --- | --- |
| M1 default, depth 8 (≤ 2,000,000 states) | 911,098 states, 3,098,877 transitions, exhausted, 70.6 s | 1,041,989 states, 3,592,885 transitions, exhausted, 90.4 s |
| M1 deep, depth 12 (≤ 20,000,000 states) | 7,937,271 states, 23,381,944 transitions, exhausted, 687.9 s | 7,937,271 states, 23,381,944 transitions, exhausted, 796.9 s |
| M2 default, depth 8 (≤ 3,000,000 transitions) | 181,478 states, 932,867 transitions, exhausted, 16.0 s | 181,478 states, 932,867 transitions, exhausted, 16.5 s |
| M2 `semantic_shift`, depth 8 (≤ 3,000,000 transitions) | new profile | 181,478 states, 932,867 transitions, exhausted, 16.1 to 16.5 s; all 9 offer rows reached |

Each profile has no violation and no missing event, and reaches each oracle rule. The deep profile does not change, because AC14 gives `assessSemanticShift` the DEEP budget 0. The `semantic_shift` profile replaces `a2` with `A3` and keeps the world size, so its counts are equal to the default profile. Each installed mutation and S-M1 to S-M6 fail their checker. The seconds are for information only.

## Full suite and Node stage

Full suite (one run, through the wrapper, `uv run --locked pytest -q --tb=short`, Python 3.13.9, at `abee71cc`; the only later commit, `b34af4d7`, changes one test line):

- Result: 5 failed, 10,651 passed in 11,797.98 s (3 h 16 min 37 s). Exit 1.
- `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route`: 94 routes against the sum 93. Cause: the S12 route set of this file did not name MC8. Fixed in `b34af4d7` (S24-D3, listed above). The file alone through the wrapper after the fix: 70 passed.
- `tests/test_source_selection_gatefix2.py::test_gf7_each_checkpoint_selection_member_tamper_resumes_with_invalid_checkpoint[depth10000-policy_digest]`, `[depth10000-ranked]`, `[depth10000-omitted]` and `tests/test_source_selection_tasks.py::test_r33_tampered_checkpoint_selection_reads_unreadable_and_resume_refuses[depth10000]`: `AttributeError: 'str' object has no attribute 'get'` at `src/smi_tasks/plans/__init__.py:230`. Each file alone through the wrapper: 3 failed, 111 passed and 1 failed, 96 passed (the same 4 tests). The same 4 tests at the base `b552ca93` in a temporary worktree, through the wrapper: 4 failed, 48 passed, with the same error. S24 changes no file under `src/smi_tasks`, `src/smi_ingestion` or `src/smi_sources`. These failures exist at the base on Python 3.13.9; S24 does not cause them and does not change them.
- The flaky old tests named in the ticket (`test_b3_r15`; `test_discovery_rows` e12_e19 and e70) passed in the full run.

Node stage (`node --test` on every `tests/client/*.test.mjs`, as `tools/check.py` runs it; Node v25.2.1; at `b34af4d7`): 1046 tests, 1046 pass, 0 fail, 0 cancelled, 0 skipped; 2,200.5 s. Exit 0.

## Known limits

- E153 (`readAddress`, S20 file `monitoring.mjs`): an unknown address kind with an ID now gives the not-found topic view. Before S24, such an address read `/monitoring/topics/<id>`. All installed client tests pass.
- E62: the late answer comes from the harness `hold`. The freshness layer sends one read of a key at a time, so the newer read comes from the same view opened again. The test is not a true network race.
- E57: the runtime tick test covers the components `tasks`, `polling`, `volume` and `engagement`. `schedule` and `maintenance` need their own owners in the runtime harness. Structural tests show that the runtime has no shift component and no shift owner.
- E102: a negative check with a word list (planned, not available, not yet, deferred, will be). "later" is not in the list, because it gave a false hit ("a later detection window").
- E102 (`len(hits) > 40`) and E104 (`len(documents) > 50`) are lower bounds. They walk repository-wide searches, not judgments, inputs or points.
- E148: the generators `build_plan.py` and `write_sequence.py` do not render the trace note paragraphs or the S23 text of R2-STREAM. A plain regeneration deletes the S18, S22, S23, S26 and S30 notes. This drift was there before S24. The head keeps the files, takes only the rendered FR-C03 row and adds the S24 note by hand. The test checks that FR-C03 is equal in the source and in both rendered files. The "no other difference" clause has no test.
- E106: the test pins 10 every/never/both sentences about alert methods, notifications or the model. A new such sentence fails the test until a person reads it against the four methods and adds it.
- E13: the pure test compares each minimum from 1 to 100 with an independent rule of the test. The owner test uses fixed cases.
- E145: the shift package reads no system time (E154 scan). The cost admission clock is the conftest clock. Phase 6 added the process clock 1 s before and 1 s after the database clock.
- E142: the session zone test sets `SET TIME ZONE` on the statement connection only. The owner reads with its own connection.
- E142: when the stored `detection_input_ids` is `{}`, MR8 shows `[]` (the owner value, as E100 requires) with `usable` false, not the marker.
- AC3 order: a new MC8 request for a saved pair with the same configuration gives `duplicate` before the damaged-window check. The E134 and E66 route tests send MC8 through a second owner with another route bound.
- AC18 outcome 5: the client test proves the IC1 path and body and that the view sends no other POST. The receipt flow is the installed S22 flow.
- Phase 2 interpretations of AC6 to AC8 (for the review): the validator code goes into `limitations` while `reason` stays `model_output_invalid_or_unsupported`; `coding` of a row that is not usable is `{'baseline': None, 'detection': None}`; a read of a `not_assessable` row under a denied policy also reports `semantic_input_support_unavailable`.
- Phase 2 values: after a meter failure, a later pair is `blocked` with `cost_coverage_unavailable`; the held liability of the factory route is `'320'`.
- `docs/monitoring.md` and `docs/local-review.md` keep two sentences that S23 tests pin ("is installed for the volume and the controversy alert methods. The engagement method has no investigation."; "`method` (`volume`, `controversy` or `engagement`, required)"). The next sentence of each adds the shift method.
- Phase 5 ran only the two edited tests of `tests/test_graph_pages.py`. The full suite runs the whole file.
- `tests/test_s22_docs.py:100` keeps the old comment `# 104 installed tables (S23 and S27 add three each)`. No entry allows an edit of that line.

## Lessons applied

Implementor lessons (`harness/playbook/implementor.jsonl`, active):

- IMPLEM-001: after the shared controversy change, the five controversy test files ran again unchanged (565 passed). E87 shows that `tests/test_semantic_alerts.py` and `tests/test_s19_live_semantic.py` have no diff.
- IMPLEM-002: `window_limitations` and `model_refusal` give the old result for each input. `eligible` keeps its signature and result.
- IMPLEM-003: the AC17 record runs inside pytest with `-c pyproject.toml -p conftest`, so the shared fixtures and the clock apply. The record ran through `tools/check_record.py`.
- IMPLEM-004: `output_document` scans depth before it decodes (shared `cut_deep`); doubled-depth tests assert bounded time; the validator does not recurse.
- IMPLEM-007: the documented generators, `tools/check_docs.py` and the documented TOML example (E105, `PilotConfig.load`) ran for real. The five AC18 outcomes are proved with the real client module.
- IMPLEM-008: E154 applies the no-system-time scan to the real shift package and pins its exact file list.
- IMPLEM-009: the new tests use the shared fixtures, the wrapper database and no env file. Each test file passed alone and in the combined runs.
- IMPLEM-010: the version rule raises before any database use. Each refusal of MC8 changes no table (E113 digests). The saved request check, the limits and the claim run under the workspace policy lock of the recent owner; E50 runs two concurrent requests.
- IMPLEM-011: the reducer has its state model and a bounded all-orders checker (M1 default and deep, M2 default and `semantic_shift`), with one failing mutation for each new rule.
- IMPLEM-013: S24 adds no path containment check. The shift owner compares posts by exact `native_id` text (E133), not by a normalized form.
- IMPLEM-014: `git grep` of docs and tests for each changed count (104, 16, 54, 23) and each method-count sentence. It found the `src/smi_review/AGENTS.md` "(54 codes)" line and the S23, S27, conversation and graph page pins. Each existing-test hit went to an entry or a QUESTION before its edit.
- IMPLEM-015: `DEFINITION_BOUNDS` is the one bound for the dataclass and the settings parser. Each untrusted class has literal rows (bool, float, string, 4,301 and 5,000 digits, U+0000, lone surrogate, decomposed form, emoji). Each stored count has a test one above its bound (41 judgments, 301 code points, 21 captures).
- IMPLEM-016: each method version has its own rows (V1 and live page; E21, E24, E140).
- IMPLEM-017: the coverage map gives each row, AC clause and clause line its test, or a reason for the 3 process rows.
- IMPLEM-018: no hand-written scanner of another language. The TOML example loads through the product parser; the JSON goes through the shared decoder.
- IMPLEM-019: each name that the contract places exists in its home (gate lesson 1 script and `test_gate1_the_owner_and_validator_interfaces_have_their_contract_names`). MC8 compares the saved request before the model, limit and damage checks: a replay gives `duplicate` after a withdrawal, damage or a lost model (E52).
- IMPLEM-020: E74 reads 30 rows in pages of 10; E75 sizes the reply with 40 judgments of 300 code points and the longest query.
- IMPLEM-021: the shift owner calls the shared rules (`window_limitations`, `model_refusal`, `refusal_status`, `volume_store.comparability`). It copies none (E91 spy, E151). `shift_damaged` is the one damage function, and the context owner calls it.
- IMPLEM-022: expected values are literals (37.5, 62.5, 33.33, `'320'`, the base digests, the sentences) or an independent rule (E13, the no-tie check). Client stubs come from recorded real answers (E98).
- IMPLEM-023: `comparison.state` and the MR10 point use one rule; E108 shows that MR8 and MR10 agree. Each list walk asserts its exact length (E99).

Gate lessons of S21, S22, S23, S26, S27 and S30:

1. Contract names: an introspection script checked each backticked contract name in its home. `tests/test_s24_coverage.py` pins the versions, owner sets, signatures, `model_ready` as a property, `GENERATED_BY` and `OPERATION_PREFIX`.
2. Import contracts: `ReviewApp` gets the definition as an argument and imports no configuration parser (`test_ac1_review_app_imports_no_configuration_parser`; import contracts 11 kept).
3. Reply budget: E75 sizes the MR8 reply with 40 judgments of 300 code points and the longest query; the screen shows `monitoring.shift.judgmentsTruncated` when the list is cut.
4. Trusted file lists: the E133 list holds `src/smi_monitoring/semantic/AGENTS.md`; E154 pins the shift package files; E103 holds all 14 touched documents.
5. Texts on screen: each of the 47 `monitoring.shift.*` keys is used by the screen and has a screen test in EN and KO. Unknown codes show the fallback (E90).
6. Lock order: MC8 takes the workspace policy lock of the recent owner first, then reads the saved request, the limits and the windows. E50 and E131 run two calls at the same time; E147 shows that a policy change waits for the final alert commit.
7. Reducer interface: the header of `monitoring-form.mjs` and `src/smi_review/static/client/AGENTS.md` state the events, effects and payload of `assessSemanticShift`.
8. Tolerant reads: MR8 reads each stored key alone. A damaged key gives the marker in that key only (E63, E64, E142).
9. Leaf sweep: E111 shows each of the 87 `CONTROVERSY_REASONS` in the detail and list views; E89 checks each code of each shift owner set against its client map.
