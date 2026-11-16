# H1 correction round 1 report

Correct the accepted H1 findings while preserving exact human approval, the chosen comparison window, ordinary additions and complete script-written evidence.

The correction has twelve defect fixes and one intended-behavior disposition (C11). H1 itself remains pending actual human exact approval and a subsequent valid green recorded full check. C13 was rejected and its behavior was not changed.

## Scope and contract

Correction entry was `a1d07b8`; the whole-ticket guard comparison remains `4403f6cf6310de88da5a727e5bdeee3afec0cfc2`. Local branch is `integration/pilot-roadmap`; no push or helper agent was used. No real trust store was written, and no credential file was read or written.

- `cf00523`: first separate chore(scratch) commit applies the binding C10 AC2/N3 policy and R94–R95 before correction code.
- `9c8f0ee`: adds the C11 Q02/AC3 clarification and R96 after the coordinator's reply `msg_231ce9817f51` and [intent decision](../answers/H1-r1-C11-decision.md). No header-only exemption was introduced.
- The first full run checked committed `a523f40ec5f8ec4b1f1c1ca03e0c2f70517c9c13`. Final product/check/test inputs are committed at `679fb62ff0ad33665e43082756897eb7f5f660d1` after the C3/C7 boundary follow-ups below. Later evidence commits do not change those inputs.

## Per-finding result and commit trail

Every fixed finding's regression was run failing and committed before its fix. Before logs retain the actual failing output; after logs include passing controls. Commit hashes below are full IDs.

| Finding | Response | Failing-test commit | Fix commit | Actual before → after |
| --- | --- | --- | --- | --- |
| C4 | fixed | `a4c37614e4b8f183faacfae895f7c3f674d4ee5b` | `61e85420b484cb3611cf8021a27ccb2d83511bb6` | [1 failed in 0.77s](H1-r1-fix-C4-before.log) → [33 passed in 15.64s](H1-r1-fix-C4-after.log) |
| C1 | fixed | `17015d93c07ab9f359c084cea057c45a62243183` | `3508718e0496071db3a50e580ae004c59f572c09` | [22 failed, 2 passed in 4.80s](H1-r1-fix-C1-before.log) → [176 passed in 45.23s](H1-r1-fix-C1-after.log) |
| C2 | fixed | `d5e9befe313bf13aadbc5735ca2975f7a1723bbd` | `a35b72e4e2a9760e0568f1c80273505c5856b0b6` | [5 failed in 1.70s](H1-r1-fix-C2-before.log) → [7 passed in 2.19s](H1-r1-fix-C2-after.log) |
| C3 | fixed | `f4890ba3a870bb9197a5cb79a7ce586507376632` | `65b49054067fed589fea052c8386d087e1ead547` | [5 failed in 0.57s](H1-r1-fix-C3-before.log) → [7 passed in 2.26s](H1-r1-fix-C3-after.log) |
| C5 | fixed | `97832db1f3d5a44762d052979194a1c006ade839` | `9874ded457b8fc6e7e518a973555f793f5f4a98d` | [2 failed in 0.58s](H1-r1-fix-C5-before.log) → [2 passed in 0.80s](H1-r1-fix-C5-after.log) |
| C6 | fixed | `597e01a0a46acca4a73c1fac81a85a5f6d28fb1d` | `74900b6651cb16067ef1f67f6d7c72d5876b0c06` | [1 failed in 0.88s](H1-r1-fix-C6-before.log) → [3 passed in 2.59s](H1-r1-fix-C6-after.log) |
| C7 | fixed | `02ef41184dd1cddd68f6620f331b3f0ca8ea9286` | `6267227f7385847755e48e743aa50b3bb730dfc2` | [3 failed, 2 passed in 1.04s](H1-r1-fix-C7-before.log) → [69 passed in 11.30s](H1-r1-fix-C7-after.log) |
| C8 | fixed | `ca639558f133b48d7b56af6e7bec80d38e88ab60` | `b7794e833fefaff3276d1f0e1376c3e22879b166` | [1 failed in 0.49s](H1-r1-fix-C8-before.log) → [1 passed in 0.29s](H1-r1-fix-C8-after.log) |
| C9 | fixed | `eb22ab50877af8ce3e736a59d8fbcac090edd1eb` | `dabaa28dda689a486adadab819ffbfa47fe9b186` | [33 failed in 0.11s](H1-r1-fix-C9-before.log) → [35 passed in 0.43s](H1-r1-fix-C9-after.log) |
| C10 | fixed | `a2007384ecb96327063c2f7b259548463bea7e2c` | `1dbc7af96406f7280d3a4b97c2e5daa0e41cbea9` | [8 failed, 6 passed in 3.08s](H1-r1-fix-C10-before.log) → [36 passed in 11.88s](H1-r1-fix-C10-after.log) |
| C12 | fixed | `2a3e3c711f62e0463be488fbe73941d6fc7d053b` | `19d4f66f5860d3bf38f31fffcd611fa7e4e61434` | [1 failed, 8 passed in 1.98s](H1-r1-fix-C12-before.log) → [23 passed in 5.08s](H1-r1-fix-C12-after.log) |
| C14 | fixed | `1006d4688668cd4b28aabd9b0cc65907e078439d` | `489d549e7a5b4af30e26b927a30ffb32f834648e` | [3 failed, 2 passed in 0.92s](H1-r1-fix-C14-before.log) → [66 passed in 10.45s](H1-r1-fix-C14-after.log) |

C11 response: **intentional**. The coordinator confirmed whole-region association rather than authorizing a header-only policy change. The ordinary R96 test was already passing: `a523f40` commits `test_C11_whole_region_suppression_policy_R96`; [H1-r1-fix-C11-intended.log](H1-r1-fix-C11-intended.log) records **12 passed in 4.11s**. No failing-test-first commit or runtime fix was needed under the explicit clarification instruction. [The earlier isolated policy probe](H1-r1-fix-C11-policy.log) records the three intended refusals and the independent-addition control. The prior escalation `msg_e03fc3757e9d` is resolved, not an outstanding SPEC CONFLICT.

## Exact per-finding commands

Each command below ran from the repository root, sequentially. stdout/stderr were redirected to the matching `H1-r1-fix-C<ID>-before.log` or `-after.log` linked above. These are focused regressions, not claimed full-check records.

**C4**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_h1_fixtures_survive_parent_repository_baseline --tb=short`

After: `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py::test_h1_fixtures_survive_parent_repository_baseline --tb=short`

**C1**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_additions_cannot_disable_existing_static_bindings tests/test_h1_corrections.py::test_C1_independent_test_addition_control --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_additions_cannot_disable_existing_static_bindings tests/test_h1_corrections.py::test_C1_independent_test_addition_control tests/test_h1_guard.py --tb=short`

**C2**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_record_warning_summary_preserves_counts --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_record_warning_summary_preserves_counts tests/test_h1_record.py::test_R47_conflicting_or_missing_python_terminal_summary --tb=short`

**C3**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_ci_baseline_selection_for_new_branch_push tests/test_h1_corrections.py::test_C3_unavailable_event_history_refuses_actionably --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_ci_baseline_selection_for_new_branch_push tests/test_h1_corrections.py::test_C3_unavailable_event_history_refuses_actionably tests/test_h1_corrections.py::test_C3_fetches_unavailable_nonzero_event_commit --tb=short`

**C5**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_index_flags_cannot_hide_working_test_edits --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_index_flags_cannot_hide_working_test_edits --tb=short`

**C6**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_invalid_other_identity_does_not_block_matching_reuse --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_invalid_other_identity_does_not_block_matching_reuse tests/test_h1_record.py::test_R50_R58_R90_latest_failure_reuse_and_concurrency tests/test_h1_record.py::test_R49_R89_artifact_corruption --tb=short`

**C7**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_added_standard_skip_forms_are_guarded --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_added_standard_skip_forms_are_guarded tests/test_h1_guard.py::test_node_rows tests/test_h1_guard.py::test_guard_source_rows --tb=short`

**C8**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_missing_acorn_reports_install_remediation --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_missing_acorn_reports_install_remediation --tb=short`

**C9**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_diagnostic_paths_escape_del_and_c1_controls --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_diagnostic_paths_escape_del_and_c1_controls tests/test_h1_guard.py::test_diagnostic_paths_and_R81_duplicates --tb=short`

**C10**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_new_helper_can_rebind_ordinary_local_names tests/test_h1_corrections.py::test_C10_binding_and_suppression_controls --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_new_helper_can_rebind_ordinary_local_names tests/test_h1_corrections.py::test_C10_binding_and_suppression_controls tests/test_h1_corrections.py::test_additions_cannot_disable_existing_static_bindings --tb=short`

**C12**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_approval_depth_counts_empty_containers --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_approval_depth_counts_empty_containers tests/test_h1_guard.py::test_approval_input_rows --tb=short`

**C14**

Before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_multiple_removed_tests_report_each_base_definition --tb=short`

After: `uv run --locked pytest -q tests/test_h1_corrections.py::test_multiple_removed_tests_report_each_base_definition tests/test_h1_guard.py::test_guard_source_rows tests/test_h1_guard.py::test_guard_allowed_rows --tb=short`

**C11:** `uv run --locked pytest -q tests/test_h1_corrections.py::test_C11_whole_region_suppression_policy_R96 --tb=short`.

## Same-finding boundary follow-ups

- **C3**, response fixed: regression commit `e6c2ca82ffb2512a86d05f5921a1fcbb98f6af9e`, fix commit `f308ef1feaa11536f4c0c19fd3d53a350c2826d3`; [1 failed in 0.25s](H1-r1-fix-C3-availability-before.log) → [8 passed in 3.80s](H1-r1-fix-C3-availability-after.log).
- **C7**, response fixed: regression commit `8774cde7a3a17bd343d1a897d0ec19fe147e41de`, fix commit `679fb62ff0ad33665e43082756897eb7f5f660d1`; [2 failed in 0.45s](H1-r1-fix-C7-alias-before.log) → [7 passed in 1.30s](H1-r1-fix-C7-alias-after.log).

C3 follow-up command before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_C3_checkout_fetched_fork_survives_unavailable_origin --tb=short`. After: the same node plus `test_ci_baseline_selection_for_new_branch_push`, `test_C3_unavailable_event_history_refuses_actionably` and `test_C3_fetches_unavailable_nonzero_event_commit` in that file. A valid checkout-fetched default-branch fork no longer requires an unnecessary second network fetch; missing history still follows the explicit fetch/refusal path.

C7 follow-up command before: `uv run --locked pytest -q tests/test_h1_corrections.py::test_C7_unittest_base_aliases_keep_standard_skip_detection --tb=short`. After: the same node plus `tests/test_h1_corrections.py::test_added_standard_skip_forms_are_guarded`. Class identification now follows the existing bounded simple-alias pass, including known inherited TestCase bases; no runtime alias analysis was added.

## Behavior covered

- C4: representative existing recorder/integration tests execute in a real subprocess with a host SHA absent from synthetic repositories; all affected files pass under the exported host baseline. Production forwarding remains intact; fixtures choose explicit synthetic bases.
- C1: conditional definitions, delete/uncollect/class-method writes, class helper shadowing, loop/with/named-expression targets, Node helper/block/fixture assignments, literal Object.assign assertion replacement and direct process exits refuse TEST_CHANGE. Independent test additions remain allowed; synthetic exact approvals clear each changed-file case. No inspected source is executed.
- C2: mandatory counts survive singular/plural warnings, ANSI, explicit subtest and rerun fixtures. Supplemental tokens do not become passes; conflict refusal and real exits remain.
- C3: synthetic branch/tag/ordinary-push/PR events and real local-origin fetches preserve exact intended commits. Unavailable nonzero bases do not fall back. New branches/tags select a distinct default-branch fork. Invalid guard caller bases remain exit 2 with operational remediation.
- C5: both Git flags cannot hide weakened monitored bytes. Recorder DIRTY_TREE preflight launches zero children and creates no record directory. Flags remain unchanged; recorder rejects flagged inputs by metadata, even identical ones, rather than reading private contents.
- C6: A/A/B-invalid/A reuses valid matching A without a new child or rewriting historical bytes. The latest failed A still returns failure; corruption and invalid matching attempts still refuse.
- C7: unittest skipTest, known pytest wildcard suppression names and Node context subtest options are guarded. Literal skip:false and quoted text remain allowed.
- C8: an exported guard with no installed parser reports the npm install command, no raw Node exception or source canary. README/development/user-guide verification prerequisites/base prose now match the commands.
- C9: all DEL/C1 path controls escape with stable JSON spellings; ordinary Korean remains readable and exact decoded spelling is preserved.
- C10 / R94–R95: separate/combined ordinary constants, repeated imports and narrow import fallback pass in both new files and independently added names. Duplicate tests, API replacement, baseline rebinding, new suppressions and broad handlers still refuse.
- C11 / R96: all three compound-region forms refuse inside additions and retargeting; outside additions and line shifts pass. Synthetic exact approval covers the refused changes. Runtime association is unchanged.
- C12: empty/scalar/mixed-container 64/65/66 boundaries count consistently; over-limit metadata is INPUT_INVALID, schema-invalid within-limit metadata remains APPROVAL_INVALID.
- C14: multiple removals/empty/deleted files emit each base definition and assertion line once, sorted. Independent additions pass; reorder still refuses. Matching is linear in the unit lists.

The complete [R01–R96 ordinary-test map](H1-r1-fix-row-map.md) is retained separately.

## Combined verification

All execution log links below are relative to this report. The commands ran sequentially; only isolated test children were concurrent where a concurrency assertion required them.

| Command | Result | Log |
| --- | --- | --- |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | [lint](H1-r1-fix-lint.log) |
| `uv run --locked python tools/check_docs.py` | Exit 0, documentation links/ERD/instruction symlinks passed. | [docs](H1-r1-fix-docs.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py tests/test_repository_checks.py --tb=short` | Exit 0, **305 passed in 66.07s**. | [final focused](H1-r1-fix-focused-final.log) |
| Same focused command on the final release | Exit 0, **308 passed in 70.69s**. | [release focused](H1-r1-fix-focused-release.log) |
| Same focused command before R96 clarification tests | Exit 0, 293 passed in 70.22s. | [earlier focused](H1-r1-fix-focused.log) |
| `node tools/check_client.mjs` | Exit 0, 51 EN/KO keys and 54 references. | [catalog](H1-r1-fix-client-catalog.log) |
| `node --test tests/client/*.test.mjs` | Exit 0, 49 passed, 0 failed/cancelled. | [Node](H1-r1-fix-node.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q` | Exit 0, **1551 passed in 1049.97s (17:29)** against committed a523f40. | [full suite](H1-r1-fix-pytest-full.log) |
| Same full command on final committed release | Exit 0, **1554 passed in 1066.89s (17:46)** against committed 679fb62 with the host baseline exported. | [release full suite](H1-r1-fix-pytest-release.log) |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6c` | Exit 1: 20 PROTECTED_CHANGE, 4 TEST_CHANGE, 4 ASSERTION_CHANGE. | [actual guard](H1-r1-fix-guard.log) |
| `python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r1-fix` with the same explicit public base | Exit 1, guard refusal at committed 802f7793712b247be4e735a2043138330dd9602b; 1.3s, Python/Node not run. | [script JSON](../harness/check-records/802f7793712b.json), [capture](H1-r1-fix-interim.log) |

## Non-PROTECTED guard diagnostics

Every other diagnostic is in `tests/test_repository_checks.py`, relative to the same whole-H1 baseline. TEST_CHANGE at base lines 4, 5 and 6 identifies its removed old imports; line 13 identifies the adapted preflight test. ASSERTION_CHANGE at base lines 20–23 identifies the four parsed assertions changed from subprocess-result expressions to in-process status/capture expressions. All four observable requirements remain (exit 1, one sanitized PostgreSQL message, no traceback, no password), using the binding N9 deterministic connection-failure seam. The plan/clarification does not confer actual human coverage for those syntax changes. They still need exact TEST_CHANGE/ASSERTION_CHANGE approval in addition to the protected-path scope. C14 now reports every old unit, so the three import lines are individually visible rather than hidden behind the first difference. No unexpected rule/path or bypass was introduced.

## Limits and decisions

Live GitHub Actions/remote-provider execution was not performed; CI evidence uses real local Git origins with synthetic events, including successful fetch and operational refusal. Unavailable remote history remains a failed CI prerequisite. Parser grammar/static binding bounds, approved dynamic-analysis exclusions, complete raw-byte storage and the rejected C13 terminal-tail policy remain unchanged. No new signing, credentials, general DLP or H2 isolation was added.

Model the Domain shaped explicit static ownership/write markers and record validity versus artifact integrity. Fix Root Causes and the TDD skill shaped every failing-before/passing-after pair. Test Behavior, Not Implementation shaped exact exits/counts/diagnostics/child counts and approval controls. Prove It Works shaped the real subprocess/environment, Git-fetch and complete-suite checks. No helper agents were used, as dispatched.

Tracked inputs remained unchanged through the final full run. The pre-existing untracked coordinator dispatch file was preserved outside this worker's ownership; only this worker's changes/evidence are committed here. The source/config/docs `git diff --check a1d07b8..HEAD -- tools tests docs README.md .github` returned 0; [its output](H1-r1-fix-source-diff-check.log) is retained. Raw failing-test logs remain unedited, including pytest formatting whitespace.

H1 is not closed by a passing standalone pytest suite or by this correction task. The dispatched interim record must preserve the actual pending-approval refusal; only actual human exact sign-off and a subsequent valid green recorded full check can close H1.

## Script-written interim result

- Record: [802f7793712b.json](../harness/check-records/802f7793712b.json); committed executed SHA `802f7793712b247be4e735a2043138330dd9602b`; actual child/recorder exit **1**, duration **1.3s**.
- Raw script log: [802f7793712b-20261116T060420Z.log](../harness/check-records/802f7793712b-20261116T060420Z.log); verified SHA-256 `48e23a1b51ab62927c698289326776e71d50356b07f52dd3891bee4f51f7b0e9`. The final index entry equals the script JSON; neither file was manually edited.
- `head_still_matches` is true and `maxfail_1` false. The resolved whole-H1 baseline is verified in the actual child log. It is the same explicit public base used by both full pytest runs and focused exported-environment checks.
- Guard diagnostics are exactly 20 PROTECTED_CHANGE, 4 TEST_CHANGE and 4 ASSERTION_CHANGE; all non-protected diagnostics are explained above. The child stops before Node/pytest. Empty interim count objects are not zero passed tests or schema-1 success. No record was hand-authored to claim green.
- Evidence was committed first in `802f7793712b247be4e735a2043138330dd9602b`. The final record/report follow-up is metadata only; code/check/test inputs are byte-identical to full-tested `679fb62ff0ad33665e43082756897eb7f5f660d1`. Its final HEAD is provided in worker_done.
- Result: all thirteen accepted findings have dispositions (twelve fixed, C11 intentional), and the C11 conflict is resolved. Actual human exact approval plus a subsequent valid green full recorded check remains the H1 close requirement.
