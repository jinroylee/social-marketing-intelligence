# S20 correction round 1: summary of the changes

- Start: `4118f55e`. Code, docs and contract head: `d60166b7f08d55e42a0f76bfc9b717d45373bf0c`.
- Contract: `.scratch/pilot-roadmap/contracts/S20-contract.md`.

## Behaviour

- MR2 `data` has a new key `blocking_attempt`: an attempt item, or null. The polling panel uses it for the state `interval_blocked`.
- An accepted or duplicate save of a new topic makes one MR2 read of the new key.
- **Assess volume** on a kept window page, and on a window that a kept alert or investigation page shows, opens `/monitoring/topics/{topic_key}`.
- A window member with a time that cannot be read supports no finding. The read purges no judgment.
- The older Python reads and the kept pages give text in place of a damaged stored value. M1 reads give the M1 unreadable value.
- `M1_REASONS` has 53 codes. `invalid_recent_x_policy` is not in it.
- The capability label on the topic view is the catalog text of the route.
- `smi_runtime/codes.py` takes the volume refusal codes from `smi_monitoring.alerts.codes`. The set of strings is the same.

## Documents

- `docs/user-guide.md`, `docs/local-review.md`, `docs/monitoring.md`.
- AGENTS.md of `src/smi_review/`, `src/smi_review/static/client/`, and `recent/`, `alerts/` and `semantic/` of `src/smi_monitoring/`.
- Contract: AC1, AC7, AC11, AC13, E20, E52 and the M1 reasons.

## Tests

- New tests are in the S20 test files, in `tests/client/monitoring.test.mjs` and in the new file `tests/test_s20_registries.py`.
- Edits of existing tests in this round: the module docstrings of `tests/test_s19_live_volume.py`, `tests/test_s19_live_semantic.py` and `tests/test_s19_r1_proofs.py`. No assertion of these files changed.

## Checks

| Check, at `d60166b7` | Result |
|---|---|
| All `tests/test_s20_*.py` (620 tests) and 15 related files, managed wrapper | 1,012 passed, 0 failed |
| All client Node tests | 664 passed, 0 failed, 0 skipped |
| `node tools/check_client.mjs` | pass, 3,326 keys in EN and KO |
| Model checker, default profile | 780,207 states, depth 8, exhausted, no violation |
| ruff on `src`, `tests` and `tools` | pass |
| mypy on the 10 changed Python source files | pass |
| Import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `tools/check.py --static` | exit 1 at the guard; the later stages did not run |
| Recorder `S20-r1corr` at `d60166b7` | exit 1 at the guard, `valid` true; stages `node` and `python` not run |

- The recorder has 86 findings: 54 ASSERTION_CHANGE, 25 TEST_CHANGE and 7 PROTECTED_CHANGE. They are the 83 findings of record `S20-r1fix` and one TEST_CHANGE for each of the three docstring edits.
- `tools/check.py --static` compares with the last commit. It names only `tests/test_s20_monitoring_reads.py:320` and `:334`, the E94 edit. This file is new at the ticket base.
- Record: `d60166b7f08d-1798088944084173000-8c68c31b67774a71bf62042d5d33a3b4.json`. The result file names the record at the final head.
- The full pytest suite was not run.
