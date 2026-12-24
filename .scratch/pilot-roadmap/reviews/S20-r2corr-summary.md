# S20 correction round 2: summary of the changes

- Start: `49c259eb`. Code, test and docs head: `bb0b95d26110`.
- Contract: `.scratch/pilot-roadmap/contracts/S20-contract.md`. It did not change.

## Behaviour

- `src/smi_review/static/client/monitoring-form.mjs`: the object `topics` of the reducer state has no prototype, in the first state and in each later state. No other product code changed.

## Documents

- `src/smi_runtime/AGENTS.md`, line 11: the source of the alert detect refusals.

## Tests

- `tests/client/monitoring-form.test.mjs`: two new tests; in one test, the expected `topics` object has no prototype.
- `tests/client/monitoring.test.mjs`: one new test for each of the keys `constructor` and `__proto__`.
- `tests/test_s20_monitoring_reads.py`: one new length assertion for `limitations`.

## Checks

| Check | Result |
|---|---|
| All `tests/test_s20_*.py`, managed wrapper | 620 passed, 0 failed |
| All client Node tests | 668 passed, 0 failed, 0 skipped |
| `node tools/check_client.mjs` | pass, 3,326 keys in EN and KO |
| Model checker, default profile | 780,207 states, depth 8, exhausted, no violation |
| ruff, mypy, import contracts, `tools/check_docs.py` | pass |
| Recorder `S20-r2corr` | exit 1 at the guard, `valid` true; stages `node` and `python` not run |

- The recorder has 87 findings: 54 ASSERTION_CHANGE, 25 TEST_CHANGE and 8 PROTECTED_CHANGE. The one finding that `S20-r1corr` does not have is PROTECTED_CHANGE for `src/smi_runtime/AGENTS.md`.
- The full pytest suite was not run.
