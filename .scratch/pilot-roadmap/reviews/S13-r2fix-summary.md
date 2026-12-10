# S13 correction round 2 summary (neutral)

Ticket: S13 correction round 2 (C7, C10, C12). Base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Report: `.scratch/pilot-roadmap/implementor/S13-r2fix-report.md`.

## What changed

- C7:
  - TR2 `supplementation` is `{state, decision, reason, current_support_count, available_count}`. `state` is one of `selected`, `stopped`, `returned` or `completed`, and `decision` is `retrieve` or `stop`; any other stored value reads as null. The provider operation ID is not in TR2.
  - T1 shows state, decision and reason through new `task.supplementationState.*`, `task.supplementationDecision.*` and `task.supplementationReason.*` catalog keys in EN and KO.
- C10:
  - When the stored coverage is a JSON object, TR2 `historical_coverage` and the `interpretation` counts use the coverage value of `AcquisitionTasks.read`. After the adoption of a committed publication, this shows the committed members and claims.
- C12:
  - T1 shows the filter option text, the list-row status, outcome and origin, the facts status, outcome, origin, execution and progress, and the inspector stage values through new `task.lifecycle.*` (status), `task.outcome.*`, `task.origin.*`, `task.execution.*` and `task.stage.*` catalog keys in EN and KO.
  - An unknown code shows `task.value.unknown`.
  - Each code stays in a `data-value` attribute. Option `value` attributes and query values stay the codes.
- Tests:
  - New tests are in `tests/test_task_status.py`, `tests/test_task_parity.py`, `tests/test_task_recovery.py` and `tests/client/tasks.test.mjs`. S13 test assertions on T1 text read the catalog text.
  - Existing-test edits approved by the owner (S13-Q3c): `tests/test_task_lineage.py:177-178, 232, 255, 256, 297, 384` and `tests/test_tasks.py:207`.
- Docs: `docs/tasks.md`, `docs/local-review.md`, `src/smi_review/AGENTS.md` and `src/smi_review/static/client/AGENTS.md`.

## Results

- Final code head `ab2c07e`. Recorder `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/ab2c07eb96bc-1796866508905333000-a037cc60969d4e52a40fa89e011a75de.json`: exit 1 with the expected diagnostics only (5 PROTECTED_CHANGE; 29 TEST_CHANGE and 21 ASSERTION_CHANGE, all approved in S13-Q3, S13-Q3b and S13-Q3c).
- Full serial managed pytest `implementor-20261210103555-94487`: 6307 passed. An earlier full run at `d4ce260` had 2 failures (the E62 and E46 guards), which commit `ab2c07e` fixes.
- Node: 135 pass, 0 fail. Client catalogs: 657 keys, 459 references.
- Static stages by hand: ruff, mypy, import contracts and docs freshness passed.
