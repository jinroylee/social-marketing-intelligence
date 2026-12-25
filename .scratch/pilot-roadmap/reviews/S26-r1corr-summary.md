# S26 correction round 1 summary

Start `6ae75d46`. Correction head `1edb0d7a0dca872735c5586ea09236ae448b7db1` on integration/pilot-roadmap.

## Files

- `src/smi_costs/store.py`, `src/smi_costs/ledger.py`, `src/smi_review/spending_reads.py`.
- `src/smi_review/static/client/AGENTS.md` (protected), `docs/costs.md`.
- `contracts/S26-contract.md`: two sentences of AC6.
- Tests: `tests/test_s26_damage.py`, `tests/test_s26_scope_command.py`, `tests/test_s26_reads.py`, `tests/test_s26_docs.py`.

## Behaviour

- **C1.** A stored time outside the years 1 to 9999 reads as the unreadable marker in SR1 to SR4, with HTTP 200. An exact SC1 replay of a claim with such a time gives 409 `cost_scope_request_conflict` and writes nothing. This applies to seven time columns. Entries, reconciliations and recoveries are in the order of the stored time, also when that time is infinite or out of range.
- **C2.** A cursor whose JSON holds a lone surrogate gives 400 `invalid_spending_cursor`.
- **C3.** A stored `max_units` that `contracts.decimal` refuses reads as the marker in `admission.max_units`, `limits.known_unit_bound` and `limits.bound_status`.
- **C4.** A stored `measurement_id`, `reconciliation_id`, `recovery_id` or `scope_id` that is blank or longer than 200 code points reads as the marker. An `unresolved` list, its count, a commitment or forecast total, a bound status or a blocked reason that reads a damaged `measurement_id` is also the marker.
- **C5.** The client instructions state 26 mutations.
- **C6.** `docs/costs.md` states nine tables of the cost owner.
- **C7.** `docs/costs.md` lists `request_id` in the SC1 receipt.

The strict reads, the producers, the schema and the client modules did not change.

## Tests

- S26 tests: 322 passed and 25 set-up errors from lost database connections; the three files with errors ran again with the cost owner and registry tests: 643 passed.
- Node: 762 passed, 0 failed, 0 skipped.
- Recorder `S26-r1corr`: exit 1 at the guard, 98 findings (16 PROTECTED_CHANGE, 30 TEST_CHANGE, 52 ASSERTION_CHANGE). The range of the record also holds changes of S20 and S21.
