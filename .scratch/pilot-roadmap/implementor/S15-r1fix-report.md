# S15 r1fix report (Implementor)

Ticket: S15-r1fix (harness v2.1 step 8, full lane). Inputs: `reviews/S15-r1/accepted.md` (C1 to C6, the Validator correction instructions, Answerer rule S15-R1-C3), `reviews/S15-r1/candidates.md`, `reviews/S15-constraints.md`, `contracts/S15-contract.md`.

Start: the tree was clean; `git merge --ff-only coord/pilot-roadmap` went to `d69552cc`.

Lessons applied: IMPLEM-001 (each accepted reproduction is a committed test with its controls), IMPLEM-011 (C1 and C2 are one class; the pair table checks every pair), IMPLEM-014 (each doc and AGENTS.md sentence of a corrected rule changes in the same commit set), IMPLEM-017 (each binding line maps to an assertion), IMPLEM-019 (sibling instances of C4 and C6), IMPLEM-022 (expected values are literals or an independent stub server, not the implementation).

## Commits

| Finding | Failing-test commit | Fix commit(s) |
|---|---|---|
| C1 | `55120604` test(S15): failing regression for C1 | `420fbc03` fix(client) |
| C2 | `f9c09a9c` test(S15): failing regression for C2 | `68935b4e` fix(client) |
| C3 | `872b6217` test(S15): failing regression for C3 | `90ded34c` fix(S15); `9172201d` chore(scratch) contract |
| C4 | `08686c0d` test(S15): failing regression for C4 | `584c3652` fix(S15) |
| C5 | `50ffff71` test(S15): failing regression for C5 | `d15733de` docs(S15) |
| C6 | `ba28070a` test(S15): failing regression for C6 | `3f7c1f6b` docs(S15) |
| C1, C2 docs | — | `08ec555a` docs(S15); `97374a11` chore(scratch) contract AC14 |

## C1 — a leave during a draft save loses the newer draft

Fix (`composer.mjs`): a new state field `leaving` (`null`, `'thread'`, `'page'`). `threadLeave` and `pageLeave` during a save in flight or a send keep the intent; a page leave wins over a thread leave. When the save ends (`draftSaved`), one save of the newest text goes at once with `keepalive` after a page leave; no save goes when the text equals the saved text. A failed save does not retry the failed text, but a newer text saves once. A send that fails or conflicts saves the text at once after a leave (else the 1,000 ms schedule as before). A draft conflict drops the intent (S15-G18). Text above 4,000 bytes is not saved. Fix (`conversations.mjs`): after `close()` the save and send results still reach the reducer; after `close()` only `saveDraft` and `send` effects go (no timer, no read, no DOM).

Tests:
- `tests/client/composer.test.mjs` `AC14: a leave during a draft save saves the newest text after draftSaved` (both leaves; controls: no newer text gives no second save, a conflict gives no save).
- `tests/client/conversations.test.mjs` `AC13: each leave event during a held CC5 sends the newest text when the CC5 returns` (thread switch, `pagehide`, `visibilitychange` hidden, link click, `close()`; the Validator sequence; two CC5, the second with the newest text and `expected_head` 4; one CC5 before the release).
- `tests/client/composer.test.mjs` `AC13, AC14, E89 and E90: each pair of ...` (20 rows; a stub server that follows AC4 and AC9 checks at each effect: no second CC5 in flight, no CC5 during a CC2, no CC2 during a CC5, one body per request ID).

Failing, then passing (Node):
```text
before (55120604):  ✖ AC14: a leave during a draft save saves the newest text after draftSaved
                    ✖ AC13: each leave event during a held CC5 sends the newest text when the CC5 returns  (AssertionError: thread)
                    ✖ AC13, AC14, E89 and E90: each pair ...
after C1 fix:       ✔ AC14 ...; ✔ AC13 ...; the pair table then fails only at the C2 rows ("a CC2 while a CC5 is in flight")
after C2 fix:       ℹ pass 59  ℹ fail 0  (composer and conversations test files)
```

Instances found by the class check (pairs of save in flight, leave, send, retry, conflict, failed save):
1. Leave during a save in flight, then save done (thread and page leave): fixed.
2. Leave during a save, then a failed save, with a newer text: fixed (one save of the newer text).
3. Leave during a send in flight, then the send fails: fixed (the text saves at once, with keepalive after a page leave). Before, the screen only scheduled a timer, and after `close()` the result never reached the reducer.
4. Leave during a resend that waits for a save (with C2): the receipt's empty save uses keepalive.
5. `close()` dropped the save and send results: fixed.

Known limit (not changed, as the instruction says): when the browser destroys the page while a CC5 is in flight, no script runs after the response, so a newer text is not saved. A parallel second save would break "at most one save in flight" (AC14). Written in `src/smi_review/static/client/AGENTS.md`, `docs/local-review.md` and contract AC14.

## C2 — an exact send retry bypasses a draft save in flight

Fix (`composer.mjs`): `trySend` makes an exact resend wait for a save in flight (`waiting.command`); `release` sends that command unchanged (same request ID and body, also its old `draft_version`). In `sendAccepted`, when the sent body carried a draft version that differs from the version the client knows (a save ended after the first try), the server kept the saved text: the reducer keeps `saved` and sends one CC5 with text `""` at the known version. A draft that another tab changed then gives the normal conflict and is not overwritten. No server, receipt or digest change.

Tests:
- `tests/client/composer.test.mjs` `E89 and E90: an exact resend waits for the draft save in flight and keeps its body` (control: a resend before any save makes no CC5).
- `tests/client/conversations.test.mjs` `E90: after a lost send, an automatic save and an exact resend, the sent text is not the server draft` (save held, save finished, no save; a stateful CC2 and CC5 stub).
- Pair-table rows `retry, save in flight`, `retry after the save finished`, `retry before any save`, `retry, save in flight, leave`, `retry, save in flight, failed save`, `retry, save in flight, conflict`.

Failing, then passing:
```text
before (f9c09a9c):  ✖ E89 and E90: an exact resend waits ...
                    ✖ E90: after a lost send ... (AssertionError: save held: the resend waits for the save  2 !== 1)
after (68935b4e):   ℹ pass 59  ℹ fail 0
```
The C2 screen test first held also the later empty save; the fix commit adds the release loop for it (my own test file).

Instances: Enter and the Send button share `trySend` (one fix); the save held and the save finished cases (both fixed); the conflict case keeps the other tab's draft.

## C3 — preparation reclassifies an included member (Answerer rule S15-R1-C3)

Fix: `model.ANSWER_ID_RESERVE` = 34 (computed: a quoted canonical UUID in place of `null`). `Candidate.counted_bytes()` adds it when the turn has no answer yet, and `select_context` applies the byte bound to the counted bytes; the member row keeps the item bytes. `_fix_context` applies no byte bound: an included member changes only to `cancelled`; the answer ID and item bytes are fixed. A stored context above the 16,384-byte port (only a damaged row) is 409 `conversation_state_unreadable` before any write and any model call. Contract (`9172201d`): the definition **Counted bytes**, AC5 (acceptance and preparation), E14, E98 and E99 with the counted totals. Docs: `docs/knowledge.md` (context selection), `src/smi_assistant/conversations/AGENTS.md`.

Tests (`tests/test_conversations.py`):
- `test_ac5_the_send_bound_reserves_the_answer_id_bytes` (bounds 49, 82, 83; a turn with its answer counts at its item bytes).
- `test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears` (the Validator input adapted to the rule: bound 83 with one member, and two members of 1,044 item bytes with bound 2,156; digest and model input from `ContextItem`).
- `test_ac5_preparation_applies_no_byte_bound_again` (stored bound set to 0 after acceptance; the member stays included).
- `test_ac5_s15_g26_a_full_16384_byte_window_keeps_its_members_and_gets_an_answer` (five prior turns of 3,276 item bytes: 4 included, 1 omitted at acceptance; the same at preparation; `prepared`).
- `test_ac5_prepare_refuses_a_stored_context_over_the_port_bound_before_any_write`.
- `test_e09_e14_e99_context_window_and_byte_bound`: sizes are now counted sizes (item bytes = size − 34).

Failing, then passing (managed runs):
```text
before (872b6217), run implementor-20261215173809-10199: 5 failed, 4 passed
  E14/E99: At index 2 diff: 'included' != 'omitted'
  reserve: AssertionError: 49  ('included', None, 49) == ('omitted', ...)
  no bound again: ('omitted', 'context_byte_limit') == ('included', None)
  full window: At index 4 diff: (1, 'included') != (1, 'omitted')
  port refusal: KeyError: 'error' (prepare answered 200)
after (90ded34c): tests/test_conversations.py, test_conversation_unreadable.py, test_conversation_command_order.py: 62 passed
```
`test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears` passes also before the fix: under the rule, the bound that keeps the member already counts its answer ID. It guards against a later fix that applies a bound at preparation.

## C4 — damaged stored times abort K1 reads and context commands

Fix layer 1 (`src/smi_assistant/store.py`): `read` registers a marked `timestamptz` loader on its cursor; a time that Python cannot hold loads as `smi_ingestion.stored_json.DAMAGED`. A damaged `recorded_at` or `finished_at` is `DAMAGED` in the result; a damaged non-null `question_removed_at` is a removed question. Readable values give the same result as before. `conversation_reads.projection` shows a non-string `recorded_at` and a non-string, non-null `finished_at` as the unreadable value. Fix layer 2 (`conversations/store.py`): `send` guards the window `cancelled_at` with `_times` and refuses a damaged one; `_fix_context` does the same for each member; both give 409 `conversation_state_unreadable` before any write and any model call.

Tests (`tests/test_conversation_unreadable.py`):
- `test_e108_a_damaged_answer_time_reads_as_unreadable` (3 columns × `DAMAGED_TIMES`; CR2, CR3, CR4 200; CR2 state = CR3 state and in the turn states; a damaged `finished_at` keeps the state; `question_removed_at` gives `question` null and `removed`).
- `test_e108_a_damaged_member_cancellation_refuses_send_and_prepare` (snapshot equal; no model call).
- `test_e108_a_damaged_prior_ordinal_refuses_send` (class instance, 0 and 501).
- `test_e108_a_damaged_question_removal_time_still_deletes` (class instance).

Failing, then passing:
```text
before (08686c0d), run implementor-20261215174231-15480: 11 failed, 16 passed
  answer times: CR2 503 {'code': 'unavailable', ...} (conversation_support.py:99)
  member cancellation: (503, ('unavailable', None)) == (409, ('conflict', 'conversation_state_unreadable'))
  prior ordinal: send accepted (KeyError: 'error')
  question removal: KeyError: 'status' (CC6 503)
after (584c3652): tests/test_conversation_unreadable.py 27 passed; assistant, conversation and quality tests 178 passed
```

Instances found by the class check (each stored time and number column of CR1–CR4, `send` and `prepare`):
1. `knowledge_answers.recorded_at`, `finished_at`, `question_removed_at` in `read` (CR2, CR3, CR4): fixed.
2. `question_removed_at` in `remove_question` (CC6 and expiry): fixed (it now reads only `IS NOT NULL`).
3. Prior `cancelled_at` in the `send` window: fixed.
4. Member `cancelled_at` in `_fix_context`: fixed.
5. Prior `ordinal` in the `send` window (an out-of-range number became a member ordinal): fixed.
6. Already guarded (no change): CR1–CR3 turn and conversation times (`_times`, `_guarded`), CR2/CR3 ordinals, `older_omitted_count`, positions, item bytes, acceptance bounds, `head`, draft `version`, member ordinals in `prepare`.
Not in scope: other `read` callers (`smi_tasks.assistant`, `smi_review.quality`) now get `DAMAGED` in place of a driver error for a damaged time; the replay lookup of `ask` (`SELECT *`) is not reached by K1 (Validator note).

## C5 — the expiry limit text bounds every count

Fix: `docs/development.md` and the `Conversations.expire` docstring: N limits one run to N conversations, N drafts and N answers without a turn; `answers` can be larger than N. `git grep` found no other instance (`docs/knowledge.md` and the contract are correct).

Tests: `tests/test_conversation_docs.py::test_ac10_the_limit_text_names_the_three_bounded_sets` (failed before: the text held `bounds each of the three counts`); `tests/test_conversation_retention.py::test_ac10_answers_can_exceed_the_limit` (passes before and after: `{'conversations': 1, 'drafts': 0, 'answers': 2}`).
```text
before (50ffff71): 1 failed, 1 passed
after (d15733de): 5 passed
```

## C6 — the retrieval ADR omits the question-word removal

Fix: ADR 0024 "Scope and retry" adds the S15 exception with the link `../knowledge.md#question-removal`; `docs/data-model.md` adds it to the `query_scope` immutability paragraph, and "the same immutable scope" of the compiler v2 paragraph becomes "the same scope". The ADR decision and status stay.

Instances (`git grep immutable` on `docs`): ADR 0024 line 35, `docs/data-model.md` lines 2117 and 2119. `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md` already had the exception.

Test: `tests/test_conversation_docs.py::test_e31_each_immutable_scope_statement_names_the_question_word_removal`.
```text
before (ba28070a): 1 failed (the ADR section did not name the removal)
after (3f7c1f6b): 5 passed; tools/check_docs.py passed
```
The first version of the test also selected a cost-scope paragraph ("immutable scope of currency"); the fix commit narrows it to query-scope paragraphs. The narrowed test fails on the old text (ADR and both data-model paragraphs).

## Checks at the final head

- ruff `src tests tools`: passed. (`ruff check .` also lists old findings in `.scratch` and `implementation-roadmap` scripts, outside the shared check.)
- mypy (`src/smi_assistant/store.py`, `src/smi_assistant/conversations/store.py`, `src/smi_assistant/conversations/model.py`, `src/smi_review/conversation_reads.py`): no issues.
- lint-imports: 11 kept, 0 broken.
- `tools/check_docs.py`: passed. `node tools/check_client.mjs`: 1,372 keys, 564 references.
- Node stage (`node --test tests/client/*.test.mjs`) at `97374a11`: 220 tests, 220 passed, 0 failed.
- Full serial managed pytest (`uv run --locked pytest -q -p no:cacheprovider tests`) at code head `3f7c1f6b` (all new tests exist), run `implementor-20261215174916-25327`: 6,595 passed, 1 failed, in 1:43:17. The one failure is `tests/test_role_worktrees_round1.py::test_runtime_npm_config_isolation`: `Refused: dependency_setup` from `npm ci`, while the network was down. No change of this round is in `tools/` or touches that test. The same test, run again alone after the network came back (run `implementor-20261216081814-20273`): 1 passed.
- After the full run, two commits changed only text: `08ec555a` (`docs/local-review.md`) and `97374a11` (the contract). After them: `tools/check_docs.py` passed and `tests/test_conversation_docs.py` 5 passed.
- Recorder `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-r1fix` at `97374a112f68995c63aadc400eb90e9f4b944d1e` (clean tree), run `implementor-20261216081900-20605`: exit 1, `CHECK_FAILED` at the guard, stages `node` and `python` `not_run`, record valid. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/97374a112f68-1797376742918226000-73e9d51d42f846c0821d24d8697aa634.json`.

## Recorder diagnostics, and a correction of the earlier S15 record reports

The record log has 55 diagnostics: 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE` and 32 `ASSERTION_CHANGE`. The 55 lines are line-for-line identical to the logs of the S15-r1 record (`56e7e748`) and the S15-r1b record (`f58455d6`). This round edited no test file that exists at the base, so it added no diagnostic.

Correction: the S15-r1 and S15-r1b record reports gave 39 diagnostics (26 `ASSERTION_CHANGE`, 13 `TEST_CHANGE`, 0 `PROTECTED_CHANGE`). Those reports counted the truncated command output, not the record log. The 16 lines that they did not list are in all three logs:

| Path | Lines (rule) |
| --- | --- |
| `src/smi_assistant/AGENTS.md`, `src/smi_assistant/conversations/AGENTS.md`, `src/smi_assistant/conversations/CLAUDE.md`, `src/smi_knowledge/queries/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` | 1 PROTECTED_CHANGE each (the AGENTS.md paths that the ticket expects; `conversations/CLAUDE.md` is the new symlink of a new AGENTS.md) |
| `tests/client/dom.mjs` | 42 TEST_CHANGE (the stub DOM helper, S15-Q10) |
| `tests/client/http-integration.mjs` | 10 TEST_CHANGE |
| `tests/test_assistant.py` | 150 TEST_CHANGE; 165, 166, 167, 168, 172, 173 ASSERTION_CHANGE |

The other 39 lines are the table of the S15-r1b report. No other kind of diagnostic occurs.

## Files changed (product)

`src/smi_review/static/client/composer.mjs`, `src/smi_review/static/client/conversations.mjs`, `src/smi_review/static/client/AGENTS.md`, `src/smi_assistant/store.py`, `src/smi_assistant/AGENTS.md`, `src/smi_assistant/conversations/model.py`, `src/smi_assistant/conversations/store.py`, `src/smi_assistant/conversations/AGENTS.md`, `src/smi_review/conversation_reads.py`, `docs/knowledge.md`, `docs/development.md`, `docs/data-model.md`, `docs/adr/0024-governed-literal-retrieval.md`, `docs/local-review.md`; tests `tests/client/composer.test.mjs`, `tests/client/conversations.test.mjs`, `tests/test_conversations.py`, `tests/test_conversation_unreadable.py`, `tests/test_conversation_docs.py`, `tests/test_conversation_retention.py` (all S15 test files); `.scratch/pilot-roadmap/contracts/S15-contract.md`.
