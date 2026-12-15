# S15 correction round 1 summary (neutral)

Ticket: S15-r1fix. Findings: `.scratch/pilot-roadmap/reviews/S15-r1/accepted.md` (C1 to C6). Report: `.scratch/pilot-roadmap/implementor/S15-r1fix-report.md`. Final head `97374a11`.

## What changed

- **C1, client draft saves (`composer.mjs`, `conversations.mjs`).**
  - New composer state field `leaving` (`null`, `thread`, `page`).
  - `threadLeave` or `pageLeave` during a draft save or a send records `leaving`. When that request ends, one save of the current text starts at once, with `keepalive` after a page leave. No save starts when the text equals the saved text.
  - `draftFailed` does not save the failed text again; a different current text saves once when `leaving` is set.
  - `sendFailed` and `sendConflict` with `leaving` set save at once in place of the 1,000 ms schedule.
  - `draftConflict` clears `leaving`.
  - After `close()`, the screen still gives the save and send results to the reducer and performs only `saveDraft` and `send` effects.
- **C2, client exact resend (`composer.mjs`).**
  - An exact resend waits for a draft save in flight and then sends the same request ID and body.
  - `sendAccepted`: when the sent `draftVersion` differs from the known version, `saved` stays and one save with text `""` at the known version starts.
- **C3, context bytes (`conversations/model.py`, `conversations/store.py`).**
  - `ANSWER_ID_RESERVE` (34) and `Candidate.counted_bytes()`. `select_context` applies the byte bound to the counted bytes; member rows keep the item bytes.
  - `_fix_context` applies no byte bound: an included member changes only to `cancelled`; it fixes the answer ID and item bytes. A stored included total above 16,384 bytes gives 409 `conversation_state_unreadable` before any write and any model call.
  - Contract: definition "Counted bytes", AC5, E14, E98, E99.
- **C4, damaged stored times.**
  - `KnowledgeAssistant.read` loads stored times with a marked `timestamptz` loader (`DAMAGED` for a time that Python cannot hold). A damaged non-null `question_removed_at` gives `question` null and `question_state` `removed`. `remove_question` reads `question_removed_at IS NOT NULL`.
  - `conversation_reads.projection` gives the unreadable value for a non-string `recorded_at` and a non-string, non-null `finished_at`.
  - `send` refuses a damaged prior `cancelled_at` or a prior ordinal outside 1–500 in the context window; `_fix_context` refuses a damaged member `cancelled_at`. Both give 409 `conversation_state_unreadable` before any write.
- **C5, expiry limit text.** `docs/development.md` and the `Conversations.expire` docstring: N limits N conversations, N drafts and N answers without a turn; `answers` can be larger than N.
- **C6, query-scope immutability text.** ADR 0024 "Scope and retry" and `docs/data-model.md` state the question-word removal exception with a link to `knowledge.md#question-removal`. One data-model sentence no longer says "immutable".
- **Docs and AGENTS.md.** `docs/knowledge.md`, `docs/local-review.md`, `docs/development.md`, `docs/data-model.md`, ADR 0024; `src/smi_assistant/AGENTS.md`, `src/smi_assistant/conversations/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`. Contract AC5, AC14, E14, E98, E99 and the definitions.
- **Tests (S15 test files only).**
  - `tests/client/composer.test.mjs`: 3 tests, among them a table of 20 event pairs.
  - `tests/client/conversations.test.mjs`: 2 tests.
  - `tests/test_conversations.py`: 5 tests; E14/E99 sizes are counted sizes.
  - `tests/test_conversation_unreadable.py`: 4 tests (11 cases).
  - `tests/test_conversation_docs.py`: 2 tests.
  - `tests/test_conversation_retention.py`: 1 test.

## Checks

- ruff `src tests tools`, mypy on the changed source files, lint-imports (11 kept), `tools/check_docs.py`, `node tools/check_client.mjs`: passed.
- Node: 220 tests, 220 passed.
- Full serial managed pytest at `3f7c1f6b` (run `implementor-20261215174916-25327`): 6,595 passed, 1 failed (`tests/test_role_worktrees_round1.py::test_runtime_npm_config_isolation`, `npm ci` refused with no network). That test alone later (run `implementor-20261216081814-20273`): 1 passed.
- Recorder `S15-r1fix` at `97374a11` (run `implementor-20261216081900-20605`): exit 1, `CHECK_FAILED`, stages `not_run`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`; the same 55 lines as the S15-r1 and S15-r1b record logs. The S15-r1 and S15-r1b reports gave 39; the report lists the 16 other lines.
