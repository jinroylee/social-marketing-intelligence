# S09 round 3 — Validator vote (blind third voter)

role: validator · generation: c3457d806289480aaa4772f007686b36 · dispatch_id: S09-r3-validate
Activation: cwd `/Users/makinarocks/smi-h2/sources/validator/c3457d806289480aaa4772f007686b36/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2` (= pinned SHA); branch: empty (detached HEAD). Product files equal 7dae98c.
Own probes: the scratchpad file `test_validator_s09r3.py` (outside the tree), run with `dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked python -B -m pytest -p conftest -p no:cacheprovider -q -s …`. Managed runs: `validator-20261125090557-94487` (C1, C3, C4), `validator-20261125090628-95214` (C2) and `validator-20261125090735-96263` (stage RuntimeError). Logs: `/Users/makinarocks/smi-h2/outputs/validator/c3457d806289480aaa4772f007686b36/runs/<run_id>/stdout.log`. I did not open any hunter probe script. I did not rerun the full suite (check record: 4406 passed).

Root-cause note: C1, C2 and C3 have one root cause. `_turn` (`src/smi_runtime/runtime.py:251-264`) sets the component state only from the one exception that escapes the component method, and only for `EvidenceError` and `_LOCAL_FAILURES`. Two cases follow. (a) Any other `Exception` from a `COUNTS` site escapes `tick` after `_account` counted it on a local `_Turn` (C3, and the hidden C1 rows). (b) A later `NO_COUNT` raise in the `_maintain` `finally` replaces an earlier `EvidenceError` (C2). The class instruction K below covers C1, C2 and C3. C4 is separate.

## C1 — REAL, MINOR (own_repro=true)
Evidence (run 94487, enumerating `tests/test_runtime_tick.py::_class_cases` at HEAD):
```
C1 polling.run_due ['OperationalError', 'OSError', 'EvidenceError']
C1 evidence.expire ['OperationalError', 'OSError', 'EvidenceError']
C1 evidence.reconcile_orphans ['OperationalError', 'OSError', 'EvidenceError']
C1 evidence_sets.list_sets ['OperationalError', 'OSError', 'EvidenceError']
C1 knowledge.reconcile ['OperationalError', 'OSError', 'EvidenceError']
C1 worker_factory().run_one ['OperationalError', 'OSError', 'EvidenceError', 'RuntimeError']
C1 alerts.detect ['OperationalError', 'OSError', 'EvidenceError', 'RuntimeError']
C1 total cases 50
```
Line 565 adds `RuntimeError` only when `rule == ITEM`. The binding S09-R2-C1 METHOD CHANGE requires the class test to cover "`psycopg.OperationalError`, `OSError`, `EvidenceError`, and one other `Exception` where the contract says an item or a stage failure counts". AC5 says "A run in which a stage raises counts `failed = 1`", so the four stage sites need that fourth row, and the test omits it. The omitted rows would fail at HEAD. In run 96263, a `RuntimeError` injected at `evidence.expire` gives `('escaped', 'RuntimeError') last_tick_at None maintenance_runs [False]`: the tick returns nothing and records nothing. (In that run my harness had a recursion bug for the other three stages, so I rely only on the `expire` line. The other three stages use the same `_call` → `_turn` path.)
Severity: MINOR. This is a gap in the binding verification method, not a production result by itself. Its input is synthetic (an injected stage exception), and the product defect it hides is voted under C3.

## C2 — REAL, MINOR (own_repro=true)
Evidence (run 95214): stage `evidence.expire` raises `EvidenceError('workspace_access_denied')`, maintenance cadence 3600 s, second tick at +61 s:
```
C2 record_fails=False first= {'state': 'blocked', 'reason': 'workspace_access_denied', 'failed': 1} expire_calls_after_61s= 1 ... blocked= {'maintenance': 'workspace_access_denied'}
C2 record_fails=True  first= {'state': 'failing', 'reason': 'runtime_component_failed', 'failed': 1} expire_calls_after_61s= 2 second= {'state': 'blocked', ...}
```
When `store.record_maintenance` also raises `psycopg.OperationalError` in the `finally` (`runtime.py:540-542`), Python replaces the pending `EvidenceError`. The tick then reports `failing/runtime_component_failed`, `_blocked` stays empty, and the stage is called again at +61 s. AC5 state precedence says "1. `blocked`, with the `EvidenceError` code, when a component call raised `EvidenceError`". AC7 says "makes the component `blocked` with that code, and it is not retried in this instance". AC5 treats a stage exception as a component exception. The failure count (1) is correct.
Severity: MINOR. AC5 precedence rule 1 and AC7 "not retried in this instance" fail, but only on a synthetic compound input: an owner refusal and a database failure of the record write in the same turn, both injected.

## C3 — REAL, MINOR (own_repro=true)
Evidence (run 94487): real PostgreSQL, real `RecentPolling.run_due` and installed `XRecentRoute`, simulated HTTPS only. Tick 1 used a normal reply. Tick 2 (+3600 s) got a 200 body equal to `response()` plus `"extra": [[[…]]]`, 20,000 levels deep (40,270 bytes, under `MAX_BYTES = 65536`):
```
C3 depth 20000 bytes 40270 first healthy 1 second ('escaped', 'RecursionError') http_sent 2 last_tick_unchanged True health_polling healthy third ('waiting', 'live_x_response_unavailable', 0, 1) occurrence_states ['uncertain', 'collected']
```
`json.loads` (`route.py:134`) raises `RecursionError`. That is a `RuntimeError`, so the route's `except (ValueError, UnicodeError)` does not catch it, and `run_due` lets it out. `_call` counts it on a local `_Turn` (`runtime.py:293-297`), but `_turn` catches only `EvidenceError`/`_LOCAL_FAILURES`, so `tick` raises. No tick is recorded, health still says polling `healthy` with the old `last_tick_at`, and `run()` (`runtime.py:554`) leaves its loop. The CLI then exits 1 through `cli.py:104`. On the next tick the dispatched occurrence becomes `uncertain`, with no second HTTP request, so no duplicate effect occurs. The decided S09-R2-C1 binding says "each `run_due` call that raises counts `failed = 1` for polling (any `Exception`)" and "The tick's top-level `failed` is at least 1". AC5 polling says "a raised exception count[s] as failed". The tick returns no count at all. One more `run_due` reached the same path in my depth-10 control: `('escaped', 'IndexError')`. That `IndexError` came from my simulated-HTTP stub running out of replies, so it is a harness artifact and is not claimed.
Severity: MINOR, not MAJOR. The contract covers the input (AC5 polling, the decided R2-C1 "any Exception"), and a documented provider-mode path can produce it, so it is real. But it is rare: the fixed official HTTPS host must send a 20,000-deep JSON body. No data is lost and no request is reissued. REVIEW.md says "MINOR = wrong result on a rare reachable input".

## C4 — NOT REAL (own_repro=true)
Evidence (run 94487; I called the checked-in `test_r2_c1_class_the_call_site_table_covers_every_owner_call_in_runtime_py` with only `Path.read_text` of `runtime.py` replaced by in-memory mutations):
```
C4 original scan=PASS
C4 extra_unwrapped_run_due scan=PASS
C4 aliased_new_method scan=PASS
```
The mechanics reproduce. The cited requirement does not ask for more, though. S09-R2-C1 names the accepted method itself: "for example by asserting the table covers every `self.<owner>.<method>(` call in `runtime.py`, found by a source scan". That is a name-set comparison, which by construction cannot detect a second call of a listed `owner.method` or a call through a local alias. The implementation follows the binding example. The input is a future source mutation, so there is no reachable wrong product result. Hardening the guard (an AST check) would change the method the binding accepted, so it belongs to a later decision and is not a defect of this correction. The guidance in `src/smi_runtime/AGENTS.md` ("every owner call … goes through `LocalRuntime._call`") is a rule for authors and has no additional test requirement.

## CORRECTION INSTRUCTION K (class; covers C1, C2, C3)
Behaviour to reach (binding, from AC5, AC7, AC10 and the S09-R2-C1 METHOD CHANGE):
1. A raised call at a `COUNTS` site (`polling.run_due`, `evidence.expire`, `evidence.reconcile_orphans`, `evidence_sets.list_sets`, `knowledge.reconcile`) with any `Exception` counts `failed = 1` for that component. It does not escape `tick`. The tick returns the AC5 result and calls `store.record_tick(successful=False)`. `last_successful_tick_at` is not updated and `last_tick_at` is. Later components still have their turn. Counts from calls that returned before the raise stay.
2. One place decides the component state of a turn: `_turn`, or one helper it uses. It considers every exception raised by a component call of that turn, not only the last one to escape, and applies AC5 precedence. If any call raised `EvidenceError`, the state is `blocked` with that code, `_blocked[name]` is set, and the component is not called again in this instance. Otherwise, if any call raised `psycopg.OperationalError`/`OSError`, the state is `failing` with `runtime_component_failed` and the existing capped backoff in `_component_backoff`. For C2, a record-write failure in `_maintain`'s `finally` must not replace a stage `EvidenceError`: the result is blocked with `workspace_access_denied` and `failed = 1`.
3. Non-binding, possibly a PRODUCT DECISION: the state for a `COUNTS` raise that is neither `EvidenceError` nor local. AC7 names only those kinds. A literal reading of AC5 precedence would give `healthy` with reason `runtime_component_failed`. I recommend `failing` with `runtime_component_failed` and the same capped backoff, which is the state the existing class test asserts for non-`EvidenceError` rows. If the coordinator does not accept that reading, ask the Answerer.
4. Non-binding mechanism: `_account` records the error kind on the `_Turn` for `COUNTS` and `NO_COUNT` sites, for example the first `EvidenceError` code and a local-failure flag. `_turn` catches `Exception`, but only re-raises when the escaping error is from a `NO_COUNT` site and is neither `EvidenceError` nor local, so today's behaviour stays. Do not add a per-site `turn.fail`.
Failing regression tests to commit first:
- `tests/test_runtime_tick.py::test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule`: extend `_class_cases` so every `COUNTS` row also gets `RuntimeError('injected')`. That adds 5 rows (`polling.run_due-RuntimeError`, `evidence.expire-RuntimeError`, `evidence.reconcile_orphans-RuntimeError`, `evidence_sets.list_sets-RuntimeError`, `knowledge.reconcile-RuntimeError`), 55 in total. Expected per row: component `failed == 1`, tick `failed == 1`, `last_successful_tick_at is None`, state per item 3. (Covers C1.)
- `tests/test_runtime_monitoring.py::test_r2_c1_a_real_nested_provider_body_raising_in_run_due_counts_failed_and_the_tick_returns`: use the `Monitoring` harness, `settings(components=('polling',), max_polls=1)`, and tick 1 with `m.reply(1)`. Then advance the clock 3600 s and reply `200` with the body `json.dumps(response())[:-1] + ', "extra": ' + '['*20000 + ']'*20000 + '}'` as bytes. Expected: `tick` returns, polling `failed == 1`, top-level `failed == 1`, health `last_successful_tick_at` equals tick 1's value, `last_tick_at` advanced, `len(m.sent) == 2`. (Covers C3.)
- `tests/test_runtime_maintenance.py::test_ac7_a_stage_evidence_error_stays_blocked_when_the_run_record_write_also_fails`: parametrize over the 4 stage sites × `psycopg.OperationalError('record network')`/`OSError('record disk')` raised by `store.record_maintenance`, with the stage raising `EvidenceError('workspace_access_denied')`. Expected: maintenance `blocked`/`workspace_access_denied`, `failed == 1`, tick `failed == 1`. After +61 s (record write restored), tick again: the stage is not called, the state is `blocked` and `failed == 0`. (Covers C2.)
Scope limits: change only `src/smi_runtime/runtime.py` (`_call`/`_account`/`_turn`/`_Turn`), the tests above, and one sentence in `src/smi_runtime/AGENTS.md` if the boundary rule text changes. No owner change: a `RecursionError` mapping in `smi_monitoring/polling/route.py` is a non-binding follow-up and out of scope. Do not change `NO_COUNT` or `ITEM` behaviour, the backoff formula, the blocked-until-restart rule, `ownership_lost`, `next_due`/`runnable`, `run()` or the CLI. All existing tests must pass unchanged, except the parameter list of the class test.

## CORRECTION INSTRUCTION C4 (only if accepted despite the NOT REAL vote; all non-binding)
Behaviour: replace the name-set comparison with an `ast` scan of `src/smi_runtime/runtime.py`. Every `ast.Attribute` on `self.<owner>` (owner in `OWNERS`) or `self.worker_factory()` that is called directly must be a `LIFECYCLE` site, or must sit inside a `self._maintenance_*` helper that `_call` wraps, or must be passed uncalled as the `function` argument of `self._call`. Any assignment of `self.<owner>` to a local name fails the test. Failing test first: `tests/test_runtime_tick.py::test_r2_c1_class_the_source_scan_rejects_unwrapped_and_aliased_owner_calls`, with the two in-memory mutations above (an extra `self.polling.run_due(self.actor)` after the `schedule.tick` call, and `poller = self.polling; poller.brand_new_call(self.actor)`). Expected: the scan fails for both and passes for the HEAD source. Scope: tests only.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
```
