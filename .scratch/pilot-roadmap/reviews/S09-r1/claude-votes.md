# S09 round 1 blind votes

Twelve fresh independent voters, two per candidate, with no inherited context and no access to other votes. Required voter labels claude-1/claude-2 are report labels. Managed database/dependency invocations were serialized by lead clearance; independent preparation ran in waves of at most three voters. The approved hunt schedule was L1/L2/L3 together, followed by fresh L4 on the first free slot.

| Candidate | claude-1 | claude-2 | Tally severity |
|---|---|---|---|
| C1 | REAL / BLOCKER | REAL / BLOCKER | BLOCKER |
| C2 | REAL / BLOCKER | REAL / BLOCKER | BLOCKER |
| C3 | REAL / BLOCKER | REAL / BLOCKER | BLOCKER |
| C4 | REAL / MINOR | REAL / MINOR | MINOR |
| C5 | REAL / MINOR | REAL / MINOR | MINOR |
| C6 | REAL / BLOCKER | REAL / BLOCKER | BLOCKER |

Each vote has own_repro=true. C4 uses synthetic injected owner failures and is MINOR. C3 voters disclose bulk historical seeding and independently establish a producible public history within installed limits. This is the review tally, not an implementation completion or a Validator acceptance decision.

## C1 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

AC5 exposes `LocalRuntime.tick(actor, TickBounds)`; AC6 requires at most `max_concurrency` executions at once for each tick. `TickBounds` itself documents per-tick concurrency budgets.
At pinned head `a9aa0c0b9a2758da377cc84a8099bc29b60d3234`, `src/smi_runtime/runtime.py:300` computes free slots from `self.settings.tick.max_concurrency`, ignoring the supplied bounds.
My independent probe normally submitted two fixture tasks through `Harness.queue(2)` and used the real runtime/task owners and workers with a trusted observation gate. With startup concurrency 2, `tick(RUNTIME, TickBounds(2, 1, 1, 5))` allowed both worker calls to overlap. This is a real public-interface input, not synthetic stored state.

Probe: `C1-claude-1-probe.py::test_explicit_tick_concurrency` in this directory.
Command (run from the review tree, after lead DB clearance):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C1-claude-1-pytest-temp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C1-claude-1-probe.py
```
Literal output, managed run `review-20261124215232-12202`:
```text
>       assert peak <= bounds.max_concurrency
E       assert 2 <= 1
E        +  where 1 = TickBounds(max_tasks=2, max_polls=1, max_concurrency=1, max_seconds=5).max_concurrency
1 failed, 1 warning in 1.35s
```
The warning was pytest's unknown `cache_dir` option after disabling its cache provider; setup and execution completed. BLOCKER follows REVIEW.md's acceptance-criterion-failure rule. The common `_refill` path affects initial admission and subsequent refills. The runtime module is new in the reviewed range.

## C1 — claude-2

Vote: REAL
Severity: BLOCKER
Voter: claude-2
own_repro: true

AC5 specifies LocalRuntime.tick(actor, TickBounds); AC6 requires at most max_concurrency run_one executions at once for each tick. TickBounds itself documents per-tick concurrency budgets. This is a documented public call, not synthetic input.
At review head a9aa0c0b9a2758da377cc84a8099bc29b60d3234, runtime.py:300 uses self.settings.tick.max_concurrency instead of bounds.max_concurrency; the pool has two configured slots.
My independent probe queues two tasks through the existing Harness.queue public submission path, holds their real OfflineTaskWorker.run_one calls at the observation hook, and invokes tick(RUNTIME, TickBounds(2, 1, 1, 1)) on a runtime configured for concurrency two.
The workers are released and awaited before the assertion. No owner eligibility or execution implementation is stubbed.
Probe: C1-claude-2-probe.py::test_explicit_tick_bound_controls_worker_overlap
Command:
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C1-claude-2-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C1-claude-2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C1-claude-2-probe.py
```
Literal output (managed run review-20261124215320-13453):
```text
>       assert peak <= 1
E       assert 2 <= 1
1 failed, 1 warning in 1.31s
```
First attempt failed collection with ModuleNotFoundError: conftest; adding an explicit tracked tests import path corrected the probe. The remaining warning was PytestConfigWarning: Unknown config option: cache_dir.
The shared _refill path governs initial admission and subsequent refills, so each ignores the explicit lower concurrency budget. AC6 fails on reachable public input, meeting REVIEW.md's BLOCKER criterion.

## C2 — claude-1

Vote: REAL
Severity: BLOCKER
Voter: claude-1
own_repro: true

AC9 explicitly requires at least `cadence_seconds` since the workspace's last successful run; R51 covers two instances. No constraint relaxes that cadence.
At `src/smi_runtime/runtime.py:418`, both cadence timestamp and cursor are read before the workspace lock; line 432 uses that snapshot without rereading after lock acquisition.
Independent probe: `C2-claude-1-probe.py::test_cadence_is_rechecked_under_workspace_lock`.
The probe pauses one instance immediately after its real store read, completes the other instance's real tick, then releases the first. PostgreSQL locks, records and lifecycle operations remain real.
Real reachable input: two runtime instances for one workspace, valid cadence 3600/max_items 1, two expired observations. The pause selects a possible process scheduling interleaving, not an invalid stored value.
Command (from pinned review head):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-1-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-1-probe.py
```
Literal output:
```text
C2 independent: {'cadence_seconds': 3600, 'successful_runs': 2, 'finished_at': ['2026-10-28T10:00:00+00:00', '2026-10-28T10:00:00+00:00'], 'expired_per_run': [1, 1], 'attempted': [1, 1]}
E       AssertionError: second successful run must wait for workspace cadence
E       assert 2 == 1
1 failed, 1 warning in 1.60s
```
Managed run `review-20261124215354-14464`; failure is the intended cadence assertion. Warning: unknown pytest `cache_dir` option with cacheprovider disabled. Source tree stayed clean.
BLOCKER follows REVIEW.md: AC9 fails on the documented multi-instance path. Cadence failure is independently reproduced; cursor staleness follows the same pre-lock snapshot use.

## C2 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

AC9 requires at least `cadence_seconds` since the workspace's last successful maintenance run; R51 applies the cadence across two instances. This acceptance criterion fails on a reachable two-instance schedule.
Location: `src/smi_runtime/runtime.py:418-432`: timestamp/cursor are read before the try-lock, and acquiring the lock does not refresh them.
The independent probe uses two public LocalRuntime instances, real owners and PostgreSQL. A pause after a real store read models ordinary process preemption; it introduces no fabricated stored input or owner result. One runtime finishes before the paused runtime takes the released lock.
Command (lead cleared; managed run `review-20261124215441-15496`, pinned head `a9aa0c0`):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-2-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C2-claude-2-probe.py::test_cadence_revalidated_after_workspace_lock
```
Literal output:
```text
captured_last_success=None
cadence_seconds=3600
attempted=[1, 1]
successful_runs=2
successful_finish_times=['2026-10-28T10:00:00+00:00', '2026-10-28T10:00:00+00:00']
sequential_control_attempted=0
E           AssertionError: second runtime ran within the workspace maintenance cadence
E           assert 2 == 1
```
The sequential control skips correctly. This independently establishes the cadence breach; the cursor consequence was not separately probed. Relevant runtime/store files equal endpoint `9ac635e`; source status is unchanged.

## C3 — claude-1

Vote: REAL
Severity: BLOCKER
Voter: claude-1
own_repro: true

AC8 and binding constraint 14 require saved D/B pairs without a result to be handled across ticks and restarts; neither allows an oldest-5000 lifetime horizon.
At runtime.py:384 the runtime reads collected_windows without pagination. polling/store.py:113 selects the oldest 5000 before runtime filters completed requests; later ticks cannot advance it.
Independent PostgreSQL probe at a9aa0c0b9a2758da377cc84a8099bc29b60d3234 collected B and D through real run_due with simulated HTTP, then bulk-seeded older history.
Reachable history: 50 topics (MAX_TOPICS=50), <=100 activations/topic (installed activation limit), <=102 windows/topic (MAX_WINDOWS=1000), <=102 occurrences/topic (limit=1000).
The historical activations each collect one empty window and are deactivated; cushion's final activation also collects B and D. All historical times fit the public seven-day window and cadence. This state is producible through public configure/activate/run_due/deactivate; seeding abbreviates that history, so the synthetic-input severity ceiling does not apply.
Command: sh /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C3-claude-1-run.sh
Managed run: review-20261124215713-18557; lead granted exclusive DB clearance. Literal output:
```text
C3 independent: topics=50 max_activations=100 max_windows=102
C3 independent: saved=5002 visible=5000 baseline_visible=False detection_visible=False
C3 independent: fresh_instance_attempts=[0, 0] assessments_before_control=0 direct_detect_succeeds=True
E       AssertionError: AC8 requires the saved target pair to be processed after restart
E       assert 0 == 1
1 failed, 4 warnings in 4.17s
```
The real detect control succeeds for the omitted pair. Both fresh instances silently create zero assessments, violating AC8. The range introduces both the capped public read and its sole unpaged runtime consumer; endpoint and pin have identical affected product files.

## C3 — claude-2

Vote: REAL
Severity: BLOCKER
Voter: claude-2
own_repro: true

Evidence:
- Contract AC8 requires saved D/B pairs without the exact request result to be found on each tick and after restart; constraint 14 restates this without a lifetime-prefix exception.
- At pin a9aa0c0b9a2758da377cc84a8099bc29b60d3234, polling/store.py:112–114 caps the oldest workspace occurrences before runtime.py:395–402 finds baselines and removes completed requests. Neither read nor runtime has a cursor.
- Independent probe: `C3-claude-2-probe.py::test_history_does_not_hide_valid_new_pair`; literal output is retained in `C3-claude-2-output.txt`.
- Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C3-claude-2-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C3-claude-2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C3-claude-2-probe.py`
```text
limits={'topics': 6, 'max_activations': 1, 'max_occurrences': 1000, 'windows': 5002}
visible=5000 target_baseline_visible=False target_detection_visible=False prior_results=4995
volume_turns=[('healthy', 0, 0), ('healthy', 0, 0), ('healthy', 0, 0)] target_result=False
public_detect_control=True target_result_after_control=True
1 passed, 4 warnings in 3.00s
```
- The first two volume turns use one instance; the third starts a new instance. The 4995 historical results leave assessment capacity for the target, which the public detect control successfully saves.
- Reachability: six topics fit MAX_TOPICS=50; each historical topic fits MAX_WINDOWS=1000 and the 1000-occurrence cap, with only one activation each. Normal repeated run_due collections can produce this history; no workspace-wide 5000-window retention limit exists. Thus this is a reachable AC8 failure, not a synthetic-only input class.
- Limitation: I bulk seeded the historical windows/results; I did not replay 5000 acquisitions. The target pair was collected through real run_due with simulated HTTP. No live provider was called.
- The baseline has no collected_windows method; the defect is introduced in the reviewed range. The single capped read and its unpaged volume consumer cover the reported instances.

## C4 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Review head: a9aa0c0b9a2758da377cc84a8099bc29b60d3234; runtime.py equals endpoint 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee.
- AC5 explicitly says a maintenance run in which a stage raises counts failed=1. AC7 and the decided list classify the exception as a component exception; they do not waive that count.
- runtime.py:462–463 rethrows EvidenceError without changing the turn count; :227 passes successful=failed == 0 to record_tick. store.py:66–69 uses this flag to update last_successful_tick_at.
- Independent probe: C4-claude-1-probe.py. It runs real LocalRuntime.tick, _maintenance, _maintain and RuntimeStore write methods against a recording fake connection, with correctly matching workspace/actor and valid settings. No actual database connection is opened by the probe.
- Input classification: SYNTHETIC. Stage owners inject EvidenceError('workspace_access_denied'); no installed invocation producing it in a correctly composed runtime is established. MINOR cap applies.
- All instances reproduced: expire, reconcile_orphans, KnowledgeStore.reconcile. OSError control takes the separate failure-counting branch.
- Command (lead clearance obtained; exit 0):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C4-claude-1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C4-claude-1-probe.py
```
Literal probe output (also C4-claude-1-probe.log):
```text
expire/EvidenceError: state=blocked failed=0 reason=workspace_access_denied maintenance_succeeded=False tick_successful=True calls=expire
reconcile_orphans/EvidenceError: state=blocked failed=0 reason=workspace_access_denied maintenance_succeeded=False tick_successful=True calls=expire,reconcile_orphans
reconcile/EvidenceError: state=blocked failed=0 reason=workspace_access_denied maintenance_succeeded=False tick_successful=True calls=expire,reconcile_orphans,reconcile
expire/OSError: state=failing failed=1 reason=runtime_component_failed maintenance_succeeded=False tick_successful=False calls=expire
```

## C4 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract AC5 explicitly says a maintenance run in which a stage raises counts `failed = 1`; AC7 additionally requires EvidenceError to block the component with its code.
- The decided list classifies maintenance stage errors as component errors; it does not remove the explicit maintenance failed-count rule.
- `src/smi_runtime/runtime.py:462` rethrows EvidenceError without `turn.fail`, unlike the adjacent local-failure catch. This shared catch covers all three maintenance stages.
- `src/smi_runtime/runtime.py:227` records `successful=failed == 0`, so the missing count advances last_successful_tick_at (AC10).
- Independent probe uses real PostgreSQL and a synthetic expire seam raising workspace_access_denied after checking the supplied workspace and bound. No normal installed path producing this exact refusal was established; MINOR cap applies.
- Review head a9aa0c0b9a2758da377cc84a8099bc29b60d3234; runtime product files match endpoint 9ac635e. Runtime module absent at base 1c48ead.
- With lead clearance, ran the command below; managed run review-20261124220024-22833 exited 1 at the AC5 assertion. Temporary schema dropped in finally.
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C4-claude-2-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C4-claude-2-probe.py
```
```text
C4_INDEPENDENT {"component": {"attempted": 0, "busy": 0, "failed": 0, "next_due": null, "reason": "workspace_access_denied", "state": "blocked", "waiting": 0}, "last_successful_after": "2026-10-28T10:00:00+00:00", "last_successful_before": null, "maintenance_succeeded": false, "synthetic": true, "top_failed": 0}
AssertionError: AC5: a maintenance stage raise must count failed=1
```
- Initial probe setup failure (missing required tasks keyword) is separately recorded in C4-claude-2-setup-failure.txt; corrected probe supplies tasks=None for maintenance-only settings.

## C5 — claude-1

# C5 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (21 lines):
- AC16 requires current architecture/operator docs; S09 scope ships a supervised local process. Constraint 7 requires launchd/systemd definitions.
- docs/README.md calls architecture the current system and the user guide the complete implemented-workflow manual, so these are active operator paths.
- The three obsolete clauses contradict the installed runtime and the positive documentation at architecture:24 and user-guide:90/176.
- Their presence at baseline is confirmed below. They become false when this range installs continuous runtime; no product-file difference exists between endpoint and review pin.
- Runtime CLI `_run` calls `runtime.run(stop)`; the runtime calls public scheduling/task/polling operations. No live acceptance is inferred.
- The email and live-readiness qualifications are not disputed. Severity follows REVIEW.md's explicit MINOR classification for doc drift.
- Probe: `python3 OUT/C5-claude-1-probe.py` (OUT is this artifact directory). Literal output:
```text
HEAD=a9aa0c0b9a2758da377cc84a8099bc29b60d3234
docs/architecture.md:44: Runtime supervision and email transport stay uninstalled.
baseline_contains_clause[docs/architecture.md]=True
docs/campaigns.md:446: Continuous deployment of a scheduler or dispatcher stays future work.
baseline_contains_clause[docs/campaigns.md]=True
docs/user-guide.md:990: this guide supplies no continuous process.
baseline_contains_clause[docs/user-guide.md]=True
docs/architecture.md:24: The optional `smi-runtime run` process calls these same public operations continuously
docs/user-guide.md:176: ExecStart=uv run --locked smi-runtime run --config pilot.toml
docs/user-guide.md:90: ### 2.4 Continuous local runtime
pyproject.toml:11: smi-runtime = "smi_runtime.cli:main"
```
- No database, full-suite or live-provider call was needed; check records were read instead. This independently reproduces the documentation defect, not runtime execution.

## C5 — claude-2

Vote: REAL
Severity: MINOR
Voter: claude-2
own_repro: true

Evidence:
- AC16 requires the runtime architecture and operator documentation; AC13 and constraint 7 require shipped launchd/systemd definitions. Repository guidance requires docs to match current implementation.
- At pin a9aa0c0b9a2758da377cc84a8099bc29b60d3234, the active architecture, campaign and operator docs retain all three contradictory clauses. These are real operator-facing files, not synthetic input.
- `src/smi_runtime/runtime.py:479–483` implements the continuous tick loop; `docs/architecture.md:24` documents supervision, and `docs/user-guide.md:176` supplies the service command. Section 19 itself links to that continuous runtime at line 984.
- Own reproduction: `sh C5-claude-2-probe.sh` from the review checkout, exit 0; literal output:
```text
a9aa0c0b9a2758da377cc84a8099bc29b60d3234
docs/architecture.md:44:It gives no evidence of language, quality or semantic detection. Runtime supervision and email transport stay uninstalled.
docs/campaigns.md:446:A durable refusal from a source or configuration stays historical. It is never silently retried under a different configuration. Task completion or publication does not regenerate or change any shortlist. Explicit regeneration and keyword due ticks are installed. Continuous deployment of a scheduler or dispatcher stays future work. See [ADR 0010](adr/0010-save-before-coverage-discovery-admission.md).
docs/user-guide.md:990:**Status.** The software is installed and disabled by default. Live readiness and the current acceptance of the account, the use rights and the commercial terms are not verified. This is separate from the offline manual poll, the registered keyword schedules and the acquisition task authority. There is no `smi-review --live-x` flag, and this guide supplies no continuous process.
docs/architecture.md:24:The optional `smi-runtime run` process calls these same public operations continuously, under one configured automation. It is one process with one main loop and a bounded thread pool for task executions. PostgreSQL stays the only durable work source. There is no broker, workflow engine or separate service for each component. A service manager (launchd or systemd, as the [operator guide](user-guide.md#24-continuous-local-runtime) documents) restarts the process. The review server does not start or stop it. See [the runtime owner](../src/smi_runtime/AGENTS.md).
docs/user-guide.md:176:ExecStart=uv run --locked smi-runtime run --config pilot.toml
```
- Base inspection confirms these clauses existed when the runtime was absent; the reviewed range creates the contradiction by shipping and documenting it elsewhere. The live-readiness and email qualifications remain valid and are not challenged.
- Classification follows REVIEW.md's explicit MINOR rule for doc drift. No database, provider or full-suite command was run; the supplied check records were inspected.

## C6 — claude-1

Vote: REAL
Severity: BLOCKER
Voter: claude-1
own_repro: true

Evidence:
- AC5 requires the first failed-item code; AC10 says health values come from that instance's own configuration and last turns. AC15/R33 requires registry agreement.
- At pin a9aa0c0b9a2758da377cc84a8099bc29b60d3234, runtime.py:355 forwards installed task failure codes; codes.py:106 omits input_changed; store.py:131–134 replaces that runtime-written reason and state.
- Independent probe: C6-claude-1-probe.py::test_installed_failure_code_is_preserved_in_health.
- Real input: submit an offline campaign task using installed public owners, edit the saved local manifest's items before execution, tick, wait, then tick to harvest. No stored-state tampering or invented exception.
- tests/test_tasks.py::test_changed_manifest_and_live_route_cannot_dispatch_live_work already covers this installed input_changed path.
- Managed DB execution was authorized by lead; run review-20261124220139-24535; literal output retained in C6-claude-1-output.log:
```text
task_outcome={"failure": {"code": "input_changed", "phase": "collection"}, "outcome": "failure"}
last_turn={"failed": 1, "reason": "input_changed", "state": "healthy"}
health={"reason": "runtime_reason_unrecognized", "state": "unrecognized"}
E           AssertionError: assert 'runtime_reason_unrecognized' == 'input_changed'
1 failed, 1 warning in 1.30s
```
- BLOCKER follows REVIEW.md: a reachable installed path fails AC10. AC15's unknown-value fallback does not authorize losing a known owner reason that AC5 requires the runtime to record.
- Full suite was not rerun; provided check records show expected protected-change guard failures and supplied suite log shows 4337 passed.

## C6 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Head: a9aa0c0b9a2758da377cc84a8099bc29b60d3234; no source edits.
- AC5 requires the first failed-item code as the healthy component reason; AC10 requires health values from that instance's last turns. AC15/R33 requires emitter/consumer registry agreement.
- `runtime.py:355` forwards installed task failure codes; `codes.py:106` omits those codes from STORED_REASONS; `store.py:131–134` consequently replaces both the state and reason.
- Independent probe `C6-claude-2-probe.py` submits real campaign tasks through installed owners, changes a manifest or supplies an invalid account ID, executes the real worker, and reads tick/health. No stored-data tampering, invented exception, or live provider call.
- Both paths already exist in tracked `tests/test_tasks.py:116–149`; these are real inputs under REVIEW.md's definition, despite the offline fixture provider's synthetic data label.
- Command (after explicit lead clearance):
```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C6-claude-2-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C6-claude-2-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/C6-claude-2-probe.py
```
- Literal observations from managed run `review-20261124220222-25446` (full output in `C6-claude-2-output.txt`):
```text
{"case": "manifest", "health_reason": "runtime_reason_unrecognized", "health_state": "unrecognized", "in_registry": false, "task_failure": "input_changed", "tick_failed": 1, "tick_reason": "input_changed"}
F{"case": "mapping", "health_reason": "runtime_reason_unrecognized", "health_state": "unrecognized", "in_registry": false, "task_failure": "normalization_failed", "tick_failed": 1, "tick_reason": "normalization_failed"}
2 failed, 1 warning in 1.97s
```
- BLOCKER follows REVIEW.md because this violates AC10 on normal emitted owner failures; the fallback for deliberately unknown stored codes does not authorize loss of installed runtime-emitted reasons.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
