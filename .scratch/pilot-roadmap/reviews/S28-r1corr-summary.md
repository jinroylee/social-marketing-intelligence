# S28-r1corr summary of the change

- Ticket base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Start: `f42747ad`. Code head: `9e2a8d9b797a096ec139641cf40e254f26686b14`.
- Compare the code and tests of this round with `git diff f42747ad 9e2a8d9b`.

## Product code

- `src/smi_ingestion/adapters/bright_data.py`: one function decodes the rows of a detail response for the collector and the mapper. An unreadable value (a too long integer or a too deep container) refuses the response only under a key that the reader uses. The last value of a duplicate key counts.
- `src/smi_tasks/plans/store.py`: a stored `field_support` is readable only when `requested` is the saved record bound of the step and `unsupported` is the list of the capability entry of the route. A null or unreadable `bounds` skips the comparison with the bound.
- `src/smi_tasks/plans/__init__.py`: a selected detail step of a kind that is not installed stops with `capability_unavailable` before its request. A step with a dispatch record continues to the cost admission.

## Documents

- `docs/source-integrations.md`, `docs/tasks.md`, `src/smi_tasks/plans/AGENTS.md`.
- `.scratch/pilot-roadmap/contracts/S28-contract.md`: one amendment line for each of S28-D1 to S28-D9.

## Tests

- `tests/test_s28_route.py`, `tests/test_s28_plans.py`, `tests/test_s28_reads.py` and `tests/test_s28_docs.py` have new tests for C1 to C4 and for the decisions S28-D3 to S28-D10.
- The two E48 inputs that the ticket permits changed from `followers` to `play_count` for `post_history`.
- No other existing test, helper, fixture or tool changed in this round.
