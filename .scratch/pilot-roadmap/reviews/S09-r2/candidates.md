# S09 round 2 candidates

Reviewed code: 1612303086be3178ad3cd57b97ca2d878bde8446, identical product paths at pinned 4fed423eb3c56aa5b2678753cc3c58abb926f0d7.

Five hunter claims merge into three candidates: L1/L2/L3 polling claims become C1; L2 cursor claim becomes C2; L3 page-boundary accounting claim becomes C3. L4 reported NO CANDIDATES. No decided claim is replayed without new evidence. Baseline `git show` evidence is preserved in baseline-checks.md. The plan-gate table contains contract gaps, not candidates.

Tag note: C1 is an in-scope class extension present at 9ac635e and absent at the ticket base. It does not meet PRE-EXISTING, INTRODUCED-BY-CORRECTION or exact UNFIXED-ACCEPTED predicates, so it is labeled IN-SCOPE-ACCEPTED-CLASS rather than claiming the corrected maintenance finding remains.

Proposed counts: 3 candidates; IN-SCOPE-ACCEPTED-CLASS 1, INTRODUCED-BY-CORRECTION 2, UNFIXED-ACCEPTED 0, PRE-EXISTING 0; MAJOR 1, MINOR 2, BLOCKER 0. These are candidate classifications, not votes.

## C1 — a raised polling call records a successful tick with zero failures

- **Class:** spec-intent, test-gap; exception path does not count a failure (request scope 2(f)).
- **Proposed severity:** MAJOR.
- **Lenses:** L1, L2, L3 (duplicate polling claims merged).
- **Tag:** IN-SCOPE-ACCEPTED-CLASS (scope 2(f)); present before corrections.
- **PRE-EXISTING:** no.
- **Baseline verification:** `git show 1c48eadbc34189cbf865c9ba261a7db10a37949e:src/smi_runtime/runtime.py` reports the path absent; `git show 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee:src/smi_runtime/runtime.py` contains the same `_turn` catch-without-count and `_polling` call. Not INTRODUCED-BY-CORRECTION. Not UNFIXED-ACCEPTED: the original C4 maintenance stage is fixed; this is a newly reproduced polling instance of the accepted class.
- **Locations:** `src/smi_runtime/runtime.py:369`, `src/smi_runtime/runtime.py:229`, `src/smi_runtime/runtime.py:232`; successful-tick consequence at `src/smi_runtime/runtime.py:208`–`214`.
- **Expected:** Contract AC5, polling counts: “`ownership_lost` and a raised exception count as failed.” AC7 still requires `failing` plus local-error backoff (or `blocked` for EvidenceError). Therefore a `run_due` call that raises must add one to polling and top-level `failed`. AC10 says only a tick ending with zero failed updates `last_successful_tick_at`.
- **Actual:** `_polling` only calls `turn.fail` for returned statuses. If `run_due` raises, `_turn` sets `failing`/`blocked` and returns the unchanged turn. The failed call contributes zero failures. `record_tick(successful=failed == 0)` advances `last_successful_tick_at`, even on the first tick where the polling owner lost its PostgreSQL session.
- **Real input:** A due configured topic and a PostgreSQL connection that dies before the polling owner's initial activation read. The reproduction uses installed `Monitoring`/`RecentPolling`, a real PostgreSQL backend and `pg_terminate_backend`, rather than a stubbed result or exception. The connection wrapper scopes the actual session failure to the polling owner's connection so that the runtime can still record health. PostgreSQL session loss during this read is a reachable operational failure; no malformed SQL rows or provider calls are involved.
- **New evidence relative to decided C4:** C4 concerned a maintenance-stage EvidenceError. That path now counts failed and its regression passes. This is a separate uncorrected branch of the explicitly requested exception-counting class: the polling component's actual database loss. It does not challenge the maintenance ruling.

Reproduction artifact: `probe-L1.py::test_poll_database_session_loss_counts_failed` in this output directory. Exact executed command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-L1.py
```

Managed run: `review-20261124232950-63397`; original literal stdout excerpt:

```text
{"component": {"attempted": 0, "busy": 0, "failed": 0, "next_due": "2026-10-28T12:02:00+00:00", "reason": "runtime_component_failed", "state": "failing", "waiting": 0}, "last_successful_tick_at": "2026-10-28T12:01:00+00:00", "tick_failed": 0}
F
```

```text
>           assert component['failed'] == 1
E           assert 0 == 1
```

```text
1 failed, 4 warnings in 1.20s
```

The probe artifact subsequently gained a separate passing keyset test; the failing reproduction remains unchanged and can be selected by its test name. Full literal output is in `/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/runs/review-20261124232950-63397/stdout.log`.

**Instances/class audit:** This omission covers both `_turn` handlers reachable from a raised `run_due`: EvidenceError at lines 229–231 and OperationalError/OSError at lines 232–237. Only the real OperationalError branch is dynamically reproduced here; the EvidenceError branch has the same unchanged-counter data flow. Returned `ownership_lost` is correctly counted by `_polling`'s final status branch. Task item exceptions are counted by `_execute`/`_harvest`; volume item exceptions by `_volume`; maintenance stage EvidenceError and local failures by `_maintain`. No broader failure-count requirement is asserted for schedule errors (AC5 expressly fixes schedule failed at zero), or unspecified non-item read/lock failures.


## C2 — New keyset cursor validation leaks UTC-overflow exceptions

- Lenses: L2.
- Class: `hostile-input`; proposed severity **MINOR** (synthetic-only cursor).
- PRE-EXISTING: no.
- Baseline verification: tracked `git show` reads show no `collected_windows` at 1c48ead, and a cursorless `collected_windows(actor, *, limit=5000)` at 9ac635e. The `after` parser first appears in the correction. No decided point covers this parser input.
- Location: `src/smi_monitoring/polling/store.py:118`–119.
- Expected: the public keyset read documented in `docs/monitoring.md:440` parses `after=[window_end, window_id]`; invalid cursor timestamps should follow the read's `invalid_recent_x_window` refusal, consistently with its malformed/empty/full-width timestamp controls. The hostile-input catalog C3 requires out-of-range UTC conversions to be handled rather than escaping from a parser.
- Actual: `instant(end)` raises `OverflowError` on a syntactically valid offset timestamp whose UTC conversion exceeds Python's year range. The newly added cursor handler catches TypeError, ValueError, AttributeError and EvidenceError, but omits OverflowError. The raw exception escapes before any database access.
- Input: **synthetic-only malformed cursor**. The public Python caller can supply it, but an installed `collected_windows`-generated `next` cursor cannot produce it; no runtime failure on ordinary generated cursors is claimed.
- Instances: upper extreme `9999-12-31T23:59:59-05:00` and lower extreme `0001-01-01T00:00:00+05:00` in the cursor timestamp field. Both share the same newly added handler. No claim is made about pre-existing `instant` call sites outside this correction's scope.
- Tag: **INTRODUCED-BY-CORRECTION**: `after` and its parsing were added by the correction; the old `collected_windows` did not accept a cursor. No decided finding covers this parser defect.

Executed non-database reproduction (also supplies the three exception-path controls for finding 1):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-L2.py
```

Literal relevant output (full output retained in `probe-L2.stdout`):

```text
cursor '9999-12-31T23:59:59-05:00' OverflowError date value out of range
cursor '0001-01-01T00:00:00+05:00' OverflowError date value out of range
cursor 'not-a-time' EvidenceError invalid_recent_x_window
cursor '' EvidenceError invalid_recent_x_window
cursor '２０２６-０１-０１T００:００:００Z' EvidenceError invalid_recent_x_window
polling exception OperationalError {"attempted": 0, "busy": 0, "failed": 0, "reason": "runtime_component_failed", "state": "failing", "waiting": 0}
polling exception EvidenceError {"attempted": 0, "busy": 0, "failed": 0, "reason": "monitoring_poll_worker_required", "state": "blocked", "waiting": 0}
polling exception OSError {"attempted": 0, "busy": 0, "failed": 0, "reason": "runtime_component_failed", "state": "failing", "waiting": 0}
```


## C3 — Deadline termination drops the waiting count for candidates on later pages

- Lenses: L3.
- Class: composition-order; tag INTRODUCED-BY-CORRECTION.
- PRE-EXISTING: no.
- Lead baseline verification: `git show 1c48ead:src/smi_runtime/runtime.py` reports the path absent. `git show 9ac635e:src/smi_runtime/runtime.py` shows a single read then global pending-pair counting; `git show 1612303:src/smi_runtime/runtime.py` shows the page-local count and deadline return. This new boundary evidence is not a decided fixed-cap replay.
- Proposed severity: MINOR (synthetic bulk-history/fault-timing probe).
- Location: `src/smi_runtime/runtime.py:420-422`, also the page-local count/return at 410-412; each turn resets `after=None` at 390.
- Expected: AC5 volume counts say each candidate window not reached before max_seconds counts as waiting. AC8/constraint 14 require saved pairs to be found independently of presentation cardinality. A deadline may stop detect calls, but must not turn two unprocessed candidate windows into a zero-work healthy component.
- Actual: the first page contains no pairs, its read consumes the tick budget, and the loop exits without inspecting or counting later pages. Two valid, unassessed pairs remain, but waiting=0 and state=healthy on both ticks. Both turns restart at the same oldest page. This is an accounting defect proven here; the probe does not claim a measured production throughput regression.
- Input qualification: SYNTHETIC reproduction. Four current windows are collected through installed public polling with simulated HTTP. The existing tree's `_clone_older_unpaired_windows` helper inserts 998 older historical windows, so total counts are 1000 for cushion and 2 for serum, respecting the per-topic cardinality cap. Those old SQL-inserted windows do not establish historical public activation chronology; no claim is made that these exact rows were all created through polling. The real owner page read is wrapped to advance the trusted monotonic clock by two seconds with max_seconds=1, modeling a slow page read. No provider requests beyond the fixture HTTP are made.
- Baselines: at 9ac635e this 1002-window input is below the former 5000-window read cap. The old code builds both pairs before its deadline check and counts len(pending), so the later-page loss is absent there. The runtime is absent at ticket base 1c48ead. This is not a re-report of C3's former fixed oldest-5000 cap: the new evidence is a deadline reached at a keyset-page boundary below that former cap.
- All instances of this class found: (1) the return at 421-422 when the completed page consumes the deadline omits all later pages; (2) the return at 410-412 counts only the current page's pending suffix and likewise omits later-page candidates. The executed probe exercises (1). The same omitted pages can contain a just-collected no-baseline window, which is also counted only when its page is visited; that variant was not executed.

Executed command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/tests:/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src uv run --locked python -m pytest -p conftest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l3-volume-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/test_l3_probes.py::test_volume_deadline_before_later_page_counts_waiting
```

Literal output:

```text
PER_TOPIC_COUNTS [{'topic_key': 'cushion', 'n': 1000}, {'topic_key': 'serum', 'n': 2}]
PENDING_CANDIDATES 2 PAGE_READS [(1000, True), (1000, True)]
VOLUME_FIRST {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
VOLUME_SECOND {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
E       assert 0 == 2
1 failed, 4 warnings in 2.26s
```

Complete log: `/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/runs/review-20261124233634-69635/stdout.log`. Failing test: `test_l3_probes.py::test_volume_deadline_before_later_page_counts_waiting`.

