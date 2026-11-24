# S09 round 1 candidates

Merged from four fresh independent lenses. Base: 1c48eadbc34189cbf865c9ba261a7db10a37949e. Code endpoint: 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee. Activated pin: a9aa0c0b9a2758da377cc84a8099bc29b60d3234, with identical product-scope files. Baseline evidence: baseline-check.md. No votes are included.

## C1 — Explicit per-tick concurrency bound is ignored

Lens(es): L1, L2, L3
Tag: composition-order / spec-intent
Proposed severity: BLOCKER
Location: src/smi_runtime/runtime.py:300 (pool created at :125–128)

Expected: AC5 exposes tick(actor, TickBounds); AC6 limits concurrent run_one executions to max_concurrency for each tick.

Actual: With configured pool concurrency 2 and explicit valid TickBounds.max_concurrency=1, two real worker calls execute concurrently. _refill reads settings.tick.max_concurrency instead of bounds.max_concurrency.

Reproduction input: REAL: documented public tick/TickBounds call with normally submitted tasks. Trusted observation hooks hold worker calls to expose overlap.

PRE-EXISTING: NO. git show at 1c48ead confirms the runtime module is absent; for C3, collected_windows is absent too. See baseline-check.md.

Decided-list check: No decided finding is reopened.

All instances: The shared _refill calculation affects initial admission, refills after each later component and final blocking refill. Pool creation also fixes the upper capacity at startup; the demonstrated case is the smaller explicit bound being exceeded.

### Reproduction from L1

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-probes.py
```

```text
  L1-CONCURRENCY requested=1 observed_peak=2
  >       assert peak[0] <= 1
  E       assert 2 <= 1
  ```

### Reproduction from L2

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/test_L2_hostile.py
```

```text
L2 concurrency: 2 simultaneous calls with per-tick max_concurrency=1
>       assert len(entered)<=1
E       AssertionError: assert 2 <= 1
```

### Reproduction from L3

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3_probe_test.py -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-temp
```

```text
explicit_max_concurrency=1 observed_peak=2
E       assert 2 <= 1
```

Focused test selectors: `L1-probes.py::test_explicit_concurrency`, `test_L2_hostile.py::test_lower_tick_concurrency_is_observed`, `L3_probe_test.py::test_explicit_tick_concurrency`.

## C2 — Maintenance cadence decision and dataset cursor can be stale when the lock is acquired

Lens(es): L1, L3
Tag: composition-order / spec-intent
Proposed severity: BLOCKER
Location: src/smi_runtime/runtime.py:418, :432

Expected: AC9 permits maintenance only after cadence_seconds since the last successful workspace run; AC11/R51 require safe composition of two instances.

Actual: Both instances can read the old successful-run timestamp before either acquires the lock. After one completes, the other acquires the released lock and runs immediately using its stale timestamp and cursor. Two successful runs occur at the same trusted time with cadence_seconds=3600.

Reproduction input: REAL: two normally composed runtimes sharing a workspace. Deterministic pause after a real store read schedules a possible preemption; locks, owners, writes and records remain real.

PRE-EXISTING: NO. git show at 1c48ead confirms the runtime module is absent; for C3, collected_windows is absent too. See baseline-check.md.

Decided-list check: No decided finding is reopened.

All instances: Single pre-lock last-run read and post-lock _maintain sequence. Both the cadence decision and stored dataset cursor can be stale.

### Reproduction from L1

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-probes.py
```

```text
  L1-CADENCE same_clock_run_count=2 attempted=[1, 1]
  >       assert len(life.runs()) == 1
  E       AssertionError: assert 2 == 1
  ```

### Reproduction from L3

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3_probe_test.py -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-temp
```

```text
cadence_seconds=3600 same_clock_runs=2 attempted=[1, 1]
E       AssertionError: assert 2 == 1
```

Focused test selectors: `L1-probes.py::test_maintenance_due_race`, `L3_probe_test.py::test_maintenance_rechecks_cadence_after_lock`.

## C3 — Volume processing cannot see saved windows beyond a fixed oldest-5000 prefix

Lens(es): L1, L2, L3
Tag: composition-order / hostile-input / spec-intent
Proposed severity: BLOCKER
Location: src/smi_runtime/runtime.py:384; src/smi_monitoring/polling/store.py:101–114

Expected: AC8 and constraint 14 require saved D/B pairs without matching assessments to be discovered across ticks and after restart; there is no 5000-window lifetime cutoff.

Actual: collected_windows always selects the oldest 5000 workspace rows before baseline and completed-assessment filtering. There is no cursor and _volume never advances this prefix. Later saved D and B never enter the candidate set, even after older assessments are saved.

Reproduction input: REAL / publicly producible history, with bulk-seeded historical prefix in the probes: six topics, at most 1000 historical windows per topic, under the installed 50-topic limit. L2 and L3 collect the final target pair through real run_due with simulated HTTP; L3 separately verifies real detect succeeds. No probe performs all 5000 historical public acquisitions. Voters must assess this reachability and the synthetic-input ceiling independently.

PRE-EXISTING: NO. git show at 1c48ead confirms the runtime module is absent; for C3, collected_windows is absent too. See baseline-check.md.

Decided-list check: No decided finding is reopened.

All instances: One capped collected_windows query and its sole unpaged runtime volume consumer. It hides later baselines and targets across topics, later ticks, newly collected windows and restarts.

### Reproduction from L1

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-probes.py
```

```text
  L1-VOLUME total=5002 public_read=5000 newest_present=False
  >       assert str(newest['window_id']) in {w['window_id'] for w in read}
  E       AssertionError: assert 'f4d384d9-c0ea-46de-8794-7442f06b71b1' in {...}
  ```

### Reproduction from L2

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/test_L2_hostile.py
```

```text
L2 volume backlog: 5002 saved; 5000 visible; 0 of 2 newest visible
L2 volume ticks: 29 29 detect attempts; states healthy healthy
L2 target assessments after two ticks: 0
>       assert {w['window_id'] for w in targets} <= {w['window_id'] for w in visible}
E       AssertionError: assert {'03e5b94e-d2...08074876784c'} <= {'0009e4d9-ec...4fbe2e7', ...}
```

### Reproduction from L3

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3_probe_test.py -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-temp
```

```text
saved_windows=5002 selected_windows=5000 target_in_read=False runtime_assessments=0
public_detect_control=True repeat_attempted=[0, 0]
E       assert 0 == 1
```

Focused test selectors: `L1-probes.py::test_collected_window_horizon`, `test_L2_hostile.py::test_latest_saved_windows_remain_visible_above_5000`, `L3_probe_test.py::test_volume_after_oldest_5000_windows`.

## C4 — A maintenance EvidenceError leaves failed count zero and records the tick successful

Lens(es): L1
Tag: spec-intent / test-gap
Proposed severity: MINOR
Location: src/smi_runtime/runtime.py:462; success projection at :227

Expected: AC5 explicitly counts a maintenance run whose stage raises as failed=1. AC7 additionally classifies EvidenceError as blocked with its code.

Actual: The EvidenceError catch rethrows without incrementing maintenance.failed; tick reports blocked but failed=0 and consequently updates last_successful_tick_at despite the failed maintenance record.

Reproduction input: SYNTHETIC: expire is replaced at the test seam to raise workspace_access_denied for the correctly composed workspace. No normal installed invocation producing that specific error was established. Severity is capped at MINOR.

PRE-EXISTING: NO. git show at 1c48ead confirms the runtime module is absent; for C3, collected_windows is absent too. See baseline-check.md.

Decided-list check: The decided item/component classification remains accepted. New evidence concerns the separate explicit AC5 failed count and last_successful_tick_at, which the decided list does not waive.

All instances: Common _maintain EvidenceError catch covers expire, reconcile_orphans and KnowledgeStore.reconcile. OSError/OperationalError use a separate catch that increments failed.

### Reproduction from L1

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-probes.py
```

```text
  L1-MAINTENANCE-REFUSAL {'state': 'blocked', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': 'workspace_access_denied', 'next_due': None}
  >       assert result['failed'] == 1
  E       assert 0 == 1
  ```

Focused test selectors: `L1-probes.py::test_maintenance_owner_refusal_count`.

## C5 — Active human docs still say continuous runtime and supervision are absent

Lens(es): L3
Tag: doc-drift
Proposed severity: MINOR
Location: docs/architecture.md:44; docs/campaigns.md:446; docs/user-guide.md:990

Expected: AC16 requires active architecture and operator docs to describe the shipped runtime. architecture.md:24 and user-guide.md section 2.4 now describe the continuous process and service definitions.

Actual: Three active documents still say runtime supervision is uninstalled, scheduler deployment is future work, or the guide supplies no continuous process.

Reproduction input: REAL: tracked documentation read by operators.

PRE-EXISTING: NO. The three clauses existed at baseline, when runtime was absent; the inconsistency arises when this range ships it. Baseline checked with git show; see baseline-check.md.

Decided-list check: No decided finding is reopened.

All instances: All three active-document clauses listed in the literal grep output. Email/live-readiness qualifications are not claimed wrong. Planning snapshots are not included.

### Reproduction from L3

```sh
git grep -n -i -E 'Runtime supervision and email transport stay uninstalled|Continuous deployment of a scheduler or dispatcher stays future work|this guide supplies no continuous process' -- docs
```

```text
docs/architecture.md:44:It gives no evidence of language, quality or semantic detection. Runtime supervision and email transport stay uninstalled.
docs/campaigns.md:446:A durable refusal from a source or configuration stays historical. It is never silently retried under a different configuration. Task completion or publication does not regenerate or change any shortlist. Explicit regeneration and keyword due ticks are installed. Continuous deployment of a scheduler or dispatcher stays future work. See [ADR 0010](adr/0010-save-before-coverage-discovery-admission.md).
docs/user-guide.md:990:**Status.** The software is installed and disabled by default. Live readiness and the current acceptance of the account, the use rights and the commercial terms are not verified. This is separate from the offline manual poll, the registered keyword schedules and the acquisition task authority. There is no `smi-review --live-x` flag, and this guide supplies no continuous process.
```


## C6 — Runtime-written installed owner failure codes become unrecognized in health

Lens(es): L4
Tag: registry-drift
Proposed severity: BLOCKER
Location: src/smi_runtime/codes.py:106; src/smi_runtime/store.py:131–134; src/smi_runtime/runtime.py:340, :355

Expected: AC5 retains the first failed-item code; AC10 projects that instance last turn; AC15/R33 requires emitter/consumer registry agreement. The installed input_changed failure should remain identifiable in immediate health.

Actual: A normally admitted task whose local manifest changes fails with input_changed. Tick forwards and persists the code, but STORED_REASONS omits it, so health changes state to unrecognized and reason to runtime_reason_unrecognized without stored-data tampering.

Reproduction input: REAL: submit_campaign plus local manifest change before execution, an installed recovery path also covered in tests/test_tasks.py:134. No owner exception is invented.

PRE-EXISTING: NO. git show at 1c48ead confirms the runtime module is absent; for C3, collected_windows is absent too. See baseline-check.md.

Decided-list check: No decided finding is reopened.

All instances: All 27 installed task-lineage failure codes are absent from STORED_REASONS; runtime.py:355 forwards the codes. Alert item EvidenceError forwarding also lacks detection_request_conflict, monitoring_assessment_limit, monitoring_detection_request_limit and argument guards invalid_detection_request/invalid_monitoring_window_id. Alert guards were statically enumerated only; severity relies on the real task-manifest reproduction. Full code list follows.

Installed task failure codes:

```text
byte_limit_reached, discovery_selection_unassessable, evidence_unavailable, incomplete_input,
ingested_support_not_found, input_changed, interpretation_selection_limit,
invalid_interpretation_caption, invalid_interpretation_support, invalid_interpretation_value,
knowledge_preparation_method_changed, knowledge_preparation_request_conflict, knowledge_support_changed,
normalization_failed, offline_input_unavailable, processing_not_permitted, provider_snapshot_canceled,
provider_snapshot_failed, provider_snapshot_pending_limit, publication_request_conflict,
publication_support_unavailable, record_limit_reached, replay_unavailable, request_limit_reached,
source_unavailable, supplementary_source_failure, unsupported_task_route
```

### Reproduction from L4

```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/test_l4_registry.py
```

```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/test_l4_registry.py
```

```text
task_failure={"code": "input_changed", "phase": "collection"}
tick_component={"attempted": 0, "busy": 0, "failed": 1, "next_due": "2026-10-28T10:02:00+00:00", "reason": "input_changed", "state": "healthy", "waiting": 0}
health_component={"enabled": true, "last_attempt_at": "2026-10-28T10:01:00+00:00", "last_success_at": "2026-10-28T10:01:00+00:00", "next_due": "2026-10-28T10:02:00+00:00", "reason": "runtime_reason_unrecognized", "state": "unrecognized"}
E           AssertionError: assert 'runtime_reason_unrecognized' == 'input_changed'
1 failed, 1 warning in 1.24s
```

```text
byte_limit_reached, discovery_selection_unassessable, evidence_unavailable, incomplete_input,
ingested_support_not_found, input_changed, interpretation_selection_limit,
invalid_interpretation_caption, invalid_interpretation_support, invalid_interpretation_value,
knowledge_preparation_method_changed, knowledge_preparation_request_conflict, knowledge_support_changed,
normalization_failed, offline_input_unavailable, processing_not_permitted, provider_snapshot_canceled,
provider_snapshot_failed, provider_snapshot_pending_limit, publication_request_conflict,
publication_support_unavailable, record_limit_reached, replay_unavailable, request_limit_reached,
source_unavailable, supplementary_source_failure, unsupported_task_route
```

Focused test selectors: `L4-probes/test_l4_registry.py::test_real_task_failure_survives_runtime_health`.
