## D1-r1-C1 — Two people start the first database setup at the same moment
Situation: `smi-ingest migrate` makes the database tables. When two people start it at the same moment and a table does not exist yet, one run succeeds and the other run stops with `database_error`. No data is lost, and one repeat always succeeds. When all tables exist, two simultaneous runs both succeed.
Requirement: "`smi-ingest migrate` also installs the review tables. [...] A second run changes nothing." (D1 contract, AC1). The guide says "The migration is idempotent." No text speaks of simultaneous runs.
Options:
  (a) No change in D1 — the behaviour stays a known limit, and the backlog gets one item: one lock for the full setup command. A user who meets the error runs the command again.
  (b) D1 protects only its new step — the first setup after an upgrade is safe for two people, but two simultaneous first setups on an empty database still fail at an earlier step.
  (c) other: give the rule
Proposal: (a), from the Validator: no requirement speaks of simultaneous runs, and a lock for all steps belongs to a separate ticket.
Earlier decision: D1-G8 — D1 adds only the review tables to what the installed command does.
Checked facts:
  - The version before D1 fails in the same way on an empty database (6 of 6 trials of the Validator).
  - 11 of the 12 steps of the command have this property; no step takes a lock (`git grep -n advisory -- src` shows none in a `migrate` method).
  - The upgrade of an installed database from before D1 is the one new case.
