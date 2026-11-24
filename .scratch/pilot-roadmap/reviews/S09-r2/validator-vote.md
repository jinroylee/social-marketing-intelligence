# S09 round 2 — Validator vote (blind third voter)

role: validator · generation: 0979691192c541acada052d012d427e1 · dispatch_id: S09-r2-validate

## Activation

```text
$ pwd
/Users/makinarocks/smi-h2/sources/validator/0979691192c541acada052d012d427e1/tree
$ git rev-parse HEAD
4fed423eb3c56aa5b2678753cc3c58abb926f0d7        (= pinned SHA)
$ git branch --show-current
                                                  (empty: detached HEAD)
```

Product files at 4fed423 equal 1612303. The full suite was not rerun: the check record and the run log (4351 passed) exist and nothing contradicts them.

My probes (written only in this OUT directory):
- `test_validator_probes.py` (C1, C3): real PostgreSQL through `dbtest_lock.sh --managed validator`, managed run `validator-20261124234842-84333`. Owners are stubbed with `runtime_support.Spy`. Log: `/Users/makinarocks/smi-h2/outputs/validator/0979691192c541acada052d012d427e1/runs/validator-20261124234842-84333/stdout.log`.
- `probe_c2.py` (C2): no database. The DB stub raises if it is reached. Managed run `validator-20261124234829-83899`.

Command for the DB probes:

```sh
PATH="$PATH:/opt/miniconda3/bin" <repo>/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=<tree>/tests:<tree>/src uv run --locked python -m pytest -p conftest -p no:cacheprovider \
  --rootdir=<OUT> --basetemp=<OUT>/probe-tmp -q -s <OUT>/test_validator_probes.py
```

Result: 5 failed (all are the expected failures that confirm the defects), 1 warning, 3.17 s.

---

## C1 — a raised `run_due` counts zero failures, so the tick is recorded as successful

**Vote: REAL — MAJOR** (own_repro = true)

Evidence (literal output of `test_c1_raised_run_due_counts_failed`, one polling-only tick):

```text
C1 OperationalError {"state": "failing", "reason": "runtime_component_failed", "component_failed": 0, "tick_failed": 0, "last_successful_tick_at": "2026-10-28T10:00:00+00:00"}
C1 OSError {"state": "failing", "reason": "runtime_component_failed", "component_failed": 0, "tick_failed": 0, "last_successful_tick_at": "2026-10-28T10:00:00+00:00"}
C1 EvidenceError {"state": "blocked", "reason": "monitoring_poll_worker_required", "component_failed": 0, "tick_failed": 0, "last_successful_tick_at": "2026-10-28T10:00:00+00:00"}
E       assert 0 == 1      (x3)
```

Code path: `src/smi_runtime/runtime.py:225` calls `_polling`. `_polling` (`:363-383`) calls `turn.fail` only for returned statuses. When `run_due` raises, `_turn` (`:227-237`) sets `blocked` or `failing` and returns the turn with `failed = 0`. `tick` (`:208-213`) then calls `record_tick(successful=failed == 0)`, which sets `last_successful_tick_at`.

Requirement: AC5 polling counts say "`ownership_lost` and a raised exception count as failed." AC10 says "A tick that ends with zero `failed` updates `last_successful_tick_at`." AC5 also classifies each `run_due` as a component call whose exception "sets the component state by AC7". The two rules do not conflict: the state follows AC7, and the count follows the polling count rule. The existing R53/R54 tests (`tests/test_runtime_tick.py:224-280`) assert only the state, never `failed`, so they do not cover this.

Severity: MAJOR. AC5 is a contract row with an exact rule ("a raised exception count[s] as failed"), and the input is reachable in this repository. R54 is a documented configuration path: the automation is missing from the polling `workers`, so `run_due` raises `monitoring_poll_worker_required`. A transient `psycopg.OperationalError` from `run_due`'s first `db.connect()` (`store.py:166`, outside its `psycopg.Error` wrapper) is a reachable operational failure. It is not MINOR: the input is real and not rare, and health then reports a successful tick for an instance whose polling is blocked. It is not BLOCKER: no data is lost and the check passes.

Not a replay of decided C4: C4 was the maintenance stage branch, which is fixed (`_maintain`). This is the polling branch of the same "exception path does not count a failure" class.

Class audit (I checked each AC5 count rule against the code):
- Tasks: `run_one` exceptions are counted in `_execute`/`_harvest`.
- Volume: `detect` exceptions are counted in `_volume`.
- Maintenance: stage exceptions are counted in `_maintain` (C4).
- Schedule: AC5 fixes `failed` at 0.
- No count rule exists for a raised `runnable`, a raised volume candidate read or the maintenance lock/record writes.

So the polling `run_due` raise is the only remaining instance.

### CORRECTION INSTRUCTION — C1

**Behaviour to reach (binding):**
- AC5: each `run_due` call that raises counts `failed = 1` for `polling`. This applies to any `Exception`, including `EvidenceError`, `psycopg.OperationalError` and `OSError`.
- AC5/AC7: the component state and reason stay as they are now: `blocked` with the error code, or `failing` with `runtime_component_failed` and the capped backoff. The exception still reaches `_turn`, and the polling loop stops at that call.
- AC10: the tick's top-level `failed` is ≥ 1, `record_tick` is called with `successful=False`, and `last_successful_tick_at` is not updated by that tick.
- A tick in which polling is skipped because of backoff or an earlier block makes no `run_due` call. That tick counts `failed = 0` for polling (a turn without a call is not a failed call).
- Counts from calls that returned before the raise in the same turn are kept.

**Mechanism (non-binding):** in `LocalRuntime._polling`, wrap the `self.polling.run_due(self.actor)` call in `try/except Exception: turn.fail(None); raise`. `_Turn.fail(reason)` exists at `runtime.py:63`. `_finish` already replaces the reason with the forced reason.

**Failing regression test to commit first:** `tests/test_runtime_tick.py::test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful`, parametrized over `psycopg.OperationalError('database unavailable')`, `OSError('disk')` and `EvidenceError('monitoring_poll_worker_required')`.
- Setup: `Harness(stack, tmp_path)`. Polling is `_polling(run_due=<error>)`. `settings(components=('polling',))`, `Clock()`. Call `rt.tick(RUNTIME)`, then `rt.health(RUNTIME)`.
- Expected:
  - `components.polling.failed == 1` and top-level `failed == 1`.
  - State/reason is `failing`/`runtime_component_failed` (OSError, OperationalError) or `blocked`/`monitoring_poll_worker_required` (EvidenceError).
  - `health['instances'][0]['last_successful_tick_at'] is None`.
- Second case: with `OperationalError`, advance the clock by 30 s (inside the 60 s backoff) and tick again. Expect no new `run_due` call, polling `failed == 0` and state `failing`.

**Scope limits:**
- Change only `_polling` (and `_turn` only if needed).
- Do not change the AC7 state precedence, the backoff rule, the blocked-until-restart rule or the `ownership_lost` branch.
- Do not count exceptions from `self.polling.next_due` (it is not a listed polling call), from `runnable` or from the volume candidate read.
- Do not change `RecentPolling`.

---

## C2 — the new `collected_windows(after=...)` cursor parser lets `OverflowError` escape

**Vote: REAL — MINOR** (own_repro = true; synthetic input)

Evidence (literal output of `probe_c2.py`; the database is never reached):

```text
'9999-12-31T23:59:59-05:00' OverflowError date value out of range
'0001-01-01T00:00:00+05:00' OverflowError date value out of range
'not-a-time' EvidenceError invalid_recent_x_window
'' EvidenceError invalid_recent_x_window
'2026-01-01T00:00:00' EvidenceError invalid_recent_x_window
```

Code path:
- `src/smi_monitoring/polling/store.py:115-119` calls `instant(end)` from `smi_monitoring.recent.route` (`route.py:24-31`). That function calls `result.astimezone(timezone.utc)`, which raises `OverflowError` at the edges of the year range. `instant` catches only `ValueError`, `AttributeError` and `TypeError`.
- The new handler catches `TypeError`, `ValueError`, `AttributeError` and `EvidenceError`, but not `OverflowError`. `OverflowError` is an `ArithmeticError`, not a `ValueError`, so the raw exception escapes.

The handler shows the intended contract: an invalid cursor is refused with `invalid_recent_x_window`, as the malformed, empty and naive controls show. REVIEW.md lists "Parsers ... that crash"; edge-case catalog C3 row 3 covers out-of-range values. The cursor is new in this correction (`git diff 9ac635e 1612303`: the old `collected_windows(actor, *, limit=5000)` had no `after`), so this was introduced by the correction.

Severity: MINOR. The input is synthetic. The runtime passes only `page['next']`, built from a stored `window_end.isoformat()`. No file in the tree and no documented caller can produce a year-1 or year-9999 boundary timestamp with a non-UTC offset, so REVIEW.md caps the severity at MINOR. The wrong result is a raw `OverflowError` instead of the owner refusal, raised before any database access. No data is affected.

### CORRECTION INSTRUCTION — C2

**Behaviour to reach (binding):** `RecentPolling.collected_windows(actor, after=[end, window_id])` refuses every malformed or out-of-range `after` with `EvidenceError('invalid_recent_x_window')` (`recent_codes.INVALID_RECENT_X_WINDOW`), before any database access. This covers a timestamp whose UTC conversion overflows. Valid cursors behave as now.

**Mechanism (non-binding):** add `OverflowError` to the except tuple at `store.py:118`. Changing `recent.route.instant` itself would also affect its pre-existing callers, so it is outside this correction. If the Implementor wants that change, it is a separate item.

**Failing regression test to commit first:** a new test in the polling-store tests (non-binding location, for example the existing recent polling test module), named `test_collected_windows_refuses_an_out_of_range_cursor_timestamp`.
- Parametrize over `'9999-12-31T23:59:59-05:00'` and `'0001-01-01T00:00:00+05:00'`, with window ID `'00000000-0000-0000-0000-000000000001'`.
- Expected: `EvidenceError` with code `invalid_recent_x_window`.
- Control: `'not-a-time'` gives the same code.

**Scope limits:**
- Change only the cursor handler in `collected_windows` and its test.
- Do not change `smi_monitoring.recent.route.instant`, its other callers, the page shape or the SQL.
- Update `docs/monitoring.md` and `src/smi_monitoring/polling/AGENTS.md` only if they state the refusal code. Today they do not, so no doc change is required.

---

## C3 — at the deadline, the volume waiting count omits candidates on pages that were not read

**Vote: REAL — MINOR** (own_repro = true; synthetic input)

Evidence (literal output of `test_c3_deadline_counts_later_page_candidates_as_waiting`; stub owners; `max_seconds = 1`; page size as installed):

```text
C3 deadline_after_page_read {"state": "healthy", "attempted": 0, "waiting": 0, "failed": 0, "reason": null} reads 1 detects 0 expected_waiting 2
C3 deadline_during_page_detects {"state": "healthy", "attempted": 1, "waiting": 1, "failed": 0, "reason": null} reads 1 detects 1 expected_waiting 3
E       assert 0 == 2
E       assert 1 == 3
```

- Variant 1: page 1 has no pairs and its read uses up the budget. Page 2 has 2 pending pairs. The return at `runtime.py:420-422` reports `healthy` with `waiting = 0`.
- Variant 2: page 1 has 2 pending pairs, and the first `detect` uses up the budget. Page 2 has 2 more pairs. The in-page return at `:410-412` counts only page 1's remaining pair (1 instead of 3).

Both return points are the same root cause: the deadline stops reading pages as well as calling `detect`.

Requirement:
- AC5 volume: "A candidate window not reached before `max_seconds`, and a window collected in this tick that has no baseline, each count as waiting."
- AC8: "On each tick, the volume component reads ... the saved windows D that have a baseline B and no volume result."
- AC6 forbids only new `run_one`, `run_due` or `detect` calls after `max_seconds`, not owner reads.

At 9ac635e a single read counted `len(pending)` over every candidate. The page loop was added by the R1-C3 correction, so this was introduced by the correction.

The same omission also drops the AC5/AC8 `volume_baseline_unavailable` wait for a window collected in this tick that lies on a page that was not read. The newest windows are on the last page, so polling that uses up `max_seconds` (R61's slow-HTTP shape) with more than 1000 collected windows would give `healthy` instead of `waiting`. I did not execute this variant. It follows from the same return.

Severity: MINOR. The wrong result is the AC5 waiting count and the component state. It needs more than 1000 collected windows in the workspace and a tick deadline reached inside volume, which is a rare reachable state. Both my reproduction and the hunter's use synthetic inputs (stubbed pages and a forced monotonic clock), so REVIEW.md caps the severity at MINOR. No assessment is lost: later ticks restart from the first page and `requested` excludes finished pairs.

### CORRECTION INSTRUCTION — C3

**Behaviour to reach (binding, AC5/AC8/AC6):**
- When `max_seconds` is reached in the volume turn, the runtime makes no further `detect` call.
- Every candidate pair (D, B) that has no result for `runtime-volume:<method>:<D>:<B>` and that was not called in this tick counts `waiting`. This includes pairs on pages not yet read. Each one counts once.
- Each window collected in this tick without a baseline still counts `waiting` with reason `volume_baseline_unavailable`, whatever page it is on.
- Calls stay in order of D's end, then D's ID. Request IDs are unchanged. No runtime table records volume work. A window that failed earlier in this instance (`_volume_failed`) is not counted as waiting, as now.

**Mechanism (non-binding):** after the deadline, keep following `collected_windows` pages, using `requested` as the exclusion check, only to count. Alternatively, add an owner read in `src/smi_monitoring/polling/store.py` that returns the remaining candidates or their count; that change must update `src/smi_monitoring/polling/AGENTS.md` and `docs/monitoring.md`. Each choice is acceptable if the result above holds. Reading after the deadline is allowed by AC6, which restricts only `run_one`, `run_due` and `detect`.

**Failing regression test to commit first:** `tests/test_runtime_monitoring.py::test_ac5_a_volume_deadline_counts_candidates_on_unread_pages_as_waiting` (or the tick-test module with stubs, as in my probe).
- Setup: `max_seconds = 1`, a `Monotonic()` clock, and a polling stub whose `collected_windows` returns two pages:
  - Page 1: one window without a predecessor and 2 consecutive-cadence pairs, with `next` set.
  - Page 2: 2 more pairs, with `next = None`.
- Alerts: `requested` returns an empty set. The first `detect` advances the monotonic clock by 2.
- Expected: one `detect` call; volume `attempted == 1` and `waiting == 3`.
- Second case: the page-1 read itself advances the clock by 2 and page 1 has no pairs. Expected: `attempted == 0`, `waiting == 2`, state `waiting`.
- Third case: a window collected in this tick without a baseline on page 2. Expected: reason `volume_baseline_unavailable`.

**Scope limits:**
- Change only `_volume`, plus the polling-owner read and its docs/AGENTS.md lines if one is added.
- Do not change the pair rule (predecessor end equals D's end minus the pinned cadence), the request-ID format, `detect` semantics or the tasks pagination.
- Add no new table.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
