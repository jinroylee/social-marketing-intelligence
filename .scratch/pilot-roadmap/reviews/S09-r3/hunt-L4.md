# S09 round 3 — L4 contracts and drift

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/878565cb7f7047a4b133204c3020fb59/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2`; detached branch (empty `git branch --show-current`). Product code head: `7dae98c0d2cccfa2a21d99a88fda6b430d6b7df0`.

## S09-R3-L4-1 — A real non-local `run_due` exception still aborts the tick without recording the required failure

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

## S09-R3-L4-2 — The mandatory source-scan gate accepts undeclared owner call sites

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

## Other probes

- Read the full correction diff (`1612303..7dae98c`) scoped to `src tests tools docs pyproject.toml README.md`; it changes runtime.py, runtime AGENTS.md and test_runtime_tick.py only.
- Read the authorized spec, contract, constraints, decided/known/accepted findings, neutral correction summary, check record, review instructions and lens/catalog. No earlier votes or implementor reports opened.
- Compared runtime reason/state registry imports, `_finish` fallback mapping, health projection and the touched documentation statements; searched tracked emitters/refusals and the relevant `runtime_component_failed`, `runtime_item_failed`, count-rule literals with `git grep`. No additional code-list disagreement found in the in-scope correction.
- Verified `src/smi_runtime/CLAUDE.md` is a tracked relative symlink to `AGENTS.md`.
- Read `1612303:src/smi_runtime/runtime.py` exception handling. The ticket base has no runtime.py, so neither issue is pre-existing at `1c48ead`; L4-1 is an incomplete accepted correction, and L4-2 is introduced by this correction.
- Did not rerun the full suite or use live providers. Source tree was kept read-only; probe scripts and pytest temporary files are under OUT. Exclusive managed DB turn was released after the two focused runs.
