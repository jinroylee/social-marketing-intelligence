# S30 sign-off preparation report

**State: NOT READY for sign-off.** The full test run found one S30 defect. The approval below is valid only for the present head. Do not install it before the question is decided.

Goal: prepare the human sign-off of the protected-path changes and of the edits of existing tests of S30. I installed no approval. Only the human product owner decides, and the real trust store was not opened, created or written.

- Guard base: `abd984c62c624a011584f69b9d28534042027945` (the signed-off S21 and S26 head).
- Sign-off code head: `381394f1011d1fc16a0512c394aa46707c350cfb` on `integration/pilot-roadmap`, not pushed. The commit of this report comes after it and changes only `.scratch`.
- Start: fast-forward to `e8e26048`. The product diff against `40358b47` was empty.

## Read this first

1. **S30 breaks one existing test.** `tests/test_graph_pages.py::test_e25_frontier_comes_from_both_owner_validity_reads` fails in the full run and alone. See "Product defect".
2. **Three old checks became weaker and one became empty** in two of the five edited test files. The contract (line 627) says that no assertion becomes weaker. New tests hold the four checks now. See "Lost checks".
3. **One fact is dropped:** the raw reason code is no longer visible text. See "Dropped facts".
4. **Two known issues stay open** (V1 and V2, both MINOR, `reviews/S30-known-issues.md`).
5. This ticket changed no product code.

## Product defect

- Test: `test_e25` opens one graph page and expects one call of `IngestedEvidence.validity`. It gets three (`assert (3 == 1)`).
- Cause: my commit `67eeaa04` of S30-r1corr, the fix of the E179 deadlock. `KnowledgeQueries.read` now calls `_lock_support` when a result has more than one publication. `_lock_support` calls `validity`. A graph page reads the result two times (process and display), so it makes two more calls.
- Proof: with the call off, the test passes (run `implementor-20261226012559-48538`). With the file restored, it fails (run `implementor-20261226012607-49276`). The file has no change now.
- Why it is late: S30-r1corr did not run the full suite, as its ticket says. Its report did not list the graph pages as a caller of `read`.
- Effect: the page result is not proven wrong. Each read of a result with more than one publication does one more validity read. This applies to all callers of `read`, not only to P1.

Options. I tried none of them:

| Option | Change | Result |
|---|---|---|
| A (recommended) | `read` takes the ordered lock only when the caller asks for it. The P1 paths (LR3, LR5, LC2) ask | `test_e25` stays as it is. The other callers go back to the behaviour at the base, which includes their old lock order |
| B | the ordered lock gets its own source lock method and does not call `validity` | all callers keep the protection; more new code in the ingestion owner |
| C | the product code stays and `test_e25` expects three calls | one more edit of an existing test, which needs exact approval; the extra reads stay |

After A or B, the E179 barrier tests, the graph tests and the full suite must run again. Each option changes the head, so the manifest and the approval commit must be built again.

## Approval request

- Approval commit: `f442d6325d4994aba3fe51637fcc1fdbc55ee881` on the local branch `approval/S30-signoff-2026-12-25`, parent `381394f1011d1fc16a0512c394aa46707c350cfb`, not pushed. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S30-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `63711be75d04589624e77b6c43a0483db28fba267d7e18af90b52272f5b8f0df`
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
{"approval_commit": "f442d6325d4994aba3fe51637fcc1fdbc55ee881", "manifest_sha256": "63711be75d04589624e77b6c43a0483db28fba267d7e18af90b52272f5b8f0df", "decision_id": "S30-signoff-2026-12-25"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory. The clone is removed. Output: `S30-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No approval | 1 | 26 (8 P, 6 T, 12 A) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | the same 26; their 13 paths are exactly the 13 of the manifest |

## Changed lines of the existing tests

Source: `git diff abd984c6 381394f1 -- tests`. Five existing files changed, with the 6 entries of the contract table. None is deleted or renamed. Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other.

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

I edited no existing test for this. The new tests are in `tests/test_s30_signoff_checks.py`, a file that does not exist at the base. They use the real loopback server and the real screen module. The S30 test renderer `tests/client/learning-render.mjs`, also new since the base, now also gives each attribute of each element.

| ID | Old assertion | What was lost | New test | Mutation that made it fail |
|---|---|---|---|---|
| L1 | `form(html, campaign_path + "/plans")` with one edited field, then `status == 303` (`:321-324`); the same for the notes (`:327-329`) | weakened: the new lines send a body made by hand, so they do not prove that the form of the page can save with its default values | `test_the_forms_of_the_screen_save_with_their_default_values_on_the_real_server` | M1: the default gaps are not sent |
| L2 | `"HTTP_SOURCE_COPY_SENTINEL" not in html` (`:348`) | weakened: the whole page, attributes included, became texts, fields, values and links | `test_no_text_value_or_attribute_of_the_screen_echoes_a_withdrawn_note_and_the_reviewer_stays` | M3: the refused text stays in an attribute |
| L3 | `"marketer-reviewer" in html` (`:349`) | weakened: only the JSON of LR3 | the same test | M2: the recorder of a note is not shown |
| L4 | `'/regenerate"' not in page and 'href="/shortlists/' not in page and f'href="/campaigns/{campaign_id}"' not in page` for the planning page (`test_decisions_retirement.py:115`) | **made empty** for the shell, which has no such content; the added check reads only link addresses | `test_no_text_value_or_attribute_of_the_screen_holds_a_retired_address` | M4: a retired form address in an attribute; M5: a retired shortlist address in an attribute |

Before the mutations and after the restore, all 3 tests pass. Under each mutation, exactly the named test fails (`S30-signoff-prep-evidence/mutations.txt`).

My first version of the L1 test failed with 409. The cause was the test: two renders used the same stub request ID, and the server refused the second use with `learning_request_conflict`, as the contract tells. The test now uses one page for both forms.

## Dropped facts

| ID | Exact old assertion | The screen now | Contract row |
|---|---|---|---|
| D1 | `"decision_note_support_unavailable" in html` (`test_monitoring_planning.py:349`) | the raw code is not visible text. The screen shows its sentence, "The pinned shortlist support is unavailable or requires review. Source-dependent note text is withheld." The code is in `error.reason` of the answer | P60 |

## Checks

All at `381394f1`. The Python default is 3.14.9.

| Check | Result |
|---|---|
| ruff on `src tests tools` | passed |
| mypy on the 9 changed files of `src` and `tools` (the scope of `tools/check.py`) | passed |
| mypy on changed test files (not in that scope) | 3 errors: `tests/test_s30_parity.py:38`, `tests/test_s30_client_display.py:58`, `tests/fixtures/s30/make_legacy.py:51` |
| lint-imports | 11 kept, 0 broken |
| `tools/check_docs.py`, `tools/check_client.mjs` | passed |
| Recorder, label `S30-signoff` | exit 1 at the guard, as expected: 26 findings, all S30. Record `harness/check-records/381394f1011d-1798208102973104000-88ce91a32dd84ec8a6800f4c5af1bfce.json` |
| Node stage, all client tests | 853 passed, 0 failed, 0 skipped, 2,519 s |
| Full serial pytest, run `implementor-20261225231531-26994` | **exit 1**: 8258 passed, 10 failed, 258 errors, 6,987 s |
| The 14 files with failures or errors, alone, run `implementor-20261226011222-92062` | **exit 1**: 917 passed, 8 failed, 1 error, 805 s |
| `tests/test_s20_monitoring_reads.py` alone, run `implementor-20261226012619-50463` | 121 passed |

The failures of the full run:

- 258 errors and 2 failures (`test_runtime_tick.py`, `test_s07_r2_fixes.py`) are database connection drops on port 6543. All of them passed in the reruns; one test needed the second rerun.
- 7 failures are the known failures of Python 3.14 in `S18-interpreter-evidence.md`: `test_graph_pages.py` 2, `test_task_status.py` 4, `test_role_worktrees_round3.py` 1.
- 1 failure is `test_e25`, the S30 defect.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script ran for real, with the refused and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail, and a positive control for each negative check.
