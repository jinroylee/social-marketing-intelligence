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
