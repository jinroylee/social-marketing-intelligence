# S09 round 3 blind votes

Two independent fresh voters per candidate, with no inherited context and no access to other votes or hunter debate. All eight voters produced their own reproductions. Database probes were run one at a time through the managed review wrapper. The first C1 voter attempt failed at the usage limit before producing a vote; its independent fresh replacement is claude-1 below. No vote from the failed attempt is counted.

| Candidate | Votes | Tally severity | Note |
|---|---|---|---|
| C1 | 2 REAL / 2 | MINOR | Both severity votes MINOR. |
| C2 | 2 REAL / 2 | MINOR | Both severity votes MINOR. |
| C3 | 2 REAL / 2 | MINOR | REAL severity votes MINOR / MAJOR; lower severity used (REVIEW.md). |
| C4 | 2 REAL / 2 | MINOR | Both severity votes MINOR. |

The four candidates remain findings; review completion does not mean they are corrected. The real-provider-response path in C3 was exercised with simulated HTTPS and real PostgreSQL; C1, C2 and C4 are synthetic reproductions. No full suite was rerun.

## C1 — claude-1

Vote: REAL
Severity: MINOR

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/878565cb7f7047a4b133204c3020fb59/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2`; detached branch (empty branch output).
- `inputs/S09-r2-accepted.md`, C1 METHOD CHANGE, explicitly makes the class test binding and requires another Exception where an item or stage failure counts.
- `tests/test_runtime_tick.py:514–517` declares all four maintenance calls as COUNTS; line 565 adds RuntimeError only for ITEM. The generated matrix therefore misses all four required stage cases.
- The class test was added after `1612303`; the file does not exist at baseline `1c48ead`. Its reviewed contents match product head `7dae98c` (empty diff against HEAD).
- This is new evidence about the correction's mandatory verification, not the previously decided zero-count symptom. Synthetic-only test coverage gap: MINOR; no demonstrated production accounting defect.

Own literal reproduction (no database, external I/O, source writes, pytest, or caches; exit 0 confirms the four omissions):
```sh
PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B -c 'import test_runtime_tick as t; rows=list(t._class_cases()); stages=[s for s,(c,r,_) in t.CALL_SITES.items() if c=="maintenance" and r==t.COUNTS]; covered={p.values[0] for p in rows if isinstance(p.values[1],RuntimeError)}; print("generated:",len(rows)); print("stages missing other Exception:",sorted(set(stages)-covered)); assert len(set(stages)-covered)==4'
```
```text
generated: 50
stages missing other Exception: ['evidence.expire', 'evidence.reconcile_orphans', 'evidence_sets.list_sets', 'knowledge.reconcile']
```

## C1 — claude-2

Vote: REAL
Severity: MINOR
Evidence:
- Activated at the requested source cwd; HEAD b41035fa071f9c9849b4db0e4e9f58e9eb77fef2, detached branch.
- `inputs/S09-r2-accepted.md`, METHOD CHANGE, explicitly binds the class test to an additional Exception for item or stage failures; correctness is settled by that instruction.
- `tests/test_runtime_tick.py:565` adds RuntimeError only for ITEM; the four maintenance stage entries at lines 514–517 use COUNTS.
- My probe independently inspects the actual test function's pytest parametrization, rather than executing the candidate's script. All four stage entries have only the three named exceptions.
- The correction diff adds this test matrix; this is new verification noncompliance, not another claim that production failure accounting is broken.
- Input is synthetic; MINOR follows REVIEW.md. No database, provider, or full suite was used.
Own reproduction (exit 1):
```sh
PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C1-claude-2-repro.py
```
Literal output:
```text
declared test rows: 50
evidence.expire: EvidenceError, OSError, OperationalError
evidence.reconcile_orphans: EvidenceError, OSError, OperationalError
evidence_sets.list_sets: EvidenceError, OSError, OperationalError
knowledge.reconcile: EvidenceError, OSError, OperationalError
stage rows missing the fourth exception kind: 4
Traceback (most recent call last):
  File "/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C1-claude-2-repro.py", line 14, in <module>
    assert not missing, 'binding METHOD CHANGE requires one other Exception for stages'
           ^^^^^^^^^^^
AssertionError: binding METHOD CHANGE requires one other Exception for stages
```

## C2 — claude-1

Vote: REAL
Severity: MINOR (synthetic compound owner failures; no real database outage reproduced).
Identity: cwd `/Users/makinarocks/smi-h2/sources/review/878565cb7f7047a4b133204c3020fb59/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2`; branch output empty.
Contract AC5 gives EvidenceError blocked precedence; AC7 forbids retrying that component in the instance; S09-r1-accepted C4 expressly preserves this for stages. S09-r2-accepted C1 preserves AC7.
At `src/smi_runtime/runtime.py:540-542`, the final record error replaces the stage error; `_turn:251-262` classifies only the replacement. The single-error control confirms the intended blocked disposition.
Independent memory-only probe exercises real tick, maintenance lock/stages, final record boundary and retry; only connection transport, store and owner results are doubles. No PostgreSQL, providers, full suite or source writes.
Reproduction: `PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C2-claude-1-probe.py`
Literal output (exit 0):
```text
{"blocked_after_first": {"maintenance": "workspace_access_denied"}, "failed": 1, "first_reason": "workspace_access_denied", "first_state": "blocked", "record_failure": null, "second_state": "blocked", "stage": "expire", "stage_calls_after_60s": 1, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OperationalError", "second_state": "failing", "stage": "expire", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OperationalError", "second_state": "failing", "stage": "reconcile_orphans", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OperationalError", "second_state": "failing", "stage": "list_sets", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OperationalError", "second_state": "failing", "stage": "reconcile", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OSError", "second_state": "failing", "stage": "expire", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OSError", "second_state": "failing", "stage": "reconcile_orphans", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OSError", "second_state": "failing", "stage": "list_sets", "stage_calls_after_60s": 2, "successful": false}
{"blocked_after_first": {}, "failed": 1, "first_reason": "runtime_component_failed", "first_state": "failing", "record_failure": "OSError", "second_state": "failing", "stage": "reconcile", "stage_calls_after_60s": 2, "successful": false}
```
All four shared-finalizer stage sites reproduce: expire, reconcile_orphans, list_sets, reconcile. Failure count and unsuccessful tick flag remain correct; state/reason and retry are wrong. This adds compound-failure evidence beyond the accepted single-error case. Final `git status --porcelain` output was empty.

## C2 — claude-2

Vote: REAL
Severity: MINOR
Evidence:
- Independently reproduced at b41035fa071f9c9849b4db0e4e9f58e9eb77fef2; source cwd and detached HEAD verified.
- AC5 places blocked/EvidenceError before failing/local error; AC7 forbids retry in the same instance. Accepted R1-C4 explicitly preserves the stage's blocked disposition.
- runtime.py:540-542 writes the maintenance record in finally; its local error replaces the pending stage EvidenceError before _turn at :251-262 classifies it.
- The own probe exercises all four stages with successful recording and with OSError/OperationalError recording failures, using only in-memory connections and owners. No PostgreSQL or live provider is contacted.
- All controls stay blocked and call the refused stage once; all eight compound cases become failing, lose _blocked and call the stage twice after 60 seconds. Counts and unsuccessful-tick flags remain correct.
- This is new compound-failure evidence for incomplete R1-C4 preservation, within scope (2); neither known issue covers it. Synthetic-only reproduction limits severity to MINOR.
Own reproduction command:
`PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C2-claude-2-probe.py`
Representative literal output (other three stages produced the same states and call counts):
```text
{"blocked": {"maintenance": "workspace_access_denied"}, "failed": 1, "first_tick_successful": false, "reason": "workspace_access_denied", "record_error": null, "stage": "expire", "stage_calls_after_60s": 1, "state": "blocked"}
{"blocked": {}, "failed": 1, "first_tick_successful": false, "reason": "runtime_component_failed", "record_error": "OSError", "stage": "expire", "stage_calls_after_60s": 2, "state": "failing"}
{"blocked": {}, "failed": 1, "first_tick_successful": false, "reason": "runtime_component_failed", "record_error": "OperationalError", "stage": "expire", "stage_calls_after_60s": 2, "state": "failing"}
```

## C3 — claude-1

Vote: REAL
Severity: MINOR
Evidence:
- Activation: cwd is the requested read-only source; HEAD=b41035fa071f9c9849b4db0e4e9f58e9eb77fef2; detached branch.
- Binding S09-R2-C1 explicitly requires any raised `run_due` Exception to produce polling failed=1 and top-level failed>=1; AC5 requires a tick result.
- Independent probe C3-claude-1-probe.py uses installed test setup, real PostgreSQL, RecentPolling and LocalRuntime; only HTTPS is simulated, with no owner replaced.
- An empty-data shallow response with an ignored unknown field succeeds. The next response changes that field to 20,000 nested arrays, remains valid JSON, and is 40,049 bytes (<65,536).
- route.py:134 emits RecursionError; runtime.py:293–297 counts then rethrows, and runtime.py:252–264 does not catch that Exception. The tick is never persisted and health retains the previous healthy component.
- This is reachable through the documented provider HTTP response path, not synthetic-only. I assign MINOR because the demonstrated trigger requires an exceptionally deep response; no ordinary shallow-response trigger was established.
- The accepted any-Exception requirement settles correctness despite AC7 naming only the three classified exception kinds. The omitted fourth exception kind in tests/test_runtime_tick.py:560–566 permits this incomplete correction.
Own literal reproduction (exclusive database turn granted by lead):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B -m pytest -p conftest -p no:cacheprovider -q -s --tb=short --basetemp=/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C3-claude-1-tmp /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C3-claude-1-probe.py
```
```text
control_state=healthy
response_bytes=40049
http_calls=2
escaped=RecursionError
tick_returned=False
last_tick_unchanged=True
health_polling_state=healthy
1 failed, 4 warnings in 1.37s
```
Log: /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/runs/review-20261125081719-77766/stdout.log (exit 1, assertion: accepted R2-C1 requires every raised run_due Exception to be recorded as failed).

## C3 — claude-2

Vote: REAL
Severity: MAJOR

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/878565cb7f7047a4b133204c3020fb59/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2`; branch empty (detached).
- Binding `inputs/S09-r2-accepted.md`, S09-R2-C1 requires every raised `run_due` Exception to yield polling failed=1, tick failed>=1 and no last-success update.
- `runtime.py:293-297` accounts then rethrows; `_turn` at 252-264 handles only EvidenceError, OperationalError and OSError; the later tick-record write is never reached.
- Independently authored `C3-claude-2-probe.py` uses real PostgreSQL and installed RecentPolling through the tracked Monitoring/Harness setup. Only HTTPS is simulated; no owner is replaced with an exception stub.
- Control extra field `[0]` succeeds. The subsequent body contains ordinary valid response fields plus an unused array nested 24,000 levels, totaling 48,270 bytes (under 65,536).
- Real external-input boundary: the documented provider-mode HTTP path reads this bounded body; no synthetic internal state or fabricated owner exception is needed. Runtime abort and stale healthy read-back violate the accepted observable failure rule.
- This is an incomplete correction of accepted R2-C1. Scope is the reachable polling instance; other COUNTS sites share the propagation gap but are not independently demonstrated here.

Own literal reproduction (from the pinned source cwd):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B -m pytest -p conftest -p no:cacheprovider -q -s --tb=short --basetemp=/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C3-claude-2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C3-claude-2-probe.py
```
Literal relevant output (run `review-20261125081804-79007`, exit 1):
```text
control_state=healthy
response_bytes=48270
http_requests=2
escaped=RecursionError
tick_returned=False
last_tick_unchanged=True
last_success_unchanged=True
stored_polling_state=healthy
E   AssertionError: Accepted R2-C1 requires a returned tick with at least one polling failure
1 failed, 4 warnings in 1.35s
```
Run log: `/Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/runs/review-20261125081804-79007/stdout.log`.

## C4 — claude-1

Vote: REAL
Severity: MINOR

Evidence:
- Verified cwd is the requested managed source; HEAD is b41035fa071f9c9849b4db0e4e9f58e9eb77fef2; branch output is empty.
- Binding `inputs/S09-r2-accepted.md`, METHOD CHANGE: “A new call site that is not in the table must make the test fail”. `src/smi_runtime/AGENTS.md:7` additionally requires every component owner call to pass through `_call` and be declared.
- `tests/test_runtime_tick.py:535-537` compares sets of owner/method references; repeated calls collapse, and references through local aliases are absent from its regex matches.
- My independent probe executes the checked-in scan function and its literal table, extracted with AST, replacing only `Path.read_text` with syntax-valid in-memory runtime variants. It does not import or execute mutated production code.
- An additional direct, unwrapped existing method call and an undeclared alias method both escape the mandatory scan. A direct undeclared-method control fails, demonstrating the substitution reaches the actual assertion.
- These are synthetic future mutations, not claims that those owner calls exist in production today. The required verification gate is incomplete; synthetic-only severity is MINOR. Neither the decided list nor known issues covers this new gate defect.

Own reproduction (exit 0):
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C4-claude-1-probe.py
```
Literal output:
```text
original: PASS
extra_direct_run_due: PASS
alias_new_method: PASS
direct_new_method_control: FAIL
mutations_syntax: valid; production_source_writes: 0; database_calls: 0
```

## C4 — claude-2

Vote: REAL
Severity: MINOR

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/878565cb7f7047a4b133204c3020fb59/tree`; HEAD `b41035fa071f9c9849b4db0e4e9f58e9eb77fef2`; branch output empty (detached).
- `inputs/S09-r2-accepted.md`, binding METHOD CHANGE: “A new call site that is not in the table must make the test fail”. The request expressly includes checking whether new call sites escape the source scan.
- `src/smi_runtime/AGENTS.md:7` requires every component owner call to use the boundary and declare every new call site in the class test.
- `tests/test_runtime_tick.py:535-537` compares sets of attribute spellings, discarding occurrences and failing to follow owner aliases.
- My probe imports the actual checked-in test function, inserts each mutation at the beginning of `_polling` in an in-memory source string, verifies Python syntax with `ast.parse`, and substitutes only `Path.read_text` during that function's call.
- Adding `self.polling.run_due(self.actor)` creates an unwrapped call site that the unchanged table accepts. Adding `poller = self.polling; poller.unregistered_call(self.actor)` also escapes the table.
- The positive control, `self.polling.unregistered_call(self.actor)`, is rejected, confirming the guard runs against the supplied source.
- These are synthetic future mutations, not existing production calls; MINOR follows the synthetic-input severity cap. The guard is newly added in `1612303..7dae98c`.

Own literal reproduction (exit 0):
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/878565cb7f7047a4b133204c3020fb59/dispatches/S09-r3-review/C4-claude-2-probe.py
```
```text
baseline: ACCEPTED
duplicate_direct_call: ACCEPTED
aliased_undeclared_method: ACCEPTED
control_direct_undeclared_method: REJECTED
```

## Final vote records

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
