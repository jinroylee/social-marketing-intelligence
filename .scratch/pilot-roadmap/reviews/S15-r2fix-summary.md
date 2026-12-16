# S15 correction round 2 summary (neutral)

Ticket: S15-r2fix. Findings: `.scratch/pilot-roadmap/reviews/S15-r2/accepted.md` (C1, C2, C3, C6). Report: `.scratch/pilot-roadmap/implementor/S15-r2fix-report.md`. Start `8e714c8f`; final code head `8c3b744e`; final text head `a9a34f7e`.

## What changed

- **C1 and C6, stored draft in the composer (`composer.mjs`, `conversations.mjs`).**
  - New composer state fields `unproved` (`null` or `{floor, asked, sent}`), `unknownSave`, `reads` and `choice`.
  - `sendAccepted` with a draft version that is not the known version sets `unproved`. While it is set, no CC5 starts and a new CC2 carries `draft_version` null. An exact resend keeps its body.
  - `logLoaded` with a draft at `floor` or above clears `unproved`. The empty text, the sent text, the text of a save with no known result or the text in the box becomes the saved text at that version, and a conflict state ends. Any other text gives the draft conflict.
  - One function, `flush`, starts the timer save, the leave save and the save after a receipt or a CR2 read.
  - A save that waits starts one CR2 read of its own, at most one for each receipt. Effect `readLog` has the field `read`.
  - `logLoaded` does not decrease `head`.
- **Conflict choice.** `conflictKeepMine` and `conflictLoadSaved` start a CR2 read and use only its result. New event `logFailed`: the conflict stays and the two actions show again.
- **C3, page leave (`conversations.mjs`).** `pagehide`, hidden, a leaving link and `close()` dispatch `pageLeave` to each thread in memory.
- **C2, research status (`conversations.mjs`).** The log and the standalone answer read AR3 when the answer ID or the state changes (for CR4: `status` or `usable`). An older AR3 response does not replace a newer one.
- **Docs and AGENTS.md.** `docs/local-review.md`, `docs/development.md`, `src/smi_review/static/client/AGENTS.md`.
- **Contract.** AC13, AC14 and the new rows E112 to E118.
- **Tests (S15 test files only).**
  - New `tests/client/composer-check.mjs`: explores the orders of the composer events against a model server.
  - `tests/client/composer.test.mjs` and `tests/client/conversations.test.mjs`: 17 new tests. No existing test changed.
- No Python file changed. C4, C5 and C7 have no change.

## Checks

- ruff `src tests tools`, lint-imports (11 kept), `tools/check_docs.py`, `node tools/check_client.mjs`: passed. mypy: no changed Python file; the four S15 source files of round 1 gave no issues.
- Node at `a9a34f7e`: 237 tests, 237 passed.
- Full serial managed pytest at `a9a34f7e` (run `implementor-20261216103930-6165`): 6,596 passed, 0 failed.
- Recorder `S15-r2fix` at `a9a34f7e` (run `implementor-20261216123056-13083`): exit 1, `CHECK_FAILED`, stages `not_run`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`; the same 55 lines as the S15-r1fix record log.
