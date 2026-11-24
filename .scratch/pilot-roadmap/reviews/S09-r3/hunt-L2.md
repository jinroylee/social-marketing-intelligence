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
