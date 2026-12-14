# S14 L3 fresh hunt

Head: `e4df64e208c4157cf53d07d525dbba5fc588088b`; base: `7cc96c9efbeb1ce9b158e8fead289be231c24490`.

## S14-R1-L3-1 — Valid configured route versions become unapprovable and unsubmitable

- Class: `behaviour-change` (producer/consumer validation mismatch).
- Severity: **MAJOR**.
- Location: `src/smi_tasks/proposals.py:172`.
- Input classification: **real, reachable**. A trusted operator can supply `OfflineRoute(..., version='offline fixture v1')` or `version='오프라인-v1'`, including through the documented `--offline-route-version` flag or `offline.version` configuration. Both values pass the unchanged public `OfflineRoute.validate` and are saved by `AcquisitionTasks.save_proposal`. The probe uses those public writers on real PostgreSQL; no row is tampered with. Fixture collection is simulated and no provider is called.
- Expected: S14-Q8 says to keep every saved revision approvable. Contract AC1 preserves existing `save_proposal`, `approve_proposal`, and `submit_approved` signatures/results, and AC2 shows the exact saved route version. The installed validation at `src/smi_tasks/contracts.py:69` permits any nonblank string of at most 100 characters; it imposes no ASCII identifier grammar. A valid unchanged saved revision must remain approvable and its valid approval must remain submitable.
- Actual: the new projection applies the S13 task-status `_identifier` grammar to `route_version`. A space, a Korean character, or another character outside `[A-Za-z0-9._:@+-]` (or a non-alphanumeric first character) makes the valid version `a1_value_unreadable`. AR2 removes both actions. The new `_require_intact` gate turns this display restriction into 409 `proposal_input_changed` for approval and submission, even though the scope, digest, manifest, and configuration have not changed. The base commit's actual owner methods approve and submit these same saved rows.
- All instances found: the shared projection at `proposals.py:172` affects AR2 and tool `proposal.read` through `research_reads.scope_review`; `store.py:432` blocks new approvals; `store.py:482` blocks submission of an existing valid approval; both use `store.py:457`. The A1 commands and the journey/tool write wrappers all reach these two owner gates. The pre-existing S13 task-status projection also uses `_identifier`, but only the new S14 proposal projection and write gates are the regression reported here.
- This is not on the decided list.

### Reproduction

Probe: `l3-fresh/test_l3_versions.py::test_valid_route_version_stays_approvable`. It saves through the current public owner, reads AR2 and calls AC2 through `ApiRouter`. After a refusal it loads the actual base method with `git show 7cc96c9:src/smi_tasks/store.py`, calls that base approval method, then calls current AC3 and the actual base submission method. The normal ASCII version is the passing control.

Run from the pinned source directory:

```sh
L3_SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree
L3_OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l3-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$L3_SRC/src:$L3_SRC/tests" python -B -m pytest -c "$L3_SRC/pyproject.toml" -p no:cacheprovider --basetemp="$L3_OUT/pytest-tmp2" -s -q "$L3_OUT/test_l3_versions.py"
```

Literal output (run `review-20261214130744-38198`, source SHA confirmed by the managed record):

```text
VERSION 'offline-fixture-v1' SAVE saved AR2 200 route_version offline-fixture-v1 actions ['approve'] AC2 200 None
.VERSION 'offline fixture v1' SAVE saved AR2 200 route_version {'state': 'unreadable', 'code': 'a1_value_unreadable'} actions [] AC2 409 proposal_input_changed
BASE_APPROVE approved
AC3 409 proposal_input_changed
BASE_SUBMIT accepted
FVERSION '오프라인-v1' SAVE saved AR2 200 route_version {'state': 'unreadable', 'code': 'a1_value_unreadable'} actions [] AC2 409 proposal_input_changed
BASE_APPROVE approved
AC3 409 proposal_input_changed
BASE_SUBMIT accepted
```

```text
2 failed, 1 passed, 1 warning in 2.08s
```

The warning is pytest's `Unknown config option: cache_dir`, produced with the cache plugin disabled. The two failures are the intended `assert status == 200` assertions at probe line 43, receiving 409. The initial approval-only run (`review-20261214130619-37246`) likewise gave 2 failed, 1 passed in 1.86s.

## Other checks and limits

- Read the supplied spec, contract, constraints, neutral handoff, decided list, check record, staged full-suite log, review rules, edge-case catalog, root guidance, and relevant owner/client guidance.
- Read the changed owner operations and their base versions, callers, paging/reply composition, route retirement, client code, parity and budget tests. Searched the ticket name, retirement/approval prose, tool-absence prose and quoted limits in tracked docs and planning files. No other evidence-backed L3 finding is reported.
- `node --test tests/client/research.test.mjs`: **17 passed, 0 failed**.
- DB probes ran only after the lead granted the exclusive slot, through the managed wrapper, one command at a time. Both slots were released after completion. Probe files and pytest temporary paths are under `l3-fresh/`.
- No full suite, live-provider call, browser automation, or human browser checklist was run. The staged suite/check record were treated only as evidence at their stated commits. No additional DB, tamper-matrix, crash, or concurrency tests were run. Coverage is a focused independent review, not proof of every edge-case row.
- Final `git status --short` produced no output. No source file was written.
