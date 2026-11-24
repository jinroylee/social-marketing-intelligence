# L2 hostile-input hunt

Source: `4fed423eb3c56aa5b2678753cc3c58abb926f0d7` (managed review head containing code head `1612303`). Source remained unchanged. Database slot was granted for the single focused database test below and has been released. No full-suite rerun or live provider call.

## S09-R2-L2-1 — Raised polling exceptions still count zero failures and mark the tick successful

- Class: `hostile-input`, exception-counting class (scope 2(f)); proposed severity **BLOCKER** because AC5 fails.
- Location: `src/smi_runtime/runtime.py:369`, shared exception handlers at `:229` and `:232`; successful-tick decision at `:207`.
- Expected: contract **AC5**, polling counts: “`ownership_lost` and a raised exception count as failed.” AC10 updates `last_successful_tick_at` only when the tick has zero failures. AC7/R53 classify a PostgreSQL OperationalError as `failing` and back it off.
- Actual: an actual `psycopg.OperationalError` from the real `RecentPolling.run_due` enters `_turn`'s exception handler without `turn.fail`. Polling and the tick report `failed=0`; health records the failed tick as `last_successful_tick_at`.
- Input: **real** failure class explicitly covered by AC7/R53: a PostgreSQL connection drops before the polling query. The focused test closes a genuinely opened PostgreSQL connection at the database I/O boundary; it runs the installed `RecentMonitoring`, `RecentPolling`, `LocalRuntime.tick` and `health`, with real runtime persistence. No task/poll data is assumed, and no owner method is stubbed.
- Relation to decided findings: this is **new evidence for the broad C4 class**, not a replay of accepted maintenance-stage EvidenceError C4. The latter is fixed; the polling path is still uncounted, including a real PostgreSQL OperationalError rather than its synthetic maintenance spy. Present at `9ac635e`; `smi_runtime` does not exist at ticket base `1c48ead`, so not PRE-EXISTING under the request's definition.
- Instances reproduced: raised `run_due` **OperationalError**, **OSError** and **EvidenceError** (both `_turn` handlers). The first has an additional real-PostgreSQL public-operation reproduction. This report does not claim the schedule's expressly zero failed count is wrong, nor that a backoff-only tick itself must count another failure.

Executed reproduction (exclusive database slot; artifact `test_L2_polling_disconnect.py` in this output directory):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src:/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/tests /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -m pytest /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/test_L2_polling_disconnect.py -q -s -o addopts= -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/L2-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/L2-pytest-tmp
```

Literal output excerpts from managed run `review-20261124233141-65339` (`runs/review-20261124233141-65339/stdout.log` under the generation):

```text
observed {"last_successful_tick_at": "2026-10-28T10:00:00+00:00", "polling": {"attempted": 0, "busy": 0, "failed": 0, "next_due": "2026-10-28T10:01:00+00:00", "reason": "runtime_component_failed", "state": "failing", "waiting": 0}, "tick_failed": 0}
E           AssertionError: AC5: a raised run_due exception counts failed
E           assert 0 == 1
1 failed in 0.59s
```

## S09-R2-L2-2 — New keyset cursor validation leaks UTC-overflow exceptions

- Class: `hostile-input`; severity **MINOR** (synthetic-only cursor).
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

Other probes executed in the same script passed:

- Exact fallback matching for 12 unregistered reasons, including empty/whitespace, attached CJK, NFC/NFD accents, full-width text, German/Turkish case-fold cases, negation/exclusion and 100,000 characters. Contract C1 is explicitly not applicable to runtime human-text matching; these controls exercise exact machine-code matching without assuming normalization.
- Eight wrong-shape, 10,000-level nested, signed 5,001-digit integer and 100,000-character cursor inputs refuse as `invalid_recent_x_window`.
- Ten invalid page limits, including booleans, floats, huge signed integers and nesting, refuse as `invalid_recent_x_capacity`.
- Abbreviated `--conf`, `ti` and `--sch` return exit 2 / `invalid_arguments`.
- Tick concurrency 3 and 8 above a configured pool size of 2 refuse as `invalid_tick_bounds` before database access.

The staged check record and full-suite log were read: the record's guard-only exit 1 is expected, and the staged full managed suite reports 4351 passed. No repeated full-suite check was run.
