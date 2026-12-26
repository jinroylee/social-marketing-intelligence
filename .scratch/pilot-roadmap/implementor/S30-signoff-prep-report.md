# S30 sign-off preparation report

**State: READY for the human decision.** I installed no approval. The real trust store was not opened, created or written.

Goal: prepare the human sign-off of the protected-path changes and of the edits of existing tests of S30.

- Guard base: `abd984c62c624a011584f69b9d28534042027945` (the signed-off S21 and S26 head).
- Sign-off code head: `4e1fd3027f19a5752535dc59ecb6999ec661068b` on `integration/pilot-roadmap`, not pushed. The commit of this report comes after it and changes only `.scratch`.
- This ticket changed no product code and no test. It merged no branch.

## Read this first

1. **Three old checks became weaker and one became empty** in two of the five edited test files. The contract (line 627) says that no assertion becomes weaker. New tests hold the four checks. See "Lost checks".
2. **One fact is dropped:** the raw reason code is no longer visible text. See "Dropped facts".
3. **Known issues 1 to 5 stay open** (`reviews/S30-known-issues.md` in the control checkout). Issues 1 and 2 need a damaged stored value. Issues 3 to 5 are lock cases; issues 4 and 5 can give a 503 on a P1 read.
4. **The full run was not clean.** Database connections dropped. It gave 9 failures and 50 errors. 7 failures are the known Python 3.14 failures. Each other test passed later at the same head. One of them, `test_b3_r15`, passed only one time in three when it ran alone; the cause is older than S30. See "Checks".
5. **An old approval is out of date.** Commit `f442d6325d4994aba3fe51637fcc1fdbc55ee881` is on `approval/S30-signoff-2026-12-25`. The ticket names the branch `2026-12-26`, but the commit is on the `2026-12-25` branch. Do not install it. The defect that stopped that attempt (`test_e25`) is corrected; the test passes in the full run.

## Approval request

- Approval commit: `a6551fc0083f11d9e3facbcbd278414cc15ce6bd` on the local branch `approval/S30-signoff-2026-12-26`, parent `4e1fd3027f19a5752535dc59ecb6999ec661068b`, not pushed. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S30-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4`
- Schema: `schema_version` 1, one entry `S30`, the full base SHA, 13 exact paths, no wildcard. Paths and rules come from the guard output. Hashes and modes come from the Git objects of the base and of the code head.

| Path | Guard | Change | Decision |
|---|---|---|---|
| `src/smi_campaigns/AGENTS.md` | P 1 | `learning_context` and `shortlist_owners` | S30-Q6 |
| `src/smi_campaigns/planning/AGENTS.md` | P 1 | PO1, PO2, the guard, the new reads | S30-Q6 |
| `src/smi_review/AGENTS.md` | P 1 | `learning_reads`, the P1 shell, the retired form routes | S30-Q6 |
| `src/smi_review/api/AGENTS.md` | P 1 | the reads LR1 to LR5 and the commands LC1 to LC3 | S30-Q6 |
| `src/smi_review/quality/AGENTS.md` | P 1 | QO1 to QO4 | S30-Q6 |
| `src/smi_review/static/client/AGENTS.md` | P 1 | the P1 screen modules and their two checkers | S30-Q6 |
| `tools/docs_freshness_allowlist.toml` | P 1 | one entry removed: the name `P1` in `docs/data-model.md` is not needed now | S30 list |
| `tools/registry_literal_exceptions.toml` | P 1 | two entries: `conflict` in `learning-form.mjs`, `unavailable` in `learning-display.mjs` | contract, S30-Q10 |
| `tests/test_decisions_commands.py` | T 1, A 2 | the eight S30 routes in the count and in the exact set | S30-Q6 |
| `tests/test_decisions_retirement.py` | T 1, A 1 | the planning links from the real screen | S30-Q6 |
| `tests/test_graph_screen.py` | T 1 | three client modules in the exact set | S30-Q6 |
| `tests/test_monitoring_planning.py` | T 2, A 7 | two tests from the old page to LR1 to LR3, LC1, LC2 and the real screen | S30-Q6 |
| `tests/test_task_reads_http.py` | T 1, A 2 | 8 to 9 governed callers | S30-Q9 |
| Total | 8 P, 6 T, 12 A: 26 | | |

P is PROTECTED_CHANGE, T is TEST_CHANGE, A is ASSERTION_CHANGE. The six `CLAUDE.md` links did not change, so the guard does not report them. No path is S21, S26 or of another owner.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "a6551fc0083f11d9e3facbcbd278414cc15ce6bd", "manifest_sha256": "2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4", "decision_id": "S30-signoff-2026-12-26"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory, with the final approval commit. The clone is removed. Full output: `S30-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No approval | 1 | 26 (8 P, 6 T, 12 A) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | the same 26; their 13 paths are exactly the 13 of the manifest |

## Changed lines of the existing tests

Source: `git diff abd984c6 4e1fd302 -- tests`. Five existing files changed, with the 6 entries of the contract table. None is deleted or renamed. Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other.

### S30-Q6

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `test_decisions_commands.py` | none | 418-421 | C | the constant `S30_ROUTES` with eight routes |
| | 427-428 | 431-432 | C | `S30_ROUTES` in the count and in the set. Both comparisons stay exact |
| `test_graph_screen.py` | none | 478 | C | `learning.mjs`, `learning-form.mjs`, `learning-display.mjs`. The set stays exact |
| `test_decisions_retirement.py` | none | 108-113 | O, R | imports; the four reads (each must be 200); the links of the real screen |
| | 112 | 118-120 | T | the back link with its exact text; the pinned shortlist link; no retired address in a link |
| `test_monitoring_planning.py` | 320 | 320-324 | R, O | the page must be 200; imports and the campaign ID |
| | 321-324 | 325-331 | R, S | the plan form POST to LC1 |
| | 325-326 | 332-334, 338-340 | R, T | the page text to the LR2 fields, and the whole sentence in the real screen |
| | 327-330 | 335-340 | R, S, T | the note form POST to LC2; the note text from LR3 and in the real screen |
| | 338-342 | 348-355 | R, S | the first note form POST to LC2 |
| | 346-348 | 359-360, 364-368 | R, S, T | the refused note to LC2; the text is not in the error body, and not in the texts, fields, values and links of the screen |
| | 349 | 361-363, 369 | T | the page text to the reason, to `recorded_by` of LR3 and to the reason sentence of the screen |

### S30-Q9

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `test_task_reads_http.py` | 485 | 485 | C | 8 to 9 calls |
| | 489 | 489 | C | `smi_review/learning_reads.py` in the exact set. The `request_time` assertion did not change |

## Expected results that changed

| Old value | New value | Where |
|---|---|---|
| form POST of a plan: 303 to the page | LC1: 200, receipt `proposed` | `test_monitoring_planning.py:324` |
| form POST of a note: 303 to the page | LC2: 200, receipt `recorded` | `test_monitoring_planning.py:329`, `:342` |
| refused note: page status 422 | LC2: 409, reason `decision_note_support_unavailable` | `test_monitoring_planning.py:348-349` |
| request ID `new-withdrawn-note` | a UUID | `test_monitoring_planning.py:346` |
| 8 governed callers | 9 | `test_task_reads_http.py:485` |

## Lost checks, now in new tests

I edited no existing test for this. The new tests are in `tests/test_s30_signoff_checks.py`, a file that does not exist at the base. They use the real loopback server and the real screen module. This ticket reused them after a check at the final head. The S30 test renderer `tests/client/learning-render.mjs`, also new since the base, now also gives each attribute of each element.

| ID | Old assertion | What was lost | New test | Mutation that made it fail |
|---|---|---|---|---|
| L1 | `form(html, campaign_path + "/plans")` with one edited field, then `status == 303` (`:321-324`); the same for the notes (`:327-329`) | weakened: the new lines send a body made by hand, so they do not prove that the form of the page can save with its default values | `test_the_forms_of_the_screen_save_with_their_default_values_on_the_real_server` | M1: the default gaps are not sent |
| L2 | `"HTTP_SOURCE_COPY_SENTINEL" not in html` (`:348`) | weakened: the whole page, attributes included, became texts, fields, values and links | `test_no_text_value_or_attribute_of_the_screen_echoes_a_withdrawn_note_and_the_reviewer_stays` | M3: the refused text stays in an attribute |
| L3 | `"marketer-reviewer" in html` (`:349`) | weakened: only the JSON of LR3 | the same test | M2: the recorder of a note is not shown |
| L4 | `'/regenerate"' not in page and 'href="/shortlists/' not in page and f'href="/campaigns/{campaign_id}"' not in page` for the planning page (`test_decisions_retirement.py:115`) | **made empty** for the shell, which has no such content; the added check reads only link addresses | `test_no_text_value_or_attribute_of_the_screen_holds_a_retired_address` | M4: a retired form address in an attribute; M5: a retired shortlist address in an attribute |

I repeated the mutations at the final head. Before the mutations and after the restore, all 3 tests pass. Under each mutation, exactly the named test fails (`S30-signoff-prep-evidence/mutations.txt`).

My first version of the L1 test failed with 409. The cause was the test: two renders used the same stub request ID, and the server refused the second use with `learning_request_conflict`, as the contract tells. The test now uses one page for both forms.

## Dropped facts

| ID | Exact old assertion | The screen now | Contract row |
|---|---|---|---|
| D1 | `"decision_note_support_unavailable" in html` (`test_monitoring_planning.py:349`) | the raw code is not visible text. The screen shows its sentence, "The pinned shortlist support is unavailable or requires review. Source-dependent note text is withheld." The code is in `error.reason` of the answer | P60 |

## Checks

All at `4e1fd3027f19a5752535dc59ecb6999ec661068b`. The Python default is 3.14.9.

| Check | Result |
|---|---|
| ruff | passed |
| mypy on the 12 changed files of `src` and `tools` (the scope of `tools/check.py`) | passed |
| mypy on the 20 changed test files (not in that scope) | 3 errors, known from before: `tests/test_s30_parity.py:38`, `tests/test_s30_client_display.py:58`, `tests/fixtures/s30/make_legacy.py:51` |
| lint-imports | 11 kept, 0 broken |
| `tools/check_docs.py`, `tools/check_client.mjs` | passed |
| Recorder, label `S30-signoff` | exit 1 at the guard, as expected without the approval: 26 findings, all S30. Record `harness/check-records/4e1fd3027f19-1798245389929778000-3f4e912152a046a6b9b2e733bf86cd26.json` in the control checkout |
| Node stage, all client tests | 853 passed, 0 failed, 0 cancelled, 0 skipped. Three parts at the same time (1, 119 and 733 tests); each part exit 0 |
| Full serial pytest, one run, `implementor-20261226093700-91836` | **exit 1**: 8528 passed, 9 failed, 50 errors, 7,747 s |
| The 7 files with connection drops, first rerun, `implementor-20261226114641-21777` | **exit 1**: 87 passed, 2 failed, 56 errors |
| `test_b3_r15` alone with one small test, three times: `implementor-20261226114900-25873`, `implementor-20261226115322-28815`, `implementor-20261226115432-29069` | **passed one time (257 s), failed two times** |
| The 7 files without `test_b3_r15`, second rerun, `implementor-20261226115726-30220` | exit 0: 143 passed, 1 deselected, 622 s |

The 9 failures and 50 errors of the full run:

- 7 failures are the known failures of Python 3.14 in `S18-interpreter-evidence.md`: `test_graph_pages.py` 2, `test_task_status.py` 4, `test_role_worktrees_round3.py` 1. They are not S30.
- 50 errors are database connection drops on port 6543 ("server closed the connection unexpectedly"). 24 of them are in `test_s30_reads.py`. All these tests passed in a rerun, `test_decisions_retirement.py` included. The error of `test_b3_r15` is the exception: see below.
- `test_discovery_rows.py::test_e13_one_hundred_fifty_occurrences_show_the_newest_hundred_with_the_count` got a 503. It passed in the second rerun.
- `test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts` got a 503. This test is unreliable. See the next section.

One more test failed only in the first rerun: `test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart` read an instance before its first tick (`last_tick_at` was null). This is a time race in the test. It passed in the full run and in the second rerun. S30 changes no runtime code.

## Unreliable test `test_b3_r15`: older than S30

- The test makes 10,000 copies of an interpretation and then accepts a regeneration offer. The accept command reads each interpretation alone, three times. In the measured sizes each read opens its own connection.
- When the test failed alone, the server also refused the next connections, so the next test failed too. The connection drops of the first rerun start at this test. I infer that the many connections cause these drops. I did not look at the server. Another writer used a database at the same time.
- S30 did not cause it. I measured the accept command with fewer rows, one time for each size, with the same test body at the base and at the head (`S30-signoff-prep-evidence/b3-scale-base.txt`, `b3-scale-head.txt`):

| Copies | Statements, base | Statements, head | Time, base | Time, head |
|---|---|---|---|---|
| 250 | 1,985 | 1,985 | 6.53 s | 5.66 s |
| 500 | 3,485 | 3,485 | 12.58 s | 9.78 s |
| 1,000 | 6,485 | 6,485 | 24.15 s | 19.71 s |

The number of statements is equal. The times are single measurements on a shared database, so the difference is not a result. The full size of 10,000 was not run at the base.

Recommendation: a separate ticket for the owner of the campaign store, to read the interpretations in one statement. I changed nothing.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script ran for real, with the refused and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail, and a positive control for each negative check.
