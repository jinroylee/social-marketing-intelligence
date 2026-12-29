# G1-C1 focused check: Validator vote

**NO FINDINGS** (BLOCKER 0, MAJOR 0, MINOR 0)

## Step 0
- pwd: `/Users/makinarocks/smi-h2/sources/validator/54df08bb6df646faad6b690024e16555/tree`
- HEAD: `031ab9133087c33adce9c30594bf68affdc024b2` (equals the pinned SHA)
- branch: empty (detached HEAD); tree clean before and after

## Scope
`git diff --name-status 4f1015b9 031ab913` without a path filter gives one file: `M src/smi_tasks/plans/__init__.py` (+2 -1, one comment and the `isinstance` guard at `:275`). No test, document, SQL or AGENTS.md file changed. The guard has the form of `:631` (`_broad_input_complete`).

## Tests
Python 3.13.9 used separate environments and `git archive` copies of the two SHAs under OUT. 3.14.9 is the managed environment.

| Tests | 3.13 without the correction | 3.13 with it | 3.14 with it |
| --- | --- | --- | --- |
| the four depth10000 cases (gf7 policy_digest, ranked, omitted; r33) | 4 failed, `AttributeError: 'str' object has no attribute 'get'` at `plans/__init__.py:274` | 4 passed | 4 passed |
| `tests/test_s27_checkpoints.py` | not run | 37 passed | 37 passed |

## Behaviour probe
`test_probe_g1c1.py`, `test_probe2_g1c1.py`; raw results in `probe-*.jsonl` and `probe2-*.jsonl`. The provider boundary is scripted. All input is synthetic (SQL writes the checkpoint).

- Seven values that are not a dict (two texts, list, number, null, true, depth 10000), in four situations (offline, offline metered, live pending, live with an open detail step), 3.13: base raises `AttributeError` in all 28 cases; head records `invalid_discovery_checkpoint` in all 28. The list and depth-10000 values give the same result on 3.14, where the deep value decodes as a list.
- Dict checkpoints (empty, bad position, other phase, unchanged): base and head give the same result in each case.
- No refused case sent a request. With an open detail step, step 2 goes from `planned` to `stopped` / `primary_source_failure`, and no profile request goes out. The unchanged control sends its one profile request on base and on head.
- Callers and other places: `_PlannedCollector.collect` (`worker.py:134`) is the only caller of `execute_next`. `_ControlledCollector.collect` serializes the value, and on the live route `check_checkpoint` runs before the `.get` of `worker.py:74`. `_execute_detail`, `_dispatch` and `_selection_keys` get only a dict checkpoint. `evidence_not_saved` copies the value and does not read into it.

## Two results that the coordinator must know (not findings)
The ticket says "no cost or plan state changes". The refusal itself has these effects. Refused dict checkpoints already have them on the base, and accepted.md asks for the installed refusal, so I do not count them as defects.

1. **Offline route with a cost binding:** the refusal leaves one more synthetic reservation (`cost_operations` 2 to 3, the new admission stays `dispatched`). The collector refuses after the admission. A dict with `position: -1` gives the same result on the base. The live route adds no operation for a value that is not a dict. The open plan steps go to `stopped`, also as for the dict.
2. **Live task that waits for a snapshot:** the refusal records the issue, but the task stays `waiting`; the second resume records a second issue. On the base, a dict with a bad `step` or `phase` also stays `waiting`. The cause is installed code: `check_checkpoint` raises `EvidenceError` and not `CollectionFailure` for a value that is not a dict, so the runner does not end the wait. This is PRE-EXISTING and outside the scope of G1-C1.

## Deviation during the check
One command had a shell quoting error (zsh emptied the test IDs), so pytest started the full suite on the 3.13 base copy, against the ticket. I interrupted it after 340 s (run `validator-20261229231910-10622`: 377 passed, 2 failed, then interrupted). The wrapper ended and released the lease. I did not examine the 2 failures, and I use nothing from that run as evidence. Three earlier runs collected 0 tests for a similar reason and are also not evidence.
