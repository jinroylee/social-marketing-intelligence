# S11 review round 1 — hunter L3 (composition and regression)

Tree HEAD f8bd834 (product code 5781c1e). Scope `8ca1200..5781c1e -- src tests tools docs pyproject.toml implementation-roadmap`.
Probe file: `OUT/scratch-L3/test_probe_l3.py` (outside the tree). It ran through the managed wrapper with
`-c <tree>/pyproject.toml --rootdir <tree> -p conftest` (runs review-20261130134442-49861 and review-20261130134626-52540).
None of the findings below is on the decided list.

---

## S11-RK-L3-1 — A selection policy added after a post-S11 live activation runs scheduled live tasks without a new activation

- **Class:** composition-order / behaviour-change (material change not compared)
- **Severity:** MAJOR
- **Input:** REAL. The operator activates a live schedule (`configure(..., live=True)`) with no `[offline.selection]` table, then adds `[offline.selection]` to the pilot TOML. Both steps are documented operator actions.
- **Location:**
  - `src/smi_tasks/store.py:231-235`: the tick builds the current authority with `key in recorded or key not in ('capability', 'selection_policy')`. A `selection_policy` key that is absent from the recorded authority is therefore dropped before the comparison, for every authority and not only for a pre-S11 one. The legacy branch at `store.py:222-227` is the only branch that should drop it.
  - `src/smi_tasks/store.py:247`: `scope.update(configuration)` still writes the unactivated `selection_policy` into the task scope.
  - `src/smi_tasks/worker.py:320-324`: the worker rebuild copies `selection_policy` only when the recorded authority has it, so the dispatch check passes too.
- **Expected:**
  - Spec §Data migration: "new versions require new approval/activation as material".
  - AC9: "A live schedule activated after S11 records ... the selection policy when one is configured, in its route authority".
  - AC10: "A scheduled live tick whose recorded authority differs from the current authority ... is refused with ... `live_schedule_route_configuration_changed`".
  - S11-G9: "only live schedules record and compare them for activation".
  - docs/tasks.md:566: "It denies a changed route version, hash, path, limits or policy".
  - The symmetric cases are refused: a removed policy (R79 second test) and a newly added `discovery_policy` (control probe below).
- **Actual:** the tick is admitted. The task scope pins the new policy, the worker dispatches, and the live record is ranked under a policy that no activation recorded.
- **Reproduction:** `test_probe1_policy_added_after_post_s11_live_activation` (it fails on its expected-refusal assertion). Literal output:
  ```
  PROBE1 recorded authority keys: ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version']
  PROBE1 occurrence: {'status': 'submitted', 'reason': None, 'task_id': '6ad5eb48-c69a-4ad0-948c-11d761c1b123'}
  PROBE1 task scope selection_policy: {'method': 'bounded-recency-engagement-v1', 'version': 'pilot-selection-1', ... 'recency_bucket_days': 1, 'unknown_disposition': 'after_known'}
  PROBE1 outcome: usable_update selection: {'status': 'recorded', 'policy': {... 'pilot-selection-1' ...}, ..., 'ranked_count': 1, 'omissions': []}
  PROBE1 observation priority/rank: selection_policy 1
  E       AssertionError: assert None == 'live_schedule_route_configuration_changed'
  ```
  The control `test_probe1_control_discovery_policy_added_after_activation` adds a `DiscoveryPolicy` after the same activation and passes. Its output: `PROBE1-CONTROL occurrence: {'status': 'refused', 'reason': 'live_schedule_route_configuration_changed', 'task_id': None}`.
- **All instances:** there is one comparison filter (`store.py:233`) and one rebuild filter (`worker.py:323`). Both are asymmetric for `selection_policy`. `capability` is always present in a post-S11 recorded authority, so it is not affected. No test covers "policy added after a post-S11 activation". R78 covers only the pre-S11 authority.

---

## S11-RK-L3-2 — On a supplemented live task the run checkpoint loses `selection`, and the task read says `not_started`

- **Class:** composition-order (new checkpoint key inside a pre-existing collector wrapper)
- **Severity:** MAJOR
- **Input:** REAL. This is a live keyword task with `[offline.supplementation]`, `[offline.selection]` and an approved `profile_supplement` target, which is the documented nickname-supplementation path (registry entry `brightdata-tiktok-profile`, `task_supplementation`).
- **Location:**
  - `src/smi_tasks/supplementation/__init__.py:143-147`: `ProfileSupplementation.collect` wraps the primary terminal checkpoint as `{'primary': <checkpoint>, 'supplementation_phase': 'select'}`.
  - The stop paths at `:150`, `:156`, `:165`, `:168`, `:171`, `:174` and `:179` return that wrapped checkpoint.
  - `:194-198`: a profile dispatch replaces the checkpoint with the profile collector's `{'profile_result': ...}`.
  - `src/smi_ingestion/support/reader.py:142,152`: `run_selection` reads only a top-level `checkpoint.selection`, so it returns None.
  - `src/smi_tasks/store.py:468`: the task read then reports `not_started`.
- **Expected:**
  - AC8: "Run checkpoint. It holds `selection: {policy_digest, ranked, omitted}`". `recorded` is the status for a task whose run recorded a selection, and `not_started` is for "queued, waiting before its first collect, or skipped by discovery history" (S11-G6, docs/tasks.md:237).
  - AC7/R87: an out-of-window live record "is omitted with `outside_query_scope`" in the task read.
- **Actual:**
  - When the profile call is made, the checkpoint ends as `{'profile_result': 'returned'}`. The selection basis is lost, and the task read says `not_started` with `ranked_count: 0`, but the primary observation has `selection_rank: 1`.
  - When supplementation stops, the selection is nested under `primary`. The `outside_query_scope` omission is invisible, and the task read says `not_started`.
- **Reproduction:**
  - `test_probe2_supplemented_live_task_selection`:
    ```
    PROBE2 outcome: usable_update supplementation reason: field_observed
    PROBE2 run checkpoint: {'profile_result': 'returned'}
    PROBE2 primary observation rank: 1
    PROBE2 task read selection: {'status': 'not_started', 'policy': {...}, 'capability': {...}, 'ranked_count': 0, 'omissions': []}
    E       AssertionError: assert 'not_started' == 'recorded'
    ```
  - `test_probe2b_supplemented_live_task_out_of_window_omission` (`create_time='2026-11-20T00:00:00Z'`):
    ```
    PROBE2B outcome: no_usable_update http calls: 1 supplementation reason: source_support_unavailable
    PROBE2B run checkpoint: {'primary': {'phase': 'completed', 'selection': {'ranked': [], 'omitted': [[1, 'outside_query_scope']], 'policy_digest': '886bad7d...'}}, 'supplementation_phase': 'select'}
    PROBE2B task read selection: {'status': 'not_started', ..., 'ranked_count': 0, 'omissions': []}
    ```
  - Control `test_probe2_control_unsupplemented_live_task_selection` (same route and policy, no `profile_supplement`) gives `'status': 'recorded', ... 'ranked_count': 1`.
- **All instances:**
  - Every terminal exit of `ProfileSupplementation.collect`: 8 stop returns plus the dispatched profile batch.
  - `EvidenceStore.close_selection` (`evidence.py:309`) reads the same top-level key, so it can never add an omission on this path either. On the live route this has no visible effect today, because the one ranked record is always collected.
  - No S11 test runs a supplemented task with a selection policy.

---

## S11-RK-L3-3 — A supplied-reference (`fixture-json`) task admitted after S11 reads `legacy_unrecorded`

- **Class:** behaviour-change / doc-drift
- **Severity:** MINOR
- **Input:** REAL. Any campaign or proposal task on the `fixture-json` route, which is the default offline manifest in `tests/test_tasks.py` and the documented supplied-reference path.
- **Location:** `src/smi_tasks/store.py:452-453`. A missing `scope.capability` always gives `legacy_unrecorded`, and AC9 requires the `fixture-json` scope to stay byte-identical, so it never has a pin.
- **Expected:**
  - S11-G6: "'legacy unrecorded' is only for tasks admitted before S11".
  - docs/tasks.md:239: "`legacy_unrecorded`: a task admitted before the capability pin existed".
  - AC8's parenthetical: "(admitted before S11)".
- **Actual:** a task submitted and run at head reports `legacy_unrecorded`.
- **Reproduction:** `test_probe3_post_s11_fixture_json_task_selection` (passes, prints):
  ```
  PROBE3 route: fixture-json selection: {'status': 'legacy_unrecorded'}
  PROBE3 after run: usable_update {'status': 'legacy_unrecorded'}
  ```
- **Note:**
  - The contract itself defines `legacy_unrecorded` as "a task without a capability pin" and also keeps `fixture-json` scopes unpinned. The code follows the first rule, and the documented meaning (pre-S11 only) is then false for every new supplied-reference task.
  - Either the read needs a non-discovery status, or docs/tasks.md:239 and source-integrations.md:40 need to state that supplied-reference tasks also read `legacy_unrecorded`. The owner decides which.

---

## S11-RK-L3-4 — Stale prose: the offline keyword order and the live-authority contents that S11 changed

- **Class:** doc-drift
- **Severity:** MINOR
- **Input:** REAL (tracked docs).
- **Instances:**
  1. `docs/tasks.md:180`: "Results follow the response order of the source, with one selected record for each simulated page and request." This is unconditional. With `[offline.selection]` the results follow the policy order (AC7). The same section's bullet at :193 was qualified ("when the task has no selection policy"), but this sentence was not. R43's grep (`source order`) misses it because of the wording "response order of the source".
  2. `docs/user-guide.md:599`: "The results follow the order of the source response, with one simulated record for each page and request." This is the same stale statement in the user guide, which AC13 does not list. CLAUDE.md requires docs to match the code.
  3. `docs/tasks.md:556-563`: "The authority contains these items:" lists adapter/version, manifest path/hash, limits, provider/schema and freshness/processing policy. It does not list the capability pin or the selection policy, which a post-S11 activation now records (`contracts.py:48-53`, AC9). docs/tasks.md:250 and data-model.md:1508 state the new keys, so the enumerated list now contradicts them. :566 "It denies a changed ... policy" is also false for an added selection policy (see S11-RK-L3-1).
  4. `docs/roadmap.md:58` (weaker): "Accepted capability extensions ... beyond installed bounds" still lists "Selection by recency, engagement ... and trend" without stating that recency and engagement ordering inside one bounded sample is now installed. Only trend and cross-route selection remain beyond bounds. This is the same class as the `docs/implementation-spec.md:42` update that S11 made.
- **Reproduction:**
  ```
  $ git grep -n "response order of the source\|order of the source response" -- docs
  docs/tasks.md:180:Results follow the response order of the source, with one selected record for each simulated page and request. ...
  docs/user-guide.md:599:... The results follow the order of the source response, with one simulated record for each page and request. ...
  $ sed -n 558,563p docs/tasks.md      # authority list: no capability / selection_policy item
  ```
  This is set against `KeywordFixtureCollector._rank` (keyword_fixture.py:124-127) reordering `selected` when `self.selection` is set, and against R2's expected order `[2, 1, 8, 3, 4, 7]`.
- **Not reported:** `implementation-roadmap/traceability.md:40` ("Future beyond installed fixture/source-order selection") and `specs/11-*.md` "Status: planned". Every spec and the traceability table keep their planning text after shipping (no earlier ticket changed them), so this is a planning-record convention, not drift.

---

## Probes run without a finding

- **Cap after filter:** R2 and R3 (order first, then the record limit). The worker stops at `records_used >= max_records` after the collector has ranked the whole sample. The policy never adds a record that the scope match rejects (`outside` is built before `_rank`).
- **Legacy live authority (pre-S11) plus an added policy (R78 path):** read `store.py:222-227` and `worker.py:320-324`. This path is correct.
- **`_capability_refusal` order:** it runs only for `queued` tasks, before `start_run`, the live gates and the history decision. The digest-mismatch fall-through keeps `task_configuration_changed`.
- **Crash between `close_selection` and the `publication_prepared` checkpoint:** a resume would meet `checkpoint.selection != saved` and append `invalid_discovery_checkpoint`. This needs a process crash and is synthetic. It does not change the task failure code (`issues[0]`). Not reported.
- **Regressions:** `TaskExecution` now selects only `outcome`, and no other column of that row is used. `compose`'s `x.fixture is not None` guard is a no-op, because settings.py:297 already refuses an enabled simulated `x_recent` without a fixture. The `fixture-json` window refusal existed at base (`git show 8ca1200:src/smi_tasks/store.py` line 261). `OfflineRoute.capability()` callers are unchanged (R51).
- **Supplementation without `profile_supplement`, and cost-controlled live dispatch with a policy:** the selection is recorded (control probe).
