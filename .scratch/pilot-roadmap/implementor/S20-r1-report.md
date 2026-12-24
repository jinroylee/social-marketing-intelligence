# S20 round 1 report

Goal: one monitoring screen (M1) in which a marketer configures and explicitly activates a topic and examines its windows, captures and assessments, with the accepted W02 method versions in the product.

- Ticket base: `cda051a85a061f876919d46fe15d09f1b7a24448`. Code head: `3989a70f3d69286d8fe8ed5d3891f03fa3ceb08a`. The commit of this report changes only `.scratch`.
- This file also holds the data that contract AC15 asks for in `implementor/S20-report.md`.
- ACs: 19 of 19 have tests. Rows: 154 of 159 are in the name of a test. The other five (E53, E93, E94, E96, E153) are process rows; the row table gives their evidence.

## Commits

- `23bf1b4a` test(monitoring): S20 owner, read and command tests before the code
- `edc63697` feat(monitoring): S20 owner ports for one locked moment, head checks and damaged values
- `e151c39e` feat(review): S20 monitoring reads MR1-MR9 and commands MC1-MC6
- `1477762a` test(client): S20 model checker, mutations and journeys of the monitoring form before the code
- `19126b51` feat(client): S20 monitoring form reducer with one offers function
- `eec7b5a9` feat(client): S20 monitoring texts in EN and KO, display schema and recorded real bodies
- `8c4db98c` feat(client): S20 monitoring screen M1 with its inspector kinds, screen tests and parity tests of the nine old pages
- `54e3a881` refactor(monitoring): export PRODUCT_METHOD_VERSION from both alert owners
- `adf55e63` S20 W02 enablement (owner decision D8, 2026-12-02)
- `89e554d3` feat(review): S20 retires the topic, capture and assessment pages and their five form routes
- `de40650b` docs: S20 states the installed M1 routes, screen and owner ports, with tests of each statement
- `99822f3d` test: S20 tests need no suppression
- `66e5b81b` test: one import block in the S20 limits tests
- `ce443bdf` test: S20 AC7 an unreadable activation refuses activation and collection (failing)
- `1007441c` fix(monitoring): S20 AC7 an unreadable enabled activation refuses activation and collection until its pause
- `3989a70f` test: the S20 documented controls use the session clock of the owners

The W02 enablement is the separate commit `adf55e63` with the exact message of the ticket. It comes before the retirement commit, because row E115 needs a parent on which the version tests pass unedited while the old pages still exist. The four version test files have no edit on that parent, and all 126 tests pass there (run `implementor-20261224075432-80726`). The managed wrapper refuses a detached checkout. So this run used the branch with the file contents of `54e3a881` in the working tree (`git diff 54e3a881` was empty), and its `source_sha` names the branch head.

## Checks

| Check | Result |
|---|---|
| Recorder `S20-r1` | record `.scratch/pilot-roadmap/harness/check-records/3989a70f3d69-1798066445112645000-8f3a6b05af12417b9e82540cfd7e984e.json` (control checkout), exit 1, `valid` true, `source_unchanged` true, stages `node` and `python` `not_run`. Findings: 54 ASSERTION_CHANGE, 22 TEST_CHANGE, 7 PROTECTED_CHANGE. No other kind |
| Full managed pytest at the code head | 7,592 passed, 7 failed, exit 1, 7,417 s (run `implementor-20261224075458-81028`, `source_sha` is the code head). The 7 failures are exactly the known interpreter failures listed below. This was the second and last permitted full run |
| Node stage | 657 tests: 657 passed, 0 failed, 0 cancelled, 0 skipped, exit 0, 2,423 s beside other work. It started at `66e5b81b`; `1007441c` and `3989a70f` change no client module, no Node test and no fixture |
| `node tools/check_client.mjs` | pass: 3,327 keys in EN and KO, 1,320 references |
| ruff (`src`, `tests`, `tools`), import contracts, `tools/check_docs.py` | pass; 11 contracts kept |
| mypy, the `types` stage of `tools/check.py` against the ticket base | 25 changed Python files, no issue |

`tools/check.py --static` stops at the guard, because the approved edits need the sign-off entries. So the stages after the guard ran one by one with the same commands.

Two earlier records have the same label: `66e5b81b7aa7-1798059244641727000-bacdd9ffbe13439cbb206a588ce2322d.json` and `1007441c21fd-1798059495420535000-f4908119e34a4970ab8a144901d8a379.json`. The findings of the three records are equal.

- After the first record, a last read of the contract found an open clause of AC7: an unreadable enabled activation did not refuse MC2 and MC4. `ce443bdf` (failing test) and `1007441c` (code) close it.
- The first full pytest, at `1007441c`, had 7,591 passed and 8 failed (run `implementor-20261224055830-72022`, 6,707 s). Seven are the known interpreter failures. The eighth was `tests/test_s20_docs.py::test_e51_the_documented_controls_activate_run_and_deactivate`, a new test of this ticket.
- Cause of the eighth: the shared test clock stays at the start of the session, but the test took the next hour from the real clock. More than an hour into the session, that interval was too far ahead of the owner clock. A clock base two hours back reproduced the failure. `3989a70f` takes the interval from the shared clock, and the test passes with both bases. No product code changed.

## Model checker (AC15)

| Profile | States | Transitions | Depth | Exhausted | Seconds |
|---|---|---|---|---|---|
| Default | 780,207 | 2,604,836 | 8 | true | 52.66 |
| Deep | 7,877,643 | 23,254,780 | 12 | true | 605.57 |

No rule violation in either profile. Each mutation of R1 to R14 and of F2 to F7 fails the checker. The seconds are from one run each on a computer with other work.

## Evidence for each AC

| AC | Main tests |
|---|---|
| AC1 | `test_s20_monitoring_reads.py` (`test_ac1_*`, E16, E58, E71, E97, E118), `test_s20_polling_owner.py` |
| AC2 | `test_s20_monitoring_reads.py` (`test_ac2_*`, E18, E70), `test_s20_monitoring_limits.py` (E28, E30) |
| AC3 | `test_s20_monitoring_reads.py` (`test_ac3_*`, E19, E98, E102 to E104, E107), `test_s20_monitoring_limits.py` (E09, E157) |
| AC4 | `test_s20_monitoring_commands.py` (E01 to E08, E59, E74 to E76, E82, E99 to E101, E131, E132), `test_s20_polling_owner.py` |
| AC5 | `test_s20_monitoring_commands.py` (E66, E67, E77, E81, E125, E126, E128, E133, E135, E137), `test_s20_alert_owners.py` |
| AC6 | `test_s20_monitoring_reads.py` (E17, E63, E72, E73) |
| AC7 | `test_s20_monitoring_reads.py` (E38, E40, E42, E44, E149), `test_s20_monitoring_commands.py` (`test_ac7_*`, E39, E43), `test_s20_alert_owners.py` (E41), `test_s20_polling_owner.py` (E38), `test_s20_recent_owner.py` |
| AC8 | `test_s20_monitoring_reads.py` (E24 to E26), `test_s20_monitoring_limits.py` (E27), `test_s20_monitoring_routes.py` |
| AC9 | `test_s20_enablement.py` (E105), `test_s20_docs.py` (E106) |
| AC10 | `tests/client/monitoring.test.mjs` (`AC10*`), `test_s20_retirement.py` (E62) |
| AC11 | `tests/client/monitoring.test.mjs` (`AC11*`, E148), `test_s20_retirement.py` (E155) |
| AC12 | `tests/client/monitoring.test.mjs` (E112 to E114) |
| AC13 | `tests/client/monitoring.test.mjs` (E84 to E86, E107, E108) |
| AC14 | `tests/client/monitoring-form.test.mjs`, `tests/client/monitoring.test.mjs` (E88 to E90, E130, E144 to E146) |
| AC15 | `tests/client/monitoring-form-check.mjs`, `tests/client/monitoring-form.test.mjs` |
| AC16 | `test_s20_client_display.py`, `tests/client/monitoring-display.test.mjs`, `tests/client/monitoring.test.mjs` (E109 to E111, E154) |
| AC17 | `test_s20_enablement.py`, `test_s20_docs.py` |
| AC18 | `tests/client/monitoring-parity.test.mjs` (one test for each of the nine retired pages, P01 to P114), `test_s20_retirement.py` |
| AC19 | `test_s20_client_values.py` (E91, E92) |

## Edits of existing tests (S20-Q8)

Line numbers are those of the code head. Each edit is in one of the 21 approved entries. The new imports (`json`, `uuid`) in three files serve only these edits. No existing test was removed.

| File | Lines |
|---|---|
| `tests/h3_registry_scan.py` | 80 |
| `tests/test_decisions_commands.py` | 408-414, 424-425 |
| `tests/test_graph_screen.py` | 475 |
| `tests/test_h3_registries.py` | 651, 653-654, 659, 661-664 |
| `tests/test_h3_registries_db.py` | 129, 146-147, 149-150 |
| `tests/test_live_recent.py` | 279-280, 288-290, 292-296 |
| `tests/test_pilot_configuration.py` | 358-360 |
| `tests/test_quantitative_alerts.py` | 3-4, 105, 107, 123-126, 128-129, 131-135, 140-141, 146-155, 157-160, 166-168, 172-178, 346, 352-355, 357-362, 364-370 |
| `tests/test_recent_monitoring.py` | 5, 221-222, 225-243, after 244 (removed), 247, 249-258, 260-261, 263-265 |
| `tests/test_runtime_config.py` | 198 |
| `tests/test_s19_live_volume.py` | 439-443, 445, 466-467, 471, 476-478, 480-481, 485-490, 494-495, 499-500, 502-504 |
| `tests/test_s19_r1_proofs.py` | 39-40, 46-49, 51-52, 54-55, 57-58 |
| `tests/test_s19_regression_docs.py` | 23-24, 82-87, 119 |
| `tests/test_semantic_alerts.py` | 4, 283-284, 297-302, 304-318, 320-321, 323, 328-330, 333-340 |
| `tests/test_task_reads_http.py` | 485, 488 |

The enablement commit holds the edits of `test_s19_live_volume.py` (two `test_r69` tests), `test_s19_r1_proofs.py`, `test_s19_regression_docs.py` and `test_runtime_config.py`. The other edits are in the commits that add the routes and retire the pages.

## Protected paths

- `AGENTS.md` in `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_monitoring/recent/`, `polling/`, `alerts/` and `semantic/`. Each `CLAUDE.md` link is unchanged.
- `tools/registry_literal_exceptions.toml`: two entries, `monitoring-form.mjs` / `conflict` and `monitoring.mjs` / `unavailable`.
- No new `AGENTS.md` pair: the ticket adds modules to directories that have one.

## Known limits and notes

- **Python version.** The managed runs use Python 3.14.9, as the ticket says (`python -V` through the wrapper). The local `.venv` of this worktree has 3.13.9; only ruff, mypy, the import contracts and the docs check ran on it.
- **Known interpreter failures** (not edited, not caused by S20): `tests/test_graph_pages.py` x2, `tests/test_task_status.py` x4, `tests/test_role_worktrees_round3.py` x1. These 7 and no others fail in the full run at the code head, on Python 3.14.9.
- **`implementation-roadmap/source/verify_plan.py` fails** at this head and also at the head without the enablement: "missing evidence src/smi_review/static/review.js". It also asserts that no decision file has `Status: resolved`, which AC17 now requires for decision 002. The script is not in the ticket scope, so it is unchanged.
- **`traceability.md`.** The generator `build_plan.py` drops a note that S18 wrote by hand. I kept that note.
- **`tests/test_s19_r1_proofs.py`.** Its module docstring still says that W02 is open. That line is not in the approved list, so it is unchanged.
- **Two small files outside the "Interfaces touched" list:** `src/smi_ingestion/stored_json.py` and `src/smi_tasks/schedules/stored.py`. The tolerant JSON reader of S16 moved to the shared module, and the schedule reader imports it from there.
- **AC7, unreadable activation.** I read "an activation whose configuration cannot be read" as the enabled activation. A pause (MC3) of it makes the topic usable again.
- **MC3 and MC4 request IDs are not stored** (S20-Q4). The screen says so when a result is not known.
- **No live call and no browser check.** Tests use simulated external I/O. The M1 checklist in `docs/client-review-checklist.md` has the state "not run".
- **Lost page.** Drafts are only in screen memory. A page load drops them after the browser question.

## Lessons applied

IMPLEM-001 (caller suites rerun), 003 (recorder entry point), 004 (depth check before the decode), 007 (each documented command ran), 010 (checks before writes), 014 and 016 (docs and both versions in one change), 015, 017 and 019 (row and clause map; it found the AC7 clause), 020 (more rows than each limit), 021 and 023 (one owner predicate for offers and commands), 022 (literal expected values).

## Row map

| Row | Tests |
|---|---|
| E01 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E02 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E03 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E04 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E05 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E06 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E07 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text`; `test_s20_monitoring_commands.py::test_e07_e13_a_setting_outside_its_range` |
| E08 | `test_s20_monitoring_commands.py::test_e01_to_e08_a_query_stays_the_literal_text` |
| E09 | `test_s20_monitoring_limits.py::test_e09_e11_the_topic_filter_keeps_exactly_the_rows_of_the_topic` |
| E10 | `test_s20_alert_owners.py::test_e10_the_filter_applies_before_the_page_limit` |
| E11 | `test_s20_monitoring_limits.py::test_e09_e11_the_topic_filter_keeps_exactly_the_rows_of_the_topic` |
| E12 | `test_s20_monitoring_routes.py::test_e12_a_limit_outside_its_range_reaches_no_owner` |
| E13 | `test_s20_monitoring_commands.py::test_e07_e13_a_setting_outside_its_range` |
| E14 | `test_s20_monitoring_commands.py::test_e14_a_setting_at_its_bound` |
| E15 | `test_s20_monitoring_limits.py::test_e15_a_volume_threshold_without_a_controversy_threshold` |
| E16 | `test_s20_monitoring_reads.py::test_e16_the_configured_defaults_replace_only_their_settings` |
| E17 | `test_s20_monitoring_reads.py::test_e17_the_lease_ends_at_the_first_expiry`; `test_s20_recent_owner.py::test_e17_validity_holds_the_clock_of_the_read_and_each_expiry_of_a_shown_body` |
| E18 | `test_s20_monitoring_reads.py::test_e18_window_pages`; `test_s20_recent_owner.py::test_e18_window_pages_hold_each_window_one_time_and_count_all` |
| E19 | `test_s20_alert_owners.py::test_e19_e156_the_history_pages_hold_each_assessment_one_time_in_descending_id_order`; `test_s20_monitoring_reads.py::test_e19_history_pages_reach_behind_the_newest_hundred` |
| E20 | `test_s20_polling_owner.py::test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred` |
| E21 | `test_s20_monitoring_limits.py::test_e21_an_edit_keeps_the_enabled_activation` |
| E22 | `test_s20_monitoring_limits.py::test_e22_offline_windows_give_the_same_values_in_both_versions` |
| E23 | `test_s20_polling_owner.py::test_e23_the_baseline_is_the_window_of_the_same_activation_one_cadence_earlier` |
| E24 | `test_s20_monitoring_reads.py::test_e24_the_largest_window_page_fits_and_the_pages_give_each_member` |
| E25 | `test_s20_monitoring_reads.py::test_e25_the_largest_revisions_keep_their_versions` |
| E26 | `test_s20_monitoring_reads.py::test_e26_twenty_longest_excerpts_fit` |
| E27 | `test_s20_monitoring_limits.py::test_e27_fifty_topics_and_policies_at_their_longest_values_fit` |
| E28 | `test_s20_monitoring_limits.py::test_e28_a_damaged_cursor_row_does_not_stop_the_pages` |
| E29 | `test_s20_monitoring_routes.py::test_e29_a_cursor_that_the_server_did_not_make_reaches_no_owner`; `test_s20_monitoring_routes.py::test_e29_controls_each_well_formed_page_request_reaches_the_owner` |
| E30 | `test_s20_monitoring_limits.py::test_e30_a_capture_that_arrives_between_two_pages_hides_no_older_capture` |
| E31 | `test_s20_monitoring_routes.py::test_e31_e33_e37_e45_the_shared_parser_refuses_first` |
| E32 | `test_s20_docs.py::test_e32_the_abbreviated_activation_command_keeps_the_installed_refusal` |
| E33 | `test_s20_monitoring_commands.py::test_e33_e90_a_null_head_creates_and_a_conflict_carries_both_heads`; `test_s20_monitoring_routes.py::test_e33_a_head_outside_its_domain`; `test_s20_monitoring_routes.py::test_e31_e33_e37_e45_the_shared_parser_refuses_first` |
| E34 | `test_s20_monitoring_routes.py::test_e34_e140_a_bad_path_or_method_is_not_found_with_the_reason_of_the_read`; `test_s20_monitoring_routes.py::test_e34_a_bad_topic_key_in_a_command_is_the_first_route_error` |
| E35 | `test_s20_monitoring_routes.py::test_e35_the_body_shape` |
| E36 | `test_s20_monitoring_routes.py::test_e36_e106_a_payload_never_carries_authority_or_configuration` |
| E37 | `test_s20_monitoring_routes.py::test_e31_e33_e37_e45_the_shared_parser_refuses_first` |
| E38 | `test_s20_alert_owners.py::test_e38_a_damaged_volume_method_is_an_unsupported_version`; `test_s20_alert_owners.py::test_e38_damaged_volume_limitations_damage_only_their_field`; `test_s20_alert_owners.py::test_e38_a_damaged_window_withholds_the_counts_and_adds_no_false_limitation` and 10 more |
| E39 | `test_s20_monitoring_commands.py::test_e39_e43_a_time_outside_the_range` |
| E40 | `test_s20_alert_owners.py::test_e40_a_damaged_policy_withholds_and_a_revoked_policy_purges`; `test_s20_monitoring_reads.py::test_e38_e40_a_damaged_policy_and_settings`; `test_s20_recent_owner.py::test_e40_a_damaged_policy_permits_nothing_and_purges_nothing` |
| E41 | `test_s20_alert_owners.py::test_e41_a_judgment_that_does_not_fit_the_inputs_damages_only_itself` |
| E42 | `test_s20_monitoring_reads.py::test_e42_a_sample_kind_needs_a_boolean` |
| E43 | `test_s20_monitoring_commands.py::test_e39_e43_a_time_outside_the_range` |
| E44 | `test_s20_monitoring_reads.py::test_e44_a_version_that_names_no_revision`; `test_s20_polling_owner.py::test_e44_a_next_end_that_python_cannot_hold_needs_a_new_activation` |
| E45 | `test_s20_monitoring_routes.py::test_e31_e33_e37_e45_the_shared_parser_refuses_first` |
| E46 | `test_s20_docs.py::test_e46_the_route_tables_list_the_reads_the_commands_the_shells_and_the_kept_pages` |
| E47 | `test_s20_docs.py::test_e47_an_activation_in_m1_is_a_record_of_the_operator_and_opens_no_gate` |
| E48 | `test_s20_enablement.py::test_e48_e49_e50_no_document_states_that_the_live_page_versions_wait` |
| E49 | `test_s20_enablement.py::test_e48_e49_e50_no_document_states_that_the_live_page_versions_wait` |
| E50 | `test_s20_enablement.py::test_e48_e49_e50_no_document_states_that_the_live_page_versions_wait` |
| E51 | `test_s20_docs.py::test_e51_the_documented_m1_reads_run_as_written`; `test_s20_docs.py::test_e51_the_two_documented_server_starts_give_the_stated_role`; `test_s20_docs.py::test_e51_the_documented_controls_activate_run_and_deactivate` |
| E52 | `test_s20_docs.py::test_e52_each_number_in_the_changed_docs_equals_the_code` |
| E53 | the guard list of this report (22 TEST_CHANGE, all in the approved entries) and the full run |
| E54 | `test_s20_docs.py::test_e54_no_changed_section_makes_a_claim_without_its_bound` |
| E55 | `test_s20_client_display.py::test_e55_e57_e124_each_client_map_equals_its_owner_set`; `test_s20_monitoring_routes.py::test_e55_the_closed_reason_list_has_54_codes` |
| E56 | `monitoring-display.test.mjs::E56: an unknown attempt reason, outcome and limitation show the unknow` |
| E57 | `test_s20_client_display.py::test_e55_e57_e124_each_client_map_equals_its_owner_set`; `test_s20_client_display.py::test_e57_the_reader_sees_one_removed_code` |
| E58 | `test_s20_client_display.py::test_e58_each_reason_that_an_attempt_can_store_has_a_text`; `test_s20_monitoring_reads.py::test_e58_e97_an_attempt_shows_its_stored_receipt` |
| E59 | `test_s20_monitoring_commands.py::test_e59_the_offer_and_the_first_blocker_equal_the_command`; `test_s20_polling_owner.py::test_e59_a_long_query_reaches_the_request_byte_limit_and_an_unusual_valid_query_does_not` |
| E60 | `monitoring-display.test.mjs::E60: each code of each code leaf has a text in EN and KO and no code t`; `monitoring-display.test.mjs::E60: null, the unreadable value, a wrong type and an unknown code each` |
| E61 | `test_s20_recent_owner.py::test_e61_e127_a_plain_request_id_keeps_its_scope_and_stored_digest`; `test_s20_recent_owner.py::test_e61_poll_without_a_version_ignores_the_head` |
| E62 | `test_s20_retirement.py::test_e62_the_inbox_and_the_alert_page_name_the_lower_bound` |
| E63 | `test_s20_monitoring_reads.py::test_e63_no_read_changes_a_row`; `test_s20_recent_owner.py::test_e63_the_snapshot_reads_change_no_row` |
| E64 | `test_s20_monitoring_limits.py::test_e64_the_application_starts_with_no_connection` |
| E65 | `test_s20_docs.py::test_e65_the_refusal_digest_reads_each_monitoring_table_and_sees_one_change` |
| E66 | `test_s20_monitoring_commands.py::test_e66_e152_each_refusal_of_the_local_file_is_one_reason` |
| E67 | `test_s20_monitoring_commands.py::test_e67_a_lost_model_response_is_saved_and_never_sent_again` |
| E68 | `test_s20_monitoring_reads.py::test_e68_e69_both_versions_stay_and_an_unknown_version_is_reported` |
| E69 | `test_s20_monitoring_reads.py::test_e68_e69_both_versions_stay_and_an_unknown_version_is_reported` |
| E70 | `test_s20_monitoring_reads.py::test_e70_a_window_has_the_same_keys_in_each_state` |
| E71 | `test_s20_monitoring_reads.py::test_e118_e71_a_stalled_state_is_equal_in_both_reads` |
| E72 | `test_s20_monitoring_reads.py::test_e72_the_owner_clock_decides_and_not_the_database_clock` |
| E73 | `test_s20_monitoring_reads.py::test_e73_a_retention_end_at_the_read_removes_the_body_and_stays_governed`; `test_s20_recent_owner.py::test_e73_a_body_whose_retention_ends_at_the_read_is_gone_and_leaves_no_expiry` |
| E74 | `test_s20_monitoring_commands.py::test_e74_a_replay_returns_the_saved_version_and_a_changed_body_conflicts`; `test_s20_recent_owner.py::test_e74_the_same_m1_id_with_another_setting_conflicts` |
| E75 | `test_s20_monitoring_commands.py::test_e75_e76_the_receipts_and_replays_of_an_activation_and_a_pause` |
| E76 | `test_s20_monitoring_commands.py::test_e75_e76_the_receipts_and_replays_of_an_activation_and_a_pause`; `test_s20_polling_owner.py::test_e76_a_late_pause_of_an_old_activation_leaves_the_new_one_enabled` |
| E77 | `test_s20_monitoring_commands.py::test_e77_e125_a_collected_end_reopens_before_every_other_check` |
| E78 | `test_s20_monitoring_commands.py::test_e128_e78_the_receipts_of_the_assessment_commands` |
| E79 | `test_s20_monitoring_limits.py::test_e79_the_app_serves_the_routes_and_refuses_a_foreign_request_before_the_body` |
| E80 | `test_s20_polling_owner.py::test_e80_two_activations_at_one_time_leave_one_enabled_row` |
| E81 | `test_s20_monitoring_commands.py::test_e81_a_collection_waits_for_a_save_and_then_conflicts`; `test_s20_recent_owner.py::test_e81_poll_reads_the_version_under_the_lock_that_the_save_holds` |
| E82 | `test_s20_monitoring_commands.py::test_e82_a_pause_while_the_worker_waits_discards_the_response` |
| E83 | `monitoring-parity.test.mjs::E83: the nine tests cover each item P01-P114` |
| E84 | `monitoring.test.mjs::E84: one timer shows what a second writer changed, with one read for e` |
| E85 | `monitoring.test.mjs::E85: a governed view ends at the deadline of its own response; an erro` |
| E86 | `monitoring.test.mjs::E86: a late answer of a closed or replaced key changes nothing` |
| E87 | `monitoring-form.test.mjs::AC15, E87: the default profile explores each order of events to depth ` |
| E88 | `monitoring-form.test.mjs::E88: a lost save of topic A stays unknown while topic B is saved, and `; `monitoring.test.mjs::E88: an unknown save of topic A stays unknown while topic B is saved, ` |
| E89 | `monitoring-form.test.mjs::E89, E146: a newer version closes the confirmation, and a confirmation`; `monitoring.test.mjs::E89, E154: a newer version closes the confirmation, says so, sends not` |
| E90 | `monitoring-form.test.mjs::E90: keep mine saves the edits over the version of a second tab`; `monitoring.test.mjs::E90: the second of two tabs gets the conflict, keeps its text and save`; `test_s20_monitoring_commands.py::test_e33_e90_a_null_head_creates_and_a_conflict_carries_both_heads` |
| E91 | `test_s20_client_values.py::test_e91_e92_the_recorded_values_have_the_real_shape` |
| E92 | `monitoring-display.test.mjs::E92: each value of each recorded real body has its schema leaf, a text`; `test_s20_client_values.py::test_e91_e92_the_recorded_values_have_the_real_shape`; `test_s20_client_values.py::test_e92_the_shape_sees_a_missing_key_and_another_type` |
| E93 | review of the S20 tests: expected counts, ratios and times are literals (`test_s20_monitoring_reads.py`, `test_s20_monitoring_commands.py`) |
| E94 | review of the S20 tests: list assertions compare the whole list or its length |
| E95 | `test_s20_docs.py::test_e95_one_stored_boolean_decides_the_count_bound_and_the_sample_kind` |
| E96 | process row: no later decision changed a value of the contract |
| E97 | `test_s20_monitoring_reads.py::test_e58_e97_an_attempt_shows_its_stored_receipt`; `test_s20_monitoring_reads.py::test_ac2_e97_the_documents_equal_the_owner_values` |
| E98 | `test_s20_monitoring_reads.py::test_e98_e150_the_offline_journey_of_s20_a01` |
| E99 | `test_s20_monitoring_commands.py::test_e99_e100_e101_the_s20_a02_journey` |
| E100 | `test_s20_monitoring_commands.py::test_e99_e100_e101_the_s20_a02_journey`; `test_s20_polling_owner.py::test_e100_an_attempted_interval_does_not_start_again` |
| E101 | `test_s20_monitoring_commands.py::test_e99_e100_e101_the_s20_a02_journey` |
| E102 | `test_s20_monitoring_reads.py::test_e102_e103_e150_lower_bounds_and_saturated_baselines` |
| E103 | `test_s20_monitoring_reads.py::test_e102_e103_e150_lower_bounds_and_saturated_baselines` |
| E104 | `test_s20_monitoring_reads.py::test_e104_a_saturated_window_supports_only_a_crossing` |
| E105 | `test_s20_enablement.py::test_e105_the_review_application_has_the_live_page_versions_and_an_omitted_argument_is_version_1` |
| E106 | `test_s20_docs.py::test_e106_no_query_configuration_key_or_flag_selects_a_method_version`; `test_s20_monitoring_routes.py::test_e36_e106_a_payload_never_carries_authority_or_configuration` |
| E107 | `monitoring.test.mjs::E107, E108: a revocation removes every governed value, and no language`; `test_s20_monitoring_reads.py::test_e107_lost_support_keeps_the_identity_and_removes_every_governed_value` |
| E108 | `monitoring.test.mjs::E107, E108: a revocation removes every governed value, and no language` |
| E109 | `monitoring.test.mjs::E109: Escape closes the open confirmation from each focus and returns ` |
| E110 | `monitoring.test.mjs::E110: Enter in a field or a select starts no command and loads no page` |
| E111 | `monitoring.test.mjs::E111: markup in stored text stays text` |
| E112 | `monitoring.test.mjs::E112: each selection pushes one entry, the inspector follows the URL, ` |
| E113 | `monitoring.test.mjs::E113: an invalid or repeated key selects nothing and sends no request;` |
| E114 | `monitoring.test.mjs::E114: the inspector links the kept English pages only when they exist` |
| E115 | `test_s20_enablement.py::test_e115_the_owner_record_names_the_owner_the_date_the_decision_the_scope_and_the_three_rules` |
| E116 | `test_s20_monitoring_commands.py::test_e116_e133_the_window_limit`; `test_s20_polling_owner.py::test_e116_the_window_limit_blocks_the_activation` |
| E117 | `test_s20_polling_owner.py::test_e117_every_blocker_that_applies_is_listed_in_the_command_order` |
| E118 | `test_s20_monitoring_reads.py::test_e118_e71_a_stalled_state_is_equal_in_both_reads`; `test_s20_polling_owner.py::test_e118_an_end_older_than_seven_days_stalls_the_activation` |
| E119 | `test_s20_polling_owner.py::test_e119_the_longest_window_that_the_live_route_can_read` |
| E120 | `test_s20_polling_owner.py::test_e120_the_default_activation_keeps_its_result_and_the_read_shows_the_stall` |
| E121 | `test_s20_polling_owner.py::test_e121_the_attempt_limit_stalls_an_activation_and_blocks_the_next` |
| E122 | `test_s20_polling_owner.py::test_e122_the_observation_limit_counts_at_most_ten_new_records` |
| E123 | `test_s20_polling_owner.py::test_e123_a_window_of_the_offline_collection_lifts_the_window_limit_for_its_own_end` |
| E124 | `test_s20_client_display.py::test_e55_e57_e124_each_client_map_equals_its_owner_set` |
| E125 | `test_s20_monitoring_commands.py::test_e77_e125_a_collected_end_reopens_before_every_other_check`; `test_s20_recent_owner.py::test_e125_an_existing_window_reopens_outside_the_end_rules_and_after_a_cadence_edit` |
| E126 | `test_s20_monitoring_commands.py::test_e126_e133_the_collection_limits_and_their_offer`; `test_s20_recent_owner.py::test_e126_the_observation_limit_counts_only_new_records` |
| E127 | `test_s20_recent_owner.py::test_e127_an_m1_request_id_names_one_revision_of_the_workspace`; `test_s20_recent_owner.py::test_e61_e127_a_plain_request_id_keeps_its_scope_and_stored_digest` |
| E128 | `test_s20_monitoring_commands.py::test_e128_e78_the_receipts_of_the_assessment_commands`; `test_s20_monitoring_commands.py::test_e128_each_receipt_has_exactly_the_eight_keys` |
| E129 | `test_s20_polling_owner.py::test_e129_a_pause_works_when_the_settings_and_the_policy_are_damaged` |
| E130 | `monitoring-form.test.mjs::E130: the result of a pause names the activation of the tab, and the n`; `monitoring.test.mjs::E130: a pause of an activation that another tab replaced names the pau` |
| E131 | `test_s20_monitoring_commands.py::test_e131_e132_the_topic_and_revision_limits_and_the_policy` |
| E132 | `test_s20_monitoring_commands.py::test_e131_e132_the_topic_and_revision_limits_and_the_policy` |
| E133 | `test_s20_monitoring_commands.py::test_e126_e133_the_collection_limits_and_their_offer`; `test_s20_monitoring_commands.py::test_e116_e133_the_window_limit`; `test_s20_recent_owner.py::test_e133_the_collection_predicate_and_the_command_share_the_row_limits` |
| E134 | `test_s20_alert_owners.py::test_e134_the_volume_limits_stop_the_offer_and_the_command_together`; `test_s20_alert_owners.py::test_e134_the_controversy_limits_stop_the_offer_and_the_command_together` |
| E135 | `test_s20_alert_owners.py::test_e135_an_unready_model_refuses_before_the_claim_and_the_same_request_runs_later`; `test_s20_monitoring_commands.py::test_e135_a_model_that_is_not_ready` |
| E136 | `test_s20_alert_owners.py::test_e136_detect_keeps_the_blocked_claim_for_the_installed_callers` |
| E137 | `test_s20_alert_owners.py::test_e137_a_request_after_a_threshold_change_conflicts`; `test_s20_monitoring_commands.py::test_e137_a_replay_after_a_configuration_change_conflicts` |
| E138 | `test_s20_alert_owners.py::test_e138_the_topic_filter_reads_the_topic_of_the_detection_window` |
| E139 | `test_s20_monitoring_routes.py::test_e139_an_unknown_or_repeated_query_key_is_the_first_error` |
| E140 | `test_s20_monitoring_routes.py::test_e34_e140_a_bad_path_or_method_is_not_found_with_the_reason_of_the_read` |
| E141 | `monitoring-form.test.mjs::E141: only the request ID of the save proves it, not equal settings` |
| E142 | `monitoring-form.test.mjs::E142: a lost collection offers the resend and the discard, and no chec` |
| E143 | `monitoring-form.test.mjs::E143: each accepted or duplicate result starts one read, a refusal sta` |
| E144 | `monitoring-form.test.mjs::E144, E145: an existing key offers only its topic, and the draft of th`; `monitoring.test.mjs::E144, E145: an existing key keeps the draft and offers to open the top` |
| E145 | `monitoring-form.test.mjs::E144, E145: an existing key offers only its topic, and the draft of th`; `monitoring.test.mjs::E144, E145: an existing key keeps the draft and offers to open the top` |
| E146 | `monitoring-form.test.mjs::E89, E146: a newer version closes the confirmation, and a confirmation`; `monitoring.test.mjs::E146: the confirmation shows the version and the first interval as tex` |
| E147 | `test_s20_monitoring_routes.py::test_e147_a_confirmation_that_is_not_a_boolean`; `test_s20_monitoring_routes.py::test_e147_a_refused_confirmation` |
| E148 | `monitoring.test.mjs::E148: a history has no form; its filter pushes one entry, starts one r` |
| E149 | `test_s20_monitoring_reads.py::test_e149_a_changed_sentence_shows_no_text` |
| E150 | `test_s20_monitoring_reads.py::test_e98_e150_the_offline_journey_of_s20_a01`; `test_s20_monitoring_reads.py::test_e102_e103_e150_lower_bounds_and_saturated_baselines` |
| E151 | `test_s20_recent_owner.py::test_e151_a_time_outside_the_reader_range_is_invalid_and_writes_nothing`; `test_s20_recent_owner.py::test_e151_control_times_inside_the_range_keep_their_result`; `test_s20_recent_owner.py::test_e151_control_a_naive_time_keeps_its_own_code` |
| E152 | `test_s20_monitoring_commands.py::test_e66_e152_each_refusal_of_the_local_file_is_one_reason` |
| E153 | the named suites, which have no edit in this ticket (full run) |
| E154 | `monitoring.test.mjs::E89, E154: a newer version closes the confirmation, says so, sends not`; `monitoring.test.mjs::E154: after each activation or pause result the focus is on the pollin` |
| E155 | `monitoring.test.mjs::E155: a malformed address shows the not-found text and sends no reques`; `test_s20_retirement.py::test_ac11_e155_each_shell_address_serves_m1_and_an_empty_or_extra_segment_is_404` |
| E156 | `test_s20_alert_owners.py::test_e19_e156_the_history_pages_hold_each_assessment_one_time_in_descending_id_order`; `test_s20_polling_owner.py::test_e156_activations_with_one_equal_time_are_in_id_order`; `test_s20_recent_owner.py::test_e156_captures_order_equal_times_by_id_with_the_null_times_last` |
| E157 | `test_s20_monitoring_limits.py::test_e157_the_newest_fifty_snapshot_questions` |
| E158 | `test_s20_monitoring_limits.py::test_e158_each_owner_exception_and_code_gives_its_fault` |
| E159 | `test_s20_polling_owner.py::test_e159_an_old_first_end_inside_seven_days_can_run` |
