# S21 round 1 decision cards (Answerer)

## S21-R1-C2
Context: the S21 history checker (`tests/client/monitoring-history-check.mjs`, AC16) explores 146,654 reachable states of the history reducer. In every state it compares the offered controls with the AC13 table and fires each control that is not offered. It prints only a total per control (for example `metric` 146,206 states, `retry` 60,081 states). AC16 bullet 3 says the run writes "the controls offered per reached state". Catalog C6.13 says "a table of the controls offered per reached state, with each event that is not offered fired and ignored". The earlier checkers (monitoring form, spending form) print no per-state list.
Question: What must the checker output show?
Options:
a) (Recommended) Per class of state: one line for each distinct set of offered controls, with the number of reached states that have it, and the check in each state stays. The total per control stays.
b) The existing totals per control are enough. AC16 and C6.13 are met by the check in each state. Amend AC16 bullet 3 to say so.
c) One line per reached state. About 146,000 lines. Not recommended.
Facts: both Reviewer voters rated this BLOCKER (a written output is absent). The Validator rated it MINOR at most (the check runs; only the printed form differs).

## S21-R1-C3
Context: a history cursor binds the "history frontier": the windows imported "not later than the read time of the cursor" (contract definition). AC3 and S21-G11 say a new window or policy does not refuse an existing cursor, and withdrawal of evidence that the cursor already covered does refuse it. At an equal clock value the two rules conflict. A window imported after the read, at the same clock value as the read, counts as covered. If it names a new policy, the cursor is refused (400 `invalid_monitoring_cursor`). With the system clock this needs two operations in the same microsecond. With the documented injected trusted clock (fixed or coarse) it is reachable.
Question: What must happen at an equal clock value?
Options:
a) (Recommended) The contract definition governs: equal-clock imports are covered. This is a known limit of the clock resolution. Document the limit in `docs/monitoring.md` and in the contract (History frontier definition and AC3), and add a test that fixes the behaviour.
b) AC3 governs: a window imported after the read never enters the frontier, also at an equal clock value. The cursor binds an import order key finer than the clock (for example the greatest visible import sequence). The contract definition changes in the same step. Larger change in the owner code; risk of changing the digest of existing cursors.
