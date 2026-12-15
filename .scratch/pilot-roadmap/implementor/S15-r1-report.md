# S15 implement — round 1 report (Implementor)

Goal: install saved conversations (S15, contract `.scratch/pilot-roadmap/contracts/S15-contract.md`, 17 ACs, rows E01–E111) on the existing answer owner, with K1 reads and commands, the conversation screen and the retirement of the question form and the answer page.

Base `0c17ac1c4cef7995c941dc4943cdbb42b757868c`; branch `integration/pilot-roadmap`; not pushed.

## Commits (oldest first)

| SHA | Subject |
| --- | --- |
| 24267007 | test(S15): failing tests of the conversation owner, K1 routes, retention and client |
| 46bd04e7 | refactor(stored_json): one marked JSON loader for stored task and answer documents |
| 9abf7493 | feat(assistant): question context port, question removal and answer lookup |
| 1da2f57a | feat(assistant): conversation owner with four tables |
| b56fa06d | feat(review): K1 conversation reads and commands, [conversations] settings and expiry command |
| bac7f40c | feat(client): conversation screen, composer and one S15 display schema |
| 349831b7 | test(S15): parity of the retired question form and answer page (rendered the retired views) |
| 8e233461 | test(S15): retirement of the question form and the Risk flags test moves |
| f01aa789 | feat(review): retire the question form and the answer page |
| 243dfd60 | docs(S15): conversations, question removal, K1 routes and the retired form |
| e5a27739 | test(S15): docs state the S15 numbers and no retired flow phrase (E29-E31) |
| 7edc0cfd | chore(scratch): S15 build plan notes |
| 56e7e748 | fix(client): no API code literal in the S15 client modules (after the full suite) |

Head of the code: `56e7e748`. The report and the summary commit follows.

Order: test-first (24267007 fails before the code), then one commit per layer in the build order of the ticket (tables and owner; context port and answer changes; K1; client), then the parity test (349831b7, rendered the retired views while they existed), then the retirement test and the approved existing-test moves (8e233461), then the retirement (f01aa789). `app.py` at b56fa06d holds only the K1 registration; the retirement edits are in f01aa789.

## Files

- New product: `src/smi_assistant/context.py`, `src/smi_assistant/conversations/` (`__init__.py`, `codes.py`, `model.py`, `store.py`, `schema.sql`, `AGENTS.md`, `CLAUDE.md` → `AGENTS.md`), `src/smi_review/conversation_reads.py`, `src/smi_review/static/client/conversations.mjs`, `composer.mjs`.
- Changed product: `smi_assistant/{__init__,answers,store}.py`, `smi_assistant/schema.sql` (`question_removed_at`), `smi_knowledge/queries/store.py` (`remove_question_words`), `smi_ingestion/stored_json.py` (`marked_loads`, `DAMAGED`, `intact`), `smi_tasks/proposals.py` (uses the shared loader), `smi_ingestion/cli.py` (migrate), `smi_review/app.py`, `views.py` (`conversation_mount`, `conversation_shell`), `http.py` (bundled assets), `configuration/{settings,composition,operator}.py`, client `catalogs.mjs`, `workspace.mjs`, `entry.mjs`, `api.mjs` (keepalive), `navigation.json`.
- Removed: `src/smi_review/answer_views.py`, `src/smi_review/enrichment_views.py`.
- New tests: `tests/conversation_support.py`, `tests/test_conversations.py`, `test_conversation_{reads,retention,configuration,reply_budget,journeys,display,parity,retirement,docs}.py`, `tests/client/{composer.test,conversations.test,conversation-values,conversation-display-values}.mjs`.
- Docs: `GLOSSARY.md`, `docs/{README,architecture,client-review-checklist,data-model,development,evaluation,functional-requirements,knowledge,local-review,tasks,user-guide}.md`, `AGENTS.md` of `src/smi_assistant`, `src/smi_knowledge/queries`, `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client`, and the new conversations pair.

## Per-AC evidence (test names)

- AC1 owner and storage: `test_ac1_migrate_installs_the_conversation_tables_after_the_answer_storage`, `test_e01_e03_e04_e05_e06_e27_inputs_are_stored_exactly_and_pin_the_standalone_scope`, `test_e108_damaged_conversation_values_read_as_unreadable_and_commands_refuse`.
- AC2 configuration and storage off: `test_conversation_configuration.py` (all), `test_e16_e78_storage_off_keeps_cr4_and_refuses_every_other_route`, `test_e19_e28_e32_expire_conversations_runs_with_storage_off_and_refuses_bad_limits`.
- AC3 create and list: `test_e52_ac3_create_replay_is_duplicate_and_a_changed_body_conflicts`, `test_e13_e24_e27_e103_ac3_title_and_synthetic_bounds`, `test_ac3_cr1_items_hold_the_first_input_cut_and_the_draft_state`, `test_e12_e21_e28_cr1_pages_newest_first_and_refuses_a_removed_cursor`.
- AC4 send: `test_e13_e46_send_order_replay_conflict_and_turn_limit`, `test_e47_e104_request_identities_are_per_command_and_per_conversation`, `test_e48_two_sends_at_one_head_give_one_turn_and_one_conflict`, `test_ac4_e90_an_accepted_send_clears_the_draft_only_at_its_version`, `test_e07_e13_e24_e39_e97_input_bounds_refuse_before_any_row`, `test_e22_e23_e103_k1_body_errors_have_the_reason_of_their_key`, `test_e23_huge_integers_are_refused_as_the_head_before_any_owner_call` (Hypothesis, C3.3).
- AC5 context: `test_e09_e14_e99_context_window_and_byte_bound`, `test_e99_e98_cancelled_members_are_never_replaced`, `test_e111_context_digest_is_the_sha256_of_the_canonical_items`, `test_e02_e08_e63_context_is_a_human_claim_and_adds_no_scope`, `test_e40_without_context_the_request_document_and_digest_keep_the_base_bytes`, `test_ac5_question_context_port_refuses_a_wrong_shape_before_any_row`, `test_e100_context_past_the_answer_input_bound_blocks_before_any_model_call`.
- AC6 prepare and cancel: `test_e110_e49_e50_prepare_and_cancel_are_idempotent_and_exclusive`, `test_e43_e69_prepare_failures_after_the_claim_keep_one_claim_and_no_second_model_call`, `test_e69_an_interrupted_claim_reads_preparing_then_interrupted_and_is_never_redispatched`, `test_e43_e87_a_failure_before_the_claim_reads_preparing_then_interrupted`, `test_e51_a_deletion_during_preparation_removes_the_question_of_the_new_answer`.
- AC7 turn states: `test_e36_turn_state_maps_each_answer_status`, `test_e36_turn_state_without_an_answer_row`, `test_e37_e45_e57_e68_cr2_and_cr3_give_one_state_in_database_time`.
- AC8 reads: `test_e11_e21_cr2_pages_cover_every_turn_once`, `test_e83_e101_cr3_is_source_free_for_each_state_without_findings`, `test_e64_e84_e12_governed_answers_compose_every_actual_input`, `test_e55_a_legacy_answer_has_no_turn_and_is_visible_to_every_human`, `test_e44_e41_e82_reads_of_removed_and_expired_conversations_hold_no_human_text_and_write_nothing`, `test_e26_damaged_answer_values_read_as_unreadable`, reply budget: `test_e34_every_k1_route_registers_through_the_reply_path_with_the_closed_reasons`, `test_every_capped_k1_list_is_declared_in_its_shape`, `test_every_k1_read_fits_the_budget_for_any_size` (property, `edge_cases.run_property`) with its near-miss control `test_the_property_fails_for_a_reader_without_the_budget`, `test_e20_every_k1_read_answers_200_at_its_bounds_in_u0001`.
- AC9 drafts: `test_e13_e24_ac9_draft_saves_bounds_and_conflicts`, `test_ac4_e90_...`, `test_e102_e72_...`, Node E71/E72/E90.
- AC10 deletion and expiry: `test_e79_ac10_deletion_removes_the_prose_from_every_table` and `test_e79_ac10_expiry_removes_the_prose_from_every_table` (the all-table search of the ticket: every table as row text; only the request digest stays), `test_e73_e105_e81_...`, `test_e74_e80_e109_...`, `test_e102_e72_...`, `test_e80_...`, `test_e58_...`, `test_e18_deletion_keeps_the_s14_journey_task_and_cost_rows`.
- AC11 pinned scope: `test_e10_the_same_question_has_one_scope_at_any_ordinal`, `test_e65_two_questions_select_from_their_own_inputs_and_later_publications_change_nothing`, `test_e01_...`.
- AC12 policy loss: `test_e64_e84_e12_...`, `test_e17_e86_synthetic_conversations_read_their_answers_with_synthetic_visibility`, Node "E66 and E85(b)…", "E85(a)…".
- AC13 screen: `conversations.test.mjs` (E38 ×3, E35, E61, E100/E107, K1_REASONS, E97 parity, E75, E86, E78, E62, E88, E87, E81, E66/E85, E106, E77), `test_e38_real_k1_bodies_show_as_text_in_en_and_ko`, `test_e61_every_client_stub_has_the_keys_of_the_real_body`.
- AC14 composer: `composer.test.mjs` (E70, E71/E94, E89–E93, E95, E96/E97).
- AC15 retirement and parity: `test_e53_...`, `test_e54_each_fact_of_the_retired_answer_page_is_in_the_k1_reads`, `test_e54_state_notes_gap_link_and_journeys_are_in_the_k1_and_a1_reads`, `test_e56_...` ×3.
- AC16 authority: `test_e67_e16_a_turn_creates_no_proposal_approval_task_or_acquisition`, `test_e76_another_actor_and_an_automation_change_nothing`, `test_e42_each_refusal_writes_no_row`.
- AC17 docs: `test_e29_...`, `test_e30_...`, `test_e31_...`, `tools/check_docs.py` pass.

Rows: 110 of 111 rows are named in a test (test name, test docstring or Node test name). E33 has no test: it is a process row, and the edit lines below are its evidence. E59 (fixture rule) is stated in each S15 test module docstring: fixtures come from `Conversations`, `KnowledgeAssistant.ask` and the fixture publications; SQL appears only in tamper, clock and stored-date rows.

## Existing-test edits (Risk flags, S15-Q10)

Every edit keeps each owner assertion. Lines are base → head hunks.

- `tests/test_graph_pages.py` 1265 (`all 93` → `all 97 installed tables`), 1833 (`len(installed) == 93` → 97).
- `tests/test_decisions_commands.py`: +401–404 the `S15_ROUTES` set (10 K1 routes); 410–411 → 414–415 add `len(S15_ROUTES)` and `| S15_ROUTES`. Lines 412–413 unchanged.
- `tests/test_task_reads_http.py` 485 (5 → 6), 487 (+ `'smi_review/conversation_reads.py'`). Line 488 unchanged.
- `tests/test_decisions_docs.py` 145 (`count('Installed') == 0` → `startswith('| S15 conversations | Installed in S15.')`).
- `tests/test_decisions_retirement.py` 90 (Origin probe `POST /knowledge/questions` → `POST /proposals`; the 403 assertion stays).
- `tests/test_assistant.py` 163–189 (the contract says 164–188; the block starts one line earlier and ends at `assert 'withheld' in page` on 189): route calls → CC1/CC2/CC3 and CR3 over loopback with the conversation settings; forged `actor_id`/`approved` → 400 with no model call (the router refuses the key; reason null); finding value, `captured_at`, `model_version`, `operation_id`; restart reopens; withdrawal → `withheld_reason` `answer_source_withdrawn` and no finding. Line 190 `len(model.calls) == 1` unchanged.
- `tests/test_assistant_enrichment.py` 71 (answer path → CR4), 74–75 (page text → CR4 status and AR3 `gap`), 106–114 → 106–123 (journey link → AR3 `journeys`; `No usable selected finding.` → CR4 `findings` `[]`; the form POST → CC1/CC2/CC3 with receipt state `unavailable` and CR3 `answer.reason` `model_route_unavailable`; the absent question form is asserted with `pytest.raises(StopIteration)` so the existing `form` import keeps its use).
- `tests/test_operator_commands.py` +382 (`[conversations]` section of the config), 415–421 → 416–432 (contract says 415–420; the assert is on 421): migrate through the CLI, then CC1/CC2/CC3, CR3 finding value `Known skincare creator` and `model_version` `pilot-fixture-v1`.
- `tests/test_pilot_configuration.py` +142 (`[conversations]` section), 166–172 → 167–184: as above (the migrate subprocess gets the database variable as `shipped_server` does).
- `tests/test_pilot_retrieval.py` 297 → 297–300 (the `ReviewApp` gets the conversation settings, with its import line), 298–305 → 302–310: CC1/CC2/CC3, CR3 `input` and `answer.scope_compiler` `human-literal-scope-v4`.
- `tests/test_review.py` 274–277: the probe form → the kept legacy form `GET /knowledge/search` and its POST. **Deviation:** the contract names `/proposals/new`; the `review` fixture has no offline route, so that page renders no form. `/knowledge/search` is another kept legacy form. Lines 278–283 unchanged.
- `tests/client/http-integration.mjs` 20, 25, 27, 37: the sample page `/knowledge/questions` → `/knowledge/search` and its controls `text` and `platforms` (same deviation and reason: the fixture app has no offline route); the `legacy-content` and locale assertions stay.
- `tests/client/dom.mjs` +50–56: document `addEventListener`/`removeEventListener`/`dispatchEvent` and `visibilityState` (additions only).

No other existing test, helper or fixture changed. `tests/test_h3_registries.py:514`, `tests/test_source_capabilities_api.py:229`, `tests/client/research.test.mjs` and the "No change" list did not need a change.

## Protected paths

The recorder reports no `PROTECTED_CHANGE`. Instruction files changed: the five `AGENTS.md` files above and the new `src/smi_assistant/conversations/AGENTS.md` + `CLAUDE.md` symlink. `tools/`, `conftest.py`, `pyproject.toml` and CI are unchanged; no baseline widened.

## Checks

- `tools/check.py --static` on the clean tree (base HEAD~1): exit 0. With `--base 0c17ac1c`, the guard lists only the approved test-change lines (as the recorder).
- ruff `src tests tools`: pass. mypy on the 19 changed Python files under `src/`: no issue (the 7 mypy errors in `smi_assistant/store.py` that exist at the base are fixed by explicit narrowing of the model route, transport and credential). import-linter: 11 kept. `tools/check_docs.py`: pass.
- Recorder (final, head `56e7e748`): `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 0c17ac1c… --label S15-r1` → exit 1, `CHECK_FAILED`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/56e7e748ee89-1797315790578401000-bd898b4c7ce846688709262ca8107a64.json` (managed run `implementor-20261215152307-78334`). Diagnostics: 26 `ASSERTION_CHANGE` and 13 `TEST_CHANGE`, all on the lines above; no `PROTECTED_CHANGE`; stages `node` and `python` `not_run`. The first record at `7edc0cfd` (`…/check-records/7edc0cfd3fda-1797307892366623000-39114e3045a94d8aa488a89bfb7a42d8.json`) has the same diagnostics.
- Targeted managed run before the full suite (S15 tests and every edited test module, 25 modules): 659 passed (`implementor-20261215123619-13800`).
- Full managed pytest (the one run, head `7edc0cfd`, run `implementor-20261215131153-51626`, 2 h 03 min): **6545 passed, 1 failed**. The failure: `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module` found 15 literals in the new client modules equal to API codes (`conflict`, `unavailable`, `inspect`). Fix `56e7e748` (client only): the composer message is `ERROR.CONFLICT` of `registry.mjs` and its flag is `conflicted`; the `unavailable` keys and attributes use `UNAVAILABLE` of `freshness.mjs` (the S14 pattern); the turn inspector link is `data-link="inspect-turn"` (label key `inspectTurn`). Two lines in each of the new Node test files (`composer.test.mjs` 200, 223; `conversations.test.mjs` 480, 1045) follow the renames. After the fix, a managed run of `test_h3_registries`, `test_conversation_display`, `test_conversation_parity`, `test_conversation_retirement`, `test_conversation_configuration` and `test_client_foundation`: 451 passed (`implementor-20261215152050-74687`, on the working tree that was then committed unchanged as `56e7e748`). I did not start a second full run, because the ticket names one; no Python file changed after the full suite.
- Node (head `56e7e748`): `node tools/check_client.mjs` pass (1,372 EN/KO keys, 565 references); `node --test tests/client/*.test.mjs` 214 tests, 214 pass, 0 fail, 0 cancelled.

## Lessons and catalog applied

- IMPLEM-019 (saved request before current state): `send`, `save_draft`, `delete` and `create` check the saved request identity before the current state (E46, E73, E105).
- IMPLEM-022 (real producers): the display test renders real K1 bodies; the client stub keys equal the real keys (E61). It found that `fee` (a declared field of the fixture `ingest_account` only) shows the fallback text; no adapter declares it.
- IMPLEM-011 / C5.6 (one display schema, one total render function): `CONVERSATION_DISPLAY` and `conversationDisplay`.
- IMPLEM-023 (one shared predicate): `turn_state` serves CR2 and CR3 (E37).
- IMPLEM-020 (caps at U+0001 worst case): E20 at the bounds in U+0001.
- IMPLEM-021 (reuse): the marked loader moved to `stored_json`.
- C2.11, C3.7, C4.4, C4.5, C5.5, C5.6, C6.9–C6.11, C8.6: rows E26/E108 (tamper), E31 (phrases), E32/E58 (commands as documented), E37, E38, E46–E52, E53/E54 (parity), E61.

## Known limits

- The full suite ran at `7edc0cfd`, one commit before the head. The head adds only the client fix `56e7e748`; its checks are the targeted managed run, Node and the recorder.

- CR2: when the reply budget cuts a page, the newest turns of that page leave the page and `next_cursor` names the oldest kept ordinal; the property test covers the cursor rule.
- A draft save replay with the same request ID answers `duplicate` with the current draft version, not the version of the first save.
- The answer view links `/knowledge/results/{id}` without `?include_synthetic=yes`; a synthetic answer's saved search needs the query key by hand.
- E62 "server restart" and E95 "after return" are proved in Node as a fresh mount that reads the CR2 draft.
- The E38 walk does not visit the finding `value` object (the S14 E45 walk does not either).
- `implementation-roadmap/traceability.md` rows FR-B01 and R2-CHAT and `gap-analysis.md` line 17 are generated planning snapshots (from `plan_source.json`); they still say "no thread/draft owner".
- `src/smi_ingestion/runner.py` is unchanged, so S11 R2-C1/R2-C3 are not in scope.
