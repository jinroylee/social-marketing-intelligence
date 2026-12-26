# S27 sign-off pack (2026-12-27)

1. Result: S27 is ready to close with known issues.
   - One review round. 6 findings, all MINOR, all fixed. The focused check of the fixes found one new MINOR finding (F1). It is a known issue. No MAJOR or BLOCKER finding is open.
   - The holdout gates found no product defect. They found 65 defects in holdout tests and 7 gaps in the contract (item 5).
   - The full pytest run at the sign-off head is not green: 8 failed, 115 errors (item 8). 7 failures are known Python 3.14 failures. The other failure and all 115 errors are lost database connections. No S27 test file fails.
   - The trust entry is not installed yet (item 17). The coordinator installs it when no green record runs.
2. Owner decision of 2026-12-24: you pre-approved every sign-off. The coordinator uses this pre-approval. This pack tells you what is approved. You can still revoke the decision id (item 22).
3. What S27 delivers. S27 is "progressive acquisition". Before S27, a keyword task had one fixed supplement: it filled one missing nickname. After S27, a keyword task has a finite "acquisition plan" of at most two steps. Step 1 is the broad step: it collects the posts of the approved keyword scope. Step 2 is the detail step: it asks for one missing field (the nickname) of one approved profile. The plan reuses evidence that the product already holds, and it stops with a visible reason. A "stop class" is the short kind of reason for a stop (for example "sufficient fresh evidence" or "monetary refusal"). Nobody and no model can add a step. This is not a refresh or a trend rule.
   - New package `src/smi_tasks/plans/` (the plan owner) with three new tables: `acquisition_plans`, `acquisition_plan_steps`, `acquisition_plan_decisions`. No installed table changes. The table count goes from 98 to 101. The old column `acquisition_tasks.supplementation` stays, and no product code writes it.
   - The read `GET /tasks/{task_id}` (TR2) loses the member `supplementation` and gains the member `plan`. The tool `task.status` follows it. No route is added or removed. The task screen shows the section "Acquisition plan" in place of "Selective supplementation", in English and Korean.
   - A task that started before S27 reads as `legacy` or `not_recorded`. A task in progress gets its plan at its next run (no backfill).
   - Task-built knowledge copies are now purged after a withdrawal or an expiry. New method `KnowledgeStore.reconcile_support_runs`, new command `smi-ingest reconcile-knowledge --task-runs [--limit N]`, and a fourth stage in the runtime maintenance. One maintenance run changes at most 4 times `max_items`.
   - Two old known issues of S11 are fixed here (owner decision D6): a failed payload save keeps the run frontier (R2-C1, AC15). A live checkpoint with a selection is refused with the new failure code `invalid_discovery_checkpoint` (R2-C3, AC16).
   - No live provider call, no credential, no price and no readiness claim.
4. The head and the range:
   - Guard base (the signed-off S30 head): `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Sign-off head H: `8ed964edc53d90d7df4d4a96a2ab99f8893c63af`, on `integration/pilot-roadmap` (not pushed). Product code head: `5e247acb8df44552f84a45cead7dee205fdf4fc1`.
   - Between the product code head and H, only two test files change: `tests/test_s27_signoff_checks.py` (new, 12 tests) and `tests/client/task-plan.test.mjs` (one new test; the file is new in S27). I checked this with `git diff --name-only`.
   - Range base to H: 42 commits (with `.scratch`). Without `.scratch`: 95 files change (25,777 lines added, 575 removed). Of them: 29 under `src/` (6 new files, 23 changed), 52 under `tests/` (33 new, 19 changed), 14 under `docs/`. The 14 documents include the new ADR `docs/adr/0028-finite-acquisition-plans.md`.
   - Existing test files changed: 19 (165 lines added, 124 removed). No test file is deleted or renamed. I checked these totals against `git diff --numstat`.
   - Scope: S27 stays on the branch of writer 1. It is not merged into `coord/pilot-roadmap`. The first merge conflicted with S23 in `tests/test_s26_client_display.py` (digests and counts). See item 20.
5. Review and gate:
   - Plan: 18 acceptance criteria (AC1 to AC18) and 223 contract rows. The plan gate had 17 questions (Q0 to Q16, all decided by the Answerer with option a). The gap exam found 42 gaps, 13 untestable ACs and 19 unlisted existing tests. 17 gap cards (G1 to G31) were decided.
   - Holdout gates: 0 product defects. 65 holdout-test defects (64 at gate 1, in 21 + 22 + 21 tests; 1 at gate 2). 7 contract-gap tests in 5 questions (S27-GF1 to GF5, decisions S27-D5 and S27-D6). Gate fix 1 made 2 product fixes: `docs/tasks.md` and `legacy_step`. Gate 3 at the corrected head: Python 562 of 562, Node 65 of 65.
   - Round 1 (Codex Sol lead; generation 20fc131c): 6 candidates, C1 to C6, all MINOR. No BLOCKER or MAJOR. The L3 hunt had no candidates. 12 of 12 Claude votes said REAL. Validator: 5 REAL and 1 NOT REAL (C4; the tally says ACCEPT). All 6 were corrected by writer 1, each with a failing test first (46 new read tests; commits `2cd07dba` to `5e247acb`).
     - C1: a valid time text longer than 64 characters (for example 76 characters) was refused. It gave `invalid_acquisition_plan_steps`, or `acquisition_plan_not_available` for a saved scope. A stored scope is now readable exactly when the admission validators accept it. C2 is the same class (synthetic input).
     - C3: a saved assertion or metric reference that the workspace does not have now reads as unreadable support, not as available support.
     - C4: a version text outside 1 to 200 characters now hides only that version (`task_value_unreadable`).
     - C5 and C6: two document drifts (the bounded purge call; the tasks that get no plan). Both are corrected.
   - Focused Validator check of the correction (`reviews/S27-r1check/validator-vote.md`): BLOCKER 0, MAJOR 0, MINOR 1 (F1). The same input gives the same output in the code before the correction. Decision S27-D7: F1 is a known issue. There is no round 2.
6. Closure note: `reviews/S27-closure-note.md` is written. Its lines "sign-off pending", "pack pending" and "green record pending" are old. This pack and the prep report replace them.
7. Tests and checks. Results are for H, Python 3.14.9.
   - Node, all client test files (36 files, run in three parts): 870 passed, 0 failed, 0 cancelled, 0 skipped. The third part took 2,434 s. About 2,031 s of it is one old test (E79 in `schedule-form.test.mjs`, S16; it took 1,837 to 2,062 s in 13 earlier logs).
   - ruff (`src tests tools`) passed. mypy on the 15 changed `src` and `tools` files passed. mypy on the 30 changed test files (`tools/check.py` does not check these) shows 18 errors in 3 old files, all on lines from before S27: `h3_registry_scan.py` 8, `test_discovery_display.py` 4, `test_s26_client_display.py` 6.
   - Import contracts: 11 kept, 0 broken. `tools/check_docs.py` passed. Client catalog check passed (4,230 keys in EN and KO).
   - New tests of the sign-off step: 12 Python tests (`tests/test_s27_signoff_checks.py`) and 1 Node test. After the mutation runs, 12 Python and 17 Node tests of these files pass (item 12).
   - Check record at H (label `S27-signoff`): exit 1 at the guard, as expected without approval. 115 findings: 56 ASSERTION_CHANGE, 47 TEST_CHANGE, 11 PROTECTED_CHANGE, 1 PARAMETER_CHANGE. The Python and Node stages did not run in the record (the guard stops first), so the record has no test counts. The new sign-off tests add no finding.
   - Green record: pending. It runs after the trust entry. The coordinator reports the result in the status message.
8. The full run and the known failures:
   - One full serial pytest run (9,096.55 s, managed run `implementor-20261227035111-22782`): 9,000 passed, 8 failed, 115 errors. It is not green.
   - 7 failures are the known Python 3.14.9 failures: `test_graph_pages.py` (2), `test_task_status.py` (4) and `test_role_worktrees_round3.py` (1). I note that `test_graph_pages.py` and `test_task_status.py` are existing files that S27 edits. I did not rerun these 7. The report calls them known from earlier tickets (S18 to S26). I did not compare them with a run at the base.
   - The 8th failure is `test_e12_e19` in `test_discovery_rows.py`. It, and all 115 errors, have one message: "server closed the connection unexpectedly" from the database port 6543. No assertion failed in it.
   - Reruns at the same head, by file:
     - `test_discovery_rows.py`: 26 passed, 1 failed, 2 errors (`test_e12_e19` and `test_e18_route_basis_…`; same message).
     - These two tests alone, serial: 2 passed (484 s).
     - `test_s30_shell.py`, `test_s30_signoff_checks.py`, `test_source_capabilities_api.py`: 45 passed.
     - `test_schedule_allowance.py`, `test_schedules.py`: 38 passed.
     - `test_semantic_alerts.py`, `test_shortlist_curation.py`: 35 passed.
   - `test_e12_e19` is intermittent: two failures and one pass at this head, always at the save loop (line 172). It failed the same way in a record from before S27. The probable cause is a high number of new connections in a short time (the Docker forwarder on port 6543). This cause is not proved.
   - No `test_s27_*` file has a failure or an error. In the writer runs, 1 S27 defect was found and fixed in `7b6c4a2f` (writer runs: 9,005 passed, 9 failed, 6 errors; 8,969 passed, 9 failed, 44 errors).
9. Sign-off reasons: 11 protected paths (10 `AGENTS.md` and 1 `CLAUDE.md` symlink); edits of existing tests in 18 files of the manifest (19 files changed; 1 is a comment only); one `PARAMETER_CHANGE`; 3 new tables; one public read changed (TR2); 115 guard findings; more than 2,000 changed lines.
10. The 11 protected paths. Each is a path that the guard protects. All are named in the contract (AC17) as expected:
    - `src/smi_ingestion/AGENTS.md`: `known_pairs`, `require_exact`, the frontier of a failed save (AC15).
    - `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`: the refusal of a live checkpoint with a selection (AC16).
    - `src/smi_knowledge/AGENTS.md`: the method `reconcile_support_runs` (AC13).
    - `src/smi_review/AGENTS.md`: T1 shows the plan; TR2 member `plan`.
    - `src/smi_review/static/client/AGENTS.md`: the new section "Acquisition plan" in `tasks.mjs`.
    - `src/smi_runtime/AGENTS.md`: the fourth maintenance stage; the old known limit is closed (AC14).
    - `src/smi_tasks/AGENTS.md`: a pointer to the plan owner.
    - `src/smi_tasks/discovery/AGENTS.md`: the call from the plan owner.
    - `src/smi_tasks/plans/AGENTS.md`: new file. It explains the plan owner (responsibility, interface, invariants).
    - `src/smi_tasks/plans/CLAUDE.md`: new relative symlink to `AGENTS.md` (mode 120000). I checked the mode in Git (`120000`).
    - `src/smi_tasks/supplementation/AGENTS.md`: the package now keeps only the policy and the target.
11. Existing-test edits. Classes: R route call, T text source, S expected status or code, C count or set, O other. Decisions: S27-Q0 (T1 to T13), S27-D1 (T14, T15, T16 and the added line of T8), S27-D4 (two words in T8). Each decision says: the Implementor lists every edit; no assertion becomes weaker; the product owner approves at sign-off. The coordinator accepted them under your delegation. The line numbers are from the prep report (`implementor/S27-signoff-prep-report.md`); I checked the file list and the line totals, not each line. The prep report does not list an edit of an existing test under S27-D2, D3, D5, D6 or D7.

    | Entry | File | Lines (base) | Class | What changed | Why | Weaker? |
    |---|---|---|---|---|---|---|
    | T1 | `tests/test_supplementation.py` | 73-75, 103, 104, 142, 173, 174, 198, 209, 212, 236-241, 257, 275, 298-300, 314-333, 358, 383, 398 | T, S | Each read of `['supplementation']` reads step 2 of `plan`. Support IDs come from `support.collected`; the basis from `support.basis`. Missingness `missing`/`present` becomes `avoidance.matched` 0/1. Freshness `fresh`/`stale` becomes `fresh_support`/`capture_stale`. Availability becomes `available_count == 0`. Title "Selective supplementation" becomes "Acquisition plan". `resumable is False` becomes stop class `response_unknown` | The member `supplementation` is replaced by `plan` (S27-Q2) | No, except line 333 (dropped fact D1, item 13). Line 318 is only a count of 0; test `test_e103_e199_…` has both counts |
    | T2 | `tests/test_pilot_configuration.py` | 487 | T | Same reason, read from step 2 | same | No |
    | T3 | `tests/test_source_selection_live.py` | 304, 317 | T | Same reason and decision, read from step 2 | same | No |
    | T4 | `tests/test_task_callers.py` | 44 | C | `'supplementation': None` becomes `'plan': None` in the exact shape | same | No |
    | T5 | `tests/test_task_parity.py` | 34, 186, 284-322, 383, 391-424 | C, T, O | Fact name; the source scan of the old owner is removed; client maps are compared with `plans/codes.py` (5 states, 2 decisions, 22 reasons, stop classes, plan states); exact members of the plan, a step and the statement; exact code set of each coded member | New plan facts and 22 owner reasons (S27-Q0) | Yes: L1 and L2 (item 12) |
    | T6 | `tests/test_task_reads_http.py` | 19 | C | TR2 key `supplementation` becomes `plan` | same | No |
    | T7 | `tests/test_task_status.py` | 197, 548-625 (guard: line 602 is the one PARAMETER_CHANGE) | C, O, S, T | Member name; two helpers and two more damaged documents added; the damaged old documents now go to a keyword task from before S27 and the result is an unreadable plan or step; expected members of a step; the decision of the owner is compared too | same | Yes: L3 and L4 (item 12) |
    | T8 | `tests/client/tasks.test.mjs` | 60, 309, 316, 339-354 | O, T | The stub has `plan`; the new section keeps the three base texts, the title and two counts; the same three texts in EN and KO; raw code in `data-value` | same | Yes: L5 (item 12) |
    | T8 (D1) | `tests/client/tasks.test.mjs` | 28 | C | `invalid_discovery_checkpoint` added to the list `CODES` | S27-D1 (new failure code, AC16) | No |
    | T8 (D4) | `tests/client/tasks.test.mjs` | new 661-662 | C | Two more words that the raw-code check permits: `recorded`, `registered` | S27-D4 (old texts "is not recorded yet" and "No registered catalogs" are ordinary words) | Yes, one rule is looser: L5 (item 12) |
    | T9 | `tests/h3_registry_scan.py` | 77 | C | Cost consumer file becomes `src/smi_tasks/plans/codes.py` | The cost codes moved to the plan owner | No, but the new name covers one file: K1 (item 12) |
    | T10 | `tests/test_runtime_tick.py` | 598 (new 518, 599) | C, O | New call site `knowledge.reconcile_support_runs` in `CALL_SITES` with `COUNTS`; the stub has the new method | Fourth maintenance stage (AC14) | No |
    | T11 | `tests/test_runtime_maintenance.py` | 138 | O | The stub has the new method; no assertion changes | same | No |
    | T12 | `tests/test_runtime_docs.py` | 110-115 | S | `3 x max_items` becomes `4 x max_items` and the old text must be absent. The known-gap sentence must now be absent (S27 closes the gap). The new sentence and the command must be present | S27 closes the known gap | No (the gap sentence is a statement that is now false) |
    | T13 | `tests/test_conversation_docs.py` (41), `tests/test_graph_pages.py` (1268, 1836), `tests/test_s20_docs.py` (140), `tests/test_s21_docs.py` (96) | as listed | C | Installed table count 98 becomes 101 | 3 new tables | No |
    | T14 | `tests/test_runtime_health.py` | 260 | C | `invalid_discovery_checkpoint` joins the exact set of task failure codes | S27-D1 | No |
    | T15 | `tests/test_s26_client_display.py` | 195, 197, 198 | C | Three digests and counts change for the new code: 208 to 209, 416 to 418, 466 to 468 | S27-D1 | No, but the diff does not show which codes changed: K2 (item 12) |
    | T16 | `tests/test_discovery_display.py` | 233 | O | A comment names `smi_tasks/plans/`. No assertion changes. The guard does not report it, so the manifest does not list it | S27-D1 | No |

    - The contract entry T13 also names `tests/test_s22_docs.py`. That file is not at the guard base (it exists only on the coordination branch). It is not edited here. See item 20.
    - Classes of change that matter to a product owner: the state names and the decisions of the old document become plan data; two expected results change on purpose (item 14).
12. Weaker checks and the new tests that carry them. The contract says no assertion becomes weaker. The prep report found five old checks that did become weaker (L1 to L5) and two edits whose diff hides a fact (K1, K2). The Implementor wrote new tests: `tests/test_s27_signoff_checks.py` (12 cases) and one test in `tests/client/task-plan.test.mjs`. Both files are new. Each test fails under at least one mutation (a deliberate break of the product code).

    | ID | Old check (entry) | What is weaker now | New test | Mutations that make it fail |
    |---|---|---|---|---|
    | L1 | `_owner_literals` read the states, decisions and reasons from the source of the old owner (T5, base 284-313) | The new lines compare the registry with the client maps, not with the code that writes the values | `test_t5_the_registry_equals_the_values_that_the_owner_source_writes` | M1, M2, M6 |
    | L2 | 32 named codes are in the display schema (T5, base 391-394, 424) | 14 codes are named; of the other 18, four are named and the rest are a count | `test_t5_each_code_that_an_old_document_can_hold_stays_a_plan_reason` | M3 |
    | L3 | Six damaged documents of a supplied-reference task keep the reads at 200 (T7, base 569-577) | These values now go only to a keyword task | `test_t7_a_damaged_document_of_a_supplied_reference_task_keeps_the_reads_at_200` | M4 |
    | L4 | `tr2['data']['supplementation'] == expected` (T7, base 624) | The whole object became five members, so an extra member does not fail this test | `test_t7_the_detail_step_of_the_status_has_exactly_its_members` | M5 |
    | L5 | The raw-code check has no exemption for `recorded` and `registered` (T8) | These two codes could show in the plan section | Node test: `T8 sign-off: the codes "recorded" and "registered" show in no text of the plan section` | M9, M10 |
    | K1 | T9 names one file of the plan owner. The old entry was the module that sends the request | (not weaker; the diff hides it) | `test_t9_no_module_of_the_plan_owner_writes_a_cost_code_as_a_literal` scans all three modules | M6 |
    | K2 | T15 replaces three digests | (not weaker; the diff does not show which codes changed) | `test_t15_without_the_new_code_the_three_sets_equal_the_base` compares with the old digests | M7, M8 |

    - Mutation proof: under each of the 10 mutations, the named test fails. After the restore, 12 Python and 17 Node tests pass. Script and output: `implementor/S27-signoff-prep-evidence/mutate.py` and `mutations.txt`. No new test found a product defect.
    - My first reading of the L5 test failed on the old text "No events are recorded yet." (not a code). The test now reads only the plan section.
    - I did not rerun the mutations. I did not check that L1 to L5 are the only weaker checks. I trust the prep report for this.
13. Dropped fact (the new plan has no equal fact; you see it here):
    - D1: `completed['supplementation']['resumable'] is False` (`tests/test_supplementation.py:333`). A step of the plan has no member `resumable`. It has the state `stopped` and the stop class `response_unknown`. The same test still proves that a second run makes no request. The contract gives the reason: AC11 (exact members of a step) and edge case E30.
    - Recommendation: accept. It is a change of form, not a lost fact that the user sees.
14. Expected results that changed (all on purpose):
    - A detail step that stops after its request: decision `retrieve` becomes `stop`; support counts 0 and 0 become 1 and 1 (counts of the broad basis). `test_task_status.py:626`. AC11 states both.
    - A damaged old document (null or count 0) becomes an unreadable plan, or one step with an unreadable state (`test_task_status.py:597-598`).
    - Missingness `missing`/`present` becomes matched 0/1; freshness `fresh`/`stale` becomes `fresh_support`/`capture_stale`; availability becomes `available_count` 0; `resumable` false becomes stop class `response_unknown`; "Selective supplementation" becomes "Acquisition plan" (`test_supplementation.py`).
    - 18 owner reasons and 4 states become 22 reasons and 5 states (`test_task_parity.py:299, 301`).
    - `3 x max_items` becomes `4 x max_items` (`test_runtime_docs.py:111`).
    - 98 tables become 101 (T13).
    - 208, 416 and 466 codes become 209, 418 and 468 (`test_s26_client_display.py:195, 197, 198`).
15. Decisions of the coordinator and the Answerer under your delegation (you approved none one by one). Full list: `reviews/S27-constraints.md`.
    - S27-Q0 to Q16 (Answerer, all option a), among them: Q2 (`plan` replaces `supplementation`), Q4 (a new eighth stop class `source_failed`), Q9 (a failed save of the detail response stops the detail step with `evidence_not_saved`; the broad evidence publishes as `partial_update`), Q10 (no backfill), Q11 (a fourth maintenance stage), Q15 (S27 starts after S23 and S24 with 107 tables).
    - S27-G1 to G31 (Answerer; contract gaps).
    - S27-D1 (the test edits T14, T15, T16 and the line of T8), D2 (support of an unfinished or failed earlier task is counted as unavailable and not reused), D3 (an imported legacy broad step is `completed` only when its input is complete), D4 (the two words in T8), D5 (gate 1 gaps), D6 (the known-gap sentence names the full command; a legacy step reads its decision from its state), D7 (F1 is a known issue; no more rounds).
    - Owner decision D6 (S11-R2-C1 and R2-C3 folded into S27).
    - One constraint line is old: S27-Q15 says 107 tables, but this branch has no S23 and S24, so the count is 101 (item 20).
16. Approval request and ownership table:
    - Branch `approval/S27-signoff-2026-12-27` (local, not pushed). Approval commit `61295e05a57741958c9d6f404080e3454f164591`. Its parent is H (I checked this with `git rev-parse`). It adds only `tools/check_approvals.json`.
    - Manifest SHA-256 `91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6`. I computed it from `git show 61295e05:tools/check_approvals.json`, and it matches. Schema 1, one entry `S27`, base `4e1fd302…`, 29 exact paths (11 protected, 18 test files), no wildcard. Hashes and modes come from the Git objects.
    - Guard findings, 115 in all: 11 P, 47 T, 56 A, 1 Pm. All belong to S27.

    | Path | Guard count | Entry |
    |---|---|---|
    | 11 protected paths (item 10) | P 1 each | AC17 file list |
    | `tests/test_supplementation.py` | T 15, A 26 | T1 |
    | `tests/test_pilot_configuration.py` | T 1, A 1 | T2 |
    | `tests/test_source_selection_live.py` | T 2, A 2 | T3 |
    | `tests/test_task_callers.py` | T 1 | T4 |
    | `tests/test_task_parity.py` | T 5, A 9 | T5 |
    | `tests/test_task_reads_http.py` | T 1 | T6 |
    | `tests/test_task_status.py` | T 4, A 4, Pm 1 | T7 |
    | `tests/client/tasks.test.mjs` | T 5, A 6 | T8 (with D1 and D4) |
    | `tests/h3_registry_scan.py` | T 1 | T9 |
    | `tests/test_runtime_tick.py` | T 2 | T10 |
    | `tests/test_runtime_maintenance.py` | T 1 | T11 |
    | `tests/test_runtime_docs.py` | T 2, A 3 | T12 |
    | `tests/test_conversation_docs.py` | T 1, A 1 | T13 |
    | `tests/test_graph_pages.py` | T 2, A 2 | T13 |
    | `tests/test_s20_docs.py` | T 1, A 1 | T13 |
    | `tests/test_s21_docs.py` | T 1, A 1 | T13 |
    | `tests/test_runtime_health.py` | T 1 | T14 |
    | `tests/test_s26_client_display.py` | T 1 | T15 |

    - Synthetic guard check (temporary clone with its own Git directory; the real trust store was not used): no approval gives exit 1 (115 findings); with the approval, exit 0 (0 findings); with the decision id revoked, exit 1 (the same 115; the protected paths are exactly the 11 of the manifest). Log: `implementor/S27-signoff-prep-evidence/synthetic-verification.log`. I did not rerun it.
    - Per-path guard counts are from the prep report. I did not recount them from the check record. I read the record header only: label `S27-signoff`, sha `8ed964ed…`, base `4e1fd302…`, exit code 1, source unchanged: true.
17. Trust entry. The entry is NOT installed. The coordinator adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json` (backup first; earlier entries stay), only when no check record runs. An edit during a green record invalidates it.

    {"approval_commit": "61295e05a57741958c9d6f404080e3454f164591", "manifest_sha256": "91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6", "decision_id": "S27-signoff-2026-12-27"}

18. Texts of the ticket that name another ticket. The sign-off prep ticket was written from the S22 ticket. Four texts name S22 and not S27. The Implementor used these readings:
    - "new tests in `tests/test_s22_*.py`" read as the S27 test files (`tests/test_s27_*.py`).
    - "guard base `1ca76ac7`" in step 2 read as `4e1fd302`. An approval is valid only for its exact base, and the ticket gives `4e1fd302` as the base of the manifest. `1ca76ac7` is the S22 base.
    - "the 22 entries" read as the 16 entries T1 to T16 and S27-D4 (22 is the S22 count).
    - "`S27-r1corr` at `65f60f36` with 93 findings" read as `5e247acb` with 115 findings. `65f60f36` is an S22 commit.
    - These readings fit the facts that I checked: the guard base is the S30 head, the record has 115 findings, and the manifest is built on `4e1fd302`. If one reading is wrong, tell the coordinator before you approve.
19. Known issues and limits (`reviews/S27-known-issues.md`). One MINOR finding:
    - F1: the execution path still accepts a saved support reference that the read calls unreadable. Where: `src/smi_tasks/plans/__init__.py`, `_permitted_control` (basis of a selected step) and `_earlier` (`publication_support` of an earlier task). Effect: a selected step with such a basis stops with `primary_source_failure` in place of `source_support_unavailable`. A damaged earlier task with the same target makes a new task end `failed`. No profile request is made. The broad evidence still publishes. Why it is open: only an SQL edit makes the input (an unknown assertion ID, no ID, or a repeated ID in a saved reference). No product path writes it. It is also in the code before the corrections. Decision S27-D7.
    - Environment: lost database connections under load (item 8). `test_e12_e19` needs its own backlog ticket (also named in the S22 and S21-S26 packs).
    - 18 mypy errors in 3 old test files (item 7). They are old lines. The type stage does not cover test files.
    - Not done: no real browser was run. The screen is tested with a DOM shim. The client review checklist for the task screen stays "not run". No live provider request. No readiness claim.
20. Open risks:
    - Integration. S27 is not merged into `coord/pilot-roadmap`. The first merge conflicted with S23 in `tests/test_s26_client_display.py`. After S23 and S24, the table count is 107 (not 101), the code counts are 211, 422 and 472 (not 209, 418 and 468), and `tests/test_s22_docs.py` also needs the count. The merge must edit these tests and set the sums. This is a backlog item. The manifest of this pack is valid only for the base `4e1fd302`. A merge or a rebase may need a new approval.
    - The full run is not green. If the green record also ends red, the cause is likely the lost connections. The coordinator reports it plainly.
    - The 7 known Python 3.14 failures include 6 tests in two files that S27 edits. If one of them hides a real S27 break, I could not see it. See "Not verified".
    - F1 (item 19). Two tasks with one target at the same time can each pay for one request. The cost ceiling bounds the spend (decision S27-G21; the docs state it).
    - The value estimate is an operator estimate. A trend rule stays deferred. No live readiness is established.
    - The prep report ran all checks on Python 3.14.9. The S22 pack ran on 3.13.9. Counts are not comparable between the two packs.
21. NOT verified (I only read records and Git objects):
    - I ran no test, no mutation and no guard. All counts of tests, mutations and guard findings come from the prep report, the closure note and the check record header.
    - I did not verify each changed line of the 19 test files. I verified the file list, the line totals (165 added, 124 removed) and the manifest hash.
    - I did not verify that the 7 failures of Python 3.14.9 also fail at the guard base.
    - I did not verify that L1 to L5 are the only weaker checks.
    - I did not verify that the final product code passes all 223 contract rows. The review and gates give this evidence, not this pack.
    - No real browser run. No live provider request. No full green run. No green record yet.
    - I did not open `.env`, any secret file, the trust store or the holdout folder.
22. What you can do now: nothing is required. After the coordinator installs the entry, a passing or known-issue green record closes S27 without a second question. To revoke, add the decision id `S27-signoff-2026-12-27` to `revoked` in `.git/h1-trust/context.json` (the guard then fails again with the 11 protected paths and 115 findings).
23. Recommendation: APPROVE S27 for close with the known issue F1, the dropped fact D1 and the five weaker-check notes L1 to L5 (each carried by a new tested check). Install the trust entry only when no record runs.

## What you see now (S27)

- Open a keyword task in the task screen. The section "Acquisition plan" is in place of "Selective supplementation". It shows the method and the steps in order. For each step it shows kind, route, field, purpose, state, decision, reason, stop class, the value estimate (marked as an operator estimate), the bounds (marked "final charge unknown"), the avoidance counts and the support counts.
- A task from before S27 shows the state `legacy` or `not_recorded`. A task that has not run yet shows `not_started` (the plan starts at the next run of the worker). A task without a plan shows no section.
- The texts of `broad_source_failure` and `primary_source_failure` say that the step did not finish. They do not say that the source failed.

## What you may want to check by eye (not a gate)

- Open one terminal keyword task with a detail step, and one that stopped at the broad step. Switch English and Korean.
- Check that each stop reason reads clearly for a marketer, and that the text "operator estimate" is not read as a promise of value.
- Check that a stopped detail step shows no profile handle or provider handle.

## Summary for the status message (paste)

- S27 sign-off pack: `.scratch/pilot-roadmap/reviews/S27-signoff-pack.md`. Owner pre-approval of 2026-12-24 used. Trust entry `S27-signoff-2026-12-27` not installed yet (approval commit `61295e05`, manifest `91083a94…`, base `4e1fd302`).
- Head H `8ed964ed`, product code head `5e247acb`; 29 paths (11 protected, 18 test files), 115 guard findings (11 P, 47 T, 56 A, 1 Pm); S27 only.
- Holdout gates: 0 product defects. Round 1: 6 MINOR, all corrected. Focused check: 1 MINOR (F1), known issue (D7). 5 weaker checks (L1 to L5) carried by new tests with mutation proofs; 1 dropped fact (D1).
- Tests at H on Python 3.14.9: Node 870 of 870; pytest 9,000 passed, 8 failed, 115 errors (7 known 3.14 failures; 1 flaky test and lost database connections; no `test_s27_*` file fails).
- Green record: see the status message.
