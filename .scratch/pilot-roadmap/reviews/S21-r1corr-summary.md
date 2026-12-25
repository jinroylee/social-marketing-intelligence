# S21 correction round 1 summary

Start `ba7464b7`. Correction head `517fcbf063b7` on integration/pilot-roadmap.

## Files

- `src/smi_monitoring/history/store.py`, `src/smi_review/static/client/monitoring-history.mjs`.
- `src/smi_monitoring/recent/snapshot.py`: docstring of `history_frontier` only.
- `src/smi_monitoring/history/AGENTS.md`, `src/smi_monitoring/recent/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` (protected).
- `docs/monitoring.md`, `docs/local-review.md`.
- `contracts/S21-contract.md`: History frontier, AC3, AC7, AC10, AC16, E21 and E89.
- Tests: `tests/client/monitoring-history-check.mjs`, `tests/client/monitoring-history.test.mjs`, `tests/client/monitoring-history-screen.test.mjs`, `tests/test_s21_history_points.py`, `tests/test_s21_history_read.py`, `tests/test_s21_docs.py`.

## Behaviour

- **C1.** The history checker sends `ended` with the reason `unavailable`. One new mutation covers it.
- **C2.** The history checker returns and prints, for each class of state (`closed`, `loading`, `page`, `failure`), one line for each distinct set of offered controls with the number of reached states.
- **C3.** No product change. A test covers an import at the clock value of the cursor and one microsecond later. The documents and the contract state the known limit.
- **C4.** When a point of a series result is refused, the savepoint of the series rolls back. The refused point is null with `point_unreadable`, and the other points stay.
- **C5.** A row whose status is not a known code has no number. Its value, numerator, denominator, support count and measurement age show the unreadable text, and its marker is in the status lane.
- **C6.** `docs/local-review.md` states the result of a 400 answer and of each other failed read.
- **C7.** `docs/monitoring.md` lists the ten keys of a registered point.
- **C8.** The client instructions name `data-value` and `data-monitoring-panel` as the exceptions of the attribute rule.

## Tests

@SUMMARY@
