# S11 review round 1: blind votes (claude voters)

Review head f8bd8340073c5e7701cc446f16a07e4b51208f98 (product code 5781c1e95c98). Candidates: OUT/candidates.md (C1-C18).
For each candidate, two fresh, independent general-purpose subagents (claude-1, claude-2) voted blind. Each had harness/templates/voter.md as its brief, the candidate text alone (OUT/vote-inputs/C<n>.md) and the staged inputs. No voter saw another vote, the hunt files or candidates.md.
Each vote is copied below verbatim from OUT/votes/C<n>-claude-<k>.md. Voter probes are in OUT/scratch-vote-C<n>-claude-<k>/.

---

## C1 / claude-1

# Vote: C1 (voter claude-1)

Vote: REAL
Severity: MAJOR

Evidence:
- Requirement: contract AC9 "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority"; the legacy exemption (compare without `capability`/`selection_policy`) applies only to an authority "without `capability`" [S11-G10]. AC10 "A scheduled live tick whose recorded authority differs from the current authority (AC9 legacy rule included) is refused with `live_schedule_route_configuration_changed`". S11-G9: live schedules "record and compare them for activation". Spec §Data migration: "new versions require new approval/activation as material".
- Code: `src/smi_tasks/store.py:231-235` builds the comparison with `if key in recorded or key not in ('capability', 'selection_policy')`. This applies the legacy exclusion to `selection_policy` for every authority that lacks it, including post-S11 authorities that have `capability`. `store.py:247` `scope.update(configuration)` then pins the current policy into the task. `worker.py:320-324` copies `selection_policy` into the rebuilt authority only `if key in scope and key in recorded`, so the worker check passes too. The removal direction is refused (tests/test_source_selection_live.py:244), so the comparison is asymmetric.
- My probe (own setup): OUT/scratch-vote-C1-claude-1/test_vote_c1.py. It activates live after S11 with no policy, adds a SelectionPolicy (version `vote-c1`, bucket 3), ticks, and runs the worker.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>  (run review-20261130135446-64194)
  Output:
    VOTE authority has capability: True selection_policy: False
    VOTE tick: submitted None True
    VOTE task scope selection_policy version: vote-c1
    VOTE scope.schedule.route_authority has selection_policy: False
    VOTE worker outcome: usable_update selection status: recorded policy version: vote-c1
    1 passed
- Result: the tick is admitted, not refused. The task ranks under a policy that no activation recorded. The input is realistic: an operator adds `[offline.selection]` after activating the live route. It is not synthetic.
- Severity: MAJOR. This is a wrong result on a reachable input that AC10 covers, and no R-row tests it. I did not rate it BLOCKER for three reasons: the live route ranks only one record, the request size and cost do not change (S11-Q8), and the listed R-rows pass.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C1 / claude-2

# Vote C1 (voter claude-2)

Vote: REAL
Severity: MAJOR

Evidence:
- Code: store.py:229-235 filters the current authority with `key in recorded or key not in ('capability','selection_policy')`. That filter is applied to every authority, post-S11 ones included, so a policy that the recorded authority lacks is dropped before the comparison. store.py:247 `scope.update(configuration)` then pins it into the task. worker.py:320-324 copies `selection_policy` only `if key in scope and key in recorded`, so the worker check also passes.
- Requirement: contract AC9 says "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured". Only the pre-S11 authority (no `capability`) is compared "without `capability` and `selection_policy`" [S11-G10]. AC10 says a tick "whose recorded authority differs from the current authority ... is refused with `live_schedule_route_configuration_changed`". Spec §Data migration: "new versions require new approval/activation as material". The reverse direction (policy removed) is refused (tests/test_source_selection_live.py:244), so the behaviour is asymmetric.
- Own probe: OUT/scratch-vote-C1-claude-2/test_vote_c1.py. It does a post-S11 live activation with no policy, sets `[offline.selection]` = POLICY, runs a tick, then runs the worker.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider -p conftest <probe>  (run review-20261130135722-80438)
  Literal output:
    VOTE recorded keys ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version'] has capability True has policy False
    VOTE occurrence {'status': 'submitted', 'reason': None} task? True
    VOTE task scope selection_policy present True
    VOTE outcome usable_update selection.status recorded http requests 1
    VOTE priority selection_policy
    1 passed
  Result: the tick was admitted, not refused with `live_schedule_route_configuration_changed`. The live task sent one provider request (simulated) and ranked under a policy that no activation recorded.
- Severity: this is a normal operator step (add `[offline.selection]` after activating live), not synthetic input, and the contract covers it, so MAJOR ("wrong result on a reachable input the spec or contract covers"). A strict reading of AC10 ("an acceptance criterion fails") could make it BLOCKER. I chose MAJOR because no AC test row lists this exact case.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 / claude-1

# Vote: C2 (voter claude-1)

Vote: REAL
Severity: MAJOR
Input: real. `[offline.limits].max_bytes` is a documented config value. Any corpus whose rank-1 record is larger than it reaches this path. The input is not synthetic.

Evidence:
- Code: `keyword_fixture.py` ranks the sample and builds `saved`, then raises `byte_limit_reached` at `:138` when `position == 0`, before any CollectedBatch returns the checkpoint with `selection`. `evidence.py:302-318 close_selection` finds no readable selection and returns, so it adds no omissions. `store.py:468-469` then gives `not_started`.
- Contract AC7: "When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`." AC8: "A run that stops at a limit or fails writes its checkpoint with these omissions at the end of the run." G6 limits `not_started` to "queued, waiting before its first collect, or skipped by discovery history". This task did its first collect and failed, so G6 does not cover it.
- Test gap: R86 / `test_hg1_r86_*` put the oversized record at rank 2 (source position 1). No test covers rank 1.
- My probe: OUT/scratch-vote-C2-claude-1/test_vote_c2.py. The standard fixture, record at source position 2 (rank 1) with a caption padded by 3000 chars, max_bytes=2000, max_records=100.
  cmd: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider OUT/scratch-vote-C2-claude-1/test_vote_c2.py
  run review-20261130135921-86095, literal output:
    VOTE task status= failed failure= {"phase": "collection", "code": "byte_limit_reached"}
    VOTE run status= partial checkpoint= {"index": 0}
    VOTE selection= {"status": "not_started", "ranked_count": 0, "omissions": []}
    1 passed, 1 warning in 1.49s
- Expected: status `recorded`, ranked_count 6, omissions [5 and 6 `outside_query_scope`] plus [2, 1, 8, 3, 4 and 7 `not_collected_run_failed`].
- Severity: the result is wrong on a reachable input that the contract covers (REVIEW.md MAJOR). It is not BLOCKER: the AC7/AC8 rows that are specified (R85, R86, R90) pass, and only the rank-1 variant fails. No data is lost.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 / claude-2

# Vote C2 (voter claude-2)

Vote: REAL
Severity: MAJOR (input is real: documented `[offline.limits].max_bytes`, docs/development.md:342; no synthetic-only path)

Evidence:
- Requirement: contract AC7 "When the run ends with a failure, each ranked candidate not collected is omitted with
  `not_collected_run_failed`"; AC8/S11-HG1 "A run that stops at a limit or fails writes its checkpoint with these
  omissions at the end of the run"; S11-G6 limits `not_started` to "queued, waiting before its first collect, or skipped".
- Code: keyword_fixture.py:125-138 ranks and builds `saved`, then raises `byte_limit_reached` at :138 before any
  checkpoint holds `selection`; evidence.py close_selection returns early when no readable selection exists; store.py
  `_selection` then returns `not_started` (run_selection is None).
- Own probe: OUT/scratch-vote-C2-claude-2/test_vote_c2.py (two cases: every record over max_bytes=50; only rank-1 R2
  oversized by padding `subjects`, max_bytes=1500, a different construction from the hunter's caption padding).
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir .
  -p no:cacheprovider <OUT>/scratch-vote-C2-claude-2/test_vote_c2.py   (run review-20261130135559-71914)
  Literal output:
    ALL task status = failed outcome = failure failure = {"phase": "collection", "code": "byte_limit_reached"}
    ALL run checkpoint = {"index": 0} run status = partial
    ALL selection = {"status": "not_started", "ranked_count": 0, "omissions": []}
    RANK1 task status = failed outcome = failure failure = {"phase": "collection", "code": "byte_limit_reached"}
    RANK1 run checkpoint = {"index": 0} run status = partial
    RANK1 selection = {"status": "not_started", "ranked_count": 0, "omissions": []}
    2 passed, 1 warning in 1.89s
- A terminal failed task reads `not_started` and loses the 2 `outside_query_scope` and 6 `not_collected_run_failed`
  omissions. The "ALL" case shows it is not tied to one odd record: any operator max_bytes below the rank-1 record's
  size hits it on every run. Existing tests (R86, test_source_selection_tasks.py:246) only oversize rank 2.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C3 / claude-1

# Vote: C3 (voter claude-1)

Vote: REAL
Severity: MINOR (wrong result on a rare reachable input: a resume after an interruption and an operator edit of the manifest)

Evidence:
- Requirement: contract AC8 / S11-HG1: "`omitted` holds every omission with its reason ... `not_collected_run_failed` for each ranked candidate not collected when the run fails." AC7: "When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`." docs/tasks.md:232 says the same.
- Code (src identical at HEAD and 5781c1e): src/smi_tasks/worker.py calls `close_selection` only after `runner.resume` returns. `input_changed` and `unsupported_task_route` (raised before `runner.resume`), and an `OSError` (offline_input_unavailable), go to the `except` at the end of `run_one`, which calls `_finish(..., outcome='failure')` and does not call `close_selection`.
- Own probe: OUT/scratch-vote-C3-claude-1/test_vote_c3.py. Standard fixture, policy, max_records=100. Interrupt after the second evidence commit (test_r83 pattern). Append one space to the manifest. Call run_one again.
- Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider -p conftest <probe>
- Literal output:
  VOTE outcome: failure {'phase': 'collection', 'code': 'input_changed'}
  VOTE run status: running
  VOTE checkpoint ranked: [2, 1, 8, 3, 4, 7] omitted: [[5, 'outside_query_scope'], [6, 'outside_query_scope']]
  VOTE task read omissions: [{'source_position': 5, 'reason': 'outside_query_scope'}, {'source_position': 6, 'reason': 'outside_query_scope'}] ranked_count: 6
  VOTE run_selection: [[5, 'outside_query_scope'], [6, 'outside_query_scope']]
  1 passed
- Result: the task failed, but ranked positions 8, 3, 4 and 7 were not collected and have no omission. The run checkpoint and the task read do not agree with AC7, AC8 or HG1.
- Why MINOR, not MAJOR: the path needs a crash or interruption in the middle of collection, then a change to the manifest file before the resume. The task still fails with a correct code. Only the omission list is incomplete. Tests R85, R86 and R90 cover only failures that the runner reports.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-2

# Vote C3 (voter claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- Contract AC7 Omissions: "When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`." AC8 Run checkpoint: "`not_collected_run_failed` for each ranked candidate not collected when the run fails ... A run that stops at a limit or fails writes its checkpoint with these omissions at the end of the run." S11-HG1 says the same.
- src/smi_tasks/worker.py:368-372 raises `input_changed` / `unsupported_task_route` (and the manifest `open` can raise OSError) before `runner.resume`; these go to the `except` at worker.py:481-483 (`_finish(..., outcome='failure')`). The only `close_selection` call (worker.py:386-391) runs after `runner.resume` returns, so these failures never write the run-failed omissions.
- Own probe (interrupt after the 2nd evidence commit as in test_r83, then remove or edit the manifest, then `run_one`):
  OUT/scratch-vote-C3-claude-2/test_vote_c3.py, run via dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s ... <probe>
  VOTE[remove] status=failed outcome=failure failure={'phase': 'collection', 'code': 'offline_input_unavailable'}
  VOTE[remove] run.status=running checkpoint.omitted=[[5, 'outside_query_scope'], [6, 'outside_query_scope']] ranked=[2, 1, 8, 3, 4, 7]
  VOTE[remove] read.omissions=[{'source_position': 5, 'reason': 'outside_query_scope'}, {'source_position': 6, 'reason': 'outside_query_scope'}]
  VOTE[edit] status=failed outcome=failure failure={'phase': 'collection', 'code': 'input_changed'}
  VOTE[edit] run.status=running checkpoint.omitted=[[5, 'outside_query_scope'], [6, 'outside_query_scope']] ranked=[2, 1, 8, 3, 4, 7]
  VOTE[edit] read.omissions=[{'source_position': 5, 'reason': 'outside_query_scope'}, {'source_position': 6, 'reason': 'outside_query_scope'}]
  2 passed in 2.46s
- The task is terminally failed in collection with 6 ranked and only 2 collected, yet ranked positions 8, 3, 4 and 7 have no omission in the checkpoint or in the task read. The task read therefore reports an incomplete selection basis for a failed task.
- Possible counter-reading: the evidence run stays `running` (never finished), so "the run ends with a failure" is arguably not met. I reject this. The task failure is terminal, so the run can never end, and the contract ties the omissions to the failed collection that the task read reports. The stuck `running` status is a separate (older) worker behaviour and does not remove the omission requirement.
- Severity: reachable only after an interruption and then an operator edit or removal of the manifest before resume. This is a rare but real input, not synthetic. The R85/R86/R90 paths that the runner reports are correct. So the severity is MINOR, not MAJOR.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 / claude-1

# C4 vote (claude-1)

Vote: REAL
Severity: MAJOR

Evidence:
- Code: `src/smi_tasks/supplementation/__init__.py:143-147` wraps the primary checkpoint as `{'primary': ..., 'supplementation_phase': 'select'}`; every stop path returns that wrapped checkpoint; a dispatched profile batch returns the profile collector's `next_checkpoint` (`{'profile_result': ...}`). `IngestedEvidence.run_selection` (`support/reader.py:142-152`) and `close_selection` (`evidence.py:309`) read only top-level `checkpoint->'selection'`, so `AcquisitionTasks._selection` (`store.py:468`) returns `not_started`.
- Requirement: AC8 "Run checkpoint. It holds `selection: {policy_digest, ranked, omitted}`"; `not_started` is only "for a task with a pinned policy and no checkpoint `selection` (queued, waiting before its first collect, or skipped by discovery history) [S11-G6]".
- Reachability: real public path (approved proposal with `profile_supplement`, route with `SupplementationPolicy` and `SelectionPolicy`, real `OfflineTaskWorker.run_one`, simulated HTTP only). Not synthetic input.
- Own probe: OUT/scratch-vote-C4-claude-1/test_vote_c4.py
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output:
    VOTE dispatched outcome: usable_update calls: 2 supp: field_observed
    VOTE dispatched checkpoint: {'profile_result': 'returned'}
    VOTE dispatched selection: {'status': 'not_started', 'ranked_count': 0, 'omissions': []}
    VOTE stopped outcome: usable_update calls: 1 supp: profile_supplementation_authorization_required
    VOTE stopped checkpoint: {'primary': {'phase': 'completed', 'selection': {'ranked': [1], 'omitted': [], 'policy_digest': '886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a'}}, 'supplementation_phase': 'select'}
    VOTE stopped selection: {'status': 'not_started', 'ranked_count': 0, 'omissions': []}
    2 passed
- Both terminal kinds (dispatched profile and a stop, here the authorization stop rather than the hunter's source_support_unavailable) give a finished task with a ranked observation and a task read of `not_started`, `ranked_count: 0`. In the dispatched case the selection is erased from the run checkpoint entirely. The AC8 task read is wrong and the omissions (including end-of-run omissions from `close_selection`) are invisible for every supplemented task with a policy. MAJOR: a contract-visible result is wrong on a supported configuration; no evidence is lost.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C4 / claude-2

# Vote C4 / claude-2

Vote: REAL
Severity: MAJOR

Evidence:
- Requirement: AC8 "Run checkpoint. It holds `selection: {policy_digest, ranked, omitted}`"; the task read gives `not_started` only for "no checkpoint `selection` (queued, waiting before its first collect, or skipped by discovery history)" [S11-G6]. A finished run with a ranked record is none of these.
- Code: `ProfileSupplementation.collect` (src/smi_tasks/supplementation/__init__.py:143-147) wraps the primary checkpoint as `{'primary': ..., 'supplementation_phase': 'select'}`, and the dispatched profile batch replaces it with the profile collector's checkpoint. `run_selection` (src/smi_ingestion/support/reader.py) and `close_selection` (src/smi_ingestion/evidence.py:309) read only a top-level `checkpoint->'selection'`, so `_selection` (src/smi_tasks/store.py:468) returns `not_started`.
- Reachable: `[offline.supplementation]` and `[offline.selection]` are both loaded by src/smi_review/configuration/settings.py:321-326 into one `OfflineRoute`. That is a real operator configuration, not synthetic input.
- Own probe: OUT/scratch-vote-C4-claude-2/test_vote_c4.py (live keyword task, pinned policy, approved `profile_supplement`, authorized; reads the task again with `tasks.read`). I also ran a control with no supplement.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Output:
  ```
  VOTE supplemented outcome: usable_update field_observed
  VOTE supplemented checkpoint: {'profile_result': 'returned'}
  VOTE supplemented fresh read selection: {'status': 'not_started', 'policy': {...}, 'capability': {...}, 'ranked_count': 0, 'omissions': []}
  VOTE control outcome: usable_update
  VOTE control checkpoint: {'phase': 'completed', 'selection': {'ranked': [1], 'omitted': [], 'policy_digest': '886bad7d...'}}
  VOTE control fresh read selection: {'status': 'recorded', ..., 'ranked_count': 1, 'omissions': []}
  2 passed, 1 warning in 2.91s
  ```
- The supplemented run loses the saved selection basis completely: the checkpoint has no `selection`, and the read reports `not_started` for a run that finished and ranked a record. On the stop paths the selection survives, but only nested under `primary`, which the read and `close_selection` do not see. (I did not reproduce the stop path myself; for that variant I rely on the hunter's PROBE2B output.)
- Severity is MAJOR, not BLOCKER: AC8 gives the wrong result on a reachable input that the spec covers (a supplemented live task with a policy). It is not a general AC failure, because tasks without a supplement record their selection correctly.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C5 / claude-1

# Vote C5 (voter claude-1)

Vote: REAL
Severity: MINOR

Evidence:
- `selection.py:92` `rank_inputs` calls `item.published_at.astimezone(UTC)` with no guard. `parse_time` (`adapters/local.py:14`) accepts any
  `datetime.fromisoformat` value with a zone, so `0001-01-01T05:00:00+14:00` parses, and the UTC conversion falls below year 1.
- The collectors catch only `(EvidenceError, ValueError, TypeError, AttributeError)` at parse time, which is before the conversion. `runner.py:226`
  catches `(EvidenceError, OSError, ValueError, KeyError, TypeError)`. `OverflowError` is an `ArithmeticError`, not a `ValueError`, so it escapes.
- Contract S11-G21 / R89: an unassessable candidate records the inputs that are present. The no-policy path ends normally on the same input, so the
  policy path is a regression that this change introduced.
- Own probe: `OUT/scratch-vote-C5-claude-1/probe.py`, run with
  `dbtest_lock.sh --managed review -- uv run --locked python <probe>` (run review-20261130135657-78723). Literal output:
    live candidate Candidate(source_position=1, matched=False, published_at=datetime.datetime(1, 1, 1, 5, 0, tzinfo=datetime.timezone(datetime.timedelta(seconds=50400))), engagement=3)
    live rank_inputs -> RAISED OverflowError date value out of range | is ValueError: False
    offline no-policy [['matched'], ['unassessable'], 'complete']
    offline policy [['matched'], 'RAISED OverflowError: date value out of range']
- The live path (`tiktok_keyword/__init__.py` `_candidate` -> `_ranked_coverage` -> `rank_inputs`) runs on the provider `create_time` when
  `description` is not a string. The offline path runs on a corpus record that has no caption. Both are documented input paths, so the input is
  real, not synthetic as REVIEW.md defines it.
- I did not rerun the worker/DB part myself. For the non-terminal task status (`ingesting`/`collecting`, outcome None), I rely on the hunter's
  `test_p1_worker.py` / `test_p2_live.py`. The escape through `runner.py:226` follows from the exception tuple above.
- Severity: the input is reachable but rare (a year-1 or year-9999 timestamp with an extreme offset). R29/R30 cover hostile metrics, not
  timestamps, so the contract does not explicitly cover this input. That matches REVIEW.md MINOR ("wrong result on a rare reachable input"),
  not MAJOR. The effect is still serious: the task never reaches a terminal state and is retried.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 / claude-2

## C5 vote (voter claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- `selection.py:92` `rank_inputs` calls `item.published_at.astimezone(UTC)`. `parse_time` (`adapters/local.py:14`) accepts any aware
  ISO 8601 value, and both collectors (`keyword_fixture._inputs` and `tiktok_keyword._candidate`) catch only ValueError/TypeError/EvidenceError
  at parse time, so a year-1 or year-9999 time reaches `astimezone`, which raises OverflowError. OverflowError is not a ValueError, and
  `runner.py:226` catches only `(EvidenceError, OSError, ValueError, KeyError, TypeError)`. So the exception leaves the collection loop.
- Contract R29/R30 and S11-G21 say a candidate with bad rank inputs records what is present, gets no collector exception, and is ordered after
  the known candidates. Without a policy, the same input ends as `unassessable` and the run completes. So behaviour differs only on the policy path.
- Own probe (different offsets from the hunter's; even modest offsets trigger it at the calendar edges):
  cmd: dbtest_lock.sh --managed review -- uv run --locked python OUT/scratch-vote-C5-claude-2/probe.py
  ```
  parse ok 0001-01-01T05:00:00+06:00 -> 0001-01-01 05:00:00+06:00
   rank_inputs RAISED OverflowError date value out of range
  parse ok 9999-12-31T22:00:00-03:00 -> 9999-12-31 22:00:00-03:00
   rank_inputs RAISED OverflowError date value out of range
  no policy -> [['matched'], ['unassessable'], 'complete']
  policy -> [['matched'], 'RAISED OverflowError: date value out of range']
  OverflowError subclass of ValueError: False
  ```
- I did not rerun the worker/PostgreSQL probe. The non-terminal task follows from reading the code: the runner's except tuple does not
  include OverflowError. For the stuck-task state I rely on the hunter's worker and live-route output.
- Severity: the input is real, not synthetic. It comes in through untrusted provider `create_time` on the live route or an operator corpus
  through `[offline].manifest`. But a publication time at year 1 or year 9999 is a rare value, so on the REVIEW.md scale this is
  "wrong result on a rare reachable input" (MINOR). The impact is worse than a wrong value (the task never finishes and the paid snapshot
  is already downloaded). That would argue for MAJOR if the review lead weighs impact over how rare the input is.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 / claude-1

# C6 vote (voter claude-1)

Vote: PRODUCT DECISION
Severity (if real): MINOR

Evidence:
- Own probe OUT/scratch-vote-C6-claude-1/test_vote_c6.py (submit_campaign, fixture-json, then OfflineTaskWorker.run_one), run with
  dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output (run review-20261130135432-62088, 1 passed):
    VOTE-C6 route = fixture-json | has capability = False | queued selection = {"status": "legacy_unrecorded"}
    VOTE-C6 after run outcome = usable_update | selection = {"status": "legacy_unrecorded"}
  So the behaviour is reachable as claimed: a task admitted now reads legacy_unrecorded (store.py:452-453, `'capability' not in scope`).
- Why not plainly REAL: the contract itself forces this result and gives no alternative.
  - AC9 "New tasks": the pin is required only for "Each discovery task (route offline-keyword-json or brightdata-tiktok-keyword)".
  - AC9 "Supplied-reference tasks": "A fixture-json task's scope is byte-identical to the installed serialization" (so it can never hold a pin).
  - AC8 task read: legacy_unrecorded is "for a task without a capability pin (admitted before S11)"; the selection status is a "closed set" of five
    (contract line 28), and none of the other four fits an unpinned non-discovery task (source_response_order and not_started both carry `capability`).
  - Against that, S11-G6 says "'legacy unrecorded' is only for tasks admitted before S11", and docs/tasks.md:239 says "a task admitted before the capability pin existed".
  The contract's parenthetical assumes every unpinned task is pre-S11, which is false for fixture-json; no requirement says what a
  fixture-json task's selection should be.
- Reading A: legacy_unrecorded means "no capability pin" (the operative condition in AC8, and docs/data-model.md:1507). Code is correct;
  only docs/tasks.md:239 needs to say "a task without a capability pin (admitted before S11, or a supplied-reference task)". Doc-only MINOR.
- Reading B: per S11-G6, legacy_unrecorded must mean pre-S11 only. Then a fixture-json task needs a different answer (omit `selection`
  for non-discovery routes, or a new status), which changes the contract's closed set or the AC8 read shape: an owner decision.
- docs/source-integrations.md:40 is scoped to "A discovery task with a selection policy" and does not by itself drift.
- Impact is a label on a non-discovery task's read; no data, digest, ordering or admission behaviour differs. MINOR at most.

{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C6 / claude-2

# Vote C6 (voter claude-2)

Vote: PRODUCT DECISION
Severity (if real): MINOR

Evidence:
- Own probe (OUT/scratch-vote-C6-claude-2/test_vote_c6.py; tests/test_tasks.py setup_task + submit, then OfflineTaskWorker.run_one), run via
  dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s ... test_vote_c6.py (run review-20261130135906-85528):
    VOTE-C6 route = fixture-json has capability = False status = queued selection = {"status": "legacy_unrecorded"}
    VOTE-C6 after run outcome = usable_update selection = {"status": "legacy_unrecorded"}
    1 passed
- Code: src/smi_tasks/store.py:452-453 returns legacy_unrecorded for any scope without `capability`.
- Behaviour reproduces and is reachable (every post-S11 fixture-json task). But the requirements conflict:
  - S11-G6 (constraints:14): "'legacy unrecorded' is only for tasks admitted before S11." docs/tasks.md:239 agrees.
  - Contract AC9: fixture-json scope "byte-identical to the installed serialization" (so never pinned); pins are
    defined only for discovery routes. AC8 closed set: `source_response_order` requires `"capability": <pin>`, so
    no closed-set status fits an unpinned post-S11 task except legacy_unrecorded. AC8's operative clause is
    "for a task without a capability pin", with "(admitted before S11)" as a gloss; docs/data-model.md:1507 states
    the operative rule ("A row without `capability` is read as `legacy_unrecorded`").
- Reading A: G6 binds; a supplied-reference task needs a different projection (new status, or no `selection`,
  or an unpinned source_response_order), which changes the closed set the contract fixes -> owner decision.
- Reading B: selection statuses describe discovery tasks only; legacy_unrecorded means "no pin", and the fix is
  doc-only (tasks.md:239, source-integrations.md:40 and G6 wording add "or a supplied-reference task").
- Either way it is a read-projection label on a non-discovery route with no digest, dispatch or data effect: MINOR.

{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C7 / claude-1

# C7 vote (voter claude-1)

Vote: REAL
Severity: MINOR (doc drift only; no runtime behaviour wrong; the product code and docs/tasks.md match the contract)

Evidence (own reproduction: git grep / git show at product head 5781c1e; pure doc claim):
- Contract AC8 (S11-contract.md:159) [S11-HG1]: "The task read takes every omission reason from the checkpoint." S11-constraints.md:33 (S11-HG1): "The run checkpoint stores every omission with its reason, including run limit and run failed".
- `git grep -n "derives limit\|derived from its ending" 5781c1e -- src docs`:
    src/smi_tasks/AGENTS.md:36: ... The task read projects `selection` (`recorded`, `not_started`, `source_response_order`, `legacy_unrecorded`, `unreadable`) and derives limit or failure omissions only for finished tasks. ...
    src/smi_tasks/store.py:450:        """Project the pinned selection basis; omissions behind a finished run are derived from its ending."""
- Current code `src/smi_tasks/store.py` `_selection` (lines ~472-475): omissions are built only from `saved['omitted']`
  (`for position, reason in saved['omitted']`), with no use of `row['outcome']`, `saved['collected']` or the remaining ranks.
- `git show 70329b6 -- src/smi_tasks/store.py | grep -n "remaining\|omissions +="`:
    51:-        remaining = saved['ranked'][saved['collected']:]
    52:-        if row['outcome'] is not None and remaining:
    55:-            omissions += [{'source_position': position, 'reason': reason} for position in remaining]
  i.e. the derivation was removed by gate fix 1; `git show 70329b6 --stat` does not touch src/smi_tasks/AGENTS.md, so the
  owner instruction and docstring were not updated in the same change.
- docs/tasks.md:236 already says "`recorded`: ... `omissions` from the run checkpoint" (correct), so only the AGENTS.md
  (protected owner file, CLAUDE.md symlink pair) sentence and the `_selection` docstring are stale.
Impact: a future agent following AGENTS.md:36 could reintroduce read-time derivation, contradicting HG1. Reachable as text
in the tree; no user-visible wrong output from these lines, hence MINOR.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 / claude-2

# C7 vote (voter claude-2)

Vote: REAL
Severity: MINOR (doc drift only; two stale sentences in an owner AGENTS.md and a private docstring; no runtime behaviour differs)

Evidence (own static reproduction at review head f8bd834 / product head 5781c1e):
- Requirement: S11-contract.md:159 "The task read takes every omission reason from the checkpoint." S11-constraints.md S11-HG1: "The run checkpoint stores every omission with its reason ... a failing run writes its checkpoint at the end."
- `sed -n 36p src/smi_tasks/AGENTS.md` -> "... The task read projects `selection` (...) and derives limit or failure omissions only for finished tasks."
- `sed -n 450p src/smi_tasks/store.py` -> `"""Project the pinned selection basis; omissions behind a finished run are derived from its ending."""`
- `sed -n 472-475p src/smi_tasks/store.py`: omissions are built only from `saved['omitted']`; no use of `row['outcome']`, `collected` or `remaining`.
- `git show 70329b6 -- src/smi_tasks/store.py | grep '^[-+].*\(remaining\|omissions\)'` ->
    -        remaining = saved['ranked'][saved['collected']:]
    -        if row['outcome'] is not None and remaining:
    -            omissions += [{'source_position': position, 'reason': reason} for position in remaining]
  i.e. gate fix 1 removed the read-time derivation, but the text was not updated.
- Not pre-existing: `git show 8ca1200:src/smi_tasks/AGENTS.md | grep -c "derives limit or failure omissions"` -> 0; `git log -S"derives limit or failure omissions" 8ca1200..5781c1e -- src/smi_tasks/AGENTS.md` -> 705948b docs(S11): owner instructions ...
- CLAUDE.md requires keeping AGENTS.md and docstrings accurate as code changes; both now describe behaviour the code no longer has and contradict contract line 159. A future agent following AGENTS.md could reintroduce the derivation.
- No probe run needed (pure doc claim; git grep/sed evidence is valid per the brief). I did not rely on the hunter's C2/C3 outputs.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 / claude-1

# Vote C8 (voter claude-1)

Vote: REAL
Severity: MINOR

Evidence:
- AC7 (contract): with a pinned selection policy the discovery collector orders candidates (recency bucket, engagement, source position) before it emits the first record. AC13: docs/tasks.md must state the installed behaviour of AC1-AC12. R42 qualified only docs/tasks.md:193; R43's grep pattern `source order` does not match "response order of the source" / "order of the source response", so these lines were missed.
- At review head the copy is unconditional:
  - src/smi_review/proposal_views.py:30 form: "Synthetic source response order; market coverage remains unknown."
  - src/smi_review/proposal_views.py:65 detail: "...select the pinned synthetic response in source response order."
  - docs/tasks.md:180 "Results follow the response order of the source, ..." (docs/tasks.md:193 two paragraphs later correctly says this applies only without a policy, so the doc contradicts itself.)
  - docs/user-guide.md:599 "The results follow the order of the source response, ..."
- Own probe (route with [offline.selection] policy pinned, standard fixture, max_records=3):
  OUT/scratch-VOTE: OUT/scratch-vote-C8-claude-1/test_vote_c8.py, run via
  dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output:
    C8 route.selection pinned = True
    C8 form contains "Synthetic source response order" = True
    C8 detail contains "in source response order" = True ; mentions selection policy = False
    C8 emitted source positions = [2, 1, 8] priority = selection_policy
    1 passed, 1 warning in 2.07s
- So the approval page tells the human the route selects in source response order while the approved task actually emits positions 2, 1, 8 under priority=selection_policy. Reachable with any operator config that has [offline.selection]. Wording-only drift with no data or authority effect, so MINOR.

{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 / claude-2

# Vote C8 (voter claude-2)

vote: REAL
severity: MINOR

Evidence:
- proposal_views.py is unchanged in 8ca1200..5781c1e (git diff --stat shows only docs/tasks.md among the four files). So the copy at :30 and :65 still says "source response order" for every offline discovery proposal, including ones whose saved scope pins a selection policy.
- Contract AC7/R2: with a pinned policy the order is R2,R1,R8,R3,R4,R7, which is not source order. Constraint S11-Q2: source order applies only "with no policy configured". R42 qualifies tasks.md:193 the same way. R43 asks for one update per stale source-order statement in docs/. tasks.md:180 and user-guide.md:599 are paraphrases ("response order of the source" / "order of the source response"), so a literal grep does not find them, but they make the same unqualified claim.
- Probe: OUT/scratch-vote-C8-claude-2/test_vote_c8.py (my own). It saves a proposal through setup(standard()) with [offline.selection], renders detail()/supplied_form(), then runs the task.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s ... test_vote_c8.py
  Output:
    C8 route policy configured = True
    C8 proposal scope selection_policy = {"method": "bounded-recency-engagement-v1", ... "unknown_disposition": "after_known"}
    C8 detail text = Bounded offline keyword discovery · literal-caption-subject-time-v1. All query terms, any exact subject and the half-open publication-time window select the pinned synthetic response in source response order. ...
    C8 form has "Synthetic source response order" = True
    C8 executed selection status = recorded ranked_count = 6
    1 passed
- docs: sed -n 180p docs/tasks.md -> "Results follow the response order of the source, with one selected record for each simulated page and request." sed -n 599p docs/user-guide.md -> "... The results follow the order of the source response, ...". Neither sentence is qualified for the policy case.
- Severity: the approval screen gives the planner a wrong ordering claim just before admission (spec User outcome). The fault is reachable on the real configured path. It is wrong copy and docs only, with no data or authority effect, so MINOR.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 / claude-1

# C9 vote (voter claude-1)

Vote: REAL
Severity: MINOR (doc drift; no behaviour impact)

Evidence (own reproduction, read-only greps at the tree HEAD; product head 5781c1e):
- `sed -n 556,563p docs/tasks.md` prints:
  "... Each save records an immutable `route_authority` together with the document. The authority contains these items:
   - the adapter and route version / - the exact manifest path and hash / - the hard limits for requests, pages, records and bytes
   - the provider and schema / - the optional freshness and processing policy"
  `git grep -n -E "capability pin|selection policy" docs/tasks.md` has no hit in lines 550-579 (exit 1 on the filter).
- Implementation: `src/smi_tasks/contracts.py` `discovery_authority()` returns `{route, route_version, manifest_hash, manifest_path, limits, **discovery_configuration(manifest)}`, and `discovery_configuration` adds `capability` (always, for the keyword routes) and `selection_policy` (when configured). So the live route authority now holds the pin and the policy as well.
- Requirement: S11-contract AC9 "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority"; R79 "Authority includes `capability` and `selection_policy`". AC13 requires docs/tasks.md to state the capability pin and the legacy schedule rule.
- Same file, line 250 (added by S11): "A live schedule activation records the pin and the policy in its route authority." The enumerated list at 556-563, which reads as exhaustive ("contains these items"), was not updated, so the file contradicts itself. The diff 8ca1200..5781c1e of docs/tasks.md does not touch that section.
- Line 566 ("denies a changed ... limits or policy"): "policy" is generic. Whether it is false for an added selection policy depends on C1's behaviour claim. I do not count it independently here.
- docs/roadmap.md:58 ("Selection by recency, engagement ... and trend" under "beyond installed bounds"): weak. The row describes the broader acquisition destination. Trend is still not installed, and the installed ordering only works inside one bounded sample. The row can stay mostly accurate, but it does not show the installed partial step, while implementation-spec.md:42 does. This line alone would be at most a nit.
- Severity: only the documentation is stale. Line 250 of the same file states the behaviour correctly. MINOR.

{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 / claude-2

# C9 vote (claude-2)

Vote: REAL
Severity: MINOR (doc drift; the same file states the correct rule elsewhere)

Evidence (own reproduction, git grep / sed at review head 5781c1e):
- `sed -n 556,563p docs/tasks.md` ->
  "Each save records an immutable `route_authority` ... The authority contains these items:
   - the adapter and route version / - the exact manifest path and hash / - the hard limits for requests, pages, records and bytes
   - the provider and schema / - the optional freshness and processing policy"
  No item for the capability pin or the selection policy.
- Code: `src/smi_tasks/contracts.py` `discovery_authority()` returns `{route, route_version, manifest_hash, manifest_path, limits, **self.discovery_configuration(manifest)}`,
  and `discovery_configuration` adds `result['capability'] = capabilities.pin(adapter)` and, when configured, `result['selection_policy'] = self.selection.document()`.
  So a post-S11 live activation's authority holds both keys.
- Contract AC9: "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority."
- Same file contradicts the list: `docs/tasks.md:250` "A live schedule activation records the pin and the policy in its route authority."
  `docs/data-model.md:1508` "`keyword_schedule_configurations.route_authority` holds the same two keys ...".
- Contract AC13 requires docs/tasks.md to describe "the capability pin ... and the legacy schedule rule"; CLAUDE.md requires docs aligned with implementation.
  The enumerated list at :556 was not updated (`git diff 8ca1200..5781c1e -- docs/tasks.md` touches no line of that list).
- Roadmap (`sed -n 58p docs/roadmap.md`): "Broader verified discovery. Selection by recency, engagement ... and trend." under
  "beyond installed bounds". This part is weak: trend is still not installed (`trend_baseline` = `none`) and the row can be read as the
  broader target, so I do not count it as a separate defect; the tasks.md list omission alone makes the candidate REAL.
- Line 566 ("denies a changed ... policy") depends on C1; not evaluated here.
Impact: a reader of the enumerated list gets an incomplete authority; no runtime effect. MINOR.

{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C10 / claude-1

# Vote: C10 (voter claude-1)

Vote: REAL
Severity: MINOR

Evidence (own reproduction, git grep/sed at review head; docs/development.md and src unchanged between 5781c1e and HEAD):
- Requirement: S11-spec AC13 (spec line 217): "`docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples."
- Code accepts both: settings.py:237 top-level keys include 'sources'; settings.py:95 `table(value, ('capability_registry',), 'sources')`; settings.py:313 offline keys `('manifest', 'version', 'limits', 'supplementation', 'selection')`.
- Probe (from tree cwd):
  $ grep -n "^### TOML version 1\|^| Section\|^| \`offline\` \|^| \`runtime.maintenance\`" docs/development.md
  269:### TOML version 1
  328:| Section | Accepted keys and defaults |
  341:| `offline` | Optional `manifest`, `version = "offline-fixture-v1"`, `limits`, `supplementation`. When this section configures them, manifest commands can omit their repeated CLI flag |
  348:| `runtime.maintenance` | Required when `components` contains ...
  $ sed -n "328,348p" docs/development.md | grep -c "selection\|sources"
  0
- So the "TOML version 1" reference table ("Accepted keys and defaults") has no `sources` row and no `offline.selection` row, and the `offline` row enumerates its accepted keys without `selection`, which is now inaccurate against settings.py:313.
- Mitigation (why MINOR, not MAJOR): the examples half of AC13 is met. A TOML example and a prose paragraph for both tables exist at docs/development.md ~245-265 (readiness section, before the TOML reference), with links to tasks.md#bounded-selection-policy. A reader can find the keys, but the authoritative key reference contradicts the code. Pure doc drift; no runtime behaviour affected.

{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C10 / claude-2

# C10 vote (claude-2)

Vote: REAL
Severity: MINOR

Evidence (own reproduction, tree HEAD f8bd834; docs/development.md identical to product head 5781c1e95c98):
- Contract AC13 (S11-contract.md:217): "`docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples."
- Code accepts both: src/smi_review/configuration/settings.py:313
  `offline = table(doc.get('offline', {}), ('manifest', 'version', 'limits', 'supplementation', 'selection'), 'offline')`
- Probe: `sed -n 329,348p docs/development.md | grep -n "selection\|sources"; echo rc=$?`
  Output: `rc=1`  (no row in the "TOML version 1" reference table mentions either key)
- Probe: `grep -n '^| `offline` ' docs/development.md`
  Output: `341:| `offline` | Optional `manifest`, `version = "offline-fixture-v1"`, `limits`, `supplementation`. When this section configures them, manifest commands can omit their repeated CLI flag |`
  The row enumerates the accepted `offline` keys and omits `selection`, so the reference now misstates the accepted keys; there is no `sources` row at all.
- The "examples" half of AC13 is met: lines ~245-265 hold a TOML example and a paragraph for both tables (in the readiness section, before "### TOML version 1"). So the gap is limited to the reference table.

Severity reasoning: REVIEW.md MINOR = "doc drift that misstates behaviour". No runtime effect; the information exists elsewhere in the same file. Not MAJOR.

{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C11 / claude-1

# Vote C11 (voter claude-1)

Vote: REAL
Severity: MINOR (doc drift; reproduces only on synthetic SQL-tamper input, so MINOR at most per REVIEW.md)

Evidence:
- `docs/data-model.md` (section "Source capability and selection persistence") lists `discovery_history.retrieval_context` holding `selection_policy` and `capability`, then states: "Reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception." No mention of KL1/S11-HG3 or any exception.
- `src/smi_tasks/discovery/history.py` `DiscoveryHistory.read` runs `SELECT * FROM discovery_history` on a plain connection with no `set_json_loads(tolerant_loads, ...)` (only store.py:483, worker.py:273, evidence.py:156 and recent/store.py install tolerant loaders), and `AcquisitionTasks.read` (store.py ~520) calls it outside its tolerant cursor.
- The contract's tamper rows R32-R35 cover scope, checkpoint, coverage and capability; none covers `retrieval_context`, and S11-HG3/KL1 names only stored coverage. So nothing accepts this case, and the doc sentence claims more than the code does.
- Own probe (OUT/scratch-vote-C11-claude-1/test_c11_vote.py): complete one standard-fixture task, confirm the key exists, `jsonb_set(retrieval_context,'{selection_policy}', '7'*4400)`, then `tasks.read(task_id, HUMAN)`.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output:
    VOTE has selection_policy key before tamper = True
    VOTE huge-number-4400: read raised ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 4400 di
    1 passed, 1 warning in 1.93s
- Fix direction (either one): give the history read the tolerant loader, or narrow the doc sentence and name the known limits (coverage KL1, retrieval_context).

{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C11 / claude-2

# C11 vote (voter claude-2)

Vote: REAL
Severity: MINOR (synthetic SQL tamper only; doc drift; policy validation rejects >4300-digit values at write, R24)

Evidence:
- docs/data-model.md:1513 (added in S11 commit ab298bb, inside the range) states: "Reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception." The list just above names `discovery_history.retrieval_context` (holds `selection_policy` and `capability`).
- src/smi_tasks/store.py:520 calls `DiscoveryHistory(self.db, self.workspace_id).read(task_id, actor)` without a connection, so src/smi_tasks/discovery/history.py:144 opens a fresh connection and runs `SELECT *` with the default psycopg JSON loader (no `set_json_loads(tolerant_loads, ...)`, which store.py:483 applies only to its own cursor).
- KL1/S11-HG3 records only `source_observations.coverage` via `IngestedEvidence.read`; it does not cover `retrieval_context`, and the doc sentence does not state any limit.
- Own probe (OUT/scratch-vote-C11-claude-2/test_vote_c11.py): complete one standard-fixture task, `jsonb_set(retrieval_context,'{selection_policy}', '9'*N)`, then `tasks.read(task_id, HUMAN)`; N=4300 control vs N=5000.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output:
    VOTE digits=4300 key_present_before=True rows_updated=1
    VOTE digits=4300: read returned; selection=recorded
    VOTE digits=5000 key_present_before=True rows_updated=1
    VOTE digits=5000: read raised ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 di
    2 passed, 1 warning in 2.90s
- So the doc's "not an exception" claim is false for a store it names; the task read raises. Fix is either the tolerant loader on the history read or a doc line naming the limit.

{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C12 / claude-1

# Vote C12 (voter claude-1)

Vote: REAL
Severity: MINOR (synthetic input: needs a hand-edited `acquisition_tasks.scope` row; pre-existing gap that S11 widens)

Evidence:
- Requirement: `src/smi_tasks/AGENTS.md:34` "`lineage.TASK_FAILURE_CODES` is the public set of installed task failure codes; add a new failure code there in the same change." The contract calls it "the installed `task_configuration_changed`" (S11-G16, R32/R35/R84/R91), and docs/tasks.md maps only "Arbitrary collector failure codes" to `unclassified_failure`. REVIEW.md lists "A code list ... that one module emits and another does not know" as a finding.
- Code: `src/smi_tasks/lineage/__init__.py:19-27` has no `task_configuration_changed`; `:112` maps any other code to `unclassified_failure`. Emitters: `src/smi_tasks/worker.py:279` (new in S11, `_refuse_before_dispatch` for a non-object scope / non-string route) and `:314` (digest check; at baseline `worker.py:257`).
- Own probe (different tampers from the hunter's): OUT/scratch-vote-C12-claude-1/test_vote_c12.py, (a) `scope.capability.entry_digest = "ABC"` -> digest path; (b) `scope = '[]'::jsonb` -> new S11 emitter.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider OUT/scratch-vote-C12-claude-1/test_vote_c12.py
  Literal output:
    VOTE digest: task read failure = {'phase': 'collection', 'code': 'task_configuration_changed'}
    VOTE digest: lineage failure = {'phase': 'collection', 'code': 'unclassified_failure'}
    VOTE non-object: task read failure = {'phase': 'collection', 'code': 'task_configuration_changed'}
    VOTE non-object: lineage failure = {'phase': 'collection', 'code': 'unclassified_failure'}
    VOTE in TASK_FAILURE_CODES = False | in STORED_REASONS = False
    2 passed, 1 warning in 1.77s
- Severity reasoning: both paths need a tampered stored row (no documented caller path produces it), so MINOR at most per REVIEW.md. The task read and lineage disagree for an installed, contract-specified worker code.

{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C12 / claude-2

# C12 vote (claude-2)

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper of the stored scope; pre-existing at baseline, but S11 adds the emitter worker.py:279 and specifies the code as an outcome in R32/R35/R84/R91)

Evidence:
- src/smi_tasks/lineage/__init__.py:19-27 `TASK_FAILURE_CODES` has no `task_configuration_changed`; :112 maps any code not in the set to `unclassified_failure`.
- Emitters at the review head: src/smi_tasks/worker.py:279 (`_refuse_before_dispatch(..., 'task_configuration_changed')`) and :314 (`raise EvidenceError('task_configuration_changed')`).
- Requirement: src/smi_tasks/AGENTS.md:34 "`lineage.TASK_FAILURE_CODES` is the public set of installed task failure codes; add a new failure code there in the same change." Contract R35/R84/R91 call it "the installed `task_configuration_changed`" (contract line 188). docs/tasks.md maps only "Arbitrary collector failure codes" to `unclassified_failure`.
- Own probe (different tamper from the hunter: `scope.capability.entry_digest = "ABC"`), OUT/scratch-vote-C12-claude-2/test_vote_c12.py:
  dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider .../scratch-vote-C12-claude-2/test_vote_c12.py
  Output:
    VOTE task.failure = {'phase': 'collection', 'code': 'task_configuration_changed'}
    VOTE lineage.failure = {'phase': 'collection', 'code': 'unclassified_failure'}
    VOTE in TASK_FAILURE_CODES = False
    1 passed, 1 warning in 1.43s
- The task read and the lineage read disagree about an installed, specified failure code. Reachable only through a hand-edited stored scope (or a legacy row whose digest fails), so MINOR at most under REVIEW.md 4.3.

{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C13 / claude-1

# Vote: C13 (voter claude-1)

Vote: NOT REAL
Severity (if real): MINOR

Evidence:
- Contract R47 (S11-contract.md:272) scopes the rule to "`OfflineRoute.capability()` method value and registry entry":
  "the method value comes from one map in the registry module (`capabilities.TASK_METHODS`) ... a test compares all three manifest adapters". S11-HG5 says the same ("R47: the method comes from one map in the registry module").
- Met at the review head: `src/smi_tasks/contracts.py:83` returns `'method': capabilities.TASK_METHODS[route]` (baseline 8ca1200 line 70 had the inline ternary of literals; that is the copy R47 removed).
  `tests/test_source_capabilities.py:271-291` parametrizes fixture-json, offline-keyword-json and brightdata-tiktok-keyword and asserts `result['method'] == capabilities.TASK_METHODS[route]`. That is the "test compares all three manifest adapters".
- The copies the hunter cites are not `capability()` values. They are the `coverage.discovery.method` written by the adapters, and the review-page HTML text. No contract row names them as copies that need agreement:
  R48 (C5.5, line 273) lists the copies that need agreement tests (`SOURCE_CONTRACTS` adapters, polling ROUTE/bounds, `tiktok_keyword.ROUTE`, `keyword_fixture.ROUTE`, SupplementationPolicy, `bright_data._MAX_*`). It does not list METHOD or coverage method literals.
- The literals are not new in the range (pre-existing):
  `git diff 8ca1200 5781c1e -- src/smi_ingestion/adapters/keyword_fixture.py src/smi_ingestion/adapters/tiktok_keyword/__init__.py | grep caption`
  -> ` METHOD = 'literal-caption-subject-time-v1'` (context line, unchanged)
  -> `-  'method': 'brightdata-keyword-caption-time-v1', 'subject_basis': ...` / `+  'method': 'brightdata-keyword-caption-time-v1', 'subject_basis': ...,` (line reflowed only)
- No behavior differs: the hunter agrees all values are equal today. Existing tests also pin the coverage values literally (`tests/test_keyword_discovery.py:74`, `tests/test_live_discovery.py:240`).
- Conclusion: the cited requirement does not say what the claim says. R47 is about the `capability()` value, and that value has one source and a three-adapter test. Asking that the adapter coverage literals also read TASK_METHODS is a refactoring or test-hardening wish (REVIEW.md "Not a finding"). own_repro=true (git grep/diff evidence above).

{"candidate":"C13","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C13 / claude-2

# C13 vote (claude-2)

Vote: NOT REAL
Severity (if real): MINOR

Evidence:
- R47 (contract line 272) has a narrow subject: "`OfflineRoute.capability()` method value and registry entry | One source: the method value comes from
  one map in the registry module (`capabilities.TASK_METHODS`) ... a test compares all three manifest adapters". S11-HG5 says the same.
  It does not cover the ingestion `coverage.discovery.method` field or the proposal HTML text.
- At head, `capability()` reads only from the map: `src/smi_tasks/contracts.py:83`
  `'method': capabilities.TASK_METHODS[route]`. `tests/test_source_capabilities.py:271-291` checks all three adapters
  (fixture-json, offline-keyword-json, brightdata-tiktok-keyword) against the literals and against `TASK_METHODS[route]`. So R47 is met as written.
- The other copies existed before the range, and the change did not add any:
  $ git grep -n "brightdata-keyword-caption-time-v1\|literal-caption-subject-time-v1" 8ca1200f -- src
  8ca1200f...:src/smi_ingestion/adapters/keyword_fixture.py:18:METHOD = 'literal-caption-subject-time-v1'
  8ca1200f...:src/smi_ingestion/adapters/tiktok_keyword/__init__.py:195:   'method': 'brightdata-keyword-caption-time-v1', ...
  8ca1200f...:src/smi_review/proposal_views.py:63 / :65  (HTML copies)
  8ca1200f...:src/smi_tasks/contracts.py:70   (inline literals in capability(); the range moved this copy into TASK_METHODS)
  The range replaced one inline copy with the registry map. The count did not go up. The coverage and HTML copies are unchanged baseline code.
- Some agreement tests exist already: tests/test_keyword_discovery.py:74 pins the offline coverage method literal,
  test_live_discovery.py:240 pins the live label in the review detail, and test_source_capabilities.py:274-275 pins the same literals in capability().
  If a copy changed, one of these tests would fail. The suite has no direct TASK_METHODS==keyword_fixture.METHOD row, but the catalog item
  C5.5 is a hunting heuristic. It is not a spec requirement. R47 does not ask for the coverage writers to read the map.
- Conclusion: the cited requirement does not say what the candidate claims. The remaining copies are earlier code and the range did not add them.
  At most this is a test-gap or refactor suggestion that is out of S11 scope.
Reproduction: git grep only (static claim). own_repro=true.

{"candidate":"C13","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C14 / claude-1

# C14 vote (claude-1)

Vote: REAL
Severity: MINOR

Evidence:
- Contract R24 (C3.3, AC6): "`recency_bucket_days` of 4,301 digits; `true`; `1.0`; `-1`; `0`; `"1"` -> `invalid_selection_policy` for each". No entry-point qualifier; AC6 is "Operator configuration", whose operator path is `PilotConfig.load` of a TOML file.
- Contract line 320 hands only C3.1, C3.2 and C3.8 to the installed `tomllib` loader; C3.3 (large integers) is not handed off, and S11-decided.md records no known limitation for it (KL1 is only about stored coverage).
- `src/smi_review/configuration/settings.py:228-231`: `tomllib.loads` raises ValueError (int str limit) -> `ConfigurationError('configuration_unreadable')`, before `from_document` sees `[offline.selection]`.
- `tests/test_selection_policy.py:63-70` asserts `configuration_unreadable` for the TOML file case, so the test pins the opposite of R24 for the load path; only `from_document` (line 49-53, Python int 10**4300) gives `invalid_selection_policy`.
- Own probe: OUT/scratch-vote-C14-claude-1/probe.py (writes a full pilot.toml with all seven keys, calls PilotConfig.load).
  Command: dbtest_lock.sh --managed review -- uv run --locked python <probe>  (run review-20261130135804-83043)
  Output:
    4300 digits -> invalid_selection_policy offline.selection
    4301 digits -> configuration_unreadable configuration
    true -> invalid_selection_policy offline.selection
    1.0 -> invalid_selection_policy offline.selection
    0 -> invalid_selection_policy offline.selection
    "1" -> invalid_selection_policy offline.selection
    7 -> loaded
- Why MINOR: it still fails closed before any owner is constructed; only the error code and prerequisite differ, and the input (a 4,301-digit number in an operator file) is synthetic. Mitigating context: S09 R21 accepted `configuration_unreadable` for a 5,000-digit TOML integer, so a contract amendment (state that the 4,301-digit row applies to `from_document`, the file path keeps the reader error) is an acceptable resolution instead of a code change.

{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C14 / claude-2

# C14 vote (claude-2)

Vote: PRODUCT DECISION
Severity (if real): MINOR (rare operator input; fails closed either way)

Evidence:
- Own probe: OUT/scratch-vote-C14-claude-2/probe.py, run review-20261130135640-77100:
  `dbtest_lock.sh --managed review -- uv run --locked python .../probe.py`
  ```
  file 4301 digits -> configuration_unreadable configuration
  file 4300 digits -> invalid_selection_policy offline.selection
  file true / 1.0 / -1 / 0 / "1" -> invalid_selection_policy offline.selection
  file review.port 4301 -> configuration_unreadable configuration
  document 4301 -> invalid_selection_policy offline.selection
  ```
- The behaviour is as the hunter says: `PilotConfig.load` maps the tomllib ValueError to
  `configuration_unreadable` (settings.py:228-231, unchanged from baseline lines 191/197) before
  `from_document` runs. `from_document` gives `invalid_selection_policy` (also covered by
  tests/test_selection_policy.py r5_r24 param `4301-digits`). tests:63-70 deliberately pins the file path.
- Why it is not settled: R24 (contract:249) and AC6 "Selection table" (contract:132-135) name no
  entry point. AC6 "Registry key" (contract:128) names both `PilotConfig.load` and `from_document`
  explicitly; the selection bullet does not. Contract:320 defers C3.1/C3.2/C3.8 (not C3.3) to tomllib.
  Precedent S09-contract R21 (C3.3) chose `configuration_unreadable` for a 5000-digit config integer
  through the file loader; S11's contract neither adopts nor rejects that precedent.
- Reading A: R24 is a validator row; it holds at `from_document`; the file path keeps the installed
  reader error for every integer key (same as `review.port`), so the test is correct.
- Reading B: R24 binds `PilotConfig.load` too, so the loader must report `invalid_selection_policy`
  for this key, and tests:63-70 asserts the wrong code.
- Either way the file is refused and no owner is constructed; only the error code differs.

{"candidate":"C14","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C15 / claude-1

# C15 vote (claude-1)
Vote: REAL
Severity: MINOR (test-gap; synthetic, no wrong registry value found; tests do not supply the evidence AC2 asks for)

Evidence (own reproduction, git grep / sed at review head, tree cwd):
- AC2 (contract l.66): "For each route in this table, one real collector and mapper run with simulated HTTP or files produces a receipt"; l.84 "For x-recent-search the comparison is made on its capture after promotion through monitoring-x"; l.90 "an input with one item more than the limit gives the installed refusal or truncation of that route".
- $ git grep -n -e "polling" -e "Collector(" -- tests/test_source_capability_receipts.py | grep -i -e x_ -e recent -e monitor
  (no output, exit 1)  -> no X collector or promotion run; tests/test_source_capability_receipts.py:272-285 calls RecentXMapper().normalize(None, payload) on a hand-built payload. The x-recent-search limit keys (max_requests, max_records, max_request_bytes, max_response_bytes) and monitoring-x max_records_per_run are never compared with a receipt (only constant equality in test_source_capabilities.py:230-262, R48).
- $ git grep -n "+ 1" -- tests/test_source_capability_receipts.py
  tests/test_source_capability_receipts.py:141: ... range(entry['limits']['max_corpus_records'] + 1) ...
  -> the only limit+1 input in the AC2 file is offline-keyword-json. snapshot-json is mapper-only (:262-269, normalize_record), no max_snapshot_bytes check.
- AC11 (l.201) lists tiktok:public among the four namespaces; tests/test_source_namespaces.py batches() builds offline-keyword, brightdata keyword, web and oEmbed only; `git grep -c "tiktok:public" -- tests/test_source_namespaces.py` returns no match.

Qualifications (do not change the vote, narrow the scope):
- Contract test-data row R66 itself lists oEmbed/web/BD-keyword/offline-keyword (no tiktok:public), so the AC11 namespace gap is an AC-vs-R66 inconsistency the test follows.
- Profile-only BD: the receipt compare() (:44-70) asserts every entity namespace of the profile+posts batches is within {tiktok:public}, so the profile batch alone is effectively covered. Minimal oEmbed: :236 asserts a full oEmbed result writes no entity or field, so a URL-only one is covered by implication. These two sub-claims are weak.
- Pre-existing tests (tests/test_bright_data.py:374,391,413; tests/test_tiktok_oembed.py:79,188) exercise some caps, but not against registry values in the AC2 receipt form.
Core claim holds: the x-recent-search/monitoring-x receipt is not a real collector run, and limit+1 inputs are missing for most AC2 routes. No behaviour is shown wrong, so MINOR.

{"candidate":"C15","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C15 / claude-2

# Vote C15 (voter claude-2)
vote: REAL
severity: MINOR

Evidence (own reproduction with git grep at HEAD f8bd834 / product head 5781c1e; pure test-gap claim):
- Contract AC2: "For each route in this table, one real collector and mapper run with simulated HTTP or files produces a receipt" and "an input with one item more than the limit gives the installed refusal or truncation of that route". AC11: "A minimal URL-only oEmbed result creates no entity, field or account."
$ git grep -n -e "Collector\|collect(" -- tests/test_source_capability_receipts.py | grep -i -e recent -e "x_" -e monitoring
(no output)   -> x-recent-search / monitoring-x only via RecentXMapper().normalize(None, payload) (receipts.py:272-285); no collector receipt, no max_requests/max_records/max_request_bytes check
$ git grep -n -e "+ 1\b" -e "+ 1)" -e "+ 1]" -- 'tests/test_source_*.py' tests/test_selection_policy.py
tests/test_selection_policy.py:215: items = [Candidate(index + 1, ...   (unrelated)
tests/test_source_capability_receipts.py:141: ... range(entry['limits']['max_corpus_records'] + 1)
  -> limit + 1 input exists only for offline-keyword-json; the other routes assert "<= limit" on the happy path only (receipts.py:90,170,205,223,238-239,258-259)
$ git grep -n "max_snapshot_bytes\|MAX_SNAPSHOT_BYTES" -- 'tests/test_source_*.py'
tests/test_source_capabilities.py:37 / :259 (registry constant equality only; snapshot-json receipt is mapper-only normalize_record, receipts.py:262)
$ git grep -n -i "url-only\|url_only\|profile_only\|profile-only\|minimal" -- 'tests/test_source_*.py' tests/test_selection_policy.py
(no output)   -> the only oEmbed test payloads carry author_name/author_url/title/html (receipts.py:226, namespaces.py), not a minimal URL-only result
$ git grep -n "tiktok:public\|BrightDataTikTokMapper" -- tests/test_source_namespaces.py
(no output)

Qualifications (do not change the vote, lower confidence on two sub-claims):
- tiktok:public namespace: AC11 text names four namespaces, but the contract test row R66 lists only oEmbed/web/BD keyword/offline-keyword and expects 3 content rows; the test matches R66. This sub-claim is a contract-internal inconsistency, not a clear gap.
- Profile-only Bright Data -> tiktok:public entities is exercised by pre-existing tests/test_bright_data.py:138-147 (not in the S11 range), though "only in tiktok:public" is not asserted there.
- The core gap holds: AC2's per-route collector receipt (x-recent-search) and limit + 1 inputs (all routes except offline-keyword-json) are untested, and the minimal URL-only oEmbed case is untested. No wrong product behaviour is shown, so MINOR.

{"candidate":"C15","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C16 / claude-1

# C16 vote (claude-1)
vote: REAL
severity: MINOR (synthetic input: pre-1970 fractional-second or year-9999 microsecond publication times, only from a hand-written offline-keyword-json fixture plus a task scope that covers those dates; no tree file or documented caller produces them)

evidence:
- Requirement: contract C2 (line 138) and docs/tasks.md: sort key `floor(published_at_epoch_seconds / (recency_bucket_days x 86400))`; contract line 153 / AC8: `rank_inputs.recency_bucket` records that bucket (also for unassessable records, G21).
- Code: src/smi_ingestion/adapters/selection.py:67 `int(published_at.timestamp()) // (days * 86400)`. `int()` truncates toward zero, and the float timestamp loses microseconds at year 9999. `bucket()` feeds both `_known_key` (rank) and `rank_inputs`.
- Reachability: keyword_fixture.parse_time (datetime.fromisoformat) accepts any aware ISO time; a record is `matched` when start <= published < end of the task scope; unassessable records still get `recency_bucket` recorded.
- Own probe: OUT/scratch-vote-C16-claude-1/probe.py (calls selection.bucket/rank/rank_inputs; exact = integer-microsecond floor).
  cmd: dbtest_lock.sh --managed review -- uv run --locked python <OUT>/scratch-vote-C16-claude-1/probe.py
  output (run review-20261130135632-76207):
    1969-12-31T23:59:59.500000Z code 0 exact -1
    1969-12-31T00:00:00Z code -1 exact -1
    1969-12-30T23:59:59.000001Z code -1 exact -2
    9999-12-31T23:59:59.999999Z code 2932897 exact 2932896
    2026-10-30T10:00:00Z code 20756 exact 20756
    rank 9999: [1, 2] exact buckets 2932896 2932896
    rank_inputs unassessable: 0
  The year-9999 pair (pos 1 views 5 at 23:59:59.999999, pos 2 views 900 at 00:00:00, same exact bucket) ranks [1, 2]; the contract order is [2, 1] (higher views first). For pre-1970 the recorded bucket is 0 instead of -1, which also changes order when a 1969-12-31T23:59:59.5 record has higher views than a 1970-01-01T00:00:00 record.
- Realistic times (2026, whole or fractional seconds after 1970, before year 9999 microsecond limits) give the exact bucket, so pilot routes are unaffected. Severity stays MINOR per REVIEW.md (synthetic input).

{"candidate":"C16","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C16 / claude-2

# C16 vote (voter claude-2)
Vote: REAL
Severity: MINOR (synthetic input: no tree file or documented caller path gives a pre-1970 or year-9999 publication time)

Evidence:
- Requirement: contract line 138 and docs/tasks.md (selection order): bucket is `floor(published_at epoch seconds / (recency_bucket_days x 86400))`; contract line 153 / AC8: `rank_inputs.recency_bucket` records that bucket.
- Code: src/smi_ingestion/adapters/selection.py:67 `int(published_at.timestamp()) // (days * 86400)`. `int()` truncates toward zero (wrong for negative fractional timestamps), and the float timestamp rounds 9999-12-31T23:59:59.999999 up to the next second.
- Reachability: keyword_fixture.py:108 and tiktok_keyword/__init__.py:187 parse publication times with local.parse_time (datetime.fromisoformat), which accepts both inputs; a record is "known" only if inside the scope window, so an operator scope that covers 1969 or 9999 is needed. Synthetic.
- Own probe: OUT/scratch-vote-C16-claude-2/probe.py (exact floor computed in integer microseconds), run via
  dbtest_lock.sh --managed review -- uv run --locked python <probe>  (run review-20261130135617-74279, code 0):
  1969-12-31T23:59:59.500000Z code 0 exact -1
  1969-12-31T00:00:00Z code -1 exact -1
  9999-12-31T23:59:59.999999Z code 2932897 exact 2932896
  2026-10-30T23:59:59.999999Z code 20756 exact 20756
  2026-10-30T10:00:00Z code 20756 exact 20756
  rank_inputs a: 0          (a = 1969-12-31T23:59:59.5Z; floor gives -1)
- So the recorded `recency_bucket` differs from the specified floor for these inputs, and the sort key uses the same value,
  so two known candidates across the boundary (e.g. 1969-12-31T23:59:59.5Z high engagement vs 1970-01-01T00:00:00.1Z low
  engagement) share bucket 0 in code but are buckets -1 / 0 under floor, which reverses their order. (My own pair in the probe
  had the higher engagement on the later item, so its order did not change; the bucket mismatch alone shows the deviation.)
- Realistic times (2026, with microseconds) give the correct bucket. Fix: integer floor from the timedelta, e.g. `(published_at - EPOCH) // timedelta(days=days)`.

{"candidate":"C16","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C17 / claude-1

# C17 vote (claude-1)

Vote: REAL
Severity: MINOR (reproduces only on synthetic input: a pre-1970 publication time or a view count above 10**18)

Evidence:
- Writer: `src/smi_ingestion/adapters/selection.py` `count()` accepts any non-negative int and `bucket()` is
  `int(ts) // (days*86400)`, which is negative for a pre-1970 time; `rank_inputs()` records both as-is.
  Contract "Known candidate" = parseable time + non-negative non-boolean int metric (no upper bound, no epoch floor).
- Reader: `src/smi_ingestion/support/reader.py:455` keeps `recency_bucket` only for `0 <= b <= 10**9`;
  `:458` keeps `engagement` only for `0 <= value <= 10**18`. Otherwise null, `unknowns` unchanged.
- AC8 types: `recency_bucket: int | null`, `engagement: {"metric","value": int} | null`; S11-GATE-P4 nulls a member
  only when it "cannot be decoded or read". These values decode fine and are what the collector wrote, so the read
  disagrees with the recorded basis (null while `unknowns: []`).
- Own probe (writer `rank_inputs` -> per-member JSON text -> reader `_decoded`/`_rank_projection`):
  OUT/scratch-vote-C17-claude-1/probe.py, run via
  dbtest_lock.sh --managed review -- uv run --locked python <probe> (run review-20261130135849-85059):
    written: {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': -214, 'engagement': {'metric': 'synthetic.views.v1', 'value': 5}, ..., 'unknowns': []}
    read   : {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': None, 'engagement': {'metric': 'synthetic.views.v1', 'value': 5}, ..., 'unknowns': []}
    written: {'published_at': '2026-10-30T00:00:00+00:00', 'recency_bucket': 20756, 'engagement': {'metric': 'synthetic.views.v1', 'value': 10000000000000000000}, ..., 'unknowns': []}
    read   : {'published_at': '2026-10-30T00:00:00+00:00', 'recency_bucket': 20756, 'engagement': None, ..., 'unknowns': []}
    (control: 2026 time, views 7 -> read equals written)
- Not a DB round trip (the per-member `::text` read is mimicked with json.dumps); the hunter's p4_bucket.py covers the
  stored path. Real TikTok data cannot predate 1970 or exceed 10**18 views, so MINOR.

{"candidate":"C17","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C17 / claude-2

# C17 vote (voter claude-2)

Vote: REAL
Severity: MINOR (input is synthetic: no tree file or documented path yields a pre-1970 publication time or a metric above 10**18; an operator corpus could hold such a value, so it is rare-reachable at most)

Evidence:
- Writer: `src/smi_ingestion/adapters/selection.py:60-66` `count` accepts any int >= 0; `bucket` = `int(ts) // (days*86400)`, negative before 1970. `rank_inputs` (:89-97) records them with `unknowns` only for missing inputs.
- Reader: `src/smi_ingestion/support/reader.py:454-458` keeps `recency_bucket` only when `0 <= b <= 10**9` and `engagement.value` only when `0 <= v <= 10**18`, else null; `unknowns` is copied from storage unchanged.
- Contract AC8: `recency_bucket: int | null`, `engagement: {"metric", "value": int} | null`; reader nulls a member only when it "cannot be decoded or read" [S11-GATE-P4]. These values decode fine as plain JSON ints, so the read misreports the recorded basis and stays inconsistent with `unknowns: []`.
- Own probe (OUT/scratch-vote-C17-claude-2/probe.py: collector `rank_inputs` -> json.dumps -> reader `_decoded` -> `_rank_projection`), run via
  `dbtest_lock.sh --managed review -- uv run --locked python .../probe.py` (run review-20261130135742-81650), literal output:
  1969-12-31T12:00:00Z 7 | written bucket -1 eng 7 unk [] | read bucket None eng 7 unk []
  1960-01-01T00:00:00Z 7 | written bucket -3653 eng 7 unk [] | read bucket None eng 7 unk []
  2026-10-30T10:00:00Z 1000000000000000001 | written bucket 20756 eng 1000000000000000001 unk [] | read bucket 20756 eng None unk []
  2026-10-30T10:00:00Z 1000000000000000000 | written bucket 20756 eng 1000000000000000000 unk [] | read bucket 20756 eng 1000000000000000000 unk []
- Last row is a control: at the bound the value is kept. Ordering is unaffected (the read is presentation only), so no AC fails outright.

{"candidate":"C17","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C18 / claude-1

# Vote: C18 (voter claude-1)

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper of keyword_schedule_configurations.route_authority; no shipped file produces a scalar)

Evidence:
- src/smi_tasks/store.py (submit_scheduled, live branch): `recorded = context['route_authority']`; the
  `isinstance(recorded, dict)` guard covers only the legacy pop; the dict comprehension then evaluates
  `key in recorded` first for every configuration key, so a non-container scalar raises TypeError.
- src/smi_tasks/schedules/__init__.py tick: `except EvidenceError` only, so TypeError escapes the tick
  transaction; the pending occurrence insert is rolled back and nothing is recorded.
- Baseline 8ca1200 compared `authority != context['route_authority']` and raised EvidenceError
  (live_schedule_route_configuration_changed) for any JSON value, so this is a regression from S11.
- Contract C3.7 tamper rows (R32-R35) require "nothing raises" for stored-value tampers; this column is not
  listed in them, but the same rule and the baseline refusal settle the expected outcome.
- Own probe: OUT/scratch-vote-C18-claude-1/test_vote_c18.py (live_owner + configure live=True, then
  UPDATE keyword_schedule_configurations SET route_authority=<value>::jsonb; owner.tick(WORKER); count occurrences)
  Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
  Literal output:
    VOTE value=0 outcome=EXC TypeError: argument of type 'int' is not iterable occurrences_rows=0
    VOTE value=false outcome=EXC TypeError: argument of type 'bool' is not iterable occurrences_rows=0
    VOTE value=7 outcome=EXC TypeError: argument of type 'int' is not iterable occurrences_rows=0
    VOTE value="s" outcome=[('refused', 'live_schedule_route_configuration_changed')] occurrences_rows=1
    4 passed, 1 warning in 2.54s
- Reachable only through a tampered row, so MINOR at most per REVIEW.md.

{"candidate":"C18","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C18 / claude-2

# C18 vote (claude-2)

Vote: REAL
Severity: MINOR (synthetic input: only an SQL tamper of keyword_schedule_configurations.route_authority produces a JSON scalar; no file or documented caller path writes one)

Evidence:
- At the review head, `src/smi_tasks/store.py` submit_scheduled does `recorded = context['route_authority']`. The `isinstance(recorded, dict)` guard covers only the legacy branch. The authority dict comprehension then runs `key in recorded`, which raises TypeError for int/bool/float.
- `ScheduledDiscovery.tick` (`src/smi_tasks/schedules/__init__.py`) catches only `EvidenceError`. The TypeError leaves the tick, so the transaction rolls back: no occurrence and no `last_tick_at` update.
- Baseline 8ca1200 compared `authority != context['route_authority']` directly, which refused any JSON value with `live_schedule_route_configuration_changed`. This is a regression introduced in the range.
- Contract AC10 "Scheduled ticks": a recorded authority that differs from the current authority "is refused with the installed `live_schedule_route_configuration_changed`". The C3.7 tamper rows (R32-R35) all say "nothing raises". route_authority is not one of the listed tamper columns, so the input is outside the enumerated catalog.

Own probe: OUT/scratch-vote-C18-claude-2/test_v_c18.py (live_owner + configure(live=True), then `UPDATE keyword_schedule_configurations SET route_authority=<value>::jsonb`, then owner.tick(WORKER); occurrence count and last_tick_at read afterwards)
Command: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>
Literal output:
  VOTE 7 -> RAISED TypeError: argument of type 'int' is not iterable; occurrences=0; last_tick_advanced=False
  VOTE false -> RAISED TypeError: argument of type 'bool' is not iterable; occurrences=0; last_tick_advanced=False
  VOTE 2.5 -> RAISED TypeError: argument of type 'float' is not iterable; occurrences=0; last_tick_advanced=False
  VOTE "s" -> [('refused', 'live_schedule_route_configuration_changed')]; occurrences=1; last_tick_advanced=True
  4 passed, 1 warning in 2.83s

{"candidate":"C18","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C15","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C15","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C16","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C16","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C18","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C18","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
