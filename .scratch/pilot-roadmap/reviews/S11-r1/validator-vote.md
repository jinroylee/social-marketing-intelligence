# S11 review round 1: Validator vote (blind third voter)

role: validator · generation: 5e2f3cce8cb64916a33e54dee6591809 · dispatch_id: S11-r1-validate · model: claude-opus-5-5

## Activation and method

```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/5e2f3cce8cb64916a33e54dee6591809/tree
$ git rev-parse HEAD
f8bd8340073c5e7701cc446f16a07e4b51208f98      (= pinned SHA)
$ git branch --show-current
                                             (empty: detached HEAD)
```

- Inputs read: candidates.md, S11-spec, S11-contract (AC1–AC13, R1–R92), S11-constraints, S11-decided, the r1/gf1/gf2 summaries, REVIEW.md, edge-case-catalog.md and templates/voter.md.
- Not opened: no vote, hunt, candidate-C*, plan-gate or result file, no probe/cache directory, and nothing on the isolation list. I did not use the hunters' probe scripts.
- My own probes are outside the tree:
  - DB probes: `<scratchpad>/probes/test_validator_probes.py`, 14 tests. I ran them once through `dbtest_lock.sh --managed validator`, run `validator-20261130140630-94695`, with `-p conftest -s`. They print outcomes and assert nothing about the claims. Result: 14 passed in 10.36 s.
  - Pure-Python probes: `<scratchpad>/probes/pure_probes.py`, run `validator-20261130140822-95933`.
  - Scratchpad = `/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-5e2f3cce8cb64916a33e54dee6591809-tree/deb7ea86-90bd-4a17-a1c7-7b3c5737cbc5/scratchpad`.
- I did not rerun the full suite. The check record and the 5458-passed log exist and nothing contradicts them.

## Summary

| ID | Vote | Severity | Own repro | Class / root cause |
|---|---|---|---|---|
| C1 | REAL | MAJOR | yes | tick authority comparison (store.py:231-235) |
| C2 | REAL | MAJOR | yes | class F (failure omissions), collector layer |
| C3 | REAL | MINOR | yes | class F (failure omissions), worker layer |
| C4 | REAL | MAJOR | yes | supplementation checkpoint wrap |
| C5 | REAL | MINOR | yes | rank_inputs UTC conversion |
| C6 | PRODUCT DECISION | MINOR (if accepted) | yes | contract tension AC9 vs S11-G6 |
| C7 | REAL | MINOR | yes (code read) | doc drift |
| C8 | REAL | MINOR | yes (code read) | doc/copy drift |
| C9 | REAL | MINOR | yes (doc read) | doc drift |
| C10 | REAL | MINOR | yes (doc read) | doc drift (AC13) |
| C11 | REAL | MINOR | yes | doc drift, synthetic tamper |
| C12 | REAL | MINOR (PRE-EXISTING) | yes | failure-code registry |
| C13 | NOT REAL | — | yes (code read) | — |
| C14 | PRODUCT DECISION | MINOR (if accepted) | yes | R24 reading |
| C15 | REAL | MINOR | yes (test read) | AC2/AC11 evidence gap |
| C16 | REAL | MINOR | yes | bucket arithmetic, synthetic |
| C17 | REAL | MINOR | yes | reader range, synthetic |
| C18 | REAL | MINOR | yes | tick type guard, synthetic |

Related groups:
- **Class F (C2 + C3):** one instruction below covers both layers.
- **C1 and C18:** both are in `submit_scheduled` at store.py:220-235 but have different causes. They can ship in one commit with two regression tests.
- **C7:** stays true only after class F is fixed. The AGENTS.md text must still change (see C7).

---

## C1 — REAL, MAJOR (own repro)

Evidence (run validator-20261130140630-94695, `test_v_c1_policy_added_after_post_s11_activation`): live schedule activated after S11 with no policy, then `[offline.selection]` added, then tick.
```
V-C1 recorded authority keys ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version']
V-C1 occurrence {'status': 'submitted', 'reason': None, 'task_id': 'ae52ca81-...'}
V-C1 scope has selection_policy True
V-C1 outcome usable_update priority selection_policy selection status recorded
```
- Code: `store.py:231-235` drops `selection_policy` from the current authority whenever the recorded authority lacks it, so the comparison cannot see an added policy. `store.py:247` then pins the policy into the scope anyway.
- The legacy exemption (S11-G10) applies only to authority without `capability`. This authority has `capability`.
- The opposite direction is refused (R79b), so the code is asymmetric.

Severity: AC10 fails: "A scheduled live tick whose recorded authority differs from the current authority (AC9 legacy rule included) is refused with the installed `live_schedule_route_configuration_changed`". The current authority has a policy and the recorded one does not. The input is real: an operator edits `pilot.toml` after a post-S11 live activation. I chose MAJOR, not BLOCKER, because the AC's own rows (R78–R80) pass. This is a wrong result on a reachable input outside those rows.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC9 live schedules, AC10 scheduled ticks, S11-G10, docs/tasks.md:250):
  - In `AcquisitionTasks.submit_scheduled` (`src/smi_tasks/store.py`), when the recorded authority is post-S11 (a dict that holds `capability`), build the current authority with `capability` and with `selection_policy` exactly as `OfflineRoute.discovery_configuration(manifest)` returns them, whatever keys the recorded authority holds. Then an added, removed or changed policy is refused with `live_schedule_route_configuration_changed`.
  - The legacy branch (authority without `capability`) keeps comparing without both keys and keeps its baseline-digest check.
- Regression test first: `tests/test_source_selection_live.py::test_r79_a_policy_added_after_post_s11_activation_is_a_changed_route_configuration`.
  - Input: `live_owner(stack, tmp_path, None)`, `live_costs`, `requests = http_boundary(monkeypatch, [])`, `owner.configure(config(), HUMAN, expected_version=0, live=True)`, then `tasks.route = replace(tasks.route, selection=SelectionPolicy(**POLICY))`, then `owner.tick(WORKER)`.
  - Expected: `created_occurrences[0]['reason'] == 'live_schedule_route_configuration_changed'`, `tasks.list(HUMAN) == []` and `requests == []`.
  - Near-miss control: R79 (`test_r79_live_schedule_activated_after_s11_pins_and_dispatches_by_its_policy`) and R78 still pass.
- Scope limits:
  - Change only the tick comparison. Do not change the recorded authority shape, the legacy rule or the activation path.
  - Non-binding: AC9 says the worker rebuild includes the keys "exactly when the recorded authority has them", and the worker at `worker.py:320-324` meets that. A worker-side defence for tasks the old code already admitted would go beyond the contract. Do not add one without an owner decision.

## C2 — REAL, MAJOR (own repro) — class F, collector layer

Evidence (`test_v_c2_oversized_record_at_rank[1]` and `[2]`; standard fixture, `max_records=100`, `max_bytes=1500`; the oversized record is at rank 1 (source position 2) or at rank 2):
```
V-C2 rank1 status failed outcome failure failure {'phase': 'collection', 'code': 'byte_limit_reached'}
V-C2 rank1 checkpoint/run ({'index': 0}, 'partial')
V-C2 rank1 selection {"status": "not_started", ..., "ranked_count": 0, "omissions": []}
V-C2 rank2 checkpoint/run ({'position': 1, 'selection': {'ranked': [2, 1, 8, 3, 4, 7], 'omitted': [[5,'outside_query_scope'],[6,'outside_query_scope'],[1,'not_collected_run_failed'],...]}}, 'partial')
V-C2 rank2 selection {"status": "recorded", ..., "ranked_count": 6, "omissions": [... 5 x not_collected_run_failed ...]}
```
- Code: `keyword_fixture.py:138` raises `byte_limit_reached` before any checkpoint holds the computed selection. `close_selection` (`evidence.py:309`) then finds no selection and returns.
- The result is a terminal failed task with status `not_started`. S11-G6 reserves that status for "queued, waiting before its first collect, or skipped".

Severity: AC7 fails: "When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`". AC8/S11-HG1 also fails: "a failing run writes its checkpoint at the end". The input is real: a documented `[offline.limits].max_bytes` and an operator corpus. R86 makes this exact failure a contract row; only the rank differs. MAJOR.

## C3 — REAL, MINOR (own repro) — class F, worker layer

Evidence (`test_v_c3_worker_raised_failure_after_partial_run`): interrupt at the second evidence commit (as in R83), append a space to the manifest, then resume.
```
V-C3 status failed outcome failure failure {'phase': 'collection', 'code': 'input_changed'}
V-C3 checkpoint/run ({'position': 1, 'selection': {'ranked': [2, 1, 8, 3, 4, 7], 'omitted': [[5, 'outside_query_scope'], [6, 'outside_query_scope']], ...}}, 'running')
V-C3 selection {"status": "recorded", ..., "ranked_count": 6, "omissions": [{5 outside_query_scope}, {6 outside_query_scope}]}
```
- Code: `close_selection` runs only after `runner.resume` returns (`worker.py:386-391`). Failures that the worker raises itself, such as `input_changed` (`:369`), go to `_finish(..., 'failure')` with no omissions.
- A correction to the hunter's text: in my run the checkpoint position is 1, so 5 ranked candidates are not collected (1, 8, 3, 4, 7), not 4.

Severity: the same AC7/AC8 text fails. The input is real but rare: an interruption, then an operator edits or removes the manifest, then a resume. MINOR.

**CORRECTION INSTRUCTION — class F (covers C2 and C3)**
- Behaviour (binding: AC7 omissions, AC8 run checkpoint / S11-HG1, S11-G6, S11-G17): every terminal failure of a discovery task with a pinned `selection_policy` whose first collect has started leaves `checkpoint.selection` = `{policy_digest, ranked, omitted}` in its run. `omitted` holds the `outside_query_scope` entries plus `[p, 'not_collected_run_failed']` for each ranked `p` not collected. The task read then gives `status: 'recorded'`. Fix both layers:
  - (a) Collector/runner layer (`KeywordFixtureCollector.collect`, `src/smi_ingestion/adapters/keyword_fixture.py`): the ranked selection must become durable even when the first post-ranking emission raises (`byte_limit_reached` at `:138`).
    - Non-binding mechanism: for example, the runner saves a checkpoint that the collector attaches to its `EvidenceError`, or the worker rebuilds the selection from the pinned, hash-checked response.
    - Constraints: no extra request or record (AC7 bounds unchanged; R9, R4), and the resume check `invalid_discovery_checkpoint` keeps working.
  - (b) Worker layer (`OfflineTaskWorker._run_one`, `src/smi_tasks/worker.py`): before `_finish(..., outcome='failure')`, every failure the worker raises after the run has started calls `EvidenceStore.close_selection(run_id, selection.NOT_COLLECTED_RUN_FAILED, connection=...)` on the fenced `execution.transaction`. This covers `input_changed`, `offline_input_unavailable`, `unsupported_task_route` and any `EvidenceError` in the later phases after a partial collection. `close_selection` is already idempotent.
- Regression tests first:
  1. `tests/test_source_selection_gatefix.py::test_r86_oversized_rank_one_record_omits_every_ranked_candidate_not_collected_run_failed`.
     - Input: `standard()` with `records[1]['video']['caption'] = 'Night serum routine ' + 'x' * 2000`, `setup(..., max_records=100, max_bytes=1500)`, `work(...)`.
     - Expected: failure `byte_limit_reached`; checkpoint `selection.ranked == [2, 1, 8, 3, 4, 7]`; `omitted == [[5,'outside_query_scope'],[6,'outside_query_scope'],[2,'not_collected_run_failed'],[1,'not_collected_run_failed'],[8,'not_collected_run_failed'],[3,'not_collected_run_failed'],[4,'not_collected_run_failed'],[7,'not_collected_run_failed']]`; `selection.status == 'recorded'`, `ranked_count == 6`.
  2. `tests/test_source_selection_gatefix.py::test_worker_raised_input_changed_after_a_partial_run_omits_the_remaining_ranks`.
     - Input: as R83 (interrupt at the second `'evidence'` commit), then `manifest.write_text(manifest.read_text() + ' ')`, then `work(...)`.
     - Expected: failure `input_changed`; checkpoint and task read add `not_collected_run_failed` for `ranked[position:]` (with the saved position 1: `[1, 8, 3, 4, 7]`).
  - Near-miss controls: the existing R85, R86 (rank 2) and R90 still pass.
- Scope limits:
  - Do not change the omission reason set, the read projection or the limit-reason path.
  - Do not derive omissions at read time (AC8: "The task read takes every omission reason from the checkpoint").

## C4 — REAL, MAJOR (own repro)

Evidence (`test_v_c4_supplemented_live_task_with_policy`): `configured()` from tests/test_supplementation.py plus `SelectionPolicy(**POLICY)`, an approved `profile_supplement`, and replies `[post()]` and `[profile()]`.
```
V-C4 outcome usable_update supplementation reason field_observed
V-C4 checkpoint/run ({'profile_result': 'returned'}, 'completed')
V-C4 primary rank 1
V-C4 selection {"status": "not_started", ..., "ranked_count": 0, "omissions": []}
```
- Code: `ProfileSupplementation.collect` (`src/smi_tasks/supplementation/__init__.py:143-147`, and `:194-198`) wraps the checkpoint under `primary` and then replaces it.
- The checkpoint readers (`IngestedEvidence.run_selection`, `EvidenceStore.close_selection`) read only a top-level `selection`.

Severity: AC8 fails: "Run checkpoint. It holds `selection: {...}`", and the task read gives `not_started` for a completed ranked task, against S11-G6. The input is real: two installed, documented features combined (`[offline.supplementation]` and `[offline.selection]` on a live keyword task with an approved profile target). MAJOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC8 run checkpoint and task read; S11-G6; S11-G18 for the out-of-window variant): for a supplemented live task with a pinned policy, the run checkpoint keeps a top-level `selection` through every exit of `ProfileSupplementation.collect` (the 8 stop returns and the dispatched profile batch). The task read gives `recorded` with the primary `ranked_count` and omissions.
- Non-binding mechanism: carry `selection` beside `primary` and into the `profile_result` checkpoint. This needs no reader change. Teaching the two readers about `primary` would also work.
- Constraint: the primary resume path and `invalid_discovery_checkpoint` must keep working, and no extra request may be added.
- Regression test first: `tests/test_source_selection_live.py::test_ac8_supplemented_live_task_keeps_its_checkpoint_selection`.
  - Input: as my probe (tests/test_supplementation.py `configured`, `boundary`, `target`, `profile`; `approved_task(tasks, proposal(profile_supplement=target()))`).
  - Expected: `selection.status == 'recorded'`, `ranked_count == 1`, `omissions == []`; `IngestedEvidence.run_selection(run_id, HUMAN)['ranked'] == [1]`.
  - Second case: `post(create_time=<outside window>)` with supplementation stopped. Expected: `omissions == [{'source_position': 1, 'reason': 'outside_query_scope'}]`, `ranked_count == 0`, status `recorded`.
- Scope limits: no change to supplementation decisions, budgets or billing. Do not change the unsupplemented path (control R87 passes).

## C5 — REAL, MINOR (own repro)

Evidence. Pure probe:
```
C5 rank_inputs raises OverflowError date value out of range | isinstance ValueError False
```
DB probe (`standard()` + `record('r9','0001-01-01T00:00:00+14:00',7,caption=None)`, `max_records=100`):
```
V-C5 without run 1 -> completed partial_update discovery_selection_unassessable
V-C5 without run 2 -> completed partial_update discovery_selection_unassessable
V-C5 with run 1 -> RAISED OverflowError date value out of range | task ingesting None
V-C5 with run 2 -> RAISED OverflowError date value out of range | task ingesting None
```
- Code: `selection.py:92` calls `astimezone(UTC)`. The runner's except list (`runner.py:226`) has no `OverflowError`, so the task is retried and never reaches a terminal state.

Severity: R29/R30 require "no collector exception", and S11-G21 says an unassessable candidate keeps its present inputs and is ordered last. The value is a valid ISO time that `parse_time` accepts, so it can come from an untrusted live `create_time` or an operator corpus. A year-0001 or year-9999 time at an extreme offset is rare. MINOR, rare reachable. I do not accept MAJOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: R29/R30 "no collector exception", S11-G21, AC7 unknown-input ordering): a publication time that parses but cannot be converted to UTC is an unknown input:
  - `rank_inputs.published_at` and `recency_bucket` are null, and `unknowns` contains `published_at`;
  - the candidate is ordered among the unknown-input candidates;
  - the task ends with the same terminal outcome as without a policy (here `partial_update` / `discovery_selection_unassessable`).
- Fix where the `Candidate` is built, so that ranking and rank inputs agree: `KeywordFixtureCollector._inputs` (keyword_fixture.py) and `TikTokKeywordCollector._candidate` (tiktok_keyword/__init__.py:213-218). Alternatively, guard `rank_inputs` and `bucket` in `src/smi_ingestion/adapters/selection.py`.
- Non-binding: whether `published_at` shows null or the original text.
- Regression tests first:
  1. `tests/test_selection_policy.py::test_r29_publication_time_outside_the_utc_range_is_an_unknown_input`.
     - Input: `rank_inputs(Candidate(9, False, datetime.fromisoformat(v), 7), POLICY, 'synthetic.views.v1')` for `v` in `'0001-01-01T00:00:00+14:00'` and `'9999-12-31T23:59:59-14:00'`.
     - Expected: no exception; `published_at is None`, `recency_bucket is None`, `unknowns == ['published_at']`, `engagement == {'metric': 'synthetic.views.v1', 'value': 7}`.
  2. `tests/test_source_selection_tasks.py::test_r29_extreme_offset_publication_time_ends_terminally`.
     - Input: as my DB probe, with the policy.
     - Expected: `work(...)` returns `status == 'completed'`, `failure.code == 'discovery_selection_unassessable'`; the second run returns the same.
  3. The same for the live route: `post(description=None, create_time='0001-01-01T00:00:00+14:00')`. Expected: terminal `discovery_selection_unassessable` and one HTTP request.
- Scope limits: no change to `parse_time`, the scope match or the runner's exception list.

## C6 — PRODUCT DECISION (own repro); MINOR if accepted

Evidence (`test_v_c6_fixture_json_task_admitted_now`, `submit_campaign`):
```
V-C6 queued route fixture-json selection {'status': 'legacy_unrecorded'} has capability False
V-C6 done usable_update {'status': 'legacy_unrecorded'}
```
The binding text conflicts with itself:
- AC9 keeps a `fixture-json` scope "byte-identical to the installed serialization", so it can never hold a pin.
- AC8 defines `legacy_unrecorded` as "a task without a capability pin (admitted before S11)".
- S11-G6 says it is "only for tasks admitted before S11".
- The closed status set (AC8) has no value for a post-S11 unpinned supplied-reference task.

Two readings:
- (A) The status means "no pin recorded". The code and docs/data-model.md:1507 are right, and docs/tasks.md:239 and docs/source-integrations.md:40 plus the G6 wording must change.
- (B) G6 is literal. A supplied-reference task needs a different projection, such as no `selection` key or a new status. That needs an owner decision, because the status set is closed and AC9 forbids a pin.

The two docs disagree today, so a doc fix is needed under either reading.

**CORRECTION INSTRUCTION (if the owner picks A; binding: AC8 status set, AC9 supplied-reference serialization)**
- Keep the code.
- Change docs/tasks.md:239 and docs/source-integrations.md:40 to say that `legacy_unrecorded` is "a task without a capability pin: admitted before S11, or a supplied-reference `fixture-json` task, which never has a pin (AC9)".
- Regression test first: `tests/test_source_selection_tasks.py::test_supplied_reference_task_admitted_after_s11_reads_legacy_unrecorded`.
  - Input: `test_tasks.setup_task` + `submit`.
  - Expected: queued and done `selection == {'status': 'legacy_unrecorded'}` and `'capability' not in scope`.
  - Also a docs assertion in `tests/test_source_capability_docs.py` that both docs name supplied-reference tasks.
- Scope: docs and the test only; the fixture-json scope bytes stay unchanged.
- Under (B), the owner must first amend AC8.

## C7 — REAL, MINOR (own repro by code read)

Evidence:
```
src/smi_tasks/AGENTS.md:36 ... "derives limit or failure omissions only for finished tasks"
src/smi_tasks/store.py:450   """Project the pinned selection basis; omissions behind a finished run are derived from its ending."""
store.py:472-475: omissions = [... for position, reason in saved['omitted']]   (checkpoint only; no derivation)
```
C2 (rank 1) and C3 show finished failed tasks with no derived omission, which is the opposite of the text.

Severity: doc drift that misstates behaviour. AC8 says "The task read takes every omission reason from the checkpoint". The input is real: the text is in the tree. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC8 / S11-HG1; AC13 instruction files): `src/smi_tasks/AGENTS.md:36` and the `AcquisitionTasks._selection` docstring (`store.py:450`) say that the read takes every omission reason from the run checkpoint, which the worker closes with `not_collected_run_limit` or `not_collected_run_failed`.
- Regression test first: `tests/test_source_capability_docs.py::test_no_read_time_omission_derivation_text`. It runs `git grep` for "derives limit or failure omissions" and "derived from its ending" over `src/` and expects no hit.
- Scope: text only. `src/smi_tasks/AGENTS.md` is on the protected-change list, so this needs the same owner sign-off; the sibling CLAUDE.md symlink stays as it is.

## C8 — REAL, MINOR (own repro by code read)

Evidence: `proposal_views.py:30` "Synthetic source response order" and `:65` "...select the pinned synthetic response in source response order" have no condition. `grep -n selection src/smi_review/proposal_views.py` gives no hit. docs/tasks.md:180 says "Results follow the response order of the source"; docs/user-guide.md:599 says "The results follow the order of the source response". docs/tasks.md:193 is correctly qualified. No test asserts these strings (`git grep` over tests: no hit).

Severity: doc/copy drift. Under AC7 a pinned policy reorders the sample (R62 `[2, 1, 8, 3, 4, 7]`), and R42 makes source order the order "without a selection policy". The input is real: a configured policy. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC7, AC13, R42, R43 "one update per hit"): each of the four sentences states source response order as the order without a selection policy, and names the bounded recency and engagement order (`priority='selection_policy'`) when a policy is pinned.
  - The proposal detail (`:65`) may state the order from the saved scope's `selection_policy` presence. The form copy (`:30`) states both conditions.
  - AC12: `proposal_views.py` must not import `smi_ingestion.adapters`.
- Regression test first: `tests/test_source_capability_docs.py::test_source_order_sentences_name_the_selection_policy_condition`. It checks the four locations, and a rendered proposal detail of a scope with `selection_policy` that does not claim unconditional source response order.
- Scope: copy and docs only.

## C9 — REAL, MINOR (own repro by doc read)

Evidence:
- docs/tasks.md:552-563, "The authority contains these items:", lists adapter/version, manifest path/hash, limits, provider/schema and freshness/processing policy. It does not list the capability pin or the selection policy, which docs/tasks.md:250 (same file) and data-model.md:1508 say a post-S11 activation records.
- docs/tasks.md:566 "It denies a changed ... policy" is also false for an added selection policy until C1 is fixed.
- docs/roadmap.md:58 lists "Selection by recency, engagement ... and trend" as future. This item is weaker: trend stays future, but recency and engagement ordering inside one sample is installed.

Severity: doc drift that misstates installed behaviour (AC13, catalog C4.4 / R43). The text is real. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC9 live schedules, AC13, R43):
  - Add "the capability pin and, when configured, the selection policy (activations after S11)" to the authority list at docs/tasks.md:556-563.
  - Keep :566 true after the C1 fix.
  - Qualify roadmap.md:58: recency and engagement ordering inside one bounded sample is installed (S11); broader selection and trend stay future.
- Regression test first: an extension in `tests/test_source_capability_docs.py`. The authority list section names `capability` and `selection_policy`, and roadmap.md:58 names the installed bounded selection.
- Scope: docs only.

## C10 — REAL, MINOR (own repro by doc read)

Evidence: the docs/development.md reference table (lines 328-348) has a `sources` row: none. The `offline` row (:341) reads "Optional `manifest`, `version = ...`, `limits`, `supplementation`", with no `selection`, and there is no `offline.selection` row. The keys appear only in the readiness section (:245-265). The loader accepts both: `settings.py:358`; `[sources]` at `settings.py:338`.

Severity: AC13 names exactly "`docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples". The reference half is missing. This is doc omission, MINOR on the REVIEW scale (doc drift).

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC6, AC13):
  - Add a `sources` row: optional `capability_registry`, only `"source-capabilities-v1"`, mismatch `capability_registry_mismatch`, no other key (`unknown_key`).
  - Add `selection` to the `offline` row.
  - Add an `offline.selection` row with the seven required keys and no defaults: `recency_bucket_days` 1–366, the closed values, error `invalid_selection_policy`.
- Regression test first: `tests/test_source_capability_docs.py::test_development_reference_table_lists_sources_and_offline_selection`. It parses the "TOML version 1" table and expects rows `sources` and `offline.selection`.
- Scope: docs only.

## C11 — REAL, MINOR (own repro; synthetic)

Evidence (`test_v_c11_history_retrieval_context_huge_number`: completed standard task, then SQL `jsonb_set(retrieval_context,'{selection_policy}', 9×5000)`, then `tasks.read`):
```
V-C11 read RAISED ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 di
```
- docs/data-model.md:1513 says "Reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception". The list just above it names `discovery_history.retrieval_context`.
- What is new relative to KL1: KL1 names only `coverage`; this is a second store and a new doc sentence that states the opposite.

Severity: doc drift that misstates behaviour. The input is synthetic (an SQL tamper), so MINOR at most. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: S11-HG3 known issue, which makes the older read unchanged in S11; CLAUDE.md docs alignment): correct docs/data-model.md:1513.
  - The tolerant decode applies to the `acquisition_tasks.scope`, `ingestion_runs.checkpoint` and rank-inputs reads.
  - The discovery history read (`DiscoveryHistory.read`, `src/smi_tasks/discovery/history.py:144`) and the older evidence read still decode with the default loader, and a number of more than 4,300 digits there makes `AcquisitionTasks.read` raise (known issue S11-HG3).
- Non-binding: extend the HG3 later ticket to name `discovery_history.retrieval_context`. A code fix is beyond S11 (HG3).
- Regression test first: a docs test in `tests/test_source_capability_docs.py` that data-model.md names the S11-HG3 limit for `discovery_history.retrieval_context`.
- Scope: docs only. No change to the history loader in S11.

## C12 — REAL, MINOR, PRE-EXISTING (own repro; synthetic)

Evidence (`test_v_c12_lineage_of_configuration_change`: tamper `scope.capability.registry_version` = "source-capabilities-v2", then `run_one`, then `TaskLineage.read`):
```
V-C12 task failure {'phase': 'collection', 'code': 'task_configuration_changed'}
V-C12 lineage failure {'phase': 'collection', 'code': 'unclassified_failure'}
V-C12 in TASK_FAILURE_CODES False
```
- The baseline already emitted the code without registering it.
- S11 adds a second emitter (`_refuse_before_dispatch`) and makes the code a specified outcome (R32, R35, R84, R91).
- `src/smi_tasks/AGENTS.md:34` says to add failure codes to `lineage.TASK_FAILURE_CODES`.

Severity: registry drift (catalog C5.1/C5.4). The emitted code reaches it only through a hand-edited scope (synthetic), so MINOR at most. It is pre-existing. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (non-binding for S11: R45 lists only the new codes; this follows AGENTS.md:34 and catalog C5.4): add `'task_configuration_changed'` to `TASK_FAILURE_CODES` (`src/smi_tasks/lineage/__init__.py:19-27`). `TaskLineage.read` then shows it, and `smi_runtime.codes.STORED_REASONS` (`codes.py:120`) gains it automatically.
- Regression test first: `tests/test_source_selection_tasks.py::test_task_configuration_changed_round_trips_through_lineage`. Input: as my probe. Expected: lineage failure `{'phase': 'collection', 'code': 'task_configuration_changed'}`.
- Scope limits:
  - `tests/test_runtime_health.py:252-261` asserts `lineage.TASK_FAILURE_CODES == task_codes` against a literal set. This change needs a second existing-test edit beyond the contract's approved list, so the owner must approve it.
  - Without that approval, record it as a known pre-existing issue for a later ticket.
  - Do not add the code to `RETRYABLE_WAIT_CODES`.

## C13 — NOT REAL (own check)

Evidence:
```
git show 8ca1200:src/smi_ingestion/adapters/keyword_fixture.py  -> 18:METHOD = 'literal-caption-subject-time-v1'
git show 8ca1200:src/smi_ingestion/adapters/tiktok_keyword/__init__.py -> 195: 'method': 'brightdata-keyword-caption-time-v1'
git show 8ca1200:src/smi_tasks/contracts.py -> 70: literal method labels inline
HEAD contracts.py:83 'method': capabilities.TASK_METHODS[route]; tests/test_source_capabilities.py:291 asserts capability()['method'] == TASK_METHODS[route] for all three adapters
```
- R47 requires "the method value comes from one map in the registry module (`capabilities.TASK_METHODS`) ... a test compares all three manifest adapters". That is the `OfflineRoute.capability()` value, and the code and test (`test_r47_r51_...`) do it.
- The collector coverage copies existed at the baseline, and S11 moved the third copy into the registry rather than adding one.
- R48 lists the copies that need agreement tests and does not include the method labels.
- The values agree, and no wrong result is shown. At most a potential risk (REVIEW §Evidence 4).

## C14 — PRODUCT DECISION (own repro); MINOR if accepted

Evidence: pure probe `C14 tomllib raises ValueError Exceeds the limit (4300 digits) for integer string conversio`. `tests/test_selection_policy.py:63-70` asserts `configuration_unreadable` for `PilotConfig.load`. `from_document` gives `invalid_selection_policy` (L1 repro; consistent with the code).

Two readings:
- (A) R24 tests the policy validator. A TOML file whose integer `tomllib` cannot parse is unreadable before any table is validated, and AC6 keeps an installed configuration error ("A document with another configuration error keeps that installed error"). Under this reading the code and test are correct.
- (B) R24 is a C3.3 row, and contract line 320 defers only C3.1, C3.2 and C3.8 to the tomllib loader. The file path must then give `invalid_selection_policy`.

Under (B), `tomllib` has no `parse_int` hook, so a fix needs pre-scanning or a raised `sys.set_int_max_str_digits`. That is a design choice the contract does not settle. Both readings refuse the file at startup; only the code differs.

**CORRECTION INSTRUCTION (if the owner picks B; binding: AC6 selection table, R24)**
- `PilotConfig.load` gives `ConfigurationError('invalid_selection_policy', 'offline.selection')` for an `[offline.selection].recency_bucket_days` of 4,301 digits.
- Keep `configuration_unreadable` for over-limit integers anywhere else, unless the owner widens the scope.
- Regression test first: change `test_r24_4301_digit_bucket_in_a_toml_file_keeps_the_installed_reader_error` to expect `invalid_selection_policy`. This is an S11-new test, so no existing-test approval is needed.
- Scope: `src/smi_review/configuration/settings.py` load path only; no global change of the int digit limit.
- Under (A): no change; record the reading in the contract.

## C15 — REAL, MINOR (own check; evidence gap)

Evidence (`tests/test_source_capability_receipts.py`):
- `test_recent_x_promotion_mapper_receipt` (:272) calls only `RecentXMapper().normalize(None, payload)`, with no collector run and no limit keys compared for `x-recent-search` and `monitoring-x`.
- `test_snapshot_mapper_receipt` (:262) is mapper-only, with no `max_snapshot_bytes` check.
- The only limit + 1 input is at :139 (`offline-keyword-json`).
- `tests/test_source_namespaces.py` has no `tiktok:public` result.
- `git grep -i "minimal\|url-only\|profile-only" -- 'tests/test_source_*.py'` gives no hit.

Severity: AC2 requires for each route "one real collector and mapper run with simulated HTTP or files", the listed limit keys, and "an input with one item more than the limit gives the installed refusal or truncation". AC11 requires four namespaces, a minimal URL-only oEmbed result and a profile-only Bright Data result. The evidence is missing, but no wrong registry value is shown, so this counts as a synthetic evidence gap. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC2 table and bullets, AC11 reference/profile and namespaces, R60, R64, R66):
  - Add collector receipts for `x-recent-search` (the installed polling collector with simulated HTTP; compare `max_requests`, `max_records`, `max_request_bytes`, `max_response_bytes`) and for `monitoring-x` (`max_records_per_run`).
  - Add a `snapshot-json` import receipt with `max_snapshot_bytes`.
  - Add one limit + 1 input per compared limit key, each expecting that route's installed refusal or truncation.
  - Add a minimal URL-only oEmbed result: no entity, field or account.
  - Add a profile-only Bright Data result: entities only in `tiktok:public`.
  - Add a `tiktok:public` member in the R66 namespace check.
- Regression tests first: new tests in `tests/test_source_capability_receipts.py` and `tests/test_source_namespaces.py`, one per gap.
  - Expected values come from the AC1 table (literal, not read from the registry: R62/R65 style), with a near-miss control (R65).
  - If a new test fails, that is a product finding to report, not a test to relax.
- Scope: tests only, unless a test exposes a real mismatch.

## C16 — REAL, MINOR (own repro; synthetic)

Evidence (pure probe):
```
C16 1969-12-31T23:59:59.500000+00:00 code 0 exact floor -1
C16 9999-12-31T23:59:59.999999+00:00 code 2932897 exact floor 2932896
C16 2026-10-30T23:59:59.999999+00:00 code 20756 exact floor 20756
C16 rank [1, 2] (floor buckets -1 vs 0 -> exact order [2, 1])
```
Cause: `selection.py:67` applies `int()` (which truncates toward zero) to a float `timestamp()`.

Severity: AC7 specifies `floor(published_at_epoch_seconds / (recency_bucket_days × 86400))`. Only pre-1970 or year-9999 publication times break it, which no real source or tree file produces. Synthetic, MINOR at most. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC7 sort key, AC8 `rank_inputs.recency_bucket`): `bucket` returns the exact floor.
  - For example `(published_at - datetime(1970, 1, 1, tzinfo=UTC)) // timedelta(days=days)` in integer arithmetic, with no float.
  - Combine this with C5's out-of-range guard.
- Regression test first: `tests/test_selection_policy.py::test_r14_bucket_is_the_exact_floor_at_the_edges`.
  - Input: the four probe times with `days=1`.
  - Expected buckets: `-1`, `-1`, `2932896`, `20756`.
  - Also two known candidates, `1969-12-31T23:59:59.5Z` (views 5) and `1970-01-01T00:00:00Z` (views 1). Expected `rank` order `[2, 1]`.
  - R14's literal buckets (20756/20736, 691, 56) stay unchanged.
- Scope: `src/smi_ingestion/adapters/selection.py` only.

## C17 — REAL, MINOR (own repro; synthetic)

Evidence (pure probe; collector writer, then the reader projection `_rank_projection`):
```
C17 written {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': -214, 'engagement': {'metric': 'synthetic.views.v1', 'value': 10000000000000000000}, ..., 'unknowns': []}
C17 read {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': None, 'engagement': None, ..., 'unknowns': []}
```
Cause: `reader.py:455` requires `0 <= bucket <= 10**9`, and `:458` requires `0 <= value <= 10**18`. The writer (`selection.count`, `bucket`) allows any non-negative int and negative buckets.

Severity: AC8 types `recency_bucket: int | null` and `engagement.value: int`. S11-GATE-P4 nulls a member only when it "cannot be decoded or read". Only synthetic values (pre-1970 dates, more than 10^18 views) reach it. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC8 rank inputs read, S11-GATE-P4): every value the collector can write reads back unchanged. Either make the reader ranges equal the writer ranges, or bound the writer to the reader range and treat an out-of-range input as unknown (`unknowns` lists it).
- Non-binding: which side moves. If the writer is bounded, the C5 and C16 guards should use the same bound.
- Regression test first: `tests/test_source_selection_gatefix.py::test_rank_inputs_read_round_trips_every_written_value`.
  - Input: `rank_inputs(Candidate(1, True, datetime.fromisoformat('1969-06-01T00:00:00+00:00'), 10**19), POLICY, 'synthetic.views.v1')`, stored and read through `IngestedEvidence.rank_inputs(..., include_synthetic=True)`.
  - Expected: the read equals the written object, or `unknowns` names the dropped input. The tampered-value cases of R34 stay null.
- Scope: `src/smi_ingestion/support/reader.py` `_rank_projection` and/or `selection.py`; no change to the R34 tamper behaviour.

## C18 — REAL, MINOR (own repro; synthetic)

Evidence (`test_v_c18_scalar_route_authority`: live activation, then SQL `UPDATE keyword_schedule_configurations SET route_authority=<value>`, then `owner.tick`):
```
V-C18 5 -> RAISED TypeError argument of type 'int' is not iterable
V-C18 true -> RAISED TypeError argument of type 'bool' is not iterable
V-C18 1.5 -> RAISED TypeError argument of type 'float' is not iterable
V-C18 "text" -> [('refused', 'live_schedule_route_configuration_changed')]
```
- Cause: `store.py:233` (`key in recorded`) runs before any type check. `ScheduledDiscovery.tick` catches only `EvidenceError` (`schedules/__init__.py:233`), so the whole tick aborts.
- The baseline compared `authority != recorded` and refused.

Severity: AC10 says a differing authority "is refused with the installed `live_schedule_route_configuration_changed`", and catalog C3.7 says nothing raises. The input is synthetic (an SQL tamper), so MINOR at most. MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC10 scheduled ticks; catalog C3.7 as the contract's hostile-input class): in `AcquisitionTasks.submit_scheduled`, a recorded `route_authority` that is not a JSON object raises `EvidenceError('live_schedule_route_configuration_changed')`. The tick then records a refused occurrence and never raises. Put the guard before the legacy branch and the comprehension at `store.py:222-235`, with the C1 change.
- Regression test first: `tests/test_source_selection_live.py::test_scalar_recorded_route_authority_is_a_refused_occurrence`.
  - Input: parametrize `'5'`, `'true'`, `'1.5'`, plus controls `'"text"'` and `'[1]'`; after `owner.configure(config(), HUMAN, expected_version=0, live=True)`, run the SQL update, then `owner.tick(WORKER)`.
  - Expected: `[(o['status'], o['reason']) for o in created_occurrences] == [('refused', 'live_schedule_route_configuration_changed')]`, `tasks.list(HUMAN) == []` and no exception.
- Scope: the tick only. The worker rebuild (`worker.py:321`) cannot be reached first, because the digest check at `worker.py:313` comes before it, so leave it.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C14","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C15","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C16","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C18","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
