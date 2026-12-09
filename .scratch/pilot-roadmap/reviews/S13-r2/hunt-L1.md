FINAL
# S13 review round 2, lens L1 (spec intent): findings

Summary: 3 findings, all MINOR (0 BLOCKER, 0 MAJOR). Correction range (1e76572..4f79402): C1, C3/C4, C5, C6 and C7 checked against
their instructions; no new defect found there. Other probes that found no defect: T1 state rules 6 and 8 on real data (correct),
AC8 no-write oracle in the `published` state (correct), an operator `max_bytes` above 2^53 (refused at configuration by
`OfflineRoute.validate`, max 10,485,760, so TR2/TR4 `limits` cannot meet it).

Code head 4f7940209f9f (tree HEAD 002bceb). Probes and logs are in
`/Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/hunt-L1-work/`.
Python probes: `hunt-L1-work/probe/test_l1_probe.py` (run with the managed DB lock, command below).
Node probe: `hunt-L1-work/ko-probe.mjs`.

Probe command (from the tree):
`PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=<work>/tmp/bN -c <tree>/pyproject.toml --rootdir <tree> <work>/probe/test_l1_probe.py -k <name>`

---

## S13-R2-L1-1 — T1 list filter options and list row values show raw English codes in the KO locale

- Class tag: spec-intent (C5.1 code list / catalog), test-gap.
- Severity: MINOR.
- Input: real (any KO user opens `/tasks`). PRE-EXISTING: no (T1 and `tasks.mjs` are new in S13; the retired page was English-only).
- `file:line`:
  - `src/smi_review/static/client/tasks.mjs:154` — `select.append(filters.value('option', value, {value}))`: each status, outcome and origin filter option text is the raw code.
  - `src/smi_review/static/client/tasks.mjs:201-202` — list row `[data-field]` `status`, `outcome`, `origin` render `taskValue(task?.[key])`, which returns the raw string (`catalogs.mjs:1434`).
  - Same class in the T1 facts: `tasks.mjs:68-77` (`FACT_VALUES.status`, `outcome`, `origin`, `execution` state, `progress` phase) and the inspector stage lines (`workspace.mjs` `STAGE_TEXT` with the raw stage value).
- Expected: contract AC11 "Every text uses `task.*` catalog keys with EN and KO values"; spec §UI reads "add this screen's EN/KO catalog keys". The filter controls are UI text that a KO user must read to use the AC3 filters.
- Actual: the KO screen shows the filter labels in Korean but every option as an English code (`queued`, `usable_update`, `no_usable_update`, `campaign`, `assistant`, ...). The list rows show `status=completed`, `outcome=usable_update`, `origin=campaign` in KO. Only `state` is translated.
- Reproduction (`node hunt-L1-work/ko-probe.mjs`, T1 list over a stub TR1 reply, locale `ko`), literal output:
  ```
  KO filter labels: 상태전체queuedcollectingingestingpublishingwaitingcompletedfailed | 결과전체usable_updatepartial_updateno_usable_updatefailure | 시작 경로전체campaignassistantschedule | 캠페인 ID
  KO status options: 전체, queued, collecting, ingesting, publishing, waiting, completed, failed
  KO outcome options: 전체, usable_update, partial_update, no_usable_update, failure
  KO origin options: 전체, campaign, assistant, schedule
  KO row fields: state=사용 가능한 업데이트로 완료 | status=completed | outcome=usable_update | origin=campaign | submitted=2026-11-01T00:00:00+00:00
  ```
- Tests that assert the implementation's reading: `tests/client/tasks.test.mjs` "element text contract" asserts `facts.status.textContent === 'Status: collecting'` and `facts.origin.textContent === 'Origin: campaign'`; `tests/test_task_parity.py::test_e53_parity_of_the_retired_task_list` asserts the row `[data-field]` text equals the raw code. No test checks the filter option text in KO.
- All instances: filter options (status 7, outcome 4, origin 3 codes); list row fields status/outcome/origin; T1 facts status/outcome/origin/execution/progress; inspector stage values. There is no `task.status.*`, `task.outcome.*` or `task.origin.*` catalog namespace.

## S13-R2-L1-2 — TR2 `waiting.resumable` is true for a waiting task that `runnable()` excludes as `runtime_wait_unreadable` (E27 "exactly when")

- Class tag: spec-intent (C5.5), test-gap.
- Severity: MINOR (synthetic input: the only producer, `LiveDiscoveryUnavailable`, writes `due.isoformat()`; the reproduction needs an SQL tamper of `progress.retry_not_before`).
- PRE-EXISTING: no (TR2 is new).
- `file:line`: `src/smi_tasks/status.py:219-221` (`_waiting`): `resumable` tests only the code, `progress.resumable` and `running`; it does not apply the `retry_not_before` readability rule that `runnable.classify` applies (`src/smi_tasks/runnable.py` `classify`: `has_not_before` and an unreadable value give `RUNTIME_WAIT_UNREADABLE`).
- Expected: contract E27 "`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time"; S13-G12/G23 ("one rule" with runnable, comment at `runnable.py` "for the S13 status reads (one rule, S13-G12)"). A task that the runtime never resumes must not read as resumable.
- Actual: with a `provider_pending` wait and `retry_not_before` = `true`, `null` or a naive time, TR2 says `resumable: true` and `retry_not_before: null`, while `runnable` excludes the task with `runtime_wait_unreadable` at every time. The T1 screen thus tells the marketer that a safe resume will happen, but it never does.
- Reproduction: `test_l1_probe.py::test_probe_unreadable_retry_not_before` (F13 waiting task, `runtime_tasks`, SQL tamper), literal output:
  ```
  RETRY true TR2.waiting= {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable= {"tasks": [], "cursor": null, "next_not_before": null, "excluded": {"runtime_wait_unreadable": 1}}
  RETRY null TR2.waiting= {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable= {"tasks": [], "cursor": null, "next_not_before": null, "excluded": {"runtime_wait_unreadable": 1}}
  RETRY "2026-10-04T00:00:00" TR2.waiting= {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable= {"tasks": [], "cursor": null, "next_not_before": null, "excluded": {"runtime_wait_unreadable": 1}}
  ```
- Test gap: `tests/test_task_status.py::test_e21_retry_not_before_outside_the_utc_range_reads_as_null` tampers the same values (`true`, naive time, out-of-range) but asserts only `retry_not_before`, not `resumable` against `runnable`.
- All instances: the three unreadable forms above and the out-of-range forms of E21 (`9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+05:00`), which `runnable._instant` also refuses.
- Note: contract AC4 lists only three conditions for `resumable`; E27 and the "one rule" design require agreement with `runnable`. If the owner reads AC4 as complete, this is a contract text conflict, not a code defect.

## S13-R2-L1-3 — E30 no-write oracle runs at 6 of the 10 T1 states (`published`, `running`, `completed_partial`, `completed_no_update` absent); no test reaches `published` or `running` through the real predicate

- Class tag: test-gap (C6.2).
- Severity: MINOR (the code is correct on the probed states; the gap is in the evidence for E30 and for state rules 6 and 8).
- Input: real (F13 worker paused with its session connected). PRE-EXISTING: no.
- `file:line`: `tests/test_task_reads_http.py:310-350` (`test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value`): `assert list(states.values()) == ['completed_usable', 'queued', 'waiting', 'failed', 'recoverable', 'retrieved_not_usable']`.
- Expected: contract E30 "TR1–TR4 at each T1 state, each with the rows of the AC8 tables before and after". The state list has 10 values (AC Definitions, `progress.STATES`).
- Actual: the oracle never runs at `published`, `running`, `completed_partial` or `completed_no_update`. `grep` of `tests/test_task_*.py` finds no Python test that reads TR1/TR2 state `published` or `running` (only `execution.state == 'running'`); state rules 6 and 8 of the predicate have no real-data test.
- Reproduction (shows the missing states work, so the gap is only evidence): `test_l1_probe.py::test_probe_running_state`, `test_probe_published_state`, `test_probe_published_state_reads_write_nothing`, literal output:
  ```
  RUNNING-PAUSE collecting running {'state': 'running', 'owner': {'actor_id': 'offline-task-worker', 'kind': 'automation'}} running
  PUBLISHED-PAUSE publishing published {'state': 'running', 'owner': {'actor_id': 'offline-task-worker', 'kind': 'automation'}} ['38a2d2a7-00ce-43b4-9b72-c580d2df03eb'] published
  PUBLISHED-AC8 [200, 200, 200, 200, 200] True published
  ```
- All instances: the four states above in E30; state rules 6 (`published`) and 8 (`running`) in the TR1/TR2 tests.
