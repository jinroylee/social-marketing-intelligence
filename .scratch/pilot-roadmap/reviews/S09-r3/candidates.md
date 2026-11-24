# S09 round 3 candidates

Product head: 7dae98c0d2cccfa2a21d99a88fda6b430d6b7df0; managed pinned head: b41035fa071f9c9849b4db0e4e9f58e9eb77fef2.

All four hunter lenses completed. Duplicate L2/L3 compound-failure reports are merged. No known issue or decided finding is re-reported without new evidence. PRE-EXISTING means present at the ticket base, not merely present before the correction. No votes are included in this file.

## C1

- Lenses: L1
- Tag: INTRODUCED-BY-CORRECTION
- Proposed severity: MINOR
- File:line: tests/test_runtime_tick.py:565
- PRE-EXISTING: no
- Baseline / decided-list check: No runtime/tick tests exist at 1c48ead. The class-test generator does not exist at 1612303; it is added at 7dae98c. This is new verification evidence for the accepted R2-C1 correction, not a decided zero-count symptom.

# S09-R3-L1-1 — Mandatory class test omits the other-Exception cases for every maintenance stage

- Class: `test-gap`
- Severity: **MINOR**
- Location: `tests/test_runtime_tick.py:565`
- Input: **synthetic** (inspection of the fault-injection test matrix; this finding does not claim a reachable provider failure or a demonstrated production accounting defect).
- Expected: `inputs/S09-r2-accepted.md`, S09-R2-C1, **METHOD CHANGE**, explicitly requires the table-driven class test to include the three named exception kinds **“and one other Exception where the contract says an item or a stage failure counts.”** The same document requires this verification as part of the correction, in addition to the AC5/AC7/AC10 behavior.
- Actual: `_class_cases()` adds `RuntimeError` only when `rule == ITEM`. All maintenance stages have `COUNTS`, so the generated 50 cases contain no other-Exception case for any stage. The new test therefore does not fulfill the binding class-test requirement, even though its current 50 cases pass.
- All instances: `evidence.expire`, `evidence.reconcile_orphans`, `evidence_sets.list_sets` (declared inside the knowledge stage), and `knowledge.reconcile`, at table lines 514–517. All are omitted by the common generator at line 565.
- New evidence relative to decided S09-R2-C1: this is the newly added correction test's actual generated parameter list at `7dae98c`; the accepted finding and its required method predate this test. This does not re-report the original raised-`run_due` zero-count symptom.

Reproduction (no database or external I/O; exact reviewed source imported with `-B`):

```sh
PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/probe-l1-required-stage-cases.py
```

Probe contents:

```python
from test_runtime_tick import _class_cases

actual = {(case.values[0], type(case.values[1]).__name__) for case in _class_cases()}
required_stages = ('evidence.expire', 'evidence.reconcile_orphans', 'evidence_sets.list_sets', 'knowledge.reconcile')
missing = [site for site in required_stages if (site, 'RuntimeError') not in actual]
print('missing other-Exception stage rows:', ', '.join(missing))
assert not missing, 'R2-C1 binding class-test requirement is incomplete'
```

Literal output (exit 1):

```text
missing other-Exception stage rows: evidence.expire, evidence.reconcile_orphans, evidence_sets.list_sets, knowledge.reconcile
Traceback (most recent call last):
  File "/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/probe-l1-required-stage-cases.py", line 7, in <module>
    assert not missing, 'R2-C1 binding class-test requirement is incomplete'
           ^^^^^^^^^^^
AssertionError: R2-C1 binding class-test requirement is incomplete
```

Additional scope verification: `probe-l1.py` exercised the actual `_call` boundary at all 16 declared sites with OperationalError, OSError, EvidenceError and RuntimeError (64 combinations); all failure-count and propagation assertions passed. Actual polling `_turn` probes also returned `failed=1` with the required failing/blocked states and zero new failures on a second turn skipped by backoff/block. No additional product-behavior candidate was established. The staged full-suite record was read; no full suite, database test, live provider, or source write was performed.

## C2

- Lenses: L2, L3
- Tag: UNFIXED-ACCEPTED
- Proposed severity: MINOR
- File:line: src/smi_runtime/runtime.py:540
- PRE-EXISTING: no
- Baseline / decided-list check: No runtime exists at 1c48ead. At 1612303, the maintenance finally record write already masks a pending stage error before _turn classifies it. The correction retains that behavior. Tag denotes incomplete R1-C4 state/blocked preservation on new compound-failure evidence; its single-error failure count is fixed. Independent L2 and L3 reports merge into this one candidate.

# S09-R3-L2-1 — a failed maintenance record write erases a stage's blocked-until-restart disposition

- Class: `hostile-input` / `behaviour-change` (compound owner exceptions).
- Severity: **MINOR**.
- Input: **synthetic**. The reproduction injects two owner exceptions and substitutes an in-memory connection/recording seam; it runs the real `LocalRuntime.tick`, `_maintenance`, `_maintain`, `_call` and `_turn`. No database is contacted. The synthetic-input severity cap applies. An actual simultaneous owner refusal and failed PostgreSQL record connection has not been reproduced.
- Location: `src/smi_runtime/runtime.py:540-542` (the record call in `finally`), with classification at `src/smi_runtime/runtime.py:251-262`.

Expected: S09 contract AC5 component-state precedence puts `blocked` above `failing` when a component call raised `EvidenceError`. AC7 says a component call raising `EvidenceError` makes that component `blocked` with its code and it is not retried in that instance. S09-r1-accepted.md C4 explicitly applies this rule to a maintenance-stage `EvidenceError`; S09-r2-accepted.md C1 requires checking exception state and the lock/record paths throughout the runtime.

Actual: a maintenance stage raises `EvidenceError('workspace_access_denied')`, but the `store.record_maintenance` call in the `finally` block then raises `psycopg.OperationalError('record network')`. Python replaces the exception being propagated. `_turn` sees only the later local failure, returns `failing/runtime_component_failed`, and never records `_blocked['maintenance']`. At the next backoff due time the failed stage is called again in the same instance. `failed=1` and the unsuccessful tick flag are correct; the state, reason, and blocked-until-restart behavior are wrong.

All instances: the shared `finally` write can mask a refusal from each stage site: `evidence.expire` (`runtime.py:520`), `evidence.reconcile_orphans` (`:521`), `evidence_sets.list_sets` (`:522`, inside the knowledge stage), and `knowledge.reconcile` (`:527`). The probe exercises all four. The same mechanism applies when the record connection or record write raises `OSError` instead of `OperationalError`; the reported reproduction uses `OperationalError`.

Decided-list comparison: this is new compound-failure evidence for the C4 exception class, not a repeat of its original zero-failure-count claim. The single-error control is correctly blocked and is not called again. Neither the decided points nor known issues authorize a later record-write failure to remove an earlier stage refusal's blocked disposition.

Reproduction (run from the pinned source cwd; no source files or caches are written):

```sh
PYTHONPATH=src /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2_probe.py
```

Literal output:

```text
boundary cases passed: 64
{"control": "record write succeeds", "reason": "workspace_access_denied", "stage_calls_after_60s": 1, "state": "blocked"}
{"blocked": {}, "failed": 1, "reason": "runtime_component_failed", "stage": "expire", "stage_calls_after_60s": 2, "state": "failing", "successful": false}
{"blocked": {}, "failed": 1, "reason": "runtime_component_failed", "stage": "reconcile_orphans", "stage_calls_after_60s": 2, "state": "failing", "successful": false}
{"blocked": {}, "failed": 1, "reason": "runtime_component_failed", "stage": "list_sets", "stage_calls_after_60s": 2, "state": "failing", "successful": false}
{"blocked": {}, "failed": 1, "reason": "runtime_component_failed", "stage": "reconcile", "stage_calls_after_60s": 2, "state": "failing", "successful": false}
generic expire: escaped=RuntimeError; tick_records=0
generic reconcile_orphans: escaped=RuntimeError; tick_records=0
generic list_sets: escaped=RuntimeError; tick_records=0
generic reconcile: escaped=RuntimeError; tick_records=0
hostile config/CLI probes passed: 31 (Unicode preserved; invalid input refused)
```

Other probes: all 16 declared boundary rules × `OperationalError`, `OSError`, `EvidenceError`, and `RuntimeError` give their declared counts (64 cases). Four generic stage exceptions escape as unexpected errors; no separate finding is claimed because AC13 defines unexpected command failure. Thirty-one config/CLI probes cover positive/negative 5000-digit integers, out-of-range integers, 10,000-level inline nesting, empty/whitespace files, wrong types, duplicate keys, a 1 MB input, a 10,000-character path, abbreviated flags/subcommands, and exact identity preservation for mixed CJK/Latin, NFC/NFD accents, fragments, full-width forms, sharp-s, dotted-I, particles, exclusion/negation text and emoji. These probes found no additional candidate. C1 matching is not applicable per the contract; the runtime compares closed codes and preserves identity text. No full suite, live provider call, or database test was run. Final `git status --porcelain` output is empty.


### Independent duplicate reproduction (L3)

## S09-R3-L3-1 — maintenance record failure replaces an earlier blocking stage error

- Class: `behaviour-change` (exception composition / AC7 state precedence).
- Severity: MINOR. Reproduction input is **synthetic**: injected owner and record-write exceptions over memory-only database doubles. No real database or live provider was used.
- Location: `src/smi_runtime/runtime.py:540-542`, with classification at `:252-262`.
- Expected: contract AC5 state precedence gives `blocked` with the `EvidenceError` code when a component call raises `EvidenceError`; AC7 says it is not retried in that instance. S09-r1-accepted C4 specifically requires a stage `EvidenceError` to keep maintenance blocked while counting one failure. S09-r2-accepted C1 requires the central boundary to preserve AC7 state precedence and the blocked-until-restart rule.
- Actual: `_call` counts the stage error but does not classify or retain it. `_maintain` then calls `record_maintenance` in its `finally`. If that call raises `OSError`/`psycopg.OperationalError`, Python replaces the pending `EvidenceError`. `_turn` sees only the record-write error, reports `failing/runtime_component_failed`, leaves `_blocked` empty, and retries the blocked stage when local backoff ends. Failure count remains correctly one; it is the state, reason, and next-call behavior that are wrong.
- All instances: the shared finalizer can replace an `EvidenceError` from `evidence.expire` (`:520`), `evidence.reconcile_orphans` (`:521`), `evidence_sets.list_sets` (`:522`), or `knowledge.reconcile` (`:527`). Each was probed. A local error while opening/committing the record connection uses the same finalizer path as the probed `store.record_maintenance` error.
- Relationship to decided findings: this is new two-error evidence for the accepted maintenance exception class, not a repeat of the corrected zero-failure count. The single-error stage cases still count one and block correctly. The nested-error behavior is already present at `1612303`; it is in round-3 scope (2), which explicitly includes every exception kind, component state and reason for maintenance owner calls. It is not present at ticket base `1c48ead` (the runtime file does not exist there).

Reproduction command (source is read-only; the script loads the pre-correction runtime with `git show` and uses the installed exact source for HEAD):

```sh
PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/L3-composition-probe.py
```

Relevant literal output:

```text
1612303 maintenance EvidenceError (1, 'blocked', 'workspace_access_denied', False, {'maintenance': 'workspace_access_denied'})
1612303 maintenance nested EvidenceError/OSError (1, 'failing', 'runtime_component_failed', False, {})
HEAD maintenance EvidenceError (1, 'blocked', 'workspace_access_denied', False, {'maintenance': 'workspace_access_denied'})
HEAD maintenance nested EvidenceError/OSError (1, 'failing', 'runtime_component_failed', False, {})
HEAD nested retry expire_calls= 2 first= {'state': 'failing', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 1, 'reason': 'runtime_component_failed', 'next_due': '2026-10-28T10:01:00+00:00'} second= {'state': 'failing', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 1, 'reason': 'runtime_component_failed', 'next_due': '2026-10-28T10:03:00+00:00'}
HEAD nested stage expire => 1 failing runtime_component_failed blocked= {}
HEAD nested stage reconcile_orphans => 1 failing runtime_component_failed blocked= {}
HEAD nested stage list_sets => 1 failing runtime_component_failed blocked= {}
HEAD nested stage reconcile => 1 failing runtime_component_failed blocked= {}
```

## C3

- Lenses: L4
- Tag: UNFIXED-ACCEPTED
- Proposed severity: MAJOR
- File:line: src/smi_runtime/runtime.py:252
- PRE-EXISTING: no
- Baseline / decided-list check: No runtime exists at 1c48ead. At 1612303, _turn already lets non-EvidenceError/non-local exceptions escape. At 7dae98c the new boundary counts locally and rethrows, so the accepted R2-C1 any-Exception observable failure requirement remains incomplete. UNFIXED-ACCEPTED here explicitly refers to R2-C1, extending that tag to the accepted round-2 correction. Not INTRODUCED-BY-CORRECTION.

— A real non-local `run_due` exception still aborts the tick without recording the required failure

- Class: `registry-drift` (declared call rule versus observable tick/health); proposed severity: **MAJOR**.
- Locations: `src/smi_runtime/runtime.py:293`–297 (`COUNTS` records into a temporary turn then rethrows), `src/smi_runtime/runtime.py:252`–264 (only `EvidenceError`, `psycopg.OperationalError` and `OSError` become a component result), and `src/smi_runtime/runtime.py:239` (record never reached). Real owner origin: `src/smi_monitoring/polling/route.py:134`–136.
- Expected: `inputs/S09-r2-accepted.md`, S09-R2-C1, binding paragraph: “each `run_due` call that raises counts `failed = 1` for polling (any `Exception`)”; “The tick's top-level `failed` is at least 1”. AC5 also says a polling raised exception counts failed. The correction's declared `CALL_RULES['polling.run_due'] = COUNTS` at runtime.py:41 must yield that observable result.
- Actual: a valid, 40,047-byte HTTP JSON body with an extra field nested 20,000 arrays deep raises `RecursionError` inside the installed `XRecentRoute`. `_call` increments a local `_Turn`, then `_turn` lets that exception escape. `tick` returns no result and never records the tick or its component state. A previously healthy polling component still reads `healthy`, with the old `last_tick_at`. A continuous `run` process also exits the loop because runtime.py:554 does not handle the exception.
- Reachability: **real** input through the documented provider-mode polling path. The probe uses real PostgreSQL, real `RecentPolling.run_due`, the installed X route and the installed runtime. Only the HTTPS transport is simulated, as AC17 requires. No owner call is replaced or made to raise. The body is valid JSON and smaller than the installed 65,536-byte limit. An extra response field is accepted by the route on the shallow control. The depth-5,000 control returned normally; depth 20,000 exposes the real parser exception.
- Decided comparison / new evidence: this is **incomplete correction of accepted S09-R2-C1**, not a re-report of its three already-tested exception types. The new evidence is an actual fourth exception kind emitted by an installed owner on bounded external input. The new class-case generator at `tests/test_runtime_tick.py:560`–566 tests only the three named kinds for `polling.run_due`; it also omits the separately mandated fourth exception kind for every maintenance stage.
- Instances: the unsupported-`Exception` exit is shared by every component via `_turn`. Every `COUNTS` site (`polling.run_due`, `evidence.expire`, `evidence.reconcile_orphans`, `evidence_sets.list_sets`, `knowledge.reconcile`) increments an in-memory count and then loses it if a non-`EvidenceError`/non-local exception escapes. The real-owner reproduction establishes polling; other stage kinds are not claimed real without a separate reachable input. Item sites are handled correctly by the `ITEM` swallow path. No unknown-code projection defect was found.

Runnable reproduction, from the pinned source cwd:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B -m pytest -p conftest -p no:cacheprovider -q -s --tb=short --basetemp=/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/L4-pytest-tmp-depth20k /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/L4_exception_probe.py
```

Literal relevant output (managed run `review-20261125010236-10872`, exit 1):

```text
response_bytes=40047
simulated_http_calls=2
escaped=RecursionError
tick_returned=False
last_tick_unchanged=True
health_polling_state=healthy
F
=================================== FAILURES ===================================
____________ test_l4_real_nested_http_response_records_poll_failure ____________
../../../../outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/L4_exception_probe.py:28: in test_l4_real_nested_http_response_records_poll_failure
    assert result is not None, 'R2-C1 requires any raised run_due Exception to count failed in the tick'
E   AssertionError: R2-C1 requires any raised run_due Exception to count failed in the tick
E   assert None is not None
```

Full output: `/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/runs/review-20261125010236-10872/stdout.log`. Shallow control: run `review-20261125010213-10320`, 1 passed. The control probe then used depth 5,000 before its explicit change to 20,000.

## C4

- Lenses: L4
- Tag: INTRODUCED-BY-CORRECTION
- Proposed severity: MINOR
- File:line: tests/test_runtime_tick.py:535
- PRE-EXISTING: no
- Baseline / decided-list check: No tick tests exist at 1c48ead. The source-scan test does not exist at 1612303; it is added at 7dae98c. These are new false-negative mutation reproductions, not a decided production finding.

— The mandatory source-scan gate accepts undeclared owner call sites

- Class: `registry-drift`; proposed severity: **MINOR** (synthetic mutation only).
- Location: `tests/test_runtime_tick.py:535`–537.
- Expected: `inputs/S09-r2-accepted.md`, S09-R2-C1 METHOD CHANGE, class-test requirement: “A new call site that is not in the table must make the test fail”. The round-3 request explicitly asks whether “a new call site [can] escape it”. `src/smi_runtime/AGENTS.md:7` requires every new component owner call site to use the boundary and be declared in the class test.
- Actual: the test reduces all attribute references to a set of `owner.method` strings. Adding an additional, direct/unwrapped `self.polling.run_due(self.actor)` call passes unchanged because `polling.run_due` was already in that set. Adding a call through a local owner alias (`poller = self.polling; poller.unregistered_call(self.actor)`) also passes, with no declared rule for the new method. Thus the required guard does not establish the boundary invariant it claims to check.
- Reachability: **synthetic** future source mutations, performed only on in-memory strings; no source file was written or loaded as production code. This is a defect in the explicitly required correction-verification gate, not a claim that either added call currently exists in runtime.py.
- All instances proven: (1) another call of an already-listed method; (2) a new method reached through a local owner alias. The source-scan test uses the same lossy set/regex mechanism for every owner in `OWNERS`, and for `worker_factory().method`; it cannot distinguish repeated sites of those methods.
- Decided comparison / new evidence: this new test is introduced by the correction. No decided finding covers its demonstrated false negatives. The reproduction directly invokes the checked-in source-scan function and substitutes only its file-read result, so it is testing the actual guard rather than a separately reimplemented scanner.

Runnable reproduction, from the pinned source cwd (no database):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/L4_coverage_probe.py
```

Literal output (exit 0):

```text
original_source_scan=PASS
added_unwrapped_polling_run_due_scan=PASS
added_aliased_unregistered_call_scan=PASS
evidence.expire_exception_kinds=OperationalError,OSError,EvidenceError
evidence.reconcile_orphans_exception_kinds=OperationalError,OSError,EvidenceError
evidence_sets.list_sets_exception_kinds=OperationalError,OSError,EvidenceError
knowledge.reconcile_exception_kinds=OperationalError,OSError,EvidenceError
polling.run_due_exception_kinds=OperationalError,OSError,EvidenceError
```
