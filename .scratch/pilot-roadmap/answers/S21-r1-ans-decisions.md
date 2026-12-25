# S21-r1 decisions (Answerer)

## S21-R1-C2
DECISION: a
RULE: The history checker writes, for each class of state, one line for each distinct set of offered controls with the number of reached states that have it, keeps the check in each state and keeps the total per control.
WHY: A reviewer can read the offered-control table that AC16 and C6.13 ask for, without 146,000 lines.

## S21-R1-C3
DECISION: a
RULE: A window imported at a clock value equal to the cursor read time counts as covered by the frontier, a test fixes this behaviour, and `docs/monitoring.md` and the contract (History frontier definition and AC3) state it as a known limit of the clock resolution.
WHY: The case needs a coarse clock, the user only reloads the first page, and no existing cursor changes.
