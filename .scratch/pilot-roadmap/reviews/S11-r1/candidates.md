# S11 review round 1: merged candidates

Review head f8bd8340073c5e7701cc446f16a07e4b51208f98 (product code 5781c1e95c98). Baseline 8ca1200f9ac2098316669ce05de2df552e58cfb8.
Sources: OUT/hunt-L1.md, OUT/hunt-L2.md, OUT/hunt-L3.md, OUT/hunt-L4.md. The probe scripts are in OUT/scratch-L1/ through OUT/scratch-L4/.
The PRE-EXISTING tag comes from `git show 8ca1200…:<path>`. No candidate is on the decided list (S11-decided.md KL1, KL2, guard result, run notes). Where a candidate is close to a decided point, its entry says what is new.
This file holds no votes.

| ID | Lens(es) | Tag | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | L1, L3 | behaviour-change / composition-order | MAJOR | REAL | no |
| C2 | L1 | spec-intent / test-gap | MAJOR | REAL | no |
| C3 | L4 | registry-drift (omission emitter) | MINOR | REAL | no |
| C4 | L3 | composition-order | MAJOR | REAL | no |
| C5 | L2 | hostile-input | MAJOR | REAL | no |
| C6 | L1, L3 | spec-intent / doc-drift | MINOR | REAL | no |
| C7 | L1, L4 | doc-drift (AGENTS.md) | MINOR | REAL | no |
| C8 | L1, L3 | doc-drift / behaviour-change (source-order copy) | MINOR | REAL | no (the text is at the baseline, but S11 makes it false) |
| C9 | L3 | doc-drift (live authority list, roadmap) | MINOR | REAL | no |
| C10 | L4 | doc-drift (configuration reference) | MINOR | REAL | no |
| C11 | L4 | doc-drift (tolerant read claim) | MINOR | SYNTHETIC | no (new doc claim; the history read loader is at the baseline) |
| C12 | L4 | registry-drift (failure code) | MINOR | SYNTHETIC (+ legacy rows) | YES |
| C13 | L4 | registry-drift (method label copies) | MINOR | REAL | no |
| C14 | L1 | test-gap / spec-intent (R24 via TOML) | MINOR | REAL (rare) | no |
| C15 | L1 | test-gap (AC2 receipts, AC11 namespaces) | MINOR | SYNTHETIC (evidence gap) | no |
| C16 | L2 | hostile-input (bucket arithmetic) | MINOR | SYNTHETIC | no |
| C17 | L2 | hostile-input (rank-inputs read range) | MINOR | SYNTHETIC | no |
| C18 | L2 | hostile-input (scalar stored authority) | MINOR | SYNTHETIC | no |

Count: 18 candidates. Proposed severity: 4 MAJOR, 14 MINOR, 0 BLOCKER. PRE-EXISTING: 1 (C12).

---

## C1: a selection policy added after a post-S11 live activation runs scheduled live tasks with no new activation
- Lens: L1 (S11-RK-L1-1), L3 (S11-RK-L3-1). Tag: behaviour-change / composition-order. Proposed severity: MAJOR. Input: REAL. PRE-EXISTING: no (`selection_policy` does not exist at the baseline).
- file:line: `src/smi_tasks/store.py:231-235`. The tick builds the current authority with `if key in recorded or key not in ('capability', 'selection_policy')`. `store.py:247` (`scope.update(configuration)`) still writes the policy into the scope. `src/smi_tasks/worker.py:320-324`: the worker rebuild copies `selection_policy` only `if key in scope and key in recorded`.
- Expected:
  - AC9: "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority."
  - AC10: "A scheduled live tick whose recorded authority differs from the current authority (AC9 legacy rule included) is refused with the installed `live_schedule_route_configuration_changed`."
  - Spec §Data migration: "new versions require new approval/activation as material".
  - S11-G9 and S11-G10: only a pre-S11 authority is exempt.
  - docs/tasks.md:566: "It denies a changed route version, hash, path, limits or policy".
  - The removal direction is refused (R79b, `tests/test_source_selection_live.py:244`).
- Actual: the operator activates live with no `[offline.selection]`, then adds the table. The next tick is admitted, the task scope pins a policy that the recorded authority does not hold, and the worker ranks under it.
- Reproduction (L3, `OUT/scratch-L3/test_probe_l3.py::test_probe1_policy_added_after_post_s11_live_activation`):
  ```
  PROBE1 recorded authority keys: ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version']
  PROBE1 occurrence: {'status': 'submitted', 'reason': None, 'task_id': '6ad5eb48-c69a-4ad0-948c-11d761c1b123'}
  PROBE1 task scope selection_policy: {'method': 'bounded-recency-engagement-v1', 'version': 'pilot-selection-1', ... 'recency_bucket_days': 1, 'unknown_disposition': 'after_known'}
  PROBE1 outcome: usable_update selection: {'status': 'recorded', 'policy': {... 'pilot-selection-1' ...}, ..., 'ranked_count': 1, 'omissions': []}
  PROBE1 observation priority/rank: selection_policy 1
  E       AssertionError: assert None == 'live_schedule_route_configuration_changed'
  ```
  Control: `test_probe1_control_discovery_policy_added_after_activation` gives `PROBE1-CONTROL occurrence: {'status': 'refused', 'reason': 'live_schedule_route_configuration_changed', 'task_id': None}`.
  Reproduction (L1, `OUT/scratch-L1/test_probe_l1.py::test_p4_policy_added_after_post_s11_live_activation_without_policy`, run review-20261130134642-53237):
  ```
  P4 recorded authority keys = ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version']
  P4 tick occurrence = {"task_id": "f7df8534-3405-4424-b218-48dfe0895fd9", "reason": null, "status": "submitted"}
  P4 task scope has selection_policy = True ; recorded authority has selection_policy = False
  P4 outcome = usable_update priority = selection_policy selection status = recorded
  ```
- All instances: the tick comparison at `store.py:229-235` and the worker rebuild at `worker.py:320-326`. The docs say the opposite (docs/tasks.md:250, `src/smi_tasks/schedules/AGENTS.md:13`). No test covers a policy added after a post-S11 activation.

## C2: when the top-ranked candidate fails the run at the first collect, the run checkpoint gets no selection, and the failed task reads `not_started` with no omissions
- Lens: L1 (S11-RK-L1-2). Tag: spec-intent / test-gap. Proposed severity: MAJOR. Input: REAL (a documented `[offline.limits].max_bytes`; the record that ranks first is larger than the remaining byte bound). PRE-EXISTING: no.
- file:line:
  - `src/smi_ingestion/adapters/keyword_fixture.py:125-139`: the ranking and the checkpoint `selection` exist only in the returned `CollectedBatch`. `byte_limit_reached` is raised at `:138` before any checkpoint holds them.
  - `src/smi_ingestion/evidence.py:311-318`: `close_selection` finds no selection and returns.
  - `src/smi_tasks/store.py:468-469`: the read gives `not_started`.
- Expected:
  - AC7: "Non-matching records are omitted with `outside_query_scope` ... When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`."
  - AC8 / S11-HG1: the run checkpoint stores every omission with its reason, and a failing run writes its checkpoint at the end.
  - S11-G6: `not_started` means "queued, waiting before its first collect, or skipped".
- Actual: a terminal failed task reads `status: not_started`, `ranked_count: 0`, `omissions: []`.
- Reproduction (`OUT/scratch-L1/test_probe_l1.py::test_p2_first_ranked_record_over_byte_limit` and control, run review-20261130134504-50538):
  ```
  P2 outcome = failure failure = {"phase": "collection", "code": "byte_limit_reached"} status = failed
  P2 run checkpoint = {"index": 0} run status = partial
  P2 task selection = {"status": "not_started", "policy": {...pilot-selection-1...}, "capability": {...}, "ranked_count": 0, "omissions": []}
  P2c failure = {"phase": "collection", "code": "byte_limit_reached"} selection status = recorded ranked_count = 6 omissions = [{"source_position": 5, "reason": "outside_query_scope"}, {"source_position": 6, "reason": "outside_query_scope"}, {"source_position": 1, "reason": "not_collected_run_failed"}, {"source_position": 8, "reason": "not_collected_run_failed"}, {"source_position": 3, "reason": "not_collected_run_failed"}, {"source_position": 4, "reason": "not_collected_run_failed"}, {"source_position": 7, "reason": "not_collected_run_failed"}]
  ```
- All instances: `keyword_fixture.py:138` is the only post-ranking raise in the first collect. The tests put the oversized record at rank 2 only (`tests/test_source_selection_tasks.py:246`, `tests/test_source_selection_gatefix.py:42`).

## C3: `not_collected_run_failed` is not written when the worker, not the runner, fails the run (resume after the manifest changes)
- Lens: L4 (S11-RK-L4-1). Tag: registry-drift (an omission emitter misses a failure path) / doc-drift. Proposed severity: MINOR. Input: REAL (interruption, then an operator edit or removal of the manifest, then a resume). PRE-EXISTING: no.
- file:line: `src/smi_tasks/worker.py:386-391` calls `close_selection` only after `runner.resume` returns. Failures that the worker raises itself go to `worker.py:481-483` (`_finish(..., outcome='failure')`) with no `close_selection`: `input_changed` (`worker.py:369`), the `OSError` → `offline_input_unavailable` (`worker.py:366`) and `unsupported_task_route` (`worker.py:372`).
- Expected: AC7, AC8 / S11-HG1 (as in C2). docs/tasks.md:232: "`not_collected_run_failed` (a ranked candidate after a run that failed)". docs/source-integrations.md:40: "records one omission reason for each sample record that it does not collect".
- Actual: the task fails with `input_changed` after 2 of 6 ranked candidates are collected. The checkpoint and the read list only the two `outside_query_scope` omissions. Ranked positions 8, 3, 4 and 7 have no omission. The run stays `running`.
- Reproduction (`OUT/scratch-L4/test_l4_probe.py::test_probe_resume_failure_outside_runner_omissions`: interrupt after the second evidence commit as in `tests/test_source_selection_tasks.py::test_r83`, append a space to the manifest, then call `run_one`):
  ```
  PROBE resume: outcome = failure failure = {'phase': 'collection', 'code': 'input_changed'}
  PROBE resume: checkpoint selection = {'ranked': [2, 1, 8, 3, 4, 7], 'omitted': [[5, 'outside_query_scope'], [6, 'outside_query_scope']], 'policy_digest': '886bad7d...'} run status = running
  PROBE resume: task read selection = {'status': 'recorded', ..., 'ranked_count': 6, 'omissions': [{'source_position': 5, 'reason': 'outside_query_scope'}, {'source_position': 6, 'reason': 'outside_query_scope'}]}
  ```
- All instances: every terminal failure that reaches `worker.py:481` after the first collect with a pinned policy: `input_changed` (probed), `offline_input_unavailable`, `unsupported_task_route`, and any `EvidenceError` from the publication phases after a partial collection. The tests cover only failures that the runner reports (R85, R86, R90).

## C4: on a live task with an approved `profile_supplement` and a selection policy, the run checkpoint loses `selection`, and the task read gives `not_started`
- Lens: L3 (S11-RK-L3-2). Tag: composition-order. Proposed severity: MAJOR. Input: REAL (a live keyword task with `[offline.supplementation]`, `[offline.selection]` and an approved `profile_supplement`). PRE-EXISTING: no.
- file:line:
  - `src/smi_tasks/supplementation/__init__.py:143-147` wraps the primary checkpoint as `{'primary': <checkpoint>, 'supplementation_phase': 'select'}`.
  - The stop returns at `:150, :156, :165, :168, :171, :174, :179` return the wrapped checkpoint.
  - `:194-198` replaces it with `{'profile_result': ...}`.
  - `src/smi_ingestion/support/reader.py:142,152` (`run_selection`) and `src/smi_ingestion/evidence.py:309` (`close_selection`) read only a top-level `checkpoint.selection`.
  - `src/smi_tasks/store.py:468` then gives `not_started`.
- Expected: AC8: "Run checkpoint. It holds `selection: {policy_digest, ranked, omitted}`". `recorded` is the status after a recorded selection. `not_started` is for queued / before the first collect / skipped (S11-G6, docs/tasks.md:237). AC7/R87: an out-of-window live record is omitted with `outside_query_scope`, and the read shows it.
- Actual: after the profile call the checkpoint is `{'profile_result': 'returned'}`, and the read says `not_started`, `ranked_count: 0`, while the primary observation has `selection_rank: 1`. When supplementation stops, the selection is nested under `primary`, and the `outside_query_scope` omission is invisible.
- Reproduction (`OUT/scratch-L3/test_probe_l3.py`):
  ```
  PROBE2 outcome: usable_update supplementation reason: field_observed
  PROBE2 run checkpoint: {'profile_result': 'returned'}
  PROBE2 primary observation rank: 1
  PROBE2 task read selection: {'status': 'not_started', 'policy': {...}, 'capability': {...}, 'ranked_count': 0, 'omissions': []}
  E       AssertionError: assert 'not_started' == 'recorded'
  ```
  ```
  PROBE2B outcome: no_usable_update http calls: 1 supplementation reason: source_support_unavailable
  PROBE2B run checkpoint: {'primary': {'phase': 'completed', 'selection': {'ranked': [], 'omitted': [[1, 'outside_query_scope']], 'policy_digest': '886bad7d...'}}, 'supplementation_phase': 'select'}
  PROBE2B task read selection: {'status': 'not_started', ..., 'ranked_count': 0, 'omissions': []}
  ```
  Control `test_probe2_control_unsupplemented_live_task_selection` (no `profile_supplement`) gives `'status': 'recorded', ... 'ranked_count': 1`.
- All instances: every terminal exit of `ProfileSupplementation.collect` (8 stop returns plus the dispatched profile batch). `close_selection` (`evidence.py:309`) reads the same key. No S11 test runs a supplemented task with a selection policy.

## C5: a valid publication time with an extreme UTC offset makes the policy-ordered collectors raise `OverflowError`, and the task stays non-terminal
- Lens: L2 (S11-RK-L2-1). Tag: hostile-input (C3.3/C3.5). Proposed severity: MAJOR (the hunter states MINOR as the floor if voters find the value too rare). Input: REAL per the hunter (an untrusted provider `create_time` on the live route, or an operator corpus through `[offline].manifest`); the values are valid ISO 8601 with a real `+14:00` offset. PRE-EXISTING: no (`rank_inputs` is new).
- file:line: `src/smi_ingestion/adapters/selection.py:92` `published = item.published_at.astimezone(UTC)` in `rank_inputs`. Callers: `keyword_fixture.py:155` (via `_ranked_coverage`, :179) and `tiktok_keyword/__init__.py:204` (via `_ranked_coverage`, :220). `src/smi_ingestion/runner.py:226` catches only `(EvidenceError, OSError, ValueError, KeyError, TypeError)`, and `OverflowError` is not a `ValueError`.
- Expected: AC7/AC8 and S11-G21 (an unassessable candidate records the inputs present and is ordered after the known candidates). R29/R30: "no collector exception". Spec §Failure and recovery. Without a policy, the same input ends with the terminal `discovery_selection_unassessable`.
- Actual: `OverflowError` escapes `OfflineTaskWorker.run_one` on every retry. The task stays `ingesting` (offline) or `collecting`/`waiting` (live) with outcome None. On the live route the paid snapshot was already downloaded.
- Reproduction (`OUT/scratch-L2/p1_overflow.py`, collector, no DB):
  ```
  0001-01-01T00:00:00+14:00 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  0001-01-01T00:00:00+14:00 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  9999-12-31T23:59:59-14:00 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  9999-12-31T23:59:59-14:00 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  0001-01-01T00:00:00+23:59 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  0001-01-01T00:00:00+23:59 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  OverflowError is ValueError? False
  ```
  Reproduction (`OUT/scratch-L2/test_p1_worker.py`, worker + PostgreSQL, offline, standard fixture plus `record('r9', '0001-01-01T00:00:00+14:00', 7, caption=None)`, `max_records=100`):
  ```
  without run 1 -> completed partial_update discovery_selection_unassessable
  without run 2 -> completed partial_update discovery_selection_unassessable
  with run 1 -> RAISED OverflowError date value out of range | task status ingesting outcome None selection recorded
  with run 2 -> RAISED OverflowError date value out of range | task status ingesting outcome None selection recorded
  ```
  Reproduction (`OUT/scratch-L2/test_p2_live.py`, live route, simulated HTTP, `post(description=None, create_time='0001-01-01T00:00:00+14:00')`):
  ```
  without run 1 -> failed failure discovery_selection_unassessable http requests 1
  without run 2 -> failed failure discovery_selection_unassessable http requests 1
  with run 1 -> RAISED OverflowError date value out of range | status collecting outcome None http requests 1
  with run 2 -> waiting None None http requests 1
  ```
- All instances: `rank_inputs` (`selection.py:92`) through both collectors. With a proposal window at the edge of the calendar, a `matched` known candidate reaches the same line.
- Decided list: not KL1. KL1 is about a >4300-digit number at read time; this is a write-time exception on a valid timestamp.

## C6: a supplied-reference (`fixture-json`) task admitted after S11 reads `legacy_unrecorded`
- Lens: L1 (S11-RK-L1-3), L3 (S11-RK-L3-3). Tag: spec-intent / doc-drift. Proposed severity: MINOR. Input: REAL (any post-S11 `fixture-json` task through `submit_campaign` or `submit_approved` of a windowless proposal). PRE-EXISTING: no.
- file:line: `src/smi_tasks/store.py:452-453`: a scope with no `capability` reads `{"status": "legacy_unrecorded"}`. AC9 keeps `fixture-json` scopes byte-identical, so they never have a pin.
- Expected: S11-G6: "'legacy unrecorded' is only for tasks admitted before S11". AC8: "(admitted before S11)". docs/tasks.md:239: "`legacy_unrecorded`: a task admitted before the capability pin existed".
- Actual: a new task reads `legacy_unrecorded` while queued and after it finishes. docs/data-model.md:1507 ("A row without `capability` is read as `legacy_unrecorded`") matches the code, so the two docs disagree. The hunters note that the contract defines the status as "no pin" and also keeps fixture-json unpinned, so the fix may need an owner decision.
- Reproduction (L1, `OUT/scratch-L1/test_probe_l1.py::test_p1_fixture_json_task_admitted_now_reads_legacy`):
  ```
  P1 queued fixture-json selection = {"status": "legacy_unrecorded"} scope keys = ['brief_id', 'brief_version', 'campaign_id', 'manifest_hash', 'purpose', 'references', 'route', 'route_version']
  P1 done fixture-json outcome = usable_update selection = {"status": "legacy_unrecorded"}
  ```
  (L3, `test_probe3_post_s11_fixture_json_task_selection`): `PROBE3 route: fixture-json selection: {'status': 'legacy_unrecorded'}` / `PROBE3 after run: usable_update {'status': 'legacy_unrecorded'}`.
- All instances: every post-S11 `fixture-json` task on both admission paths, plus docs/tasks.md:239 and docs/source-integrations.md:40.

## C7: `src/smi_tasks/AGENTS.md` and the `_selection` docstring describe omission derivation at read time that the code no longer does
- Lens: L1 (S11-RK-L1-5), L4 (S11-RK-L4-2). Tag: doc-drift (AGENTS.md, protected file). Proposed severity: MINOR. Input: REAL (text in the tree). PRE-EXISTING: no.
- file:line: `src/smi_tasks/AGENTS.md:36`: "The task read projects `selection` (...) and derives limit or failure omissions only for finished tasks." `src/smi_tasks/store.py:450` docstring: "omissions behind a finished run are derived from its ending".
- Expected: AC8 / S11-HG1: "The task read takes every omission reason from the checkpoint." Gate fix 1 (`70329b6`) removed the derivation.
- Actual: `store.py:472-475` copies `saved['omitted']` only. A finished failed task with no checkpoint omissions shows none (see C2 and C3).
- Reproduction: `git show 70329b6 -- src/smi_tasks/store.py` shows the removed lines (`remaining = saved['ranked'][saved['collected']:]` … `omissions += [...]`). The C2 output (P2) and the C3 output show finished failed tasks with no derived omissions.
- All instances: these two.

## C8: user-facing copy and docs still say "source response order" when a selection policy is pinned
- Lens: L1 (S11-RK-L1-4), L3 (S11-RK-L3-4 items 1-2). Tag: doc-drift / behaviour-change. Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no. The text is the same at the baseline (`git show 8ca1200:src/smi_review/proposal_views.py` lines 30 and 65; base docs/tasks.md:180; base docs/user-guide.md:599), but at the baseline it was true. S11 makes it false.
- file:line:
  - `src/smi_review/proposal_views.py:30` (form): "Synthetic source response order".
  - `src/smi_review/proposal_views.py:65` (proposal detail / approval page): "...select the pinned synthetic response in source response order".
  - `docs/tasks.md:180`: "Results follow the response order of the source, with one selected record for each simulated page and request."
  - `docs/user-guide.md:599`: "The results follow the order of the source response, with one simulated record for each page and request."
- Expected: AC7: with a pinned policy the collector orders the candidates first (R2: `[2, 1, 8, 3, 4, 7]`). AC13 / R42: source order is the order when no policy is set. docs/tasks.md:193 was qualified that way. Spec §User outcome: planners can tell what the route does before work is admitted.
- Actual: the approval screen and the docs give source response order without a condition.
- Reproduction (`OUT/scratch-L1/test_probe_l1.py::test_p3_proposal_detail_text_with_policy`):
  ```
  P3 scope has selection_policy = True
  P3 detail says source response order = True
  P3 form says Synthetic source response order = True
  ```
  ```
  $ git grep -n "response order of the source\|order of the source response" -- docs
  docs/tasks.md:180:Results follow the response order of the source, ...
  docs/user-guide.md:599:... The results follow the order of the source response, ...
  ```
- All instances: the four lines above.

## C9: docs list the live-authority contents without the capability pin and the selection policy; the roadmap still lists recency and engagement selection as beyond installed bounds
- Lens: L3 (S11-RK-L3-4 items 3-4). Tag: doc-drift (stale prose). Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (the base text was correct before S11 added the keys and shipped the selection).
- file:line:
  - `docs/tasks.md:556-563`: "The authority contains these items:" lists adapter/version, manifest path/hash, limits, provider/schema and freshness/processing policy. It does not list the capability pin or the selection policy.
  - `docs/tasks.md:566`: "It denies a changed ... policy" (false for an added selection policy, see C1).
  - `docs/roadmap.md:58` (weaker): "Selection by recency, engagement ... and trend" is still under capability extensions beyond installed bounds.
- Expected: AC9 (a post-S11 activation records the pin and the policy; `contracts.py:48-53`). docs/tasks.md:250 and data-model.md:1508 state the new keys. S11 updated `docs/implementation-spec.md:42` in the same class.
- Actual: the enumerated list contradicts docs/tasks.md:250 in the same file. The roadmap does not show that recency and engagement ordering inside one bounded sample is installed.
- Reproduction: `sed -n 556,566p docs/tasks.md` (no capability / selection_policy item); `sed -n 58p docs/roadmap.md`.
- All instances: the three lines above.

## C10: the `docs/development.md` configuration reference table omits `[sources]` and `[offline.selection]`
- Lens: L4 (S11-RK-L4-3). Tag: doc-drift (AC13). Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (the keys are new; the base row is `| \`offline\` | Optional \`manifest\`, ..., \`limits\`, \`supplementation\`.` at line 321).
- file:line: `docs/development.md:341` (the `offline` row of the "TOML version 1" reference table, lines 328-348). The table has no `sources` row and no `offline.selection` row.
- Expected: AC13: "`docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples". The code accepts them (`src/smi_review/configuration/settings.py:358` `('manifest', 'version', 'limits', 'supplementation', 'selection')`; top-level `sources` at `settings.py:338`, `_registry` at `:91-99`).
- Actual: only a separate example and paragraph in the readiness section (`docs/development.md:245-265`).
- Reproduction: `sed -n 329,348p docs/development.md | grep -n "selection\|sources"; echo rc=$?` prints only `rc=1`. `grep -n "^| \`offline\` " docs/development.md` prints line 341.
- All instances: the `offline` row, and the missing `sources` and `offline.selection` rows.

## C11: `docs/data-model.md` says the S11 stored JSON reads never raise; the discovery-history `retrieval_context` read raises on a huge number
- Lens: L4 (S11-RK-L4-4). Tag: doc-drift. Proposed severity: MINOR. Input: SYNTHETIC (an SQL tamper). PRE-EXISTING: no. The doc sentence is new in S11. The `DiscoveryHistory.read` `SELECT *` default loader is at the baseline, and S11 adds `selection_policy` into `retrieval_context`.
- New evidence relative to KL1 / S11-HG3: KL1 names `coverage`. This candidate is the doc line, which states the opposite and does not mention KL1, plus a second store (`discovery_history.retrieval_context`) that KL1 does not name.
- file:line: `docs/data-model.md:1513`: "Reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception." It follows a list that names `discovery_history.retrieval_context`. Code: `src/smi_tasks/discovery/history.py:144` (default psycopg JSON loader), called by `src/smi_tasks/store.py:520`.
- Expected: the docs state the implemented behaviour and the known limit (CLAUDE.md docs alignment).
- Actual: a 5,000-digit integer in `retrieval_context.selection_policy` makes `AcquisitionTasks.read` raise `ValueError`.
- Reproduction (`OUT/scratch-L4/test_l4_probe.py::test_probe_history_retrieval_context_huge_number`): complete one standard-fixture task, then `UPDATE discovery_history SET retrieval_context = jsonb_set(retrieval_context, '{selection_policy}', '9'*5000)`, then `tasks.read(task_id, HUMAN)`:
  ```
  PROBE history: task read raised ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use
  ```
- All instances: `discovery_history.retrieval_context` (probed) and `source_observations.coverage` (KL1). `keyword_schedule_configurations.route_authority` was not probed.

## C12: `task_configuration_changed` is a documented S11 outcome, but `TASK_FAILURE_CODES` does not have it; lineage shows `unclassified_failure`
- Lens: L4 (S11-RK-L4-5). Tag: registry-drift. Proposed severity: MINOR. Input: SYNTHETIC (a tamper of `scope.capability`, as in R35/R91); a legacy row whose digest fails also reaches it. PRE-EXISTING: YES. At the baseline, `src/smi_tasks/worker.py:257` raised `EvidenceError('task_configuration_changed')`, and base `TASK_FAILURE_CODES` (`git show 8ca1200:src/smi_tasks/lineage/__init__.py`) did not have it. S11 adds a second emitter (`worker.py:279`, `_refuse_before_dispatch`) and makes the code a specified outcome (R32, R35, R84, R91; docs/tasks.md).
- file:line: `src/smi_tasks/lineage/__init__.py:19-27` (the set), `:112` (maps an unknown code to `unclassified_failure`). `STORED_REASONS` in `src/smi_runtime/codes.py:119` is built from the set.
- Expected: `src/smi_tasks/AGENTS.md:34`: "`lineage.TASK_FAILURE_CODES` is the public set of installed task failure codes; add a new failure code there in the same change." docs/tasks.md:719 maps only "Arbitrary collector failure codes" to `unclassified_failure`.
- Actual: the task read shows `task_configuration_changed`; `TaskLineage.read` shows `unclassified_failure`.
- Reproduction (`OUT/scratch-L4/test_l4_probe.py::test_probe_lineage_of_tampered_pin`, set `scope.capability.registry_version` to `"source-capabilities-v2"`, then `run_one`):
  ```
  PROBE pin: task read failure = {'phase': 'collection', 'code': 'task_configuration_changed'} selection = {'status': 'unreadable'}
  PROBE pin: lineage failure = {'phase': 'collection', 'code': 'unclassified_failure'}
  PROBE pin: task_configuration_changed in TASK_FAILURE_CODES = False
  ```
- All instances: `task_configuration_changed` only. `source_capability_changed` is registered.

## C13: the task method labels have four literal copies and no agreement test (R47 "one source")
- Lens: L4 (S11-RK-L4-6). Tag: registry-drift (C5.5). Proposed severity: MINOR (the values agree today). Input: REAL (code in the tree). PRE-EXISTING: no (`TASK_METHODS` and R47 are new).
- file:line: `src/smi_ingestion/adapters/capabilities.py:189-193` (`TASK_METHODS`); `src/smi_ingestion/adapters/keyword_fixture.py:20` (`METHOD = 'literal-caption-subject-time-v1'`, written into offline `coverage.discovery.method`); `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:203` (inline `'brightdata-keyword-caption-time-v1'`, written into live coverage); `src/smi_review/proposal_views.py:63,65` (HTML copy).
- Expected: contract R47 / S11-HG5: "One source: the method value comes from one map in the registry module (`capabilities.TASK_METHODS`) ... a test compares all three manifest adapters". Catalog C5.5: a second copy needs agreement rows.
- Actual: the R47 test (`tests/test_source_capabilities.py:277-291`) compares `capability()` with literals and with `TASK_METHODS` only. No test ties `TASK_METHODS` to `keyword_fixture.METHOD` or to the live coverage `method`.
- Reproduction:
  - `git grep -n "brightdata-keyword-caption-time-v1\|literal-caption-subject-time-v1" -- src` gives `capabilities.py:191-192`, `keyword_fixture.py:20`, `tiktok_keyword/__init__.py:203` and `proposal_views.py:63,65`.
  - `git grep -n "TASK_METHODS\|keyword_fixture.METHOD" -- tests` gives only `tests/test_source_capabilities.py:291`.
- All instances: the two discovery labels.

## C14: R24 expects `invalid_selection_policy` for a 4,301-digit `recency_bucket_days`; through a TOML file it gives `configuration_unreadable`, and the test asserts that
- Lens: L1 (S11-RK-L1-6). Tag: test-gap / spec-intent. Proposed severity: MINOR. Input: REAL but rare (an operator `pilot.toml`). PRE-EXISTING: no. Note: the L2 hunter saw the same result and judged it the installed reader error, with no finding. The contract (line 320) defers only C3.1, C3.2 and C3.8 to the tomllib loader, not C3.3.
- file:line: `tests/test_selection_policy.py:63-70` (`test_r24_4301_digit_bucket_in_a_toml_file_keeps_the_installed_reader_error`) asserts `configuration_unreadable`.
- Expected: contract R24: "`recency_bucket_days` of 4,301 digits; `true`; `1.0`; `-1`; `0`; `"1"` → `invalid_selection_policy` for each" (AC6).
- Actual: `PilotConfig.load` fails in tomllib first, with `configuration_unreadable`. Only `from_document` gives `invalid_selection_policy`.
- Reproduction (`OUT/scratch-L1/probe_r24.py`, run review-20261130134728-54329):
  ```
  4301 digits -> configuration_unreadable configuration
  367 -> invalid_selection_policy offline.selection
  true -> invalid_selection_policy offline.selection
  ```
- All instances: `[offline.selection].recency_bucket_days`. `[sources].capability_registry` with 4,301 digits behaves the same, but the contract row R27 does not cover it.

## C15: test gaps: AC2 receipts and limit + 1 inputs, and AC11 namespaces, are tested more narrowly than the criteria state
- Lens: L1 (S11-RK-L1-7). Tag: test-gap. Proposed severity: MINOR. Input: SYNTHETIC (an evidence gap; no wrong registry value found). PRE-EXISTING: no.
- file:line: `tests/test_source_capability_receipts.py:272-285` (`RecentXMapper().normalize(None, payload)` only, for `x-recent-search` and `monitoring-x`); `snapshot-json` is mapper-only (`normalize_record`); limit + 1 only at `:139-144` (`offline-keyword-json`); `tests/test_source_namespaces.py` builds no `tiktok:public` result.
- Expected: AC2: for each route, "one real collector and mapper run with simulated HTTP or files", limit keys compared with the receipt, and "an input with one item more than the limit gives the installed refusal or truncation of that route". AC11: four namespaces (`brightdata:tiktok-posts`, `tiktok:public`, `web:public`, `offline-keyword:public`) plus a minimal URL-only oEmbed result and a profile-only Bright Data result.
- Actual: no collector receipt for `x-recent-search`/`monitoring-x`. No `max_snapshot_bytes` check in the receipts file (HG6 is covered in gatefix). No limit + 1 input for 8 of 9 routes. No `tiktok:public` namespace test. No minimal oEmbed and no profile-only result.
- Reproduction:
  ```
  $ git grep -n -e "polling" -e "RecentPolling" -e "XRecent" -e "OfflineXRoute" -- 'tests/test_source_*.py'
  tests/test_source_capabilities.py:234:    from smi_monitoring.polling import route as x_route
  tests/test_source_capabilities.py:268:    from smi_monitoring.polling import route as x_route
  $ git grep -n -e "+ 1)" -e "limit'\] + 1" -- tests/test_source_capability_receipts.py
  tests/test_source_capability_receipts.py:141:    manifest = keyword_manifest(tmp_path, [fixture_record(str(i)) for i in range(entry['limits']['max_corpus_records'] + 1)])
  $ git grep -n -i -e minimal -e "url-only" -e "profile-only" -- 'tests/test_source_*.py'
  (no output)
  ```
- All instances: as listed in Actual.

## C16: the recency bucket is not `floor(epoch seconds / width)` for times before 1970 with fractional seconds, or for year-9999 times with microseconds
- Lens: L2 (S11-RK-L2-2). Tag: hostile-input (boundary arithmetic). Proposed severity: MINOR. Input: SYNTHETIC. PRE-EXISTING: no.
- file:line: `src/smi_ingestion/adapters/selection.py:67` `return int(published_at.timestamp()) // (days * 86400)`.
- Expected: AC7 and docs/tasks.md:225: `floor(published_at_epoch_seconds / (recency_bucket_days × 86400))`. AC8: `rank_inputs.recency_bucket` records that bucket.
- Actual: `int()` truncates toward zero, and the float timestamp rounds year-9999 microseconds up, so the bucket is one too high and the order between two known candidates can change.
- Reproduction (`OUT/scratch-L2/p4_bucket.py`):
  ```
  1969-12-31T23:59:59.500000Z code bucket 0 exact floor -1
  1969-12-31T00:00:00Z code bucket -1 exact floor -1
  9999-12-31T23:59:59.999999Z code bucket 2932897 exact floor 2932896
  2026-10-30T23:59:59.999999Z code bucket 20756 exact floor 20756
  rank order (code): [1, 2] (contract: [2, 1])
  ```
- All instances: this line, used by `rank` (`_known_key`) and `rank_inputs`.

## C17: the rank-inputs read changes collector-written values (a negative `recency_bucket`, `engagement.value` above 10**18) to null and keeps `unknowns: []`
- Lens: L2 (S11-RK-L2-3). Tag: hostile-input (write and read ranges disagree). Proposed severity: MINOR. Input: SYNTHETIC. PRE-EXISTING: no.
- file:line: `src/smi_ingestion/support/reader.py:455` keeps `recency_bucket` only when `0 <= bucket <= 10 ** 9`; `:458` keeps `engagement` only when `0 <= value <= 10 ** 18`. The writer is `selection.count` (`selection.py:62`, any non-negative int), and `bucket` can be negative.
- Expected: AC8: `recency_bucket` is `int | null` and `engagement` is `{"metric", "value": int} | null`. S11-GATE-P4 nulls a member only when it "cannot be decoded or read".
- Actual: untampered collector values read as null, while `unknowns` stays `[]`.
- Reproduction (`OUT/scratch-L2/p4_bucket.py`):
  ```
  written: {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': -214, 'engagement': {'metric': 'synthetic.views.v1', 'value': 10000000000000000000}, 'trend': 'unknown_no_supported_baseline', 'unknowns': []}
  read projection: {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': None, 'engagement': None, 'trend': 'unknown_no_supported_baseline', 'unknowns': []}
  ```
- All instances: the two range checks.

## C18: a scalar stored live `route_authority` makes the schedule tick raise `TypeError`; the baseline refused the occurrence
- Lens: L2 (S11-RK-L2-4). Tag: hostile-input (C3.7, tampered stored value). Proposed severity: MINOR. Input: SYNTHETIC (an SQL tamper of `keyword_schedule_configurations.route_authority`). PRE-EXISTING: no. At the baseline, `store.py:219` compared `authority != context['route_authority']` and raised `EvidenceError` for any JSON value.
- file:line: `src/smi_tasks/store.py:233` (`key in recorded` with `recorded = context['route_authority']`). The `isinstance(recorded, dict)` guard at `:223` protects only the legacy branch. `ScheduledDiscovery.tick` catches only `EvidenceError` (`src/smi_tasks/schedules/__init__.py:233`).
- Expected: review class (e): a hostile stored value gives the row's outcome, never an exception. AC10 and the baseline: refuse with `live_schedule_route_configuration_changed` and record a refused occurrence.
- Actual: for a number, boolean or float the whole tick aborts. No occurrence is recorded and `last_tick_at` does not advance.
- Reproduction (`OUT/scratch-L2/test_p5_schedule.py`):
  ```
  5 -> RAISED TypeError argument of type 'int' is not iterable
  true -> RAISED TypeError argument of type 'bool' is not iterable
  1.5 -> RAISED TypeError argument of type 'float' is not iterable
  "text" -> [('refused', 'live_schedule_route_configuration_changed')]
  [1] -> [('refused', 'live_schedule_route_configuration_changed')]
  {"a": 1} -> [('refused', 'live_schedule_route_configuration_changed')]
  ```
- All instances: `store.py:233`. The worker rebuild (`worker.py:321-324`) has the same shape but is not reachable, because the execution digest check at `worker.py:313` refuses first.
