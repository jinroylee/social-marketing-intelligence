# S09 round 2 blind votes

Six independent fresh voters; each saw one candidate and authorized neutral inputs, without other votes or hunter severity debates. Every voter supplied an independent reproduction.

Tally: C1 REAL ×2 / MAJOR; C2 REAL ×2 / MINOR; C3 REAL ×2 / MINOR. Severity uses the lower REAL severity when they differ. C2 and C3 retain the synthetic-only MINOR ceiling.

## C1 — claude-1

Vote: REAL
Severity: MAJOR
Evidence:
- Independently reproduced at pinned HEAD `4fed423eb3c56aa5b2678753cc3c58abb926f0d7`; own_repro=true.
- AC5 polling explicitly says “ownership_lost and a raised exception count as failed”; AC7 requires failing/backoff for OperationalError. AC10 updates last_successful_tick_at only on zero failures.
- `src/smi_runtime/runtime.py:369` invokes run_due; `_turn` at 232–237 handles its local exception without incrementing turn.failed. Lines 210–214 then record a successful tick.
- Independent probe: `probe-C1-claude-1.py::test_real_polling_session_loss`; installed RecentPolling, configured/activated topic, real PostgreSQL, no provider calls.
- After a baseline tick, the probe advances the clock and terminates precisely the next poller connection's actual backend before its first activation query. The runtime's independent connections remain available, as with a single-session operational loss.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-C1-claude-1.py`
- Managed run `review-20261124234054-74291`; literal output:
```text
{"polling": {"attempted": 0, "busy": 0, "failed": 0, "next_due": "2026-10-28T12:03:00+00:00", "reason": "runtime_component_failed", "state": "failing", "waiting": 0}, "success_after": "2026-10-28T12:02:00+00:00", "success_before": "2026-10-28T12:01:00+00:00", "terminated_actual_backend": true, "total_failed": 0}
>           assert result['components']['polling']['failed'] == 1
E           assert 0 == 1
1 failed, 1 warning in 0.52s
```
- Reachable operational input, not malformed data or a fabricated raised exception: session loss is explicitly covered by the polling/retry contract. The wrong failure count also advances the durable successful-tick timestamp. This supports MAJOR.
- Both EvidenceError and local-failure `_turn` handlers retain unchanged counts; this probe independently verifies the OperationalError branch. Returned ownership_lost already increments failed. This is a separate polling instance of scope 2(f), not a repeat of the corrected maintenance finding.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 — claude-2

Vote: REAL
Severity: MAJOR

Evidence:
- Independently reproduced at pinned HEAD `4fed423eb3c56aa5b2678753cc3c58abb926f0d7`; source worktree remained clean.
- AC5 polling expressly says “`ownership_lost` and a raised exception count as failed.” AC10 advances `last_successful_tick_at` only when tick `failed` is zero.
- `src/smi_runtime/runtime.py:369` calls the installed poller; the handlers at lines 229–237 return its unchanged `_Turn`. Neither handler increments `failed`; lines 208–214 consequently record the tick as successful.
- Independent probe `probe-C1-claude-2.py::test_real_poll_read_connection_loss` uses configured, due monitoring and a real PostgreSQL backend terminated immediately before its activation read. No exception or owner result is stubbed; HTTP requests remain zero.
- This represents a reachable operational connection loss under the documented polling failure path, rather than synthetic malformed input. The EvidenceError handler has the same counter omission by inspection; returned `ownership_lost` is counted correctly.
- Executed command:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-C1-claude-2.py
```
- Literal output from own managed run `review-20261124234115-75040`:
```text
{"http_requests": 0, "last_successful_tick_at": "2026-10-28T12:01:00+00:00", "last_tick_at": "2026-10-28T12:01:00+00:00", "poll_failed": 0, "poll_state": "failing", "terminated": [true], "tick_failed": 0}
E           AssertionError: assert (0, 0, '2026-...:01:00+00:00') == (1, 1, None)
1 failed, 1 warning in 0.83s
```
- The poll failure is reported with the wrong count and a false successful-tick timestamp. Scope 2(f) covers this branch independently of the already corrected maintenance-stage case.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C2 — claude-1

Vote: REAL
Severity: MINOR
Evidence:
- Review HEAD: `4fed423eb3c56aa5b2678753cc3c58abb926f0d7` (matches pinned SHA).
- `docs/monitoring.md:440` documents the public `after` keyset cursor; the hostile-input catalog includes out-of-range UTC conversions among parser/read cases requiring handled refusal.
- At `src/smi_monitoring/polling/store.py:118–120`, cursor parsing maps malformed input to `invalid_recent_x_window`, but its exception list omits `OverflowError` from `instant(end)`.
- Independently constructed `RecentPolling` with a valid `ActorContext` and a database boundary sentinel; no real database or provider access occurred.
- Command: `env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l4-venv/bin/python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-C2-claude-1.py`
- Literal output:
```text
'9999-12-31T23:59:59-05:00' -> OverflowError: date value out of range; database_calls=0
'0001-01-01T00:00:00+05:00' -> OverflowError: date value out of range; database_calls=0
'not-a-time' -> EvidenceError: invalid_recent_x_window; database_calls=0
'' -> EvidenceError: invalid_recent_x_window; database_calls=0
'２０２６-０１-０１T００:００:００Z' -> EvidenceError: invalid_recent_x_window; database_calls=0
'2026-01-01T00:00:00Z' -> AssertionError: database boundary reached; database_calls=1
```
- The valid control reaching the sentinel confirms the probe exercises the actual public method and workspace validation succeeds.
- The correction diff adds `after` and this parser; `9ac635e` has no cursor parameter. This is introduced by the correction.
- Synthetic malformed cursors only: no failure of ordinary returned `next` cursors is established. MINOR follows REVIEW.md's synthetic-input ceiling.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 — claude-2

Vote: REAL
Severity: MINOR
Evidence:
- Independently reproduced at pinned HEAD 4fed423eb3c56aa5b2678753cc3c58abb926f0d7; relevant product files are unchanged from 1612303.
- docs/monitoring.md:440 documents the public after cursor. REVIEW.md includes parser crashes; catalog C3 includes out-of-range inputs and UTC conversion extremes.
- src/smi_monitoring/polling/store.py:118–120 normalizes invalid cursors to invalid_recent_x_window but omits OverflowError; recent/route.py:29 UTC conversion raises it.
- New after validation is present in 9ac635e..1612303; collected_windows is absent at 1c48ead. INTRODUCED-BY-CORRECTION.
- Own probe constructs RecentPolling, uses a real ActorContext, and replaces only the database boundary with an immediate rejection. No database connection or provider call occurs.
- Command: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l4-venv/bin/python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-C2-claude-2.py
- Literal output:
```text
'9999-12-31T23:59:59-05:00' OverflowError date value out of range
'0001-01-01T00:00:00+05:00' OverflowError date value out of range
'not-an-instant' EvidenceError invalid_recent_x_window
'' EvidenceError invalid_recent_x_window
'２０２６-０１-０１T００:００:００Z' EvidenceError invalid_recent_x_window
'2026-01-01T00:00:00+00:00' AssertionError DATABASE_REACHED
database_connect_attempts: 1
```
- Both extreme timestamps fail before the database boundary; the valid control reaches it. Malformed controls use the intended domain refusal.
- Synthetic malformed cursor only: generated next cursors use stored UTC ends, so no ordinary runtime cursor failure is established. MINOR follows REVIEW.md's synthetic-input cap.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — claude-1

Vote: REAL
Severity: MINOR
Evidence:
- Independently reproduced at pinned HEAD 4fed423eb3c56aa5b2678753cc3c58abb926f0d7; own_repro=true.
- AC5 volume counts require each candidate window not reached before max_seconds to count as waiting. AC8 and constraint 14 require saved same-activation pairs to be found independently of collected-window cardinality.
- src/smi_runtime/runtime.py:420-422 returns after the first page when its read consumes the deadline, without counting valid later-page pairs. The earlier return at 410-412 likewise counts only the current page's pending suffix.
- My probe collected B and D for two topics through installed polling and simulated HTTP, independently inserted 500 older unpaired rows per topic, and advanced the trusted monotonic clock by two seconds after each real owner page read (max_seconds=1). Each topic has 502 rows, below the installed per-topic cap.
- This input is synthetic: SQL-created historical rows do not establish documented activation chronology, and slow-read timing is injected. Under REVIEW.md its severity is capped at MINOR. No throughput claim is made.
- Own probe: OUT/test_c3_claude1.py::test_later_page_waiting_accounting. Managed run: review-20261124234324-79051. Literal output:
```text
COUNTS [{'topic_key': 'cushion', 'n': 502}, {'topic_key': 'serum', 'n': 502}]
PAGES 1000 4 PENDING 2
TICK_1 {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
TICK_2 {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
PAGE_STARTS [None, None]
E       AssertionError: assert 0 == 2
1 failed, 4 warnings in 2.93s
```
- The probe separately followed the real owner cursor and found two same-cadence pairs on page two; QuantitativeAlerts.requested confirmed both remained unassessed after both ticks. Thus this is a wrong waiting count and healthy state, not merely permitted deferral of detect calls.
- At 9ac635e, _volume reads up to 5000 rows, builds all pending pairs before checking the deadline, and counts the whole pending suffix; this 1004-row case is below that cap. The new deadline/page-boundary omission differs from the decided oldest-5000 defect.
- Reproduction command: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/tests:/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src uv run --locked python -m pytest -p conftest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/c3-claude1-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/test_c3_claude1.py
- Exclusive database-test slot explicitly released to the lead after this single managed command completed.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — claude-2

Vote: REAL
Severity: MINOR
Evidence:
- Reviewed pinned HEAD `4fed423eb3c56aa5b2678753cc3c58abb926f0d7`; source remained read-only.
- AC5 explicitly says: “A candidate window not reached before max_seconds ... count[s] as waiting.” AC8 requires reading saved unassessed baseline pairs; stopping detect calls at the deadline is allowed.
- `src/smi_runtime/runtime.py:390` restarts from `after=None`; lines 410–412 count only the current page's pending suffix; lines 420–422 return at the deadline without accounting for later pages.
- Independent probe `probe-C3-claude-2.py` calls the actual public `LocalRuntime.tick` with 1002 ordered synthetic window records, including two valid same-activation pairs on page two. The tick's persistence boundary and owner responses are replaced; there is no database or HTTP access.
- A first-page read advances the injected monotonic clock by 2 seconds against a 1-second tick budget. Both ticks restart at page one and report no waiting. A zero-delay control on exactly the same rows detects both pairs.
- Command: `env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l4-venv/bin/python /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/probe-C3-claude-2.py`
- Literal output (exit 0):
```text
{"candidate_pairs": 2, "detect_calls": 0, "read_cursors": [null, null], "read_seconds": 2, "results": [{"attempted": 0, "failed": 0, "state": "healthy", "waiting": 0}, {"attempted": 0, "failed": 0, "state": "healthy", "waiting": 0}]}
{"candidate_pairs": 2, "detect_calls": 2, "read_cursors": [null, ["2026-10-28T12:00:00+00:00", "00000000-0000-0000-0000-0000000003e8"], null, ["2026-10-28T12:00:00+00:00", "00000000-0000-0000-0000-0000000003e8"]], "read_seconds": 0, "results": [{"attempted": 2, "failed": 0, "state": "healthy", "waiting": 0}, {"attempted": 0, "failed": 0, "state": "healthy", "waiting": 0}]}
CONFIRMED: deadline hides two later-page candidates; slow ticks report healthy/waiting=0; fast control detects both.
```
- The correction diff changes global pending-pair accounting into page-local accounting with these early returns; this is new deadline-boundary evidence below the old 5000-row cap.
- Synthetic input limits this finding to MINOR under REVIEW.md. This establishes an accounting defect, without claiming measured production throughput or independently reproducing PostgreSQL/public-polling history.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## Consolidated vote records

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
