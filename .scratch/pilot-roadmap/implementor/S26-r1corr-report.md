# S26 correction round 1 report

Goal: correct every accepted finding of S26 round 1 (C1 to C7) at its root, and every other instance of the same class.

- Start: `6ae75d46`. Code head: `1edb0d7a0dca872735c5586ea09236ae448b7db1`. The commit of this report changes only `.scratch`.
- All seven findings are corrected. No existing test outside the S26 test files changed. No producer, strict read, schema or client module changed.

## Findings

| ID | Test commit | Fix commit | New cases that fail before the fix | Instances corrected |
|---|---|---|---|---|
| C1 | `2e9a7f18` | `93ba73ff` | 28 | 7 columns |
| C2 | `fe47311f` | `19d41c40` | 1 test (3 cursors) | both cursor positions |
| C3 | `dfc4c708` | `e63121a0` | 3 | 1 column, 3 shown values |
| C4 | `68f71d70` | `1f2de17e` | 27 | 5 identity columns, and the figures that read `measurement_id` |
| C5 | `50008ae6` | `7d20a31a` | 1 | 1 sentence |
| C6 | `2220ced3` | `60193d49` | 1 | 1 sentence |
| C7 | `83af2cd3` | `1edb0d7a` | 1 | 1 sentence |

### C1: a stored time that Python cannot hold

- Cause: SQL excluded only infinite times. The driver then failed on a finite time outside the years 1 to 9999.
- Fix: `_time` selects the column as text, and the Time reader of `ledger.py` reads it. `_claim` now uses the same helper, so there is one time path.
- Instances: `cost_scope_requests.recorded_at` (saved claim), `cost_scopes.created_at`, `cost_ceilings.updated_at`, `cost_operations.created_at`, `cost_entries.recorded_at`, `cost_reconciliations.recorded_at`, `cost_meter_recoveries.recorded_at`.
- Before: SR1 to SR4 gave 503 where they reached the column, and an exact SC1 replay gave 503. After: 200 with the marker in that time only, and 409 `cost_scope_request_conflict` with the claim row unchanged.
- One more effect: the text has its own column name (`<column>_text`), so `ORDER BY recorded_at` uses the stored time. Before, a row with an infinite time went to the end of its list. Now it stays at its place, which is the order of the strict `read` (AC4).
- Tests: `test_c37_*` in `tests/test_s26_damage.py` (each column with four values, controls in range, page order and cursor, entry order) and four more claims in `test_e114_unreadable_claim_is_a_request_conflict_and_keeps_the_row`.

### C2: a lone surrogate in the cursor

- Cause: `decode_cursor` called `canonical` outside its `try` block.
- Fix: the comparison is in the `try` block. `canonical` did not change.
- Before: 400 with reason null. After: 400 `invalid_spending_cursor`. Instances: the time, the operation ID, and both together.
- Test: three more cursors in `test_e18_e40_cursor_refusals`.

### C3: the unit bound outside `contracts.decimal`

- Cause: the `numeric` reader had no contract check.
- Fix: `numeric` has the flag `contract`, as `stored_decimal` has, and both use one check. Trailing zeros of the column do not count: a stored `1.0000000000000` still shows `1`.
- Instance: `cost_admissions.max_units`. It shows in `admission.max_units`, `limits.known_unit_bound` and `limits.bound_status`. `units` and `unit_rate` already had the check. `reserved_amount` and the ceiling do not need it (AC6).
- Tests: `test_e117_max_units_outside_the_producer_domain` and its controls.

### C4: identities that fail the text rule

- Cause: the tolerant loaders copied the identity columns with no reader.
- Fix: each one goes through `ledger.text`.
- Instances that the candidate names: `cost_entries.measurement_id`, `cost_reconciliations.reconciliation_id`, `cost_reconciliations.measurement_id`, `cost_meter_recoveries.recovery_id`.
- **Found by the class check:** `cost_scopes.scope_id`, which SR1 shows in `other_scopes[].scope_id` and in the allowance view.
- **Found by the class check:** the figures that match on `measurement_id`. The damaged ID was shown in the `unresolved` lists. A damaged usage ID gave `bound_status` `declared` for an operation that was `within_bound`. By the AC6 rule, a figure that reads the damaged ID is now the marker: that `unresolved` list and its count, the commitment or forecast total, `bound_status`, and the blocked reason of the scope. The amounts of the entry still read.
- The strict reads give the stored ID as before. A test proves it.
- Tests: `test_e120_identity_columns_follow_the_text_rule` and four more `test_e120_*` tests, one with the client text of the marker.

### C5, C6, C7: documents

- C5: the client `AGENTS.md` says 26 mutations. This is a protected file of the S26-Q5 list. `CLAUDE.md` is still the link.
- C6: `docs/costs.md` says that the cost owner has nine tables.
- C7: `docs/costs.md` gives the SC1 receipt with `request_id`.
- Class check: I searched `docs`, each `AGENTS.md` and the contract for the same counts and for receipt keys. No other statement is wrong. The contract (AC7, AC17) and `docs/data-model.md` were already correct.
- Tests: three new tests in `tests/test_s26_docs.py` read the schema, the adapter and the mutation lists.

### Contract text

Two sentences of AC6 in `contracts/S26-contract.md` follow the fixes: the fetch rule of a time column (C1), and the list of the Text reader, which now also names `scope_id`, `reconciliation_id` and `recovery_id` (C4).

## Failing, then passing

- Before the fixes (`83af2cd3`): 59 failed, 38 passed (run `implementor-20261225122725-29351`). The 59 are the new cases of C1 to C4; the 38 are controls and older rows. The three document tests failed with `['25'] == ['26']`, `['eight'] == ['nine']` and the receipt with no `request_id` (run `implementor-20261225122237-28045`).
- After the fixes (`1edb0d7a`): all of them pass.

## Checks at the code head

| Check | Result |
|---|---|
| All `tests/test_s26_*.py` | 322 passed and 25 set-up errors, no failure (run `implementor-20261225122959-30084`). Each error is `server closed the connection unexpectedly` |
| Rerun of the three files with the errors, with the cost owner and registry tests | 643 passed, no error (run `implementor-20261225123740-31751`). It includes `test_e62_strict_owner_reads_equal_the_recorded_base_results` |
| Node stage | 762 passed, 0 failed, 0 cancelled, 0 skipped, exit 0, 2,451 s, at the code head |
| S26 model checker, default profile | 7072 states to depth 8, exhausted true, 0 broken rules, each of the 26 mutations fails |
| Recorder `S26-r1corr` | exit 1 at the guard, `harness/check-records/1edb0d7a0dca-1798170158679011000-77294cf1165247679264ab3e93ff32bf.json` (control checkout) |
| `tools/check.py --static` | stops at the guard with the same 98 findings |
| ruff, import contracts, `tools/check_client.mjs`, `tools/check_docs.py` | pass |
| mypy, the `types` stage against `79873741` | 25 changed Python files, no issue |

This ticket does not run the full pytest suite, as its text says. Two earlier runs before the fixes also lost connections (204 and 163 set-up errors). I used only their failures and not their errors.

## Guard findings

The ticket expects only lines of the S26-Q5 list. The record has more, because its base is older than some commits of S20 and than S21:

| Ticket | PROTECTED_CHANGE | TEST_CHANGE and ASSERTION_CHANGE |
|---|---|---|
| S26 (Q5 list) | 9 | 62, of which 4 are on lines that S21 also changed |
| S21 (approved S21-Q5 to Q5d, D4) | 7 | 17 |
| S20 | 0 | 3, in `tests/client/monitoring-form.test.mjs` and `tests/test_s20_monitoring_reads.py` |

Against the start of this ticket (`6ae75d46`), the guard names only the client `AGENTS.md` (C5) and the S26 files `tests/test_s26_reads.py` and `tests/test_s26_scope_command.py`.

## Lessons applied

IMPLEM-001, 014, 015, 019, 021 and 022: the class search in every loader, documents in the same commit set, both sides of each bound, one shared time path, and expected values as literals.
