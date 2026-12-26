# S27 sign-off preparation report

**State: READY for the human decision.** I installed no approval. The real trust store was not opened, created or written.

Goal: prepare the human sign-off of the protected-path changes and of the edits of existing tests of S27.

- Guard base: `4e1fd3027f19a5752535dc59ecb6999ec661068b` (the signed-off S30 head).
- Product code head: `5e247acb8df44552f84a45cead7dee205fdf4fc1`. No file in `src`, `tools` or `docs` changed after it.
- Sign-off head: `8ed964edc53d90d7df4d4a96a2ab99f8893c63af` on `integration/pilot-roadmap`, not pushed. It adds two scratch files and the new sign-off tests to the product code head. The commit of this report comes after it and changes only `.scratch`.
- I merged no branch.

## Read this first

1. **Five old checks became weaker.** The contract says that no assertion becomes weaker. New tests now hold these checks, each with a mutation proof. No assertion was removed without a replacement or made empty. See "Lost checks".
2. **One fact is dropped:** the member `resumable` of the old document. See "Dropped facts".
3. **Two expected results changed for one input.** A detail step that stops after its request now has the decision `stop`. The old document had `retrieve`. Its support counts are now 1 and 1. They were 0 and 0. The contract states both (AC11).
4. **Known issue F1 stays open** (`reviews/S27-known-issues.md` in the control checkout).
5. **The full run was not clean.** Database connections dropped. It gave 8 failures and 115 errors. Seven failures are the known Python 3.14 failures. Each other test passed later at the same head. `test_e12_e19` failed two times and passed one time. It is intermittent from before S27. See "Checks".

## Approval request

- Approval commit: `61295e05a57741958c9d6f404080e3454f164591` on the local branch `approval/S27-signoff-2026-12-27`, parent `8ed964edc53d90d7df4d4a96a2ab99f8893c63af`, not pushed. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S27-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6`
- Schema: `schema_version` 1, one entry `S27`, the full base SHA, 29 exact paths, no wildcard. Paths and rules come from the guard output. Hashes and modes come from the Git objects of the base and of the sign-off head.

| Path | Guard | Change | Decision |
|---|---|---|---|
| `src/smi_ingestion/AGENTS.md` | P 1 | `known_pairs`, `require_exact`, the frontier of a failed save | contract file list |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | P 1 | the refusal of a checkpoint that was already ranked | contract file list |
| `src/smi_knowledge/AGENTS.md` | P 1 | `reconcile_support_runs` | contract file list |
| `src/smi_review/AGENTS.md` | P 1 | T1 shows the plan | contract file list |
| `src/smi_review/static/client/AGENTS.md` | P 1 | the section "Acquisition plan" | contract file list |
| `src/smi_runtime/AGENTS.md` | P 1 | the fourth maintenance stage; the known limit is closed | contract file list |
| `src/smi_tasks/AGENTS.md` | P 1 | a pointer to the plan owner | contract file list |
| `src/smi_tasks/discovery/AGENTS.md` | P 1 | the call from the plan owner | contract file list |
| `src/smi_tasks/plans/AGENTS.md` | P 1 | new file | contract file list |
| `src/smi_tasks/plans/CLAUDE.md` | P 1 | new link to `AGENTS.md` (mode 120000) | contract file list |
| `src/smi_tasks/supplementation/AGENTS.md` | P 1 | the package keeps only the policy and the target | contract file list |
| `tests/test_supplementation.py` | T 15, A 26 | T1 | S27-Q0 |
| `tests/test_pilot_configuration.py` | T 1, A 1 | T2 | S27-Q0 |
| `tests/test_source_selection_live.py` | T 2, A 2 | T3 | S27-Q0 |
| `tests/test_task_callers.py` | T 1 | T4 | S27-Q0 |
| `tests/test_task_parity.py` | T 5, A 9 | T5 | S27-Q0 |
| `tests/test_task_reads_http.py` | T 1 | T6 | S27-Q0 |
| `tests/test_task_status.py` | T 4, A 4, Pm 1 | T7 | S27-Q0 |
| `tests/client/tasks.test.mjs` | T 5, A 6 | T8 | S27-Q0, S27-D1, S27-D4 |
| `tests/h3_registry_scan.py` | T 1 | T9 | S27-Q0 |
| `tests/test_runtime_tick.py` | T 2 | T10 | S27-Q0 |
| `tests/test_runtime_maintenance.py` | T 1 | T11 | S27-Q0 |
| `tests/test_runtime_docs.py` | T 2, A 3 | T12 | S27-Q0 |
| `tests/test_conversation_docs.py` | T 1, A 1 | T13 | S27-Q0 |
| `tests/test_graph_pages.py` | T 2, A 2 | T13 | S27-Q0 |
| `tests/test_s20_docs.py` | T 1, A 1 | T13 | S27-Q0 |
| `tests/test_s21_docs.py` | T 1, A 1 | T13 | S27-Q0 |
| `tests/test_runtime_health.py` | T 1 | T14 | S27-D1 |
| `tests/test_s26_client_display.py` | T 1 | T15 | S27-D1 |
| Total | 11 P, 47 T, 56 A, 1 Pm: 115 | | |

P is PROTECTED_CHANGE, T is TEST_CHANGE, A is ASSERTION_CHANGE, Pm is PARAMETER_CHANGE (`tests/test_task_status.py:602`). `tests/test_discovery_display.py` (T16) changes one comment. The guard does not report it, so the manifest does not have it.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "61295e05a57741958c9d6f404080e3454f164591", "manifest_sha256": "91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6", "decision_id": "S27-signoff-2026-12-27"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory, with the final approval commit. The clone is removed. Full output: `S27-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No approval | 1 | 115 (11 P, 47 T, 56 A, 1 Pm) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | the same 115; the 11 protected paths are exactly those of the manifest |

The ticket names the guard base `1ca76ac7` for this step. I used `4e1fd302`. An approval is valid only for its exact base, and the ticket gives `4e1fd302` as the base of the manifest.

## Changed lines of the existing tests

`S27-signoff-prep-evidence/changed-lines.txt` has each changed line with its number and its entry: 19 files, 124 lines removed, 165 lines added. No file is deleted or renamed. Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other.

### S27-Q0

| Entry | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| T1 | 73, 74, 103, 104, 173, 174, 198, 209, 212, 236, 241, 257, 275, 298, 314, 317, 331, 332, 358, 383, 398 | the same | T | the same state, decision, reason or source outcome, now from step 2 of `plan`; the support ID from `support.collected` |
| | 75, 299 | the same | T, S | missingness `missing` and `present` became `avoidance.matched` 0 and 1 |
| | 300 | the same | T, S | freshness `fresh` and `stale` became `fresh_support` and `capture_stale` |
| | 142 | the same | S | the title "Selective supplementation" became "Acquisition plan" |
| | 238 | the same | T | the basis from `support.basis` of the step |
| | 318 | the same | T, S | the availability of the item became `available_count == 0` |
| | 333 | the same | S | `resumable is False` became `stop_class == 'response_unknown'` |
| T2 | 487 | 487 | T | the same reason from step 2 |
| T3 | 304, 317 | the same | T | the same reason and decision from step 2 |
| T4 | 44 | 44 | C | the member `supplementation` became `plan` in the exact shape |
| T5 | 34, 186 | 34, 186-187, 216-222 | C, O | the fact name. The new comparison has the state, the method and each step. The old one had only "is null" |
| | 284-306 | none | O | the source scan of the old owner is removed |
| | 308-322 | 292-309 | T, C | the client maps against `plans/codes.py`: 5 states, 2 decisions, 22 reasons, the stop classes, the plan states |
| | 383 | 356, 371-377 | C | the exact members of the plan, of a step and of the statement |
| | 391-394, 408-409, 423-424 | 385-389, 403-410, 424-426 | C | the exact code set of each coded member; the reason set |
| T6 | 19 | 19 | C | the member name in the exact set |
| T7 | 197 | 197 | C | the member name |
| | none | 545-552, 560, 564-573 | O | helpers and two more damaged documents |
| | 569, 570, 577 | 588-590, 597-598 | O, S | the damaged documents go to a keyword task from before S27; the result is an unreadable plan or step |
| | 603, 604 | 624-626 | S | the expected members of the step; see "Expected results that changed" |
| | 606, 607, 618, 624, 625 | 628, 629, 640, 646-648 | T, O | names; the step in place of the object; the decision of the owner is compared too |
| T8 | 60, 309, 316, 345, 346, 348, 350 | 60-63, 312, 319, 354, 355, 357, 359, 360 | O | the stub has `plan` |
| | 339-342 | 342-351 | T | the new section with the same three texts, the title and the two counts |
| | 352-354 | 362-364, 366 | T | the same three texts in EN and KO, and the raw code in `data-value` |
| T9 | 77 | 77 | C | the consumer file is `src/smi_tasks/plans/codes.py` |
| T10 | 598 | 518, 599 | C, O | the new call site; the stub has the new method |
| T11 | 138 | 138 | O | the stub has the new method |
| T12 | 110 | 111 | S | `3 × max_items` became `4 × max_items`, and the old text must be absent |
| | 114, 115 | 25, 115-117 | S | the known-gap sentence must now be absent, because S27 closes the gap; the new sentence and command must be present |
| T13 | conversation 41; graph 1268, 1836; S20 140; S21 96 | the same | C | 98 became 101 installed tables |

### S27-D1

| Entry | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| T14 | 260 | 260 | C | `invalid_discovery_checkpoint` in the exact set |
| T15 | 195, 197, 198 | the same | C | three digests and counts for the same new code |
| T16 | 233 | 233 | O | a comment |
| T8 | 28 | 28 | C | `invalid_discovery_checkpoint` in `CODES` |

### S27-D4

| Entry | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| T8 | none | 661, 662 | C | two more words that the raw-code check permits: `recorded`, `registered` |

## Expected results that changed

| Old value | New value | Where |
|---|---|---|
| stopped after the request: decision `retrieve`, counts 0 and 0 | decision `stop`, counts 1 and 1 (of the broad basis) | `test_task_status.py:626` |
| a damaged old document: null or count 0 | an unreadable plan, or one step with an unreadable state | `test_task_status.py:597-598` |
| missingness `missing`, `present` | matched 0, 1 | `test_supplementation.py:75, 299` |
| freshness `fresh`, `stale` | `fresh_support`, `capture_stale` | `test_supplementation.py:300` |
| availability not `available` | `available_count` 0 | `test_supplementation.py:318` |
| `resumable` false | stop class `response_unknown` | `test_supplementation.py:333` |
| "Selective supplementation" | "Acquisition plan" | `test_supplementation.py:142` |
| 18 owner reasons, 4 states | 22 owner reasons, 5 states | `test_task_parity.py:299, 301` |
| `3 × max_items` | `4 × max_items` | `test_runtime_docs.py:111` |
| 98 tables | 101 tables | T13 |
| 208, 416 and 466 codes | 209, 418 and 468 codes | `test_s26_client_display.py:195, 197, 198` |

## Lost checks, now in new tests

I edited no existing test for this. The new Python tests are in `tests/test_s27_signoff_checks.py` (12 cases). One new Node test is in `tests/client/task-plan.test.mjs`. Neither file exists at the base.

| ID | Old check | What was lost | New test | Mutations that made it fail |
|---|---|---|---|---|
| L1 | T5: `_owner_literals` read the states, decisions and reasons from the owner source (base 284-313) | weakened: the new lines compare the registry with the client maps, not with the code that writes the values | `test_t5_the_registry_equals_the_values_that_the_owner_source_writes` | M1, M2, M6 |
| L2 | T5: 32 named codes are in the display schema (base 391-394, 424) | weakened: 14 codes are named; of the other 18, four are named and the rest are a count | `test_t5_each_code_that_an_old_document_can_hold_stays_a_plan_reason` | M3 |
| L3 | T7: six damaged documents of a supplied-reference task keep the reads at 200 (base 569-577) | weakened: these values now go only to a keyword task | `test_t7_a_damaged_document_of_a_supplied_reference_task_keeps_the_reads_at_200` | M4 |
| L4 | T7: `tr2['data']['supplementation'] == expected` (base 624) | weakened: the whole object became five members, so an extra member does not fail this test | `test_t7_the_detail_step_of_the_status_has_exactly_its_members` | M5 |
| L5 | T8: no exemption for `recorded` and `registered` in the raw-code check | weakened: these two codes could show in the plan section | `T8 sign-off: the codes "recorded" and "registered" show in no text of the plan section` | M9, M10 |

Two more changes do not lose a check, but the edited lines do not show that:

| ID | Entry | New test | Mutations |
|---|---|---|---|
| K1 | T9 names one file of the plan owner. The old entry was the module that sends the request | `test_t9_no_module_of_the_plan_owner_writes_a_cost_code_as_a_literal` scans all three modules | M6 |
| K2 | T15 replaces three digests, so the diff does not show which codes changed | `test_t15_without_the_new_code_the_three_sets_equal_the_base` compares with the old digests | M7, M8 |

For `test_supplementation.py:318`, a count of 0 alone does not prove that the item exists. The installed S27 test `test_e103_e199_withdrawn_support_changes_the_count_and_not_the_result` has both counts (1 and 0), so I added no test.

The proof: under each of the 10 mutations, the named test fails. After the restore, 12 Python and 17 Node tests pass. Script and output: `S27-signoff-prep-evidence/mutate.py`, `mutations.txt`. No new test shows a product defect.

My first version of the L5 test read the whole screen and failed on "No events are recorded yet." This is an old text of the timeline and not a code. The test now reads the plan section, the only place that has these codes.

## Dropped facts

| ID | Exact old assertion | The plan now | Contract row |
|---|---|---|---|
| D1 | `completed['supplementation']['resumable'] is False` (`test_supplementation.py:333`) | a step has no member `resumable`. It has the state `stopped` and the stop class `response_unknown`. The same test still proves that a second run makes no request | AC11 (the exact members of a step), E30 |

## Ticket texts that name another ticket

| Text of the ticket | What I used |
|---|---|
| new tests in `tests/test_s22_*.py` | the S27 test files |
| guard base `1ca76ac7` in step 2 | `4e1fd302` |
| "the 22 entries" | the 16 entries T1 to T16 and S27-D4 |
| `S27-r1corr` at `65f60f36` with 93 findings | `5e247acb` with 115 findings; `65f60f36` is an S22 commit |

## Checks

All at `8ed964edc53d90d7df4d4a96a2ab99f8893c63af`. The Python version is 3.14.9.

| Check | Result |
|---|---|
| ruff, `src tests tools` | passed |
| mypy, the 15 changed files of `src` and `tools` | passed |
| mypy, the 30 changed test files (`tools/check.py` does not check these) | 18 errors in 3 old files, all on lines from before S27: `h3_registry_scan.py` 8, `test_discovery_display.py` 4, `test_s26_client_display.py` 6 |
| lint-imports | 11 kept, 0 broken |
| check_docs, check_client | passed (4230 keys in EN and KO) |
| Guard | exit 1, 115 findings: 56 A, 47 T, 11 P, 1 Pm. The new tests add none |
| Recorder, label `S27-signoff` | exit 1 at the guard, as expected without an approval. The same 115 findings |
| Full managed pytest run, serial, one run | 9000 passed, 8 failed, 115 errors in 9096.55 s. Run `implementor-20261227035111-22782` |
| Node stage, 36 files in three parts at the same time | 870 passed (333, 206 and 331), 0 failed, 0 cancelled, 0 skipped |

Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/8ed964edc53d-1798310450462163000-49f63befeab040dd9eedb98602eefad0.json`

The third Node part took 2434 s. The test E79 of `tests/client/schedule-form.test.mjs` (S16, not changed by S27) takes about 2031 s of this. In 13 earlier logs it took 1837 to 2062 s.

### Failures and errors of the full run

- **Seven failures are the known failures on Python 3.14.9:** `test_graph_pages.py` (2), `test_task_status.py` (4) and `test_role_worktrees_round3.py` (1). I did not run them again.
- **The other failure and all 115 errors have one message:** "server closed the connection unexpectedly" from the database port 6543. The failure is `test_e12_e19` in `test_discovery_rows.py`. No assertion failed in it.
- No S27 test file has a failure or an error.

I ran the eight files with this message again, at the same head:

| Files | Errors in the full run | Run again | Managed run |
|---|---|---|---|
| `test_discovery_rows.py` | 6, and 1 failure | 26 passed, 1 failed, 2 errors (same message): `test_e12_e19` and `test_e18_route_basis_…` | `implementor-20261227062323-18734` |
| these two tests alone, serial | | 2 passed in 484.00 s | `implementor-20261227063533-35445` |
| `test_s30_shell.py`, `test_s30_signoff_checks.py`, `test_source_capabilities_api.py` | 9, 3, 24 | 45 passed | `implementor-20261227063046-28565` |
| `test_schedule_allowance.py`, `test_schedules.py` | 14, 24 | 38 passed | `implementor-20261227063337-29069` |
| `test_semantic_alerts.py`, `test_shortlist_curation.py` | 26, 9 | 35 passed | `implementor-20261227063447-31462` |

`test_e12_e19` stays intermittent: two failures and one pass at this head, always at the save loop (line 172). It failed in the same way in a record from before S27. `S27-r1-report.md` has the probable cause, a high number of new connections in a short time. This cause is not proved.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script ran for real, with the refused and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail.
