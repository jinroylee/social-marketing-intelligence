# S27 focused check of the round 1 corrections: Validator vote

- pwd: /Users/makinarocks/smi-h2/sources/validator/8905b2e8ccda4f289faaa81b28c1c2fa/tree
- HEAD: 05cb30e9dad8f0c89e92f4fe8d38a50834cd1546 (equal to the pinned SHA); branch: none (detached HEAD)
- Range: b489f0002e9ddbf234e640c61ca57ae3597516d7..05cb30e9 (src, tests, tools, docs)

Counts: BLOCKER 0, MAJOR 0, MINOR 1. The corrections C1 to C6 reach their binding behaviour on the read and comparison paths. No new defect was found in the correction code.

## F1 (MINOR, synthetic input): the worker still accepts a support reference that the corrected read calls unreadable

- Class: remainder of C3 on the execution path. Not new in this round: the code before the corrections (b489f000) gives the same output.
- Location: `src/smi_tasks/plans/__init__.py:311` (`_permitted_control`, basis of a selected step) and `:430` (`_earlier`, `publication_support` of an earlier task). Both take a list that `store.references` (`src/smi_tasks/plans/store.py:273`) accepts, and then `SupportReference` or `IngestedEvidence.read` raises.
- Expected: the AC3 rule (G39): "A detail row that is not readable stops the detail step with `source_support_unavailable` and no request." The AC11 rule (G23): a reference that the workspace does not have makes the support unreadable. `_earlier` already ignores an earlier list that is not readable.
- Actual, instance 1 (selected step, damaged `basis`, next run): the step stops with `primary_source_failure`, class `source_failed`; the task is `partial_update` with `unclassified_failure`. No profile request is made and the broad evidence is published. The control (an ID that is not a UUID) gives `source_support_unavailable`, `policy_denied`, `usable_update`.
- Actual, instance 2 (damaged `publication_support` of an earlier finished task with the same target): a new, healthy task ends `failed` / `failure` with `unclassified_failure` and publishes 0 members. The control (an ID that is not a UUID) is ignored and the new task stops with `field_already_supported`.
- Input: SYNTHETIC. Only SQL changes make these values: an unknown assertion ID, no ID, or a repeated assertion ID. For this reason the severity is MINOR at most.
- Reproduction: `probes/test_probe.py` (all cases and controls) and `probes/test_probe2.py` (failure codes, both heads); logs `probes/probe.log` and `probes/probe2.log`:

```text
P1 unknown assertion => completed partial_update failure {'phase': 'collection', 'code': 'unclassified_failure'} ('stopped', 'primary_source_failure', 'source_failed') coverage 1
P2 unknown assertion => failed failure failure {'phase': 'collection', 'code': 'unclassified_failure'} ('stopped', 'primary_source_failure', 'source_failed') coverage 0
(the cases "no id" and "repeated" give the same two lines; the reverted source gives the same six lines)
```

- Correction instruction: when the support owner refuses a saved reference, stop the selected detail step with `source_support_unavailable` in `_permitted_control`, and ignore that earlier list in `_earlier`; commit first a failing test for each instance with the three damaged forms, and do not change `SupportReference` or the healthy paths.
- Scope note for the coordinator: the class rule of S27-r1-accepted.md names "the S27 read and admission paths". This path is execution, so F1 can be a known issue if the owner of the round reads that rule strictly.

## Checks by finding

- C1, C2: PASS. `_instant` and `validate_keyword_scope` use `parse_time` and the bound of 100 characters. 400,000 changed time texts and 16 edge texts raised nothing out of `_instant` or the validator. Wrong values in each member of the discovery scope, the supplementation policy, the discovery policy and the target gave "not available" and no exception; `selection_policy`, `route_version`, `route` and `capability` were tested with wrong whole values. Absent pins stay readable. The policy types have had the same members since their first commit, and the worker applies the same discovery, route version and limit checks, so I found no valid stored scope that is refused. `check_steps` has no request path.
- C3: PASS on the read. `require_exact` checks both ID families in the workspace and in the named derivation. No code in src deletes assertion, metric or derivation rows, so withdrawn and superseded support stays readable (E184 passes). Writers save references that `SupportReference` already accepted, so its rules refuse no legal reference. The cache key now holds the complete references.
- C4: PASS. Each of the three versions, and the legacy document, hides only its own member. The reply budget is not in the diff.
- C5, C6: PASS. The text agrees with `KnowledgeStore.reconcile_support_runs` and with `AcquisitionPlan.prepare`. A search of docs and src found no other text that contradicts them. `tools/check_docs.py` passes.
- Edited tests: only `tests/test_s27_reads.py` and `tests/test_s27_docs.py` changed, and both are new in S27. The removed lines are parameter lists and one setup line that got more cases. No assertion is weaker.

## Can the new tests fail?

- Scratch copy with src and docs of b489f000 and the tests of 05cb30e9 (`scratch/reverted`): 46 of the 65 selected read tests fail, and both new document tests fail. The 19 that pass are old cases, controls (64 characters, a version of 200 characters, the scope from before the pins) and four new C2 cases that the old code already refused: policy `5`, target with no `profile_url`, target `[]`, `max_requests` 0.
- Three more document tests (E145, E154, E155) fail in that copy only because it is not a git repository.
- Scratch copy with only the old cache key (`scratch/keyonly`): both cases of `test_e197_a_good_reference_does_not_hide_a_damaged_one_of_the_same_pair` fail.

## Observation (not counted)

A recorded plan whose `value_policy` object has no `version` shows `value_policy_version: null`, but the same damage in `capability` or `selection_policy` shows the unreadable value. The C4 rule covers a version text, and here there is no text (`src/smi_tasks/status.py:260`).

## Runs

- tests/test_s27_reads.py and tests/test_s27_docs.py: 200 passed.
- The six other tests/test_s27_*.py files and tests/test_task_status.py: 440 passed, 4 failed. All S27 tests passed. The 4 failures are depth-10000 cases of tests/test_task_status.py (`test_e71_...`, Python 3.14.9). S27-decided.md lists 4 known 3.14-only failures in this file without their names; the count, the file and the interpreter agree. I did not run them on another Python version or at b489f000. The correction diff does not touch the coverage and attempt columns that they read. Log: `probes/regress.log`.
- Node tests task-plan and tasks: 39 passed. ruff on the five changed Python files and mypy on the three changed source files: clean.
- No full suite and no live provider call. Nothing was written in the tree.
