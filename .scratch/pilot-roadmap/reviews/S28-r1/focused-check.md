# S28 round 1 correction: focused check by the validator

Step 0: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/338a4ba73cf149de820917c5096cb4b0/tree`; HEAD = `9e2a8d9b797a096ec139641cf40e254f26686b14` (equal to the pinned SHA); no branch (detached HEAD).

**Result: C1 to C4 are corrected, and the correction adds no defect that I found. One MINOR finding, V1. It is older than the correction: the order of the checks is the same at `79efeaa4`.** BLOCKER 0, MAJOR 0, MINOR 1.

## V1 — MINOR, older than the correction: a changed gate or support hides an unknown paid request

**Contract.** AC8: "A restart after a dispatch with no saved response stops with `cost_operation_in_flight_or_uncertain` and the class `response_unknown`." "Its plan shows the earlier result in `earlier_unknown`." The ticket for C3 also asks that no paid request is hidden.

**Code.** `_permission` (`src/smi_tasks/plans/__init__.py:366-391`) checks the support, then the installed kind, then the gates. Only the check of the installed kind (`:381`) looks for a dispatch record. The support check (`:375`) and the gate check (`:384`) stop a dispatched step with their own reason.

**Reproduction** (`scratch/copy/tests/test_vprobe2.py`, run `validator-20261229185835-86530`). The process stops at the second `plan_decision` commit, so the request was sent and its response is not saved. Then one thing changes, `run_one` runs again, and a second task for the same target runs:

| Kind | Change | Step 2 of the first task | `earlier_unknown` of the second task |
| --- | --- | --- | --- |
| both new kinds | none (control) | `cost_operation_in_flight_or_uncertain`, `response_unknown` | 1 |
| both new kinds | permission withdrawn | `profile_supplementation_authorization_required`, `policy_denied` | **0** |
| both new kinds | broad support revoked | `source_support_unavailable`, `policy_denied` | **0** |

The nickname kind gives the same reasons (it has no `earlier_unknown`). A retired version with a withdrawn permission gives the same result as an installed version.

**Severity.** The input is a normal operator action, not a synthetic value. The effect is limited: no request is sent again, the commitment stays outstanding, and a new task needs its own approval. Only the reason, the class and the `earlier_unknown` count are wrong.

**Correction instruction.** In `_permission`, a step whose detail request has a dispatch record stops with `cost_operation_in_flight_or_uncertain` / `response_unknown` before the support, gate and binding checks can give another reason; commit first a test for both new kinds with `interrupt('plan_decision', 2)`, then a withdrawn permission and a revoked support, and `earlier_unknown` 1 in the next task.

Limits: E73, E74, E75 and E154 stay, because they change the state before the dispatch. The nickname kind shares this code and E62 keeps it "as at the base", so the coordinator decides if the nickname kind changes too.

## Checks of the findings

| ID | Result | Evidence |
| --- | --- | --- |
| C1 | Corrected | `_detail_rows` is the one decoder of the collector and the mapper. 455,326 random bodies agree with an independent model of the rule. Each body that the old decoder accepted gives equal rows. 34,007 bodies changed from refused to accepted, and the model permits each one. The worst body near 262,144 bytes takes 0.05 s. `NaN` and `Infinity` stay refused at each depth. |
| C2 | Corrected | Both new comparisons are in `_field_support`, which the owner read and TR2 share. Only this member shows the marker. Null and unreadable `bounds` skip the bound check. `legacy_unrecorded` and rows of a retired version stay readable (E197 and E111 pass). |
| C3 | Corrected | 20 probes pass. See the next table. |
| C4 | Corrected | The paragraph agrees with the code for `[]` in both kinds and for rows with no mapped record. I found no sentence in the changed documents that became false. |

C3, a stop of the process at each commit, then only version 2 installed, then `run_one` (the nickname triple is also removed, as in the new tests):

| Stop at | Cost state | Result, for all three kinds |
| --- | --- | --- |
| `plan_decision` 1, `plan_permission` 1 | no detail operation | `capability_unavailable`, 1 HTTP request, outstanding 1 |
| `cost_dispatch` 2 | operation with no admission | the same |
| crash after a refused admission (`post_history` only) | `refused` | the same |
| after the dispatch commit, before the send | `dispatched` | E93 result, 1 HTTP request, commitment stays |
| `plan_decision` 2 | `dispatched` | E93 result, 2 HTTP requests, commitment stays |

No request was sent two times. `earlier_unknown` of a later task is 1 for the retired and dispatched step.

## Do the tests fail on wrong code?

Each mutant ran in a scratch copy under OUT, never in the tree.

| Item | Mutants that a named test catches |
| --- | --- |
| C1 | revert; all keys used; no refusal; `author_id` not used; keys of the other kind used; constants accepted; cut text not decoded |
| C2, D7 | revert; no bound comparison; null `bounds` not skipped |
| C3 | revert; plain check with no dispatch lookup; lookup that accepts another method |
| C4 | revert of the document |
| D3 | no query; only the `www` host |
| D4 | null is an error; `errors` is an error; each true `status` is an error |
| D5 | null `profile_url` treated as returned |
| D6 | limit 101; no field filter; no native ID filter; no task ID order |
| D8 | no execution lock |
| D9 | first value wins |
| D10 | wrong counts in the statement |

## Changed lines of existing tests

- The two E48 inputs changed as `S28-r1-accepted.md` permits, with the same expected values.
- `tests/test_s28_reads.py`: two more existing lines changed, the last line of the list `DAMAGED` and the last line of the dictionary of its changes. Each one only gets more cases after it, and no old case or value changed. The C2 instruction asked for more cases in this test, and `S28-r1-accepted.md` makes that instruction binding. I do not count this as a finding; the coordinator can list it at sign-off.
- `tools/` did not change.

## Runs

- `tests/test_s28_plans.py`, `tests/test_s28_reads.py`, all `tests/test_s27_*.py` and `tests/test_supplementation.py`: 853 tests, all passed, in 15 shards. Two shards lost database connections and passed when I ran them again.
- `tests/test_s28_route.py` and `tests/test_s28_docs.py`: 311 passed.
- An earlier run of the two S28 database files in one part ended with 2 failed and 232 errors, with lost database connections. The same tests passed in the shards.
- In the route mutant runs, `test_e161` and `test_e162` also fail in the control, because my copies had no `implementation-roadmap/`. I did not count them as detections.
- mypy on the three changed source files, and ruff on them and the S28 tests: no issue.
- No full suite, no live provider call.

## Observation, not a finding

A list item that is not an object, and that is a too long integer or too deep, still refuses the whole response (`[<5,000 digits>, <valid post>]`). The old decoder did the same. AC4 speaks only of a key that was not requested, and no contract row has this input.
