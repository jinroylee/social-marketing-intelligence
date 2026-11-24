# L3 findings

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/8e837e0bdfad442c887d1a03c4644869/tree`; HEAD `a9aa0c0b9a2758da377cc84a8099bc29b60d3234`; detached branch (empty `git branch --show-current`). Product range reviewed: `1c48ead..9ac635e`.

## Shared reproduction

The focused tests are `OUT/L3_probe_test.py`. Run all three, or append `::test_name` to select one:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3_probe_test.py -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L3-pytest-temp
```

Latest managed run: `review-20261124214516-5758`, role review, real PostgreSQL, no live providers. Log: `/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/runs/review-20261124214516-5758/stdout.log`. Literal summary: `3 failed, 3 warnings in 3.79s`. Initial runs had an external-test import setup error and a duplicate fixture request ID; the final run corrected those and fails at the three behavior assertions below. No source file was changed. Full suite was not rerun; staged record says 4337 passed.

## S09-R1-L3-1

- Class: composition-order.
- Severity: BLOCKER (AC6 fails).
- Location: `src/smi_runtime/runtime.py:300`.
- Expected: AC5 exposes `LocalRuntime.tick(actor, TickBounds)`; AC6 permits at most `max_concurrency` executions per tick. `TickBounds` documents itself as the per-tick task, poll, concurrency and time budgets. An explicit tighter concurrency input must restrict admission.
- Actual: `_refill` uses `self.settings.tick.max_concurrency`, ignoring the passed `bounds.max_concurrency`. With configured concurrency 2 and `tick(..., TickBounds(2, 1, 1, 2))`, two actual task-worker calls execute concurrently.
- Input: real. The public tick interface accepts this valid bounds object; tasks are queued through normal campaign submission and executed by the real `OfflineTaskWorker`. Events only hold the two worker calls at their existing before-run test seam so the overlap can be observed.
- Reproduction: shared command, test `test_explicit_tick_concurrency`. Literal output:

```text
explicit_max_concurrency=1 observed_peak=2
E       assert 2 <= 1
```

- All instances: the admission calculation at line 300 affects initial submission, refills after later components, and the final blocking refill. Pool creation at line 125 also uses configured concurrency, so raising a per-tick bound is constrained by the original pool size; the demonstrated defect is the lower explicit bound being exceeded.
- Baseline: new module/interface; not present at `1c48ead`. Not a decided finding.

## S09-R1-L3-2

- Class: composition-order.
- Severity: BLOCKER (AC9 fails).
- Location: `src/smi_runtime/runtime.py:418` (cadence read), `src/smi_runtime/runtime.py:432` (run without re-reading after lock).
- Expected: AC9 runs maintenance only when `cadence_seconds` have passed since the workspace's last successful maintenance. AC11 composes two runtime instances safely; R51 expects cadence to suppress another run within the interval.
- Actual: each instance reads last success and the dataset cursor before taking the maintenance lock. If B reads first, A then completes a successful run, and B subsequently acquires the now-free lock, B executes another full maintenance run immediately with the stale last-success and cursor. The lock prevents overlap but does not enforce the cadence or preserve the latest cursor across the check/acquire gap.
- Input: real concurrent runtimes. The reproduction pauses B immediately after its real public store read, executes A's real tick, and releases B. This schedules an ordinary process/thread preemption at an existing boundary; all maintenance owners, sessions, lock acquisition and records remain real.
- Reproduction: shared command, test `test_maintenance_rechecks_cadence_after_lock`. Literal output:

```text
cadence_seconds=3600 same_clock_runs=2 attempted=[1, 1]
E       AssertionError: assert 2 == 1
```

- All instances: one shared check/acquire gap; both the cadence result and the dataset cursor are stale. There is no check inside the acquired lock before `_maintain`.
- Baseline: new runtime maintenance orchestration; not present at `1c48ead`. Does not dispute the decided last-dataset cursor rule.

## S09-R1-L3-3

- Class: composition-order.
- Severity: MINOR (conservative synthetic-probe ceiling).
- Locations: `src/smi_runtime/runtime.py:384`; `src/smi_monitoring/polling/store.py:113`.
- Expected: AC8 reads saved D windows with an exact same-topic/activation baseline and no saved volume result, then detects them in end/ID order within the time budget. It has no workspace-wide 5,000-history cutoff. Constraint 14 explicitly requires finding saved pending windows after restart.
- Actual: `collected_windows` permanently returns the oldest 5,000 collected windows. Baseline and already-detected filters run later in `_volume`, and there is no page cursor. Pending later windows are therefore hidden forever, including a valid real B/D pair after restart. Repeating ticks rereads the same prefix and creates no assessment.
- Input: synthetic bulk historical rows plus a real final pair. The final B and D are created by `RecentPolling.run_due` using simulated HTTP, and real `QuantitativeAlerts.detect(D,B)` succeeds as a control. The probe bulk-seeds 5,000 preceding historical windows across five topics (1,000 per topic, six topics total), each in a different activation so none is a baseline pair. These sizes respect the installed 50-topic and 1,000-window-per-topic caps. Such historical identities can accumulate through activate/collect/deactivate, but the probe does not execute all 5,000 historical public operations, so severity is capped at MINOR.
- Reproduction: shared command, test `test_volume_after_oldest_5000_windows`. Literal output:

```text
saved_windows=5002 selected_windows=5000 target_in_read=False runtime_assessments=0
public_detect_control=True repeat_attempted=[0, 0]
E       assert 0 == 1
```

- All instances: the one unpaged owner query and its runtime caller. Both omission of later D and omission of its baseline follow from this same limit-before-filter ordering.
- Baseline: both APIs are new; not present at `1c48ead`. Not a decided finding.

## S09-R1-L3-4

- Class: doc-drift (stale prose only).
- Severity: MINOR.
- Location: `docs/architecture.md:44`.
- Expected: AC16 requires active architecture/operator docs to describe the shipped runtime, supervisor definitions and continuous polling. The same architecture page now describes the process and service manager at line 24; user-guide §2.4 now supplies both service definitions.
- Actual: three active human documents retain statements that continuous execution/supervision is absent or future work.
- Input: real, tracked documentation a reader follows.
- Reproduction command:

```sh
git grep -n -i -E 'Runtime supervision and email transport stay uninstalled|Continuous deployment of a scheduler or dispatcher stays future work|this guide supplies no continuous process' -- docs
```

Literal output:

```text
docs/architecture.md:44:It gives no evidence of language, quality or semantic detection. Runtime supervision and email transport stay uninstalled.
docs/campaigns.md:446:A durable refusal from a source or configuration stays historical. It is never silently retried under a different configuration. Task completion or publication does not regenerate or change any shortlist. Explicit regeneration and keyword due ticks are installed. Continuous deployment of a scheduler or dispatcher stays future work. See [ADR 0010](adr/0010-save-before-coverage-discovery-admission.md).
docs/user-guide.md:990:**Status.** The software is installed and disabled by default. Live readiness and the current acceptance of the account, the use rights and the commercial terms are not verified. This is separate from the offline manual poll, the registered keyword schedules and the acquisition task authority. There is no `smi-review --live-x` flag, and this guide supplies no continuous process.
```

- All active-document instances found: the three sentences above. The email/live-readiness qualifications remain correct; the stale clauses are runtime supervision, future scheduler deployment, and absence of a guide-provided continuous process. Roadmap planning snapshots also repeat historical runtime gaps, but are not included because they identify the inspected planning phase.
- Baseline: all three sentences existed at `1c48ead` (`user-guide.md` formerly line 892), when runtime software was absent. The inconsistency arises when this range ships the runtime, so the defect is not pre-existing. Not a decided finding.

## Additional probes and regression coverage

Read before/after implementations and every tracked product caller of optional-bound `EvidenceStore.expire`, `reconcile_orphans`, `KnowledgeStore.reconcile` and `_purge_withdrawn`; the existing CLI calls pass no new arguments and retain their SQL/result semantics. Read runtime tests for tick and monitoring, shared fixtures, relevant owner schemas, runtime CLI/settings/store, composition/readiness/settings diffs, changed docs, and configured authority changes. Searched tracked docs for S09, old runtime-absence statements, limits and defaults. No additional regression candidate established. Inspected the staged gatefix check record and full-suite summary; the eight protected-change diagnostics are excluded as instructed. Database commands were serialized with lead clearance through the managed wrapper only.
