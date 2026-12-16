# S15 correction round 2 report

Ticket: S15-r2fix. Findings: `.scratch/pilot-roadmap/reviews/S15-r2/accepted.md` (C1, C2, C3, C6). Method: `.scratch/pilot-roadmap/implementor/S15-stepback.md` section 3. Start `8e714c8f` (fast-forward). Code head `8c3b744e`; text head `a9a34f7e`.

C4, C5 and C7 are known issues. I did not change them. No Python file and no server behaviour changed.

## Commits

| Finding | Failing test | Fix |
| --- | --- | --- |
| C1 (with the send path) | `0bf03f12` | `fc882b55` |
| C6 | `9bd80441` | `fc882b55` |
| Conflict choice read (step-back 3.5) | `24154211` | `fc882b55` |
| C3 | `0972f0fa` | `51470c04` |
| C2 | `1c116d88` | `8c3b744e` |
| Docs and AGENTS.md | — | `3164a1f9` |
| Contract AC13, AC14, rows E112 to E118 | — | `a9a34f7e` |

C1, C6 and the conflict choice have one cause and one fix: the composer decided from a draft state that it did not observe.

## Failing, then passing

Command: `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`.

| Step | Result | Failing tests |
| --- | --- | --- |
| C1 tests, old code | 59 passed, 5 failed | `AC14: after sendAccepted a different stored draft gives the conflict state`; `AC14: a send before the stored draft is known carries no draft version`; `AC14 and S15-G18: no order of the events ...`; `E93: a send does not let the next save replace ...`; `E93: the next send does not empty ...` |
| C6 tests added | 59 passed, 7 failed | Also `E89: with one lost request or response ...` and `E89: a conflict that the same lost send caused ...` |
| Choice tests added | 59 passed, 10 failed | Also `AC14: a conflict choice uses only ...`, `AC14: no order of the events with a conflict choice ...` and `E93: a conflict choice does not use a CR2 read ...` |
| After `fc882b55` | 72 passed, 0 failed | — |
| C3 test, then `51470c04` | 1 failed, then 73 passed | `AC14: a page leave reaches a thread that is not active` |
| C2 tests, then `8c3b744e` | 3 failed, then 76 passed | The three `AC13: ...` tests of the gap, the standalone answer and the late AR3 response |

Three tests and one checker rule are in the fix commit `fc882b55`, not in a failing-test commit before it: `AC14: one receipt causes at most one extra CR2 read ...`, `AC14: a late CR2 read does not move the head back`, `AC14: a leave after a receipt and before its CR2 result ...` and the rule "a save waits and no CR2 read is in flight". I ran the three tests later on a scratch copy with the client of `24154211`: 3 tests, 3 failed (1 extra read expected, 0 found; head 4 expected, 3 found; 3 CR2 reads expected, 2 found).

Examples of the failures on the old code: the server text was `n`, expected `long unsent note of tab B` (C1 save); the server text was `""`, expected the same note (C1 send); `Knowledge gap: None` with 0 links, expected the gap text with 1 link (C2).

## Instances per finding

- **C1.** Fixed: (1) the timer save after a receipt; (2) the thread-leave and page-leave save after a receipt; (3) the `draft_version` of the next send; (4) the same after an exact resend and after more than one save of tab B. One gate (`flush`) starts each save of an unsaved text, and each write names an observed version.
- **C6.** Fixed: (1) the conflict from the 409 of the same lost send ends at the receipt when CR2 shows no text of another tab; (2) the sent text does not stay as the draft after a lost CC5 response, also when the thread is not open.
- **Conflict choice.** Fixed: (1) a choice takes only the CR2 read that it started; (2) a failed choice read gives the two actions back (before, the composer waited with no action); (3) a late CR2 read does not move the head back. Item 3 is a guard for this round, because a thread can now have two CR2 reads at one time.
- **C3.** Fixed: `pagehide`, hidden, a leaving link and `close()`, each with a save and with a send in flight (8 cases).
- **C2.** Fixed: (1) the log turn; (2) the standalone answer; (3) an AR3 response that arrives after a newer one; (4) a turn that leaves the log and comes back (its research part stayed empty).

## Design limits of step-back 3.5

- One receipt starts at most one extra CR2 read, also when the server always answers with an older version. No text waits: no extra read. Tests: `AC14: one receipt causes at most one extra CR2 read ...` and a rule of the checker.
- The conflict choice: see above.

## Checker

`tests/client/composer-check.mjs` explores each order of the events. It has its own list of observed versions, so its rules do not repeat the code of the reducer. `composer.test.mjs` runs four small budgets. Larger budgets, run by hand at the code head, all with 0 violations:

| Budget (changes to the default) | States |
| --- | --- |
| Default (2 inputs, 2 sends, 1 save of B, 1 loss, 1 thread leave, 1 page leave, 1 poll) | 665,482 |
| 1 conflict choice, no page leave, no poll | 402,117 |
| 2 conflict choices, no loss, no page leave | 201,269 |
| 2 saves of B, no leave | 105,490 |
| 3 inputs, 3 sends, no loss, no leave, no poll | 66,581 |

Nine mutations of the reducer on a scratch copy (for example: trust the receipt, ignore the receipt version, take any read for a choice, ask without a limit): the checker tests found each one.

## Item 2 of the decisions: existing S15 rows

No existing S15 test row asserts `sendAccepted`, `input`, `draftDue` with no `logLoaded` between them. I measured this with a recording copy of the reducer during both client test files. The only row with this order is the new read-limit test, and it expects no save. No existing test changed.

For the holdout run: a reducer test that expects a save in this order fails now by design. `logLoaded` without the field `read` still answers the open choice, so a test that sends plain `logLoaded` events stays valid.

## Checks

- ruff `src tests tools`: passed. mypy: no Python file changed; the four S15 source files of round 1 give no issues. lint-imports: 11 kept, 0 broken. `tools/check_docs.py`: passed. `tools/check_client.mjs`: 1,372 keys, 564 references.
- Node stage (`node --test tests/client/*.test.mjs`): 237 tests, 237 passed, 0 failed, at `a9a34f7e`.
- Full serial managed pytest: one run at `a9a34f7e` (run `implementor-20261216103930-6165`): 6,596 passed, 0 failed, 1 warning, in 1:50:57. The warning is the unknown option `cache_dir`, because the command turns the cache plugin off.
- Recorder: `--base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-r2fix` at `a9a34f7e` (run `implementor-20261216123056-13083`): exit 1, `CHECK_FAILED`, stages `not_run`, record valid. Record: `harness/check-records/a9a34f7ed2dd-1797391858896777000-7bee929403134adba4b666c619363942.json`. 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`. The log has no difference from the S15-r1fix log (55 lines).
- After the checks, only this report and the neutral summary were committed.

## Known limits

- When the browser destroys the page while a CC5 or the CR2 read after a receipt is in flight, the newer text is not saved (recorded in the contract, AGENTS.md and `docs/local-review.md`).
- A false conflict with no later receipt stays a known issue (decision 3).
- When the one extra CR2 read fails, the text stays in the box until the next CR2 read of the open thread, or until the thread opens again.
- I did not run a real browser. The screen tests use the real client modules with a stub server that follows AC4 and AC9.
- Lessons applied: IMPLEM-001, 010, 011, 014, 015, 017, 019, 020, 022, 023.
