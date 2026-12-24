# S20 round 1 correction summary

Base `cda051a85a061f876919d46fe15d09f1b7a24448`. Head before this correction `27574cca`. Code and contract head `da3067a48d025ebba3bdae47cae7c5fbc931d961` on integration/pilot-roadmap.

## Files

- Product: `src/smi_review/static/client/monitoring-form.mjs`.
- Client tests: `tests/client/monitoring-form-check.mjs`, `monitoring-form.test.mjs`, `monitoring.test.mjs`.
- Python tests: `tests/s20_support.py`, and `tests/test_s20_` `alert_owners`, `docs`, `monitoring_commands`, `monitoring_limits`, `monitoring_reads`, `monitoring_routes`, `polling_owner`, `recent_owner`.
- Contract: `.scratch/pilot-roadmap/contracts/S20-contract.md`.

## Behaviour

- A read of `loadCurrent`, `keepMine`, `checkSaved` or `openExisting` that is older than the newest applied read, or than the read of a receipt, sets F7 `check` to `failed`. It changes no other fact and starts no effect. This is also true for an answer "topic not found".
- No other product behaviour changed.

## Contract text

- S20-GF1: item 1 of the M1 request errors and row E35 give 413 with reason null for an empty body.
- S20-GF2: AC13, R14 and row E144 give two MR2 reads and no command for `openExisting`.
- S20-GF3: AC9 and row E115 let the enablement commit add new test files whose subject is the enablement.

## Tests

- The model checker has one fixed event order for a late read of each of the four controls, and one mutation for each.
- Two unit tests of a late read and one screen test of the two `openExisting` reads are new.
- The empty body test asserts 413, `invalid_request` and reason null.
- Each hand-made SQL statement in the S20 Python tests names its producer. The assertions over lists of a response also assert the exact length or the whole list.

## Checks

- Recorder `S20-r1fix`: record `da3067a48d02-1798079538214237000-d40ed3375ce643448241a393690e277c.json`, exit 1, `valid` true. Findings: 54 ASSERTION_CHANGE, 22 TEST_CHANGE, 7 PROTECTED_CHANGE, equal to those of record `S20-r1`. Test stages not run in the record.
- The eight touched Python test files: 557 passed. All `tests/test_s20_*.py`: 572 passed, 0 failed.
- Node, all client tests: 660 passed, 0 failed, 0 skipped. `node tools/check_client.mjs`: pass.
- ruff, mypy (9 changed Python files), import contracts (11 kept) and the docs check: pass.
- Model checker: default profile 780,207 states to depth 8; deep profile 7,937,271 states to depth 12; both exhausted, no violation.
- No full pytest run.
