# L1 findings

Activation: source `/Users/makinarocks/smi-h2/sources/review/8e837e0bdfad442c887d1a03c4644869/tree`; HEAD `a9aa0c0b9a2758da377cc84a8099bc29b60d3234`; detached branch (empty `git branch --show-current`). Reviewed the supplied spec, full contract AC1–AC17/R1–R68, constraints and decided list against source and tests. No forbidden inputs were read.

All four reproductions are in `OUT/L1-probes.py`, run against real PostgreSQL in the single managed run `review-20261124214337-3122`. Exact successful launch command (pytest intentionally exits 1 on the four violated assertions):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L1-probes.py
```

Literal test output is retained in `OUT/L1-probes-2.log` and `/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/runs/review-20261124214337-3122/stdout.log`.

## S09-R1-L1-1 — explicit tick concurrency is ignored

- Class: `spec-intent`, `composition-order`; severity: **BLOCKER** (AC6 bound fails).
- Location: `src/smi_runtime/runtime.py:300`; related instance: `runtime.py:128` creates the pool using startup settings.
- Expected: AC5 exposes `tick(actor, TickBounds)` and AC6 requires each tick to execute at most its `max_concurrency` tasks at once. `TickBounds` publicly documents these as per-tick budgets. A supplied smaller bound must restrict execution.
- Actual: `_refill` uses `self.settings.tick.max_concurrency` rather than the supplied `bounds.max_concurrency`. The other explicit bounds are consulted. With startup concurrency 2 and `tick(..., TickBounds(2, 2, 1, 1))`, two workers execute together.
- Input: **real** — the exported public `LocalRuntime.tick`/`TickBounds` interface, two normally admitted fixture-route campaign tasks, installed `OfflineTaskWorker`; the test hook holds workers to observe simultaneous execution.
- Reproduction: `OUT/L1-probes.py::test_explicit_concurrency`, using the batch command above. Literal output:
  ```text
  L1-CONCURRENCY requested=1 observed_peak=2
  >       assert peak[0] <= 1
  E       assert 2 <= 1
  ```
- Every instance found: common `_refill` path at line 300, used for initial admission and all later refills; the startup pool capacity also prevents a larger explicit concurrency bound from taking effect. Existing R4 tests only pass the startup configuration and therefore do not exercise a different explicit tick bound.

## S09-R1-L1-2 — concurrent instances can run maintenance twice inside one cadence

- Class: `spec-intent`, `composition-order`; severity: **BLOCKER** (AC9 cadence fails).
- Location: `src/smi_runtime/runtime.py:418` (last-run read before lock), `runtime.py:432` (stale decision/cursor used after acquiring lock).
- Expected: AC9 runs maintenance only when at least `cadence_seconds` has passed since the workspace's last successful run. R51 requires cadence and the shared workspace lock to prevent a second run.
- Actual: both instances can read the same old last-run timestamp before either holds the try-lock. If one pauses after that read and the other finishes and releases the lock, the paused instance then gets the lock and runs again without rereading the successful run. Both report attempted=1 and write successful rows at the same trusted instant, despite a 3600-second cadence. The stale dataset cursor is also carried into the second run.
- Input: **real** — two ordinary started runtimes sharing a workspace; a deterministic scheduling hook pauses after the existing read, without replacing its result or a maintenance owner. All three maintenance stages and locks are the installed real implementations.
- Reproduction: `OUT/L1-probes.py::test_maintenance_due_race`, using the batch command above. Literal output:
  ```text
  L1-CADENCE same_clock_run_count=2 attempted=[1, 1]
  >       assert len(life.runs()) == 1
  E       AssertionError: assert 2 == 1
  ```
- Every instance found: the single `_maintenance` due check/lock sequence. Existing R51 tests check a sequential fresh read and an already-held lock, but not the gap between the read and the lock.

## S09-R1-L1-3 — volume scan never advances beyond the oldest 5000 windows

- Class: `spec-intent`, `composition-order`; severity: **MINOR** (conservative: compact SQL fixture rather than thousands of public collection calls).
- Location: `src/smi_monitoring/polling/store.py:113`; consumer `src/smi_runtime/runtime.py:384`.
- Expected: AC8 and constraint 14 require each tick to discover saved windows with an exact same-activation baseline and no matching result, and to recover a window committed before process death. There is no 5000-window lifetime limit on this handler.
- Actual: `collected_windows` always returns the oldest 5000 rows and has neither a cursor nor a filter for assessments already present. `_volume` always calls it without an alternate page. Once these rows exist, later windows are permanently invisible, including a new same-activation B/D pair; processing old results does not remove them from the limited query. Owner limits permit 50 topics with 1000 windows apiece, so 5000 is below the public workspace capacity.
- Input: **synthetic reproduction** — SQL-materialized durable history across six normally configured/activated topics, with 1000 windows on each of five topics and two adjacent windows on the sixth. The bounded histories are structurally within public limits, but their acquisition/coverage JSON is simplified and the probe does not perform 5002 provider-mode `run_due` calls. The demonstrated omission is in the real public owner read; the permanent runtime consequence follows from the sole unpaginated consumer.
- Reproduction: `OUT/L1-probes.py::test_collected_window_horizon`, using the batch command above. Literal output:
  ```text
  L1-VOLUME total=5002 public_read=5000 newest_present=False
  >       assert str(newest['window_id']) in {w['window_id'] for w in read}
  E       AssertionError: assert 'f4d384d9-c0ea-46de-8794-7442f06b71b1' in {...}
  ```
  The final set is abbreviated here; the full literal assertion is in the retained run log. The exact diagnostic line above is unabridged.
- Every instance found: one capped public read and its one runtime consumer. AC8 tests use at most a few windows and never cross this fixed horizon.

## S09-R1-L1-4 — maintenance owner refusal reports zero failed runs

- Class: `spec-intent`, `test-gap`; severity: **MINOR** (synthetic owner error).
- Location: `src/smi_runtime/runtime.py:462`; related projection at `runtime.py:227`.
- Expected: AC5 explicitly says a maintenance run in which a stage raises counts `failed = 1`; AC7 additionally requires an `EvidenceError` component state of `blocked` with the owner code. Both should apply. The decided list classifies stage exceptions as component exceptions but does not waive the AC5 failure count.
- Actual: `_maintain` increments the failure count for `OSError`/`OperationalError` only. Its `except EvidenceError: raise` produces a blocked maintenance component with `failed=0`; the tick consequently records `last_successful_tick_at` because total failed is zero, although the maintenance record says `succeeded=false`.
- Input: **synthetic** — the test seam makes `expire` raise `EvidenceError('workspace_access_denied')`; no ordinary installed owner invocation producing that particular error for the correctly composed workspace was demonstrated. Real runtime persistence/projection and PostgreSQL are used.
- Reproduction: `OUT/L1-probes.py::test_maintenance_owner_refusal_count`, using the batch command above. Literal output:
  ```text
  L1-MAINTENANCE-REFUSAL {'state': 'blocked', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': 'workspace_access_denied', 'next_due': None}
  >       assert result['failed'] == 1
  E       assert 0 == 1
  ```
- Every instance found: common `_maintain` catch covers `expire`, `reconcile_orphans` and `KnowledgeStore.reconcile`. The existing maintenance failure test exercises `OSError`, whose separate catch correctly increments the count.

Test limitations: no full suite rerun or live provider calls; staged 4337-pass record was used. Initial external probe collection failed because the managed wrapper removed PYTHONPATH; adding explicit source/tests paths inside the OUT probe resolved collection. Synthetic findings above are capped at MINOR. No decided finding is re-reported; the maintenance-count finding concerns the distinct untouched AC5 count, not item-vs-component exception classification.
