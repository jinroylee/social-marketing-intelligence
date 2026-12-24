# S20 round 1 correction report

Goal: correct the defects that holdout gate 1 found, and make the contract text agree with decisions S20-GF1 to S20-GF5.

- Ticket base: `cda051a85a061f876919d46fe15d09f1b7a24448`. Start of this ticket: `27574cca`. Code and contract head: `da3067a48d025ebba3bdae47cae7c5fbc931d961`. The commit of this report changes only `.scratch`.
- No existing test outside the new S20 tests changed. Nothing was pushed.

## Commits

- `13eed853` test(client): S20-GF4 a late read of a control ends only its check (failing)
- `682f5039` fix(client): S20-GF4 an older read starts the step of no control
- `d6543d83` test: S20-GF1 and S20-GF2 the empty body answer and the two reads of openExisting
- `ca493c3e` test: S20-GF5 the producer of each hand-made row and the exact length of each list
- `da3067a4` chore(scratch): S20-GF1 to S20-GF3 in the contract text

## Files

- Product: `src/smi_review/static/client/monitoring-form.mjs`.
- Client tests: `tests/client/monitoring-form-check.mjs`, `monitoring-form.test.mjs`, `monitoring.test.mjs`.
- Python tests: `tests/s20_support.py`, and `tests/test_s20_` `alert_owners`, `docs`, `monitoring_commands`, `monitoring_limits`, `monitoring_reads`, `monitoring_routes`, `polling_owner`, `recent_owner`.
- Contract: `.scratch/pilot-roadmap/contracts/S20-contract.md`.

## Item 1: S20-GF4

Cause: `resolveCheck` had the freshness result, but only `checkSaved` used it, and `checkSaved` did not use it for an answer "topic not found".

| Read purpose | Before | Now, for a read that is older than the newest applied read or than the read of a receipt |
|---|---|---|
| `loadCurrent` | replaced `edited` and `base_version` | the check ends |
| `keepMine` | sent a save, or set `conflict.keep` | the check ends; no command |
| `openExisting` | opened the topic view and ended the conflict | the check ends; no view opens |
| `checkSaved`, stored topic | the check ended | the same |
| `checkSaved`, "not found" answer | set `uncertain.checked`, which offers `discardUncertain` | the check ends |
| Receipt read, timer read, navigation read | changed nothing | the same |

- `isFresh` answers the question one time, before the read applies. `apply` and `resolveCheck` use that answer. No purpose has its own check.
- Choice in the code: the check ends as `failed`, not as `idle`. `failed` is the installed end of a `checkSaved` read that is older. The screen then shows the installed text of a failed check, and the control is offered again. S20-GF4 permits a change of F7 only and does not name the end state.
- Unit tests: one test runs each purpose with three late answers (a stored version, the version that proves the save, "not found") and compares the complete state. One test has a read that is older than the read of a receipt.
- Checker oracle: a read that is not fresh ends the check as failed and changes no other fact, for each purpose.
- Checker event orders: `LATE_ORDERS` has one order for each purpose. The checker runs them before the exploration. The `openExisting` order has 12 events, which is more than the default depth of 8.
- Alphabet: four new names (`lateLoadCurrent`, `lateKeepMine`, `lateCheckSaved`, `lateOpenExisting`). The default test fails when one of them does not occur.
- Mutations: four new ones, one for each purpose. Each fails the checker, and so do all the earlier ones.

On the old reducer the two new unit tests and the default profile test failed. The checker gave `R1: F2 is wrong after loaded` 1,727 times, `R1: F7 is wrong after loaded` 222 times and `R14: the open view is wrong after loaded` 1 time.

The committed checker of round 1 did not find the defect, because its oracle had the same error as the reducer.

| Profile | States | Transitions | Depth | Exhausted | Seconds |
|---|---|---|---|---|---|
| Default | 780,207 | 2,604,869 | 8 | true | 55.20 |
| Deep | 7,937,271 | 23,381,944 | 12 | true | 636.23 |

No rule violation in either profile. The seconds are from one run each on a computer with other work.

## Item 2: S20-GF5

- A script scanned `tests/s20_support.py` and each `tests/test_s20_*.py` for a hand-made INSERT or UPDATE with no "producer" or "made by" in the eight lines before it or on the line after it. Each one now names its producer. This includes the six INSERT statements of the ticket, two more INSERT statements (`copy_rows` and the investigation scopes) and the UPDATE statements that damage a stored value.
- A second script scanned for a list of a response that a function indexes, walks or tests with `in`, with no `len` and no equality with the whole list. It found 36 places, which include the ten functions of the ticket except the E38 limitations test, which the ticket names. All now have the exact length or the whole list, except the three below.
- Two tests had a subset check of `limitations`. They now compare the whole list: E138 (three lists) and E102/E103/E150 (two lists).
- Not changed: three places in `record` of `tests/test_s20_client_values.py`. They are not in an assertion. They select an ID for the next request.
- Node tests: a text search of the monitoring tests found no assertion that indexes or walks one of these response lists without a comparison of the whole list. The Node tests have no SQL.

## Items 3, 4 and 5: contract text

| Decision | Contract text | Test |
|---|---|---|
| S20-GF1 | item 1 of the M1 request errors, row E35 | `test_e35_the_body_shape` now asserts exactly 413, `invalid_request` and reason null for each command path. Before, it also accepted 400 |
| S20-GF2 | AC13, R14, row E144 | the E144 test asserts two MR2 reads and no new command. A new test gives version 3 and then version 4, and the topic view shows version 4 |
| S20-GF3 | AC9, row E115 | no product or test change |

## Checks

| Check | Result |
|---|---|
| Recorder `S20-r1fix` | record `.scratch/pilot-roadmap/harness/check-records/da3067a48d02-1798079538214237000-d40ed3375ce643448241a393690e277c.json` (control checkout), exit 1, `valid` true, `source_unchanged` true, stages `node` and `python` `not_run`. Findings: 54 ASSERTION_CHANGE, 22 TEST_CHANGE, 7 PROTECTED_CHANGE. The 83 findings are equal to those of record `S20-r1` |
| The eight touched Python test files, managed | 557 passed, exit 0, 142.76 s |
| All `tests/test_s20_*.py`, managed | 572 passed, 0 failed |
| Node, all of `tests/client/*.test.mjs` | 660 passed, 0 failed, 0 skipped |
| Node, `tests/client/monitoring*.test.mjs` | 71 passed, 0 failed |
| `node tools/check_client.mjs` | pass: 3,327 keys in EN and KO, 1,320 references |
| ruff (`src`, `tests`, `tools`), import contracts, `tools/check_docs.py` | pass; 11 contracts kept |
| mypy on the 9 changed Python files | no issue |

- `node --test tests/client`, as the ticket writes it, fails on the installed Node 25.2.1 with "Cannot find module". The run uses the file pattern `tests/client/*.test.mjs`.
- `tools/check.py --static` ran before the commits and stopped at the guard with exit 1. It compares with the last commit, so it listed the edits of this ticket to the new S20 tests. The recorder uses the ticket base, and there these files are new.
- No full pytest run, as the ticket says.
