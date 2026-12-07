# S12 r1 implementor report: campaign decisions

Goal: a marketer creates a campaign through the C1 client and the public `/api/v1` routes R1–R17, and gets an automatically saved, supported shortlist. The marketer can curate the shortlist and can regenerate it explicitly after new knowledge. The legacy English-only campaign forms are retired after parity.

- Ticket base: `5460afeec3b5c26901d48767cdc8d208e706d04f`. Final head: ``9aaff6a` (code); the report commit follows and changes only `.scratch/``.
- Contract: `.scratch/pilot-roadmap/contracts/S12-contract.md` has 17 ACs and 74 rows (E01–E74). The request text says "11 ACs, 59 rows E01-E59". That count does not agree with the contract file. I implemented the contract file (17 ACs, 74 rows).
- Constraints: `.scratch/pilot-roadmap/reviews/S12-constraints.md` (20 lines). S12-E39 overrides row E39: server 1 uses `fail_calls` {1, 2}.
- Lessons applied (control checkout `implementor.jsonl`): IMPLEM-007, 010, 011 (one total boundary for the save-first admission), 015, 017 (one test per row, with a row map), 019, 020, 021, 022 (literal expected values from the fixture table), 023. Catalog rows applied: C3.7, C4.5, C8.3 and C8.4.
- Design and code maps: `S12-impl-design.md`, `S12-impl-codemap.md`, `S12-impl-legacy-uses.md`. Agent reports: `S12-agent-{A1,A2,B,C,D}-report.md`. They hold the full row-to-test maps.

## Commits (product, tests and docs; base..head)

- `6bdcd69` test(s12): client decision screens, reason map and decisions catalog (E34, E36, E59, E60, AC13, AC14)
- `8944ecb` feat(s12): client decision screens, campaign reason map and decisions catalog
- `c7a82ec` test(s12): A1 command, history and regeneration tests over the F12 fixtures
- `2bed09c` feat(s12): error reason and head detail in the API error envelope
- `a3b8923` feat(s12): source-free campaign history reads and save-first disposition
- `3b3fb3e` feat(s12): decision facade with commands R1-R8 and source-free reads
- `864de72` test(s12): D docs tests for AC17 and rows E29-E33
- `5999b9c` docs(s12): campaign decision routes, screens, retired legacy routes and S12 agent rules
- `3e9e2a7` test(s12): governed comparison R13 and shortlist R14 reads (AC5-AC7, AC11, AC12, E01-E74 A2 rows)
- `5318cca` feat(s12): governed comparison page R13 and shortlist view R14
- `5eed89b` test(s12): E50 parity of each retired campaign route on the new screens, and client retirement follow-ups
- `cc3968f` feat(s12): campaign page links, curation prefill from the source revision and digit-leading ID codes
- `d6674ac` test(s12): E41 transport refusals on S12 paths carry error.reason and write nothing
- `c50051b` feat(s12): server transport refusals on S12 paths carry error.reason
- `c3bcd2e` test(s12): E64 route list is exactly the S10 routes plus R1-R17
- `758b232` test(s12): E59 support withdrawal through the real server and the client modules
- `bae8c00` test(s12): AC15 retired routes return 404, E61 dataset-comparison page and new screen links
- `ccbf45b` test(s12): client HTTP checks fail without Node instead of a skip
- `27b46d7` feat(s12): retire the legacy campaign forms after parity and move their tests to /api/v1
- `0b88fc6` docs(s12): task link on the campaign history screen, transport refusal reasons and the dataset-comparison page
- `9061b58` docs(s12): name the module-mode suffixes as text after the last tracked .js file is removed
- `f09dce7` test(s12): the client HTTP script ends without process.exit, which the test guard refuses
- `4bea4d1` test(s12): keep interpretation model and method owner assertions as owner reads after the route migration
- `9aaff6a` fix(s12): decision screens read API codes from registry.mjs, as the H3 client literal scan requires

Scratch commits (design, agent reports, this report) are in `.scratch/` only.

## Files (base..head, outside `.scratch/`; added, deleted or modified)

- `docs/architecture.md` (+5 -3)
- `docs/campaigns.md` (+41 -5)
- `docs/client-review-checklist.md` (+14 -0)
- `docs/development.md` (+1 -1)
- `docs/local-review.md` (+165 -65)
- `docs/planning.md` (+1 -1)
- `docs/tasks.md` (+1 -1)
- `docs/user-guide.md` (+19 -19)
- `src/smi_campaigns/AGENTS.md` (+2 -0)
- `src/smi_campaigns/reads.py` (+681 -0)
- `src/smi_campaigns/store.py` (+7 -25)
- `src/smi_review/AGENTS.md` (+8 -10)
- `src/smi_review/api/AGENTS.md` (+5 -3)
- `src/smi_review/api/contracts.py` (+23 -4)
- `src/smi_review/api/router.py` (+23 -8)
- `src/smi_review/app.py` (+14 -185)
- `src/smi_review/decisions/__init__.py` (+43 -0)
- `src/smi_review/decisions/commands.py` (+363 -0)
- `src/smi_review/decisions/faults.py` (+73 -0)
- `src/smi_review/decisions/governed.py` (+202 -0)
- `src/smi_review/decisions/history.py` (+159 -0)
- `src/smi_review/decisions/text.py` (+18 -0)
- `src/smi_review/http.py` (+2 -2)
- `src/smi_review/inbox_views.py` (+6 -54)
- `src/smi_review/planning_views.py` (+3 -3)
- `src/smi_review/server.py` (+1 -1)
- `src/smi_review/static/client/AGENTS.md` (+3 -1)
- `src/smi_review/static/client/api.mjs` (+3 -1)
- `src/smi_review/static/client/catalogs.mjs` (+644 -2)
- `src/smi_review/static/client/decision-briefs.mjs` (+499 -0)
- `src/smi_review/static/client/decision-results.mjs` (+500 -0)
- `src/smi_review/static/client/decision-text.mjs` (+155 -0)
- `src/smi_review/static/client/decision-ui.mjs` (+191 -0)
- `src/smi_review/static/client/decisions.mjs` (+94 -0)
- `src/smi_review/static/client/entry.mjs` (+13 -2)
- `src/smi_review/static/client/workspace.mjs` (+2 -3)
- `src/smi_review/static/review.js` (+0 -56)
- `src/smi_review/task_views.py` (+1 -1)
- `src/smi_review/views.py` (+18 -322)
- `src/smi_tasks/campaigns/AGENTS.md` (+2 -0)
- `src/smi_tasks/campaigns/__init__.py` (+100 -5)
- `tests/client/decisions-catalog.test.mjs` (+158 -0)
- `tests/client/decisions-http.mjs` (+87 -0)
- `tests/client/decisions-retirement.test.mjs` (+139 -0)
- `tests/client/decisions.test.mjs` (+574 -0)
- `tests/client/http-integration.mjs` (+4 -4)
- `tests/client/workspace.test.mjs` (+5 -5)
- `tests/decisions_support.py` (+519 -0)
- `tests/test_campaign_coverage.py` (+36 -32)
- `tests/test_campaign_regeneration.py` (+94 -85)
- `tests/test_criteria_interpretation.py` (+49 -44)
- `tests/test_current_comparisons.py` (+33 -43)
- `tests/test_decisions_commands.py` (+684 -0)
- `tests/test_decisions_docs.py` (+289 -0)
- `tests/test_decisions_governed.py` (+421 -0)
- `tests/test_decisions_governed_bounds.py` (+138 -0)
- `tests/test_decisions_governed_shortlist.py` (+491 -0)
- `tests/test_decisions_history.py` (+300 -0)
- `tests/test_decisions_parity.py` (+337 -0)
- `tests/test_decisions_regeneration.py` (+242 -0)
- `tests/test_decisions_retirement.py` (+117 -0)
- `tests/test_decisions_revocation_http.py` (+80 -0)
- `tests/test_decisions_transport.py` (+64 -0)
- `tests/test_monitoring_planning.py` (+8 -6)
- `tests/test_operator_commands.py` (+12 -11)
- `tests/test_pilot_configuration.py` (+15 -14)
- `tests/test_ranked_recommendations.py` (+37 -36)
- `tests/test_recommendations.py` (+29 -34)
- `tests/test_review.py` (+174 -155)
- `tests/test_shortlist_curation.py` (+63 -82)
- `tests/test_workspace_http.py` (+5 -4)

## Per-AC evidence

Each AC lists its contract rows and the number of named tests found for the AC and its rows, with examples. The agent reports hold the full row-to-test maps. All 17 ACs and all 74 rows have at least one named test. E63 is covered by the three `test_e37_e63_*` tests in `tests/test_decisions_commands.py`.

- AC1 (rows E01, E12, E16, E21, E22, E64, E65, E71): 12 tests, e.g. `test_decisions_governed.py::test_ac1_explicit_selection_is_used_by_r4_and_r5_and_r12_offers_it`; `test_decisions_governed.py::test_ac1_non_canonical_path_ids_are_400`; `test_decisions_governed.py::test_e01_selected_interpretation_adds_c_topic_and_keeps_the_human_scope`; `test_decisions_commands.py::test_e12_include_synthetic_in_any_command_payload_is_refused`
- AC2 (rows E18, E41, E55): 6 tests, e.g. `test_decisions_commands.py::test_e18_invalid_expected_brief_head_is_400_and_rows_unchanged`; `test_decisions_commands.py::test_e41_each_refused_command_leaves_every_table_byte_identical`; `test_decisions_transport.py::test_e41_transport_refusals_of_an_s12_command_have_reason_null_and_write_nothing`; `test_decisions_transport.py::test_e41_transport_refusals_of_an_s10_route_keep_the_s10_error_object`
- AC3 (rows E19, E34, E35): 7 tests, e.g. `test_decisions_commands.py::test_e34_every_listed_reason_maps_by_the_ac3_table_and_keeps_its_code`; `test_decisions_governed.py::test_ac3_unknown_comparison_and_shortlist_are_404_with_reason`; `decisions-catalog.test.mjs::e34 each AC3 reason has one client map entry with its own EN and KO text`; `test_decisions_commands.py::test_e19_selections_outside_the_comparison_are_refused`
- AC4 (rows E05, E65, E71): 3 tests, e.g. `test_decisions_commands.py::test_e05_ranked_recommendation_without_a_model_route_is_blocked_with_no_shortlist`; `test_decisions_commands.py::test_e65_curation_without_confirmed_true_saves_nothing`; `test_decisions_commands.py::test_e71_empty_selection_with_confirmed_false_saves_nothing`
- AC5 (rows E11, E13, E23, E24, E37, E40, E43, E44, E52): 26 tests, e.g. `test_decisions_governed_shortlist.py::test_ac5_deterministic_shortlist_read_has_every_key_and_the_fixture_values`; `test_decisions_governed_shortlist.py::test_ac5_ranked_shortlist_has_the_ranking_metadata_and_no_unranked_limit`; `test_decisions_governed_shortlist.py::test_e11_successor_ids_list_the_curation_and_the_regeneration`; `test_decisions_regeneration.py::test_e11_curated_revision_keeps_its_source_and_regeneration_uses_the_saved_method`
- AC6 (rows E01, E02, E08, E14, E24, E69): 16 tests, e.g. `test_decisions_governed.py::test_ac6_page_has_the_top_level_values_once_and_compact_candidates`; `test_decisions_governed.py::test_e01_selected_interpretation_adds_c_topic_and_keeps_the_human_scope`; `test_decisions_governed.py::test_e02_publication_from_after_a3_removes_a3`; `test_decisions_governed_bounds.py::test_e08_a1_older_than_the_150_newest_publications_is_a_candidate`
- AC7 (rows E44): 3 tests, e.g. `test_decisions_governed_shortlist.py::test_ac7_shortlist_statement_has_the_ten_keys_and_the_fixture_values`; `test_decisions_governed.py::test_ac7_comparison_statement_has_the_ten_keys_and_the_fixture_values`; `test_decisions_governed_shortlist.py::test_e44_four_states_have_the_same_keys_and_ten_statement_keys`
- AC8 (rows E04, E07, E09, E15, E24, E27, E28, E40, E62, E66, E67, E68, E70, E73): 24 tests, e.g. `decisions.test.mjs::ac13 brief bounds (AC8) are hints only: the form shows them and still sends the value uncut`; `test_decisions_history.py::test_e04_history_limit_is_1_to_50`; `test_decisions_history.py::test_e07_brief_history_pages_newest_first_by_version`; `test_decisions_history.py::test_e09_shortlist_history_of_21_revisions_pages_20_then_1`
- AC9 (rows E37, E39, E42, E63): 10 tests, e.g. `test_decisions_commands.py::test_e37_e63_r5_and_r7_report_each_disposition_unchanged`; `test_decisions_commands.py::test_e37_e63_refused_and_not_needed_dispositions_are_unchanged_by_r7`; `test_decisions_commands.py::test_e37_e63_not_needed_disposition_for_sufficient_coverage`; `test_decisions_governed_shortlist.py::test_e37_r14_reports_each_disposition_unchanged`
- AC10 (rows E05, E10, E11, E54, E58, E72): 8 tests, e.g. `test_decisions_regeneration.py::test_ac10_new_request_with_old_heads_after_a_successor_is_a_shortlist_conflict`; `test_decisions_commands.py::test_e05_ranked_recommendation_without_a_model_route_is_blocked_with_no_shortlist`; `test_decisions_regeneration.py::test_e10_ranked_original_is_blocked_after_the_model_configuration_is_removed`; `test_decisions_governed_shortlist.py::test_e11_successor_ids_list_the_curation_and_the_regeneration`
- AC11 (rows E38, E56): 6 tests, e.g. `test_decisions_governed_shortlist.py::test_ac11_withdrawn_selected_input_keeps_identity_and_nulls_its_values`; `test_decisions_governed_shortlist.py::test_ac11_ranked_original_marks_its_assessment_for_review_after_an_input_withdrawal`; `test_decisions_governed_shortlist.py::test_ac11_all_support_withdrawn_is_governed_with_ids_and_positions`; `test_decisions_governed.py::test_e38_r13_r14_and_the_inspector_report_one_withdrawn_member_unavailable`
- AC12 (rows E03, E52, E53, E57, E74): 6 tests, e.g. `test_decisions_governed.py::test_ac12_judgments_follow_the_fixture_claims_and_a2_is_eligible`; `test_decisions_commands.py::test_e03_added_required_criterion_selects_a_subset_here_empty`; `test_decisions_governed_shortlist.py::test_e52_a2_is_selected_and_every_gap_list_has_fees_and_audience_geography`; `test_decisions_commands.py::test_e53_unmet_required_criterion_saves_empty_automated_then_empty_confirmed_human_revision`
- AC13 (rows E59, E60): 18 tests, e.g. `decisions.test.mjs::ac13 query keys: canonical UUIDs and known views only; a bad value shows not found and sends no request`; `decisions.test.mjs::ac13 new brief: one R1 command with the exact brief document, then the interpretation view in one history entry`; `decisions.test.mjs::ac13 brief bounds (AC8) are hints only: the form shows them and still sends the value uncut`; `decisions.test.mjs::ac13 a failure after a possible effect keeps the handle; only the person sends it again`
- AC14 (rows E34, E36, E60): 7 tests, e.g. `decisions-catalog.test.mjs::ac14 decisions keys: identical EN/KO keys and placeholders; one key per status, label, code and view state`; `decisions-catalog.test.mjs::ac14 every finite decisions map entry has EN and KO text and unknown codes fall back`; `test_decisions_commands.py::test_e34_every_listed_reason_maps_by_the_ac3_table_and_keeps_its_code`; `decisions-catalog.test.mjs::e34 each AC3 reason has one client map entry with its own EN and KO text`
- AC15 (rows E50, E61): 23 tests, e.g. `test_decisions_retirement.py::test_ac15_each_retired_route_returns_404_and_writes_nothing`; `test_decisions_retirement.py::test_ac15_home_and_recovery_link_to_the_new_brief_screen`; `test_decisions_retirement.py::test_ac15_inbox_planning_and_task_pages_link_to_the_new_screens`; `decisions-retirement.test.mjs::ac15 campaign history links to the task form, the planning page and the frozen-dataset form in EN and KO`
- AC16 (rows E51, E67, E73): 3 tests, e.g. `test_decisions_governed.py::test_e51_journey_reopens_the_same_values_after_a_restart`; `test_decisions_history.py::test_e67_original_input_of_2001_is_returned_in_full_and_other_text_within_bounds`; `test_decisions_history.py::test_e73_original_input_of_20000_survives_restart_uncut`
- AC17 (rows E29, E30, E31, E32, E33): 17 tests, e.g. `test_decisions_docs.py::test_e29_local_review_lists_the_seventeen_s12_routes`; `test_decisions_docs.py::test_e29_every_registered_s12_route_is_in_the_local_review_table`; `test_decisions_docs.py::test_e29_the_documented_reason_list_equals_the_closed_server_list`; `test_decisions_docs.py::test_e29_local_review_states_envelope_receipts_errors_and_save_first`

## Existing test files changed (approved set only)

The owner approved 15 files (answers/OWNER-2026-12-07-s12-q11.md). I changed 14 of them. `tests/test_completion_inbox.py` has no change. No other test, helper or fixture that exists at the base has a change. `conftest.py`, `tools/check.py`, `pyproject.toml` and CI have no change.

The exact edit lines of each file are in `.scratch/pilot-roadmap/implementor/S12-agent-C-test-edits.md`. That file is generated from `git diff -U0`. It has the hunks of commit `27b46d7` and, at its end, the hunks of commit `4bea4d1`.

| File | Hunks (27b46d7) | Hunks (4bea4d1) |
|---|---|---|
| tests/test_review.py | 35 | 0 |
| tests/test_recommendations.py | 7 | 0 |
| tests/test_ranked_recommendations.py | 10 | 0 |
| tests/test_campaign_coverage.py | 11 | 0 |
| tests/test_criteria_interpretation.py | 10 | 2 |
| tests/test_current_comparisons.py | 14 | 0 |
| tests/test_shortlist_curation.py | 14 | 0 |
| tests/test_campaign_regeneration.py | 20 | 2 |
| tests/test_operator_commands.py | 4 | 0 |
| tests/test_pilot_configuration.py | 8 | 0 |
| tests/test_monitoring_planning.py | 2 | 0 |
| tests/test_workspace_http.py | 4 | 0 |
| tests/client/workspace.test.mjs | 3 | 0 |
| tests/client/http-integration.mjs | 4 | 0 |
| tests/test_completion_inbox.py | 0 | 0 |

Each edit replaces a call to a retired route with a call to an S12 route (`/api/v1`), with a direct owner call, or with the new `GET /campaigns/{id}/dataset-comparison` page. The owner assertions stay. Changes of the asserted form follow from the API:

- Form status 422 becomes the API status 400, 403 or 409 with `error.reason`.
- Selection positions in R6 are 0-based list order. The legacy form used 1-based position fields.
- Some assertions read values that no S12 route returns. `4bea4d1` keeps them as owner reads: the interpretation model `synthetic-responses-model-v1`, the model revision `synthetic-model-revision-v1` and `campaign-criteria-responses-v1` (from `CampaignStore.read_interpretation(...)['configuration']`), and `model_route_unavailable` (from `interpretation_capability`). `cost_allowance_exhausted` stays asserted on the owner view and on the task page.
- Some assertions were removed because their subject does not exist after the retirement. These are English labels of the retired pages, HTML escaping of the retired pages (the JSON reads return the raw value and the tests assert it), the preserved form fields after an error, and `invalid_selection_order`. At the base, the legacy form parser raised that value (`src/smi_review/app.py:94` at `5460afe`). No owner raises it, and the R6 list payload cannot express a bad position. The value stays in `REASONS` and in the client reason map.

The static guard (`tools/check.py --static --base 5460afe`) reports 48 TEST_CHANGE and 199 ASSERTION_CHANGE lines, all in the 14 approved files. It reports 5 PROTECTED_CHANGE lines.

## Protected paths changed

- `src/smi_review/AGENTS.md`
- `src/smi_review/api/AGENTS.md`
- `src/smi_review/static/client/AGENTS.md`
- `src/smi_campaigns/AGENTS.md`
- `src/smi_tasks/campaigns/AGENTS.md`

Each `CLAUDE.md` symlink stays unchanged and points to its `AGENTS.md`.

## Check record

- Command: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-r1`.
- Run `implementor-20261207142527-95443` at `9aaff6a`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/9aaff6a96abf-1796621130648551000-2775bfd7692a431b904ff6fca149188d.json`.
- Exit code 1 (CHECK_FAILED at the guard). `valid: true`, `source_unchanged: true`, stages `python: not_run`, `node: not_run`.
- Diagnostics: only PROTECTED_CHANGE (the 5 AGENTS.md paths) and TEST_CHANGE / ASSERTION_CHANGE (the 14 approved files).
- An earlier record at `a8e873f` (run `implementor-20261207125641-17245`, `.../check-records/a8e873ff85ca-1796615803865820000-963ad71dc5f447fca7768f69ac38f95d.json`) had the same result. `9aaff6a` replaces it, because the code changed after the first full run.
- After the guard, the later static stages pass when I run them one by one at the head: ruff, mypy (18 changed files, no issues), import contracts (11 kept, 0 broken), `tools/check_docs.py`, `tools/check_client.mjs`.

## Full suite and Node stage

Full suite (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`, serial):

- Run 2 (evidence at the final code head `9aaff6a`): run `implementor-20261207142547-96089`, wrapper exit 0, 5918 passed, 0 failed, 0 errors, 0 skipped, in 4304 s (1:11:44).
- Run 1 at `a8e873f`: run `implementor-20261207125708-18234`, wrapper exit 1, 5917 passed, 1 failed (`tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module`), in 5098 s. Fixed in `9aaff6a`.
- Commits after `9aaff6a` change only `.scratch/`.

Node stage (`node --test tests/client/*.test.mjs`, as `tools/check.py` runs it) at `9aaff6a`: 95 tests, 95 passed, 0 failed.

## Known limits

- R14 with 50 large criteria and 100 selected items can be larger than 1 MiB (agent A2). The fixtures stay below the limit.
- R12 does not return the model name, the model revision or the schema version. The tests read them through the owner.
- The new brief screen does not prefill the default catalog. The legacy form did (`default_catalog_id`).
- The R14 disposition has no task progress reason. The task page shows it.
- E24 text leaves: the tamper value `"x"` is a readable string, so the tests skip that one value for the brief `objective` and the ranking `{model}` leaf.
- A whole-value tamper of the ranking `configuration` sets `method_version` and `ranking_profile` to null in the R14 `execution_profile`. A leaf tamper of `{model}` leaves them unchanged.
- R14 cuts account-key fields at 100 code points and `selected[].reason` at 500. The contract names the 100 cut only for R13.
- `recommend` is unchanged. The save-first behavior is in the new `recommend_with_disposition`, because an existing test asserts that `recommend` raises on an interrupted admission.
- The R8 receipt adds `disposition`, and R5 and R7 add `data.links.retry_discovery_admission` for `not_recorded` (needed by E39 and AC9).
- Known-account bound reasons are `invalid_brief.known_account_<field>`. The router sets `error.reason` only for a route with the same method and pattern, because S10 `GET /campaigns` and R1 `POST /campaigns` share a path.
- Process deviation: agent D ran `tests/test_runtime_docs.py` once outside the managed wrapper. It passed. No managed run was stopped.
- The first full run found one failure: `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module`. The new decision screens had API code literals. Commit `9aaff6a` reads them from `registry.mjs`. The second full run is the evidence at the final code head.
- S11 issues R2-C1 and R2-C3: S12 does not change `src/smi_ingestion/runner.py`, so they stay open.
