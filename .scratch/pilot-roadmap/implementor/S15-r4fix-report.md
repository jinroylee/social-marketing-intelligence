# S15 correction round 4 report

Ticket: S15-r4fix. Finding: `.scratch/pilot-roadmap/reviews/S15-r4/accepted.md` (C1). Start `c71dfb13` (fast-forward). Final code head `0844f71a`.

Only C1 is fixed. The known issues have no change. No Python file, server behaviour, contract row or document changed.

## Commits

| Commit | Content |
| --- | --- |
| `513afc24` | Failing tests for C1 |
| `0844f71a` | The fix in `composer.mjs` |

## Cause and fix

Round 3 found a load during a send by a comparison of the box text with the sent text. When tab B stored the same text, the comparison found no load. The receipt emptied the box, and one CC5 `""` erased the draft of tab B.

The state has the new field `loaded`. The `loadSaved` result sets it to `state.locked`. `sendAccepted` keeps the box text when `loaded` is true, else it empties the box. `sendAccepted` and `unlocked` set `loaded` to false, so it applies to one send only. The text comparison is gone.

My round 3 report named this case as a limit that AC14 permits. That was wrong: the AC14 rule about a text equal to the sent text applies only when the person did not select the load action.

## Failing, then passing

| Step | Command | Result |
| --- | --- | --- |
| `513afc24` | `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs` | 80 tests, 78 passed, 2 failed |
| `0844f71a` | `node --test tests/client/*.test.mjs` | 241 tests, 241 passed |

The two failures at `513afc24`:

- `E93: a draft loaded during a send stays when it equals the sent text`: one `saveDraft` with text `""` at version 1; none expected.
- `E93: load the stored draft together with a send keeps an equal draft of the other tab`: the stored draft was `""` at version 2; `Mine` at version 1 expected.

## Instances

| Receipt | Action order | First response | Before | After |
| --- | --- | --- | --- | --- |
| accepted | load, send | CR2 | erased | kept |
| accepted | send, load | CR2 | erased | kept |
| duplicate | load, resend | CR2 | erased | kept |
| duplicate | resend, load | CR2 | erased | kept |
| accepted and duplicate | each order | CC2 | kept | kept |

I measured each "Before" value with a scratch copy of the new screen test at `513afc24` that prints each case and does not stop at the first failure.

Controls in the tests:

- `conflictKeepMine` in the same 8 cases: one more CC5 `""` at the stored version, and an empty box.
- A later send of the loaded text empties the box and names the loaded version.
- The send fails after the load: the exact resend is a new decision of the person, so its receipt empties the sent text (round 1 C2).
- The earlier E89, E90, E93, E112 to E114, E117 and E118 tests did not change and pass.

## Class checks

Five mutations on a scratch copy: a load always sets the field; a load never sets it; the receipt does not reset it; the failed send does not reset it; the text comparison of round 3. Each made 2 or more tests fail.

The committed checker did not change. Its results at `0844f71a`, all with 0 violations:

| Budget | States |
| --- | --- |
| Default | 665,482 |
| `--acts 1` | 3,820,407 |
| `--acts 2 --bsaves 2 --leaves 0 --pages 0 --polls 0` | 359,797 |

A scratch copy of the checker (not committed) gives tab B the text `a1`, equal to the first text of tab A. Its rule reports only a write that replaces a loaded draft before the person types or sends:

| Client | Budget | States | Violations |
| --- | --- | --- | --- |
| Before the fix | `--acts 1 --pages 0 --polls 0` | 359,642 | 292 |
| After the fix | `--acts 1 --pages 0 --polls 0` | 355,863 | 0 |
| After the fix | `--acts 1` | 3,596,428 | 0 |
| After the fix | `--acts 2 --bsaves 2 --leaves 0 --pages 0 --polls 0` | 249,209 | 0 |
| After the fix | `--acts 1 --inputs 1 --sends 3 --bsaves 2 --leaves 0 --pages 0 --polls 0` | 5,543 | 0 |

I found no other loss of a stored text of another tab.

## Documents

The sentence of `src/smi_review/static/client/AGENTS.md` about a draft that is loaded during a send agrees with the code, now also for equal texts. It did not change. The header comment of `composer.mjs` documents `loaded`.

`reviews/S15-known-issues.md` still lists the equal-text case in its last line ("Limits recorded in S15-r3fix-report"). That part is now closed. I did not edit the file.

## Checks

- ruff `src tests tools`: passed. mypy: no Python file changed; the four S15 source files of round 1 give no issues. lint-imports: 11 kept, 0 broken. `tools/check_docs.py`: passed. `tools/check_client.mjs`: 1,372 keys, 564 references.
- Node stage at `0844f71a`: 241 tests, 241 passed, 0 failed.
- Full serial managed pytest: run `implementor-20261216161715-12395` at `0844f71a`: **6,595 passed, 1 failed**, 1 warning, in 2:00:21. See "The failure of the full run".
- Recorder: `--base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-r4fix` at `0844f71a`, run `implementor-20261216182117-31804`: exit 1, `CHECK_FAILED`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`. The log is identical to the S15-r3fix log (55 diagnostics).
- No real browser was run.
- Lessons applied: IMPLEM-001, 011, 014, 017, 019, 022.

## The failure of the full run

`tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support` failed. The assertion at `tests/client/workspace-http.mjs:40` found the inspector state `unavailable`; it expects `available` or `review_required`.

What I measured:

- The script of this test loads seven client modules: `api`, `catalogs`, `i18n`, `freshness`, `shell`, `registry` and `workspace`. It does not load `composer.mjs`, the only product file that this round changes.
- The test file alone passed at `0844f71a`: 28 passed (run `implementor-20261216181807-30849`).
- The test alone passed 15 of 15 times at `0844f71a` (run `implementor-20261216181951-31369`).
- The same assertion failed in a full run on 2026-12-03 (run `implementor-20261203140351-27084`: 5,678 passed, 1 failed), with the state `stale`.

The cause is not proved. The test does not print the withhold reason. In `workspace.mjs` and `freshness.mjs`, `stale` comes from an expired lease, and `unavailable` comes from a failed read, from metadata that fails the clock checks, or from a withheld answer. A clock or timing effect agrees with the two failures, but this is an inference.

I did not change the test and did not start a second full run. The coordinator accepted this run.

### For the coordinator's backlog: intermittent failure

- Test: `tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support`.
- Run `implementor-20261203140351-27084` (2026-12-03): inspector state `stale`.
- Run `implementor-20261216161715-12395` (2026-12-16): inspector state `unavailable`.
- Cause: not known. A first step is to print the withhold reason when the assertion fails.
