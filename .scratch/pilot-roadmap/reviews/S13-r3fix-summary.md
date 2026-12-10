# S13 correction round 3 summary (neutral)

Ticket: S13 correction round 3 (C1, by the step-back method). Base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Report: `.scratch/pilot-roadmap/implementor/S13-r3fix-report.md`.

## What changed

- `catalogs.mjs` has the display schema `TASK_DISPLAY` (roots `list`, `task`, `event`, `lineage`; kinds `data`, `count`, `flag`, `code`, `actor`, `record`, `list`, `counts`) and one total display function `taskDisplay` with `taskDisplayAt` and `taskDisplayAttributes`.
- New EN and KO catalog keys: `task.value.yes`, `task.value.no`, 123 `task.field.*` labels, and the value namespaces `task.scopeRoute.`, `task.intent.`, `task.failurePhase.`, `task.coverageScope.`, `task.marketCoverage.`, `task.actorKind.`, `task.availability.`, `task.discoveryDecision.`, `task.discoveryReason.`, `task.enforcement.`, `task.disposition.`, `task.runStatus.`, `task.observationStatus.`. 827 keys in each locale.
- Every T1 site (`tasks.mjs`) and every `task_lineage` inspector site (`renderLineage` of `workspace.mjs`) shows its value through `taskDisplay`. A code shows as catalog text and stays in `data-value`. Object values show labelled fields. `taskValue`, `taskText` and `taskCodeText` are deleted.
- Option `value` attributes, query values and wire values are unchanged.
- Tests:
  - The R3-C1 regression (Node, KO) and the EN pin in `tests/test_task_parity.py`.
  - The Node walk over the 48 code leaves of `TASK_DISPLAY` (1102 renders in EN and KO).
  - `test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets`, `test_r3_c1_no_task_render_site_bypasses_the_display_function`, `test_r3_c1_no_key_is_both_declared_and_not_shown`, and a real-read key check in the E53 parity tests.
  - S13 test expectations in `tests/client/tasks.test.mjs` and `tests/test_task_parity.py` read the catalog text.
  - Existing-test edits approved by the owner: S13-Q3d, `tests/test_tasks.py:917` (`'resumable'` to `'Resumable: Yes'`); S13-Q3e, `tests/client/task-coverage.mjs:12` (the copied modules `['catalogs', 'i18n', 'registry']` to `['api', 'catalogs', 'i18n', 'freshness', 'registry']`).
- `TASK_AVAILABILITY_TEXT` keys the code `unavailable` by `UNAVAILABLE` from `freshness.mjs`. This is the one import of `catalogs.mjs`.
- Docs: `docs/local-review.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` (also the catalog's one import).

## Results

- Final code head `2ba4b00`. Recorder `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2ba4b0059850-1796887904799333000-fd5f9af0554c42dea5c16fbcdb12a50d.json`: exit 1, `valid` true, `source_unchanged` true. Diagnostics: 5 PROTECTED_CHANGE; 29 TEST_CHANGE and 22 ASSERTION_CHANGE, the approved S13-Q3, S13-Q3b, S13-Q3c, S13-Q3d and S13-Q3e lines.
- Full suite: one serial managed run at `0f46f25` (`implementor-20261210140407-79418`): 2 failed, 6308 passed. Both failures were fixed in `aa2436e` and `2ba4b00`. There was no second full run. Focused managed reruns of the affected modules passed: 395 (`implementor-20261210155034-45574`), 1030 (`implementor-20261210155143-46796`), 1854 (`implementor-20261210160256-82731`), 665 (`implementor-20261210161148-17388`).
- Node at `2ba4b00`: 137 pass, 0 fail. Client catalogs: 827 keys, 453 references.
- Static stages by hand: ruff, mypy, import contracts and docs freshness passed.
