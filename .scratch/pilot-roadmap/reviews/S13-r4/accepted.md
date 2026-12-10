# S13 round 4 accepted findings (reviews/S13-r4/)

Tally: `python3 tools/tally.py reviews/S13-r4` (2 Claude votes and 1 Validator vote for each candidate). Owner decision S13-Q5 (answers/OWNER-2026-12-09-s12-signoff.md): one correction and one more narrow review round. Binding lines: reviews/S13-constraints.md.

| ID | Severity | Result |
|---|---|---|
| C1 | MAJOR (Validator MAJOR) | fix |
| C2 | MINOR | known issue (no fix) |
| C3 | MINOR | fix (docs only, narrow) |
| C4 | MINOR | known issue (no fix) |
| C7 | MINOR | fix (own S13 test only, narrow) |
| C8 | MINOR | fix (own S13 test only, narrow) |
| C9 | MINOR | fix (own S13 test only, narrow) |
| C10 | MINOR | fix (own S13 test only, narrow) |
| C5, C6 | rejected by the votes | none |

C3, C7, C8, C9 and C10 change docs or S13-new test files only: no product behaviour change, no existing-test edit. If a fix would need more, leave it as a known issue and say so in the report.

## C1 — TR4 compares the database `checked_at` with the review-process clock; a database clock that leads withholds TR4 (cause of the `KeyError: 'stages'`) (reviews/S13-r4/candidates.md C1)
CORRECTION INSTRUCTION C1 (covers C1 only)
- Behaviour to reach (binding: AC6, the S10 rule in `docs/local-review.md:740` and `api/AGENTS.md:13`): a governed TR4 takes its request time from the owner transaction. In `TaskReads.lineage_read` (`src/smi_review/task_reads.py`), pass `request_time` to `compose_governed`: the earliest `checked_at` of `view['owners']`, which is the same instant that `compose_governed` uses as the envelope `checked_at`. Then a database clock ahead of the process clock keeps TR4 `governed`, with its data and the S10 deadline rules. Non-binding: `TaskLineage.current` returns that `checked_at` as its docstring says (or the docstring is corrected), and the owner-withheld branch (`task_reads.py:117`) also carries an owner time. The source-free branch compares no clocks and needs no change.
- Failing regression test (commit first): `tests/test_task_reads_http.py::test_r4_c1_tr4_stays_governed_when_the_database_clock_leads_the_router_clock`.
  - Input: an F13 task published by `run` (`task_events_support.campaign_task`, `run`), served by `served_tasks`, with `client.app.api.clock = lambda: datetime.now(timezone.utc) - timedelta(seconds=1)`. Control: the same read with the default clock.
  - Expected: TR4 `GET /tasks/{id}/lineage` gives 200, `content_state` `governed`, `data['stages']` equal to the stages of the control read, `frontier` with the `ingestion` key, and `display_valid_until` later than `checked_at`. TR2 stays `source_free`. At HEAD it gives `withheld` and `data` `{selection, reason}`.
- Scope limits: `src/smi_review/task_reads.py`; optionally `src/smi_tasks/lineage/current.py` (return value or docstring only); S13-new tests. No change to `contracts.py`, `router.py`, the other governed reads, or the envelope rules. Non-binding: the S13-new tests that read TR4 `data` without a state check (`tests/test_task_parity.py:225,229`, the helper `lineage` in `tests/test_task_lineage_support.py`, `tests/test_task_reads_http.py:199`) may assert `content_state == 'governed'` first, so a later regression fails with a clear message and not a `KeyError`.

## C3 — `docs/local-review.md:650` value-text rule for the T1 facts disagrees with the R3 display schema (and with line 659/660 of the same section) (reviews/S13-r4/candidates.md C3)
CORRECTION INSTRUCTION C3 (doc only; done together with C2's doc edit)
- Behaviour to reach (binding: AC14 "docs … state AC1–AC12"; E25): `docs/local-review.md:650` says that `progress` shows `task.phase.*` text, or `task.lifecycle.*` text for the status fallback of an empty stored progress, and that an unknown code shows the `unknown` entry of its first map (`task.phase.unknown` for progress, `task.code.unknown` for codes), else `task.value.unknown`, never the code. No code change.
- Failing regression test (commit first): `tests/test_task_docs.py::test_r4_c3_the_t1_value_rule_matches_the_display_schema`. Input: the text of `docs/local-review.md` (T1 element contract section). Expected: the section has no sentence that says an unknown code shows only `task.value.unknown`, and it names `task.lifecycle.*` for the progress status fallback. Non-binding: a pin of the exact sentence is enough.
- Scope limits: `docs/local-review.md` and the S13-new docs test only.

## C7 — E35/A01: the "poll while the worker runs" test reads almost every event after the worker exits (reviews/S13-r4/candidates.md C7)
CORRECTION INSTRUCTION C7 (test only)
- Behaviour to reach (binding: S13-A01, AC9, E35, E46 "each every-item assertion asserts a non-empty set"): the E35 test polls until the worker exits (bounded by a timeout, not by 6 reads). It records which events it read while `process.poll() is None`, and asserts that this set is not empty and holds at least one event other than `accepted`. The union assertions stay.
- Failing regression test: edit `tests/test_task_recovery.py::test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order` (S13-new file). Input: as now (`inputs=5`, `pause=0.15`). Expected: `live` events (read while the process is alive) non-empty and with a phase in `{'collecting', 'evidence_committed', 'canonical_committed'}`. Show that it fails against a near-miss (for example, polling only after `process.wait()`), because at HEAD the product passes.
- Scope limits: this test only; no product change.

## C8 — E70: the "replayed committed observation" clause is tested by a direct `progress.record` of a waiting effect, not by a replayed observation commit (reviews/S13-r4/candidates.md C8)
CORRECTION INSTRUCTION C8 (test only)
- Behaviour to reach (binding: E70, S13-G5, AC1): a test replays one committed observation through the worker path and checks the events.
- Failing regression test: `tests/test_task_events.py::test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`.
  - Input: an F13 task run by `run_one` with a `before_commit` fault after the `checkpoint` commit that appended `evidence_committed` for the first observation and before the next phase commit. Then a successor `run_one` replays that observation (the run commit returns the existing observation).
  - Expected: exactly one `evidence_committed` and one `canonical_committed` event for that observation (by effect identity), no exception, and the sequences continue with no gap. If no public fault point gives this replay, say so in the report and keep the direct `progress.record` assertion only as a unit check beside it.
- Scope limits: S13-new test files; no product change unless the test shows a duplicate.

## C9 and C10: one class (the R3-C1 structural tests are weaker than the step-back test plan)

### C9: REAL, MINOR

Evidence (own mutation M4 on a copy in `/private/tmp/claude-501/s/627958260929/scratchpad/m4`: KO `'task.discoveryReason.capture_stale': 'capture_stale'`):
```
1091:    'task.discoveryReason.capture_stale': 'capture_stale',
node --test tests/client/tasks.test.mjs  -> ℹ tests 22 ℹ pass 22 ℹ fail 0
HEAD control                             -> ℹ tests 22 ℹ pass 22 ℹ fail 0
```
The walk (`tests/client/tasks.test.mjs:592-626`) removes the expected catalog text before it tokenizes (`tokens(s.document, expected)`), so a catalog text equal to its code passes (G2). It compares only with the baseline tokens (`known`), so a NOT_SHOWN coded key shown raw in the baseline passes (G1, mutation M3 of the hunter; I did not rerun M3).
- Severity: MINOR. The partial-correction rule of REVIEW.md keeps MAJOR only when "the rest of the class still fails the same binding sentence on real input". At HEAD there is no product instance (the hunter's strict walk found `problems 0`, and my HEAD control passes), and the failing inputs are mutated copies, so the input is synthetic. The binding METHOD of R3-C1 ("a Node walk test over every code of every owner set in EN and KO"), as the step-back test plan 2 makes it concrete ("no element text in the whole document contains a token of the union of the code sets"), is only partly met.

### C10: REAL, MINOR

Evidence (own reading, `tests/test_task_parity.py:405-449`): the expected sets for run status (`{'running', 'completed', 'partial', 'waiting'}`), publication availability, the observation status counts (`{'pending', 'applied', 'quarantined', 'skipped'}`), the discovery decision, and allowance enforcement (a substring presence check of `'enforcement': 'atomic_unique_new_posts'`) are literals in the test. `:331-332` (execution and stage sets, test_c12) are literals too. A new writer literal (for example `EvidenceStore.finish(run_id, 'failed')`) would pass.
- Severity: MINOR (synthetic: at HEAD the sets equal the writers). The failure mode is the unknown fallback text, not a raw code, so the R3-C1 binding sentence is not failed on real input. Step-back test plan 3 says "the keys of each code map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets".

CORRECTION INSTRUCTION C9+C10 (covers C9 and C10; test only, one class)
- Behaviour to reach (binding: the R3-C1 METHOD in S13-r3-accepted and the step-back test plans 2 and 3). Two layers:
  1. Node walk (C9). In each baseline and each leaf render in EN and KO, no element `ownText` token (word boundaries, attributes not checked) equals any code of the union of the `code` maps of `TASK_DISPLAY`, plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`). This check does not subtract the expected text. Also assert that, for every code of every map, the EN and KO texts do not equal the code and do not contain it as a token. Non-binding: list explicit exemptions with a reason if a catalog word equals a code by case-sensitive match.
  2. Python schema-against-owner test (C10). Derive the run status set, the observation status set, the allowance enforcement set and the discovery decision/reason sets from the writers with an `ast` read of `src` (the literal arguments of the writer calls and the column defaults/CHECKs), as test plan 3 says, instead of typed literals. Non-binding: the execution and stage sets (`:331-332`) come from a Python owner constant or an `ast` read of `TaskLineage` `_stages`.
- Failing regression tests (commit first; each fails on a mutated copy, not at HEAD):
  - `tests/client/tasks.test.mjs` test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`. Input: the walk stubs. Expected: passes at HEAD. Must fail on mutation M4 (KO `task.discoveryReason.capture_stale` = `capture_stale`) and on M3 (a timeline row that also shows `events[].status` raw).
  - `tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast`. Expected: passes at HEAD. Fails when a copy of `src` adds `evidence.finish(run_id, 'failed')` or a second enforcement literal in `src/smi_tasks/schedules/allowance.py`. The mutation check may use a temporary copy in the test.
- Scope limits: `tests/client/tasks.test.mjs` and `tests/test_task_parity.py` (S13-new) only. No product change, unless the new tests find a product instance, which then goes to the coordinator as a finding.

## C9 — R3-C1 verify row 32 PARTIAL: the Node walk test passes on two wrong-code cases (reviews/S13-r4/candidates.md C9)
(see reviews/S13-r4/validator-vote.md section C9)

## C10 — R3-C1 verify row 33 PARTIAL: the schema-against-owner Python test types several owner sets instead of reading the writers (reviews/S13-r4/candidates.md C10)
(see reviews/S13-r4/validator-vote.md section C10)
