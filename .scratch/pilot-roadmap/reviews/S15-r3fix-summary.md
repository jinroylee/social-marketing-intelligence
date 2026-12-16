# S15 correction round 3 summary (neutral)

Ticket: S15-r3fix. Finding: `.scratch/pilot-roadmap/reviews/S15-r3/accepted.md` (C1). Report: `.scratch/pilot-roadmap/implementor/S15-r3fix-report.md`. Start `40549f4b`; final code head `badbc5f5`.

## What changed

- **C1, receipt of a send (`composer.mjs`).** `sendAccepted` empties the box when the box holds the sent text. When the box holds another text, that text stays.
- **AGENTS.md.** One sentence in `src/smi_review/static/client/AGENTS.md` about a draft that is loaded during a send.
- **Checker (`tests/client/composer-check.mjs`).**
  - After "load the saved text", tab A may replace the text of tab B only after input or a send in a box that is not locked. After "keep mine" it may do so at once. A newer choice replaces an older load.
  - New move "A puts back the saved text", budget `returns`, default 0.
  - Visited states are kept as digests.
- **Tests (S15 test files only).** One new test in `tests/client/composer.test.mjs` and one in `tests/client/conversations.test.mjs`, both with "keep mine" as the control. No existing test in these two files changed.
- No Python file, contract row or other document changed. C2 to C8 and C10 have no change.

## Checks

- ruff `src tests tools`, lint-imports (11 kept), `tools/check_docs.py`, `node tools/check_client.mjs`: passed. mypy: no changed Python file; the four S15 source files of round 1 gave no issues.
- Checker: default budget 665,482 states, 0 violations; `--acts 1` 3,837,076 states, 0 violations; `--acts 1` with the client before the fix, 31,272 states with a violation.
- Node at `badbc5f5`: 239 tests, 239 passed.
- Full serial managed pytest at `badbc5f5` (run `implementor-20261216134714-67110`): 6,596 passed, 0 failed.
- Recorder `S15-r3fix` at `badbc5f5` (run `implementor-20261216153950-86207`): exit 1, `CHECK_FAILED`, stages `not_run`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`; the same 55 lines as the S15-r2fix record log.
