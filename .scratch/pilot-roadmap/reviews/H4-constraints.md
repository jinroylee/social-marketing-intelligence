# H4 constraints (neutral; binding decisions of the plan gate)

- H4-L: Run H4 on the harness lane as written: no holdout tests, lenses L1 and L3 only, at most 2 rounds, and 0 changed lines under src/.
- H4-Q1: Use one fixed, documented test profile with no per-example time limit and 100 examples per generated test.
- H4-Q2: Turn the cache off and point the tool's storage at a temporary directory set by the test library; do not change .gitignore, and if a .hypothesis/ directory still appears in the repository, stop and ask.
- H4-Q3: Add tests/edge_cases/AGENTS.md with a sibling CLAUDE.md that is a relative symlink to it, for sign-off at close.
- H4-Q4: Record each product defect that the generated tests find as a known limit with a backlog line, keep the tests to documented behaviour, and add no product fix and no expected-failure marker in H4.
- H4-Q5: Add one parametrized test on the real PostgreSQL database that stores each tamper value with SQL and checks what the database read returns.
- H4-Q6: Pin Hypothesis to one exact version: the newest release that is at least two weeks old and passes the dependency audit.
