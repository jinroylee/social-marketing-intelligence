# S15 correction round 4 summary (neutral)

Ticket: S15-r4fix. Finding: `.scratch/pilot-roadmap/reviews/S15-r4/accepted.md` (C1). Report: `.scratch/pilot-roadmap/implementor/S15-r4fix-report.md`. Start `c71dfb13`; final code head `0844f71a`.

## What changed

- **C1, a load during a send (`composer.mjs`).** The state has the new field `loaded`. The `loadSaved` result sets it to the value of `locked`. `sendAccepted` keeps the box text when `loaded` is true; else it empties the box. `sendAccepted` and `unlocked` set it to false. The comparison of the box text with the sent text is removed.
- **Tests (S15 test files only).** One new test in `tests/client/composer.test.mjs` and one in `tests/client/conversations.test.mjs` (16 cases, with "keep mine" as the control). No existing test changed.
- No Python file, contract row, checker or document changed. The known issues have no change.

## Checks

- ruff `src tests tools`, lint-imports (11 kept), `tools/check_docs.py`, `node tools/check_client.mjs`: passed. mypy: no changed Python file; the four S15 source files of round 1 gave no issues.
- Checker, 0 violations: default budget 665,482 states; `--acts 1` 3,820,407 states; `--acts 2 --bsaves 2 --leaves 0 --pages 0 --polls 0` 359,797 states.
- Node at `0844f71a`: 241 tests, 241 passed.
- Full serial managed pytest at `0844f71a` (run `implementor-20261216161715-12395`): 6,595 passed, 1 failed. The failed test is `tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support`. Alone at the same head it passed 15 of 15 times (run `implementor-20261216181951-31369`).
- Recorder `S15-r4fix` at `0844f71a` (run `implementor-20261216182117-31804`): exit 1, `CHECK_FAILED`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`; the same 55 diagnostics as the S15-r3fix record log.
