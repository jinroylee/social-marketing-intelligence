# L1 — spec intent, round 2

Activation:

```text
/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree
4fed423eb3c56aa5b2678753cc3c58abb926f0d7
```

`git branch --show-current` returned an empty line (detached HEAD). Source tree remained unchanged (`git status --short` produced no output). Required neutral inputs, REVIEW.md and the edge-case catalog were read. The staged full-suite log records `4351 passed in 2599.28s (0:43:19)` and `wrapper exit=0`; it was not rerun.

## S09-R2-L1-1 — a raised polling call records a successful tick with zero failures

- **Class:** spec-intent, test-gap; exception path does not count a failure (request scope 2(f)).
- **Severity:** MAJOR.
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

## Focused verification and other probes

One additional managed invocation, `review-20261124233034-64129`, ran these tests through the same managed wrapper and bytecode-disabled `uv run --locked python probe-L1.py` runner, with pytest's cache provider disabled and basetemp under this output directory:

- Own `test_keyset_equal_ends_public_windows`: collect four windows through public polling for two topics, page at limit 1, and verify equal-end ordering, no skipped or repeated IDs, and correct same-topic predecessors.
- `tests/test_runtime_tick.py::test_ac6_an_explicit_lower_tick_concurrency_bound_is_honoured`.
- `tests/test_runtime_tick.py::test_ac6_a_tick_concurrency_bound_above_the_pool_is_refused_before_any_work` (two parameters).
- `tests/test_runtime_maintenance.py::test_r51_variant_a_run_completed_between_the_cadence_read_and_the_lock_is_not_repeated`.
- `tests/test_runtime_maintenance.py::test_ac5_a_stage_evidence_error_counts_the_run_failed_and_the_tick_unsuccessful`.
- `tests/test_runtime_monitoring.py::test_ac8_windows_beyond_5000_saved_windows_are_still_detected`.
- `tests/test_runtime_health.py::test_ac10_a_real_task_failure_code_reads_back_in_health`.

Literal result:

```text
keyset: four public windows at equal ends visited once; same-topic predecessors retained
........
8 passed, 1 warning in 24.96s
```

Also read the entire correction diff and traced: tick-bound sources and all refill sites; maintenance fast-path and post-lock reread/cursor; task eligible-page cursor/termination; collected-window predecessor SQL and volume caller/request exclusion; runtime emitter fallback and health registry consumer; owner LIMIT reads and relevant callers. Public presentation limits in polling/alert history are not used to drive the corrected volume handler. No additional reproduced candidates arose from those checks.

The database slot was explicitly released to the lead after the final managed command completed. No full-suite rerun, source writes or live-provider calls occurred.
