# S15 round 1 summary (neutral)

Ticket: S15-implement. Base `0c17ac1c4cef7995c941dc4943cdbb42b757868c`. Contract `.scratch/pilot-roadmap/contracts/S15-contract.md`. Report: `.scratch/pilot-roadmap/implementor/S15-r1-report.md`.

## What changed

- **Answer owner (`smi_assistant`).**
  - `ask(..., context=None)` takes a `QuestionContext` (`context.py`, at most 10 prior human questions and 16,384 bytes). Without context the request document and digest do not change.
  - An answer input above 131,072 bytes is `blocked` with `answer_context_bound_exceeded` before any model call or cost row.
  - `remove_question` empties the question of a turn answer and sets `question_removed_at` (new column). `KnowledgeQueries.remove_question_words` empties `query_scope.text` and `logical_terms` of answer results only.
  - `read` gives `question_state`; `find_answers` is new. The stored JSON loader of the proposal owner moved to `smi_ingestion.stored_json` (`marked_loads`).
- **Conversation owner (`smi_assistant.conversations`).** Four tables: `assistant_conversations`, `conversation_turns`, `turn_context_members` and `conversation_drafts`. `Conversations` has create, send, prepare, cancel, draft save, delete and expire, plus the reads. Each command expires due conversations first. `turn_state` gives one of eight turn states.
- **K1 API.** `src/smi_review/conversation_reads.py` adds 4 reads (CR1–CR4) and 6 commands (CC1–CC6) under `/api/v1`. They register through `decisions.reply`, and `K1_REASONS` holds 22 reasons. No new API error code.
- **Configuration and operator.**
  - The optional `[conversations]` section requires every key.
  - `smi-ingest expire-conversations [--limit N]` (N from 1 to 10,000) is the eighth operator control.
  - `migrate` installs the tables.
- **Client.**
  - `conversations.mjs` (the screen) and `composer.mjs` (the input reducer) are new.
  - `catalogs.mjs` gets `CONVERSATION_DISPLAY` and the `conversation.*` keys in EN and KO.
  - `workspace.mjs` gets the CR3 renderers and the `conversation_turn` inspector kind.
  - `api.mjs` gets `keepalive` on request.
- **Retirement.**
  - `GET /knowledge/questions`, `/knowledge/conversations/{id}` and `/knowledge/answers/{id}` serve the conversation shell.
  - `POST /knowledge/questions` gives 404.
  - `answer_views.py` and `enrichment_views.py` are removed.
- **Docs.**
  - The 11 docs of AC17 and `GLOSSARY.md` changed.
  - 5 AGENTS.md files changed, and one new AGENTS.md/CLAUDE.md pair was added.
- **Tests.**
  - New files: 10 Python test files plus `tests/conversation_support.py`, and 4 Node files (2 test files, the stub values and the display launcher).
  - Existing-test edits are only on the Risk-flags lines, in 13 files. Two files use the kept legacy form `/knowledge/search` instead of `/proposals/new`, because their fixture app renders no proposal form. See the report.

## Results

- Head of the code `56e7e748`. Recorder S15-r1 at that head exits 1 (`CHECK_FAILED`). Its diagnostics are only the 39 approved test-change lines (26 `ASSERTION_CHANGE`, 13 `TEST_CHANGE`); there is no `PROTECTED_CHANGE`; the stages `node` and `python` are `not_run`.
- Full managed pytest at `7edc0cfd`: 6545 passed, 1 failed (the H3 client-literal scan). The client-only fix `56e7e748` followed. After the fix, 451 tests of the affected modules passed on the managed database. There was no second full run.
- Node at `56e7e748`: `check_client.mjs` passes; 214 of 214 tests pass.
- The known limits are in the report.

## Gate fix (S15-gatefix, neutral)

Report: `.scratch/pilot-roadmap/implementor/S15-gatefix-report.md`. Commits `de514baf`..`0c57794b` on top of `72615254`.

- **Expiry order (AC4, AC10, E109).** `Conversations.begin` (storage, authority, `expire()`) is the first step of CC1–CC6. The K1 command routes run it before the writer rule and the parser, through a new optional `first` argument of `reply.command`. CC6 passes `confirmed` to the owner, which checks it after the existence and the saved deletion request. The shared router's envelope refusals (CSRF, JSON, request ID, authority keys, 413) still come first.
- **Labels (S15-G13).** The EN turn actions are `Prepare` and `Cancel`, and KO is `준비` and `취소`.
- **Unreadable values (E108).** An effective expiry with one damaged stored term is unreadable. CR3 range-checks the member `position`, the member `item_bytes`, and the acceptance bounds `max_turns` and `max_bytes`. CC3 refuses a damaged bound or member ordinal with `conversation_state_unreadable`.
- **Contract text and journey row.** The answer projection lists `finding_count` and `findings_truncated`. CR2 `next_cursor` is a decimal string. A journey row shows only the approval state, the journey link and the task link (S15-H1), so the `created_at` line and the proposal link are removed.
- **Tests.** There are 2 new Python test files. Two test files of this ticket changed: the reply-budget stub owner and the Node conversation tests. No test that existed at the base changed.
- **Checks.** The focused managed runs, ruff, mypy, the import contracts, the docs check and Node all pass. The counts are in the report. No full suite was run.
