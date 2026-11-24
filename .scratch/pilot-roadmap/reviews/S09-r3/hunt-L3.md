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
