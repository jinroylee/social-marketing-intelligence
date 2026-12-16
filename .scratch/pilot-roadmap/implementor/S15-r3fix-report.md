# S15 correction round 3 report

Ticket: S15-r3fix. Finding: `.scratch/pilot-roadmap/reviews/S15-r3/accepted.md` (C1). Start `40549f4b` (fast-forward). Final code head `badbc5f5`.

Only C1 is fixed. C2 to C8 and C10 are known issues and have no change. No Python file and no server behaviour changed.

## Commits

| Commit | Content |
| --- | --- |
| `9cfb24de` | Failing tests for C1 and the checker extension |
| `6b6d48c1` | The fix in `sendAccepted` of `composer.mjs`, with one sentence in the client AGENTS.md |
| `badbc5f5` | Correction of the checker extension (see "Checker") |

## Cause and fix

A locked box refuses input. Only the result of "Load the stored draft" can change the box during a send. `sendAccepted` emptied the box in each case. When the loaded version was also the receipt version, the empty box was then an unsaved text, and one CC5 `""` replaced the draft of tab B.

`sendAccepted` now empties the box only when it holds the sent text. Another text stays in the box. It is equal to the saved text, so `flush` starts no save.

## Failing, then passing

Command: `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`.

| Step | Result |
| --- | --- |
| `9cfb24de` | 78 tests, 75 passed, 3 failed |
| `6b6d48c1` | all client tests: 239 tests, 239 passed |
| `badbc5f5` | all client tests: 239 tests, 239 passed |

The three failures at `9cfb24de`:

- `E93: load the stored draft together with a send starts no save of its own`: one `saveDraft` with text `""` at version 1; none expected.
- `E93: load the stored draft together with a send keeps the draft of the other tab`: the stored draft was `""` at version 2; `long unsent note of tab B` at version 1 expected.
- `AC14: no order of the events with a conflict choice ...` (an existing test that uses the extended checker): `a CC5 replaced the text of tab B` in 475 states.

## Instances

Each instance has a row in both E93 tests:

1. Load, then send; CR2 first. Failed before, fixed.
2. Send, then load; CR2 first. Failed before, fixed.
3. Load, then send; CC2 first. Correct before and after.
4. Send, then load; CC2 first. Correct before and after.

Controls: `conflictKeepMine` in the same four orders has the same result as before (one CC5 `""` at version 1). The round 1 C2 tests (an exact resend with an older version) did not change and pass. After a load, input of the person starts one normal save.

Three mutations of the new line on a scratch copy (always empty the box, never empty it, inverted condition) made 3, 14 and 14 tests fail.

## Checker

Changes of `tests/client/composer-check.mjs`:

- A conflict choice lets tab A replace the text of tab B only after "keep mine". After a load, the person must first type or send in a box that is not locked.
- New move "A puts back the saved text" with the budget `returns`. Its default is 0, because the move finds known issue C2.
- A visited state stays in memory only as its digest. Before this change, the default budget with `--acts 1` used all of the 4 GB Node heap. The default budget gives the same 665,482 states as before.
- Correction in `badbc5f5`: a "keep mine" for a newer version replaces an older load. Before it, the check with two choices and two saves of tab B reported a write that the person chose (106 states). The path had no loss.

Results at `badbc5f5`:

| Budget (changes to the default) | States | Violations |
| --- | --- | --- |
| Default | 665,482 | 0 |
| `--acts 1` | 3,837,076 | 0 |
| `--acts 1`, client before the fix | 3,873,505 | `a CC5 replaced the text of tab B`: 31,272 |
| `--acts 2 --lost 0 --pages 0` | 202,025 | 0 |
| `--acts 2 --bsaves 2 --lost 0 --leaves 0 --pages 0 --polls 0` | 92,329 | 0 |
| `--acts 2 --bsaves 2 --leaves 0 --pages 0 --polls 0` | 360,025 | 0 |
| `--acts 1 --inputs 3 --lost 0 --pages 0 --leaves 0 --polls 0` | 89,913 | 0 |
| `--returns 1 --pages 0 --leaves 0` | 72,955 | two rules about the box, below |
| `--returns 1 --acts 1 --pages 0 --polls 0` | 949,649 | two rules about the box, below |

## Round 3 MINOR items that the extended checker finds

- **C2: found**, with `--returns 1`. The rules are `the text in the box is not the stored draft` and `the sent text stays the stored draft`. The shortest path is the input of C2: type, 1,000 ms, put back the saved text, then the CC5 receipt.
- **C3 to C8 and C10: not found.** The checker has no rule for `keepalive` (C3) or for a false head conflict (C5). It does not model a deleted conversation (C4), a second thread with a delete (C6), catalog text (C7), the receipt state (C8) or damaged rows (C10).

Two more inputs break the same two rules. A trial correction of C2 on a scratch copy does not close them, so they are siblings of C2:

1. The CC5 reaches the server and its response is lost; the person puts back the saved text. The older text stays the stored draft and no save goes.
2. A CC2 is accepted and its response is lost; the person puts back the last saved text. The box holds that text, the stored draft is empty, and the client does not know it.

Both exist before this round. No text of another tab is lost, and the box keeps the text of the person. I did not fix them. No budget shows a new loss of the stored text of tab B, so there is no question.

## Limits

- When tab B stored the same text as the sent text, a load during the send still ends with one CC5 `""`. The words are in the turn, and AC14 treats a stored draft that is equal to the sent text as the sent text.
- When tab B empties its draft after the CR2 read of the load and before the server runs the CC2, the box keeps the old text of tab B with no conflict. A later leave saves that text. The checker does not model an empty save of tab B; I found this with direct reducer events.
- The contract did not change. E93 already gives this result for `conflictLoadSaved`, but no row names the order with a send.
- No real browser was run.

## Checks

- ruff `src tests tools`: passed. mypy: no Python file changed; the four S15 source files of round 1 give no issues. lint-imports: 11 kept, 0 broken. `tools/check_docs.py`: passed. `tools/check_client.mjs`: 1,372 keys, 564 references.
- Node stage at `badbc5f5`: 239 tests, 239 passed, 0 failed.
- Full serial managed pytest: one run at `badbc5f5` (run `implementor-20261216134714-67110`): 6,596 passed, 0 failed, 1 warning (the unknown option `cache_dir`), in 1:52:11.
- Recorder: `--base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-r3fix` at `badbc5f5` (run `implementor-20261216153950-86207`): exit 1, `CHECK_FAILED`, stages `not_run`, record valid. Record: `harness/check-records/badbc5f575b0-1797403193835540000-2ea9ef81d2e9421c9feaa3a01c94153e.json`. 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`. The log is identical to the S15-r2fix log (55 lines).
- After the checks, only this report and the neutral summary were committed.
- Lessons applied: IMPLEM-001, 011, 014, 017, 019, 022.
