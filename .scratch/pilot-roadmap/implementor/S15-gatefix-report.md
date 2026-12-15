# S15 gate fix report (Implementor)

Goal: fix the four defects that the independent contract check found, test first, and fix every instance of each defect class.

Start: the tree was clean, and `git merge --ff-only coord/pilot-roadmap` moved `d8eacafe` to `72615254`. There is no push.

## Commits (oldest first)

| SHA | Subject |
| --- | --- |
| de514baf | chore(scratch): S15 contract text for the gate fix (item 4) |
| f58c1837 | test(S15): failing tests of the gate fix (items 1–4) |
| 8e6c6602 | fix(S15): every K1 command runs storage, authority and expiry before its body refusal (item 1) |
| cc2716f0 | fix(S15): a damaged stored term or number of a K1 read is unreadable (item 3) |
| 6cedfc89 | fix(client): Prepare and Cancel labels and the S15-H1 journey row (items 2 and 4c) |
| 0c57794b | docs(S15): command first step, CC6 order, unreadable expiry terms, turn actions and journey row |

At `f58c1837` the new tests failed: 29 Python tests and 2 Node tests. Each failure was the defect itself, for example `'active' == 'expired'` for E109 and `'Prepare the answer'` for the label.

## Files

- Product:
  - `src/smi_assistant/conversations/store.py`: `begin`, `_guarded` with terms, the CR3 bounds and the CC3 checks.
  - `src/smi_assistant/conversations/model.py`: `MAX_CONTEXT_TURNS` and `MAX_CONTEXT_BYTES`.
  - `src/smi_review/conversation_reads.py`: `begin`, `first=self.begin`, and CC6 `confirmed`.
  - `src/smi_review/decisions/reply.py`: an optional `first` argument of `Admitted` and `command`. It is additive, and every other caller keeps None.
  - `src/smi_review/static/client/catalogs.mjs` and `conversations.mjs`.
- Tests:
  - New: `tests/test_conversation_command_order.py` and `tests/test_conversation_unreadable.py`.
  - Changed, both created by this ticket after the base: `tests/test_conversation_reply_budget.py` gets a stub owner with `begin`, and E23 is now "before any owner command". `tests/client/conversations.test.mjs` gets the E87 label lines, the new E75/S15-H1 test, and the removal of the E75 proposal-link assertion.
  - No test, helper or fixture that existed at the base `0c17ac1c` changed.
- Docs: `docs/knowledge.md`, `docs/local-review.md`, and the `AGENTS.md` files of `smi_assistant/conversations`, `smi_review` and `static/client`.
- Contract: `.scratch/pilot-roadmap/contracts/S15-contract.md`. The file `reviews/S15-constraints.md` was already in the tree after the fast-forward, identical to the control copy.

## Item 1: expiry before every refusal (AC4, AC10, E109)

Defect class: a check that runs before a rule that the contract puts first.

- Fix: `Conversations.begin(actor)` does storage, authority, then `expire()`. It is the first step of all six owner commands. `reply.command(..., first=...)` runs the first step before the writer rule (U+0000, lone surrogate) and the parser. Each K1 command route passes `ConversationReads.begin`.
- Result:
  - A path, body, payload or text refusal of CC1–CC6 now keeps the expiry, and no target row changes.
  - With storage off, every command body now gets 503 `conversation_persistence_disabled`, also when the body is invalid (the storage-first order).
  - A valid command now runs `expire()` two times: once in the route step and once in the owner command. The second call finds nothing.
- Same class, CC6: the parser refused `confirmed: false` before existence and the saved deletion request, but contract AC10 orders those two first. The parser now checks only that the value is a boolean, and the owner applies its order. Result: an unknown conversation with `confirmed: false` is 404 `conversation_not_found`, and a replay of a saved deletion with `confirmed: false` is `duplicate`.
- I checked the other orders against the contract. The owner `send`, `save_draft`, `prepare` and `cancel` already check authority, existence, the saved request, then the current state.
- Not changed: the router's own refusals come before route matching, with no K1 code. These are CSRF/Origin (authority), a body that is not JSON, a `request_id` that is not a UUID, an authority key in the body (`actor_id`), a query on a POST, and the HTTP 413 body limit. They stay before the expiry. Moving them needs a change to the shared router; see Known limits.
- Evidence (all in `tests/test_conversation_command_order.py`):
  - `test_e109_each_k1_refusal_keeps_the_expiry_that_ran_first`, 12 cases. CC1: blank title, title with U+0000, synthetic not boolean. CC2: blank input, no `expected_head`, malformed conversation ID. CC3 and CC4: a payload key. CC5: text above 4,000 bytes, head `true`. CC6: confirmed not boolean, confirmed false. In each case the other conversation's stored state is `expired`, its turns are gone, and the target rows are byte-identical.
  - `test_e109_the_near_miss_a_valid_command_also_expires_first`.
  - `test_ac10_cc6_checks_existence_and_the_saved_request_before_confirmed`.
  - `test_ac2_storage_off_comes_before_a_body_refusal`.
  - `test_conversation_reply_budget.py::test_e23_huge_integers_are_refused_as_the_head_before_any_owner_command`: the stub owner counts `begin` and fails on any command. Its near-miss control still fails as expected.

## Item 2: "Prepare" and "Cancel" (AC13, E110, E87, S15-G13)

- EN `conversation.turn.prepare` is now `Prepare` and `conversation.turn.cancel` is now `Cancel`. KO is `준비` and `취소`. Both catalogs are complete (`check_client.mjs`: 1,372 keys).
- Other quotes: `docs/local-review.md` was the only place that quoted the old labels, and it now says **Prepare** and **Cancel**. No test from the base, no user-guide line and no checklist line quoted them.
- Evidence: `conversations.test.mjs` "E87: Prepare and Cancel show only for accepted…" now asserts that the button texts are exactly `Prepare` and `Cancel`.

## Item 3: K1 unreadable value (E108, AC8, AC9)

Defect class: a read that hides a damaged stored column behind a readable fallback.

- Instances found and fixed:
  - The conversation `expires_at` of CR1 and CR2 was `LEAST(stored, last_activity_at + days)`, guarded on the result only. Now it is unreadable when either stored term is damaged. This covers a damaged `expires_at` and also a damaged `last_activity_at`.
  - The draft `expires_at` of CR2 was `LEAST(stored, saved_at + days)`. It gets the same fix for a damaged `expires_at` or `saved_at`.
  - CR3 returned the member `position` and `item_bytes` and the stored acceptance bounds `max_turns` and `max_bytes` with no range check. They now read as unreadable outside 1–10, 0–2,147,483,647, 0–10 and 0–16,384.
  - CC3 used the stored `context_max_bytes` and the member ordinals. It now refuses a damaged bound or member ordinal with 409 `conversation_state_unreadable` before any write and any model call.
- Checked and already correct:
  - `head`, the draft `version`, the turn and member `ordinal`, `older_omitted_count`, `accepted_at`, `preparation_started_at`, `cancelled_at`, `created_at` and `last_activity_at` were already guarded.
  - The command row (`times_damaged`) already included the stored `expires_at`.
  - The CR2 counts are computed by SQL `count(*)`.
- Evidence (all in `tests/test_conversation_unreadable.py`):
  - `test_e108_a_damaged_stored_expiry_is_unreadable_although_the_activity_term_is_readable`, for `infinity` and year 10000. CR1 and CR2 give `expires_at` unreadable, the other times stay readable, and CC2 is 409 with no row change.
  - `test_e108_a_damaged_last_activity_makes_the_activity_and_the_expiry_unreadable`.
  - `test_e108_ac9_a_damaged_draft_time_makes_the_draft_expiry_unreadable`, for `expires_at` and `saved_at`.
  - `test_e108_the_control_readable_times_read_as_times`.
  - `test_e108_ac8_damaged_member_numbers_read_as_unreadable`.
  - `test_e108_ac6_damaged_acceptance_bounds_read_as_unreadable_and_prepare_refuses`.
  - `test_e108_ac6_a_damaged_member_ordinal_makes_prepare_refuse`.

## Item 4: contract text and the journey row

- (a) The answer projection now lists `finding_count` and `findings_truncated`. The code already returned them (`_ANSWER_LISTS`, `projection`).
- (b) CR2 `next_cursor` is the decimal string of the smallest ordinal of the page, and null when no older turn exists. The code already did this (`str(smallest)`).
- (c) AC13 and E75 now state S15-H1. The screen already had the task link. It also showed a `created_at` line and a proposal link in each journey row, and both are removed.
- Evidence: `conversations.test.mjs` "E75 and S15-H1: a journey row shows only…". The row with a task ID is exactly `[journey link, approval_state, task link]`, and the row without one is `[journey link, approval_state]`. No row has a proposal link, a `created_at` field or a status field. The E75 assertion of the proposal link is removed.

## Checks

- Focused managed run before the code commits, with the final code and the pre-docs tree: `implementor-20261215154701-1202`, 617 passed. Modules: S15 command order, unreadable, reply budget, conversations, reads, retention, journeys, parity, retirement, display, configuration and docs, plus the S12 and S14 reply-budget tests, `test_research_reads`, `test_decisions_commands` and `test_h3_registries`.
- Second managed run at the final code head `0c57794b`: `implementor-20261215160339-22795`, 478 passed. Modules: `test_conversation_docs`, `test_decisions_docs`, `test_graph_pages`, `test_assistant`, `test_assistant_enrichment`, `test_pilot_configuration`, `test_pilot_retrieval`, `test_operator_commands`, `test_task_reads_http`, `test_conversation_command_order` and `test_conversation_unreadable`.
- ruff `src tests tools`: pass.
- mypy on the 4 changed Python files: no issues.
- Import contracts: 11 kept, 0 broken.
- `tools/check_docs.py`: pass.
- Node: `check_client.mjs` passes, and `node --test tests/client/*.test.mjs` gives 215 tests: 215 pass, 0 fail.
- No full suite, as the ticket says.

## Lessons applied

- IMPLEM-019, the saved request before the current state: the CC6 order.
- IMPLEM-023, one shared rule: `begin` is the one first step of the owner and the routes. `MAX_CONTEXT_*` is one bound for the settings and the readers.
- IMPLEM-022, one mutation that each structural test catches: the E109 near-miss control and the E23 near-miss control.

## Known limits

- The router's own envelope refusals (listed under item 1) come before the K1 expiry. They are in the shared `ApiRouter` before route matching and have no K1 code. Moving them needs a change to the shared router for every `/api/v1` command.
- A valid K1 command runs `expire()` two times: once in the route first step and once in the owner command, which stays self-contained for direct Python callers.
