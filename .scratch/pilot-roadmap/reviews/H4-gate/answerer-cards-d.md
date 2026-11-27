## H4-R0-3 — How much of each input form the rows cover
Situation: The gap check names forms the contract leaves out: a seed input of the scope function that switches between literal and derived meaning (catalog C2 row 6, now marked not applicable); prefixes of all four long flags of the guard command, not only two; the filter-then-cap rule checked in both orders, and with the date-window selection, not only the word filter. Covers G12, G13 and question 13.
Requirement: "One strategy for each applicable required row ... A row that no strategy can express is listed as not applicable with a one-line reason." (H4 spec, requirement 2); "a cap and a filter give the documented result in each order" (requirement 3)
Options:
  (a) Cover all three: a C2 row 6 strategy for the seed switch, prefix rows for every declared long flag, and both orders with the date-window selection.
  (b) Keep the contract as it is and write the reason for each omission.
  (c) other
Proposal: coordinator (a); the contract has room for one more row (limit 40), and the others are added cases of existing rows.
Earlier decision: none

## H4-R0-4 — Test results that depend on the Python version or on network data
Situation: (1) The database tamper test expects the database driver to fail on deeply nested data; that limit changes between Python versions (3.12/3.13 against 3.14). (2) The dependency audit result depends on the online advisory data of the day, but the full check runs without network.
Requirement: "the recorded run is repeatable" (H4 spec, requirement 1); "passes the dependency audit" (H4-Q6)
Options:
  (a) The nested-data test accepts "fails or returns" and records which one; the audit runs once when the version is chosen (as the CI audit step does), not in the recorded check.
  (b) Pin the Python version for the test and require the failure; the audit result is a contract row.
Proposal: coordinator (a).
Earlier decision: H4-Q5 (one database tamper test), H4-Q6 (exact pin).
