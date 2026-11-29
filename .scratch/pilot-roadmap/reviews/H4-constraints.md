# H4 constraints (neutral; binding decisions of the plan gate)

- H4-L: Run H4 on the harness lane as written: no holdout tests, lenses L1 and L3 only, at most 2 rounds, and 0 changed lines under src/.
- H4-Q1: Use one fixed, documented test profile with no per-example time limit and 100 examples per generated test.
- H4-Q2: Turn the cache off and point the tool's storage at a temporary directory set by the test library; do not change .gitignore, and if a .hypothesis/ directory still appears in the repository, stop and ask.
- H4-Q3: Add tests/edge_cases/AGENTS.md with a sibling CLAUDE.md that is a relative symlink to it, for sign-off at close.
- H4-Q4: Record each product defect that the generated tests find as a known limit with a backlog line, keep the tests to documented behaviour, and add no product fix and no expected-failure marker in H4.
- H4-Q5: Add one parametrized test on the real PostgreSQL database that stores each tamper value with SQL and checks what the database read returns.
- H4-Q6: Pin Hypothesis to one exact version: the newest release that is at least two weeks old and passes the dependency audit.
- H4-R0-1: Keep each strategy to the character class that its catalog row names and state that limit in the row; give each rare character found one fixed-example test with the value the code gives now, and where that value differs from what the row names, also record it as a known limit with a backlog line.
- H4-R0-2: Record items 1, 2, 3 and 5 as known limits with backlog lines, and exclude those inputs from the generated tests with the reason stated; for item 4, the test checks only that an empty path is refused, not the exact return value.
- H4-R0-3: Add a C2 row 6 strategy for the seed input that switches between literal and derived meaning, add prefix cases for every declared long flag of the guard command, and check the filter-then-cap rule in both orders with both the word filter and the date-window selection.
- H4-R0-4: Only the deeply nested tamper value may either fail or return, and the test records which one happened; every other tamper value keeps one exact expected result; the dependency audit runs once when the version is chosen, not in the recorded check.
- H4-R1-C7: Keep the C2.1 and C1.6 strategies as they are, and make contract rows E9 and E6 state which part of the catalog row is generated and which part is fixed examples; add no new strategies.
- H4-R1-C8: Limit the E29 check to the H4 change itself, so that a later ticket that mentions the library in any AGENTS.md or docs page does not fail the shared check.
