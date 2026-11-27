# H4 — Hypothesis strategy library and metamorphic helpers

Harness ticket (harness v2.1 section 3.2). Does not count toward the 45 specs or the 10-ticket checkpoint.
Lane: harness (v2.1 section 3.4): no holdout tests; review lenses L1 and L3; at most 2 review rounds. The result of the ticket is itself an executable check.
If the ticket changes `tools/check.py`, CI, the test-integrity guard or another protected file, its close needs the product owner's sign-off (harness-v2 section 6).
Use Hypothesis strategies. Do not write a parser or a scanner. If a requirement needs a custom scanner, a parser, or more than configuration, strategies and a small fixture, do not build it: record it as a known limit and continue (v2.1 section 3.3). If the contract has more than 40 edge-case rows, stop and tell the coordinator before the plan gate.

## Objective
Give every later ticket a shared library of Hypothesis strategies for the input classes of the edge-case catalog, and helpers for metamorphic tests, so that contract rows in these classes can be tested with generated input as well as with fixed examples.

## Requirements
1. Hypothesis is a locked development dependency (`uv.lock`); the full check runs the tests that use it without network access and with a fixed, documented Hypothesis profile (example count and deadline) so that the recorded run is repeatable.
2. One strategy for each applicable required row of catalog class C1 (text-unicode), C2 (composition-order) and C3 (hostile-input) in `.scratch/pilot-roadmap/harness/edge-case-catalog.md`. A row that no strategy can express is listed as not applicable with a one-line reason.
3. Metamorphic helpers, for example "an added filter never adds results" (C2 row 3) and "a cap and a filter give the documented result in each order" (C2 row 2).
4. Each strategy and helper is exercised by tests in the repository: at least one test that uses it against an existing product function where a catalog row applies, and a near-miss control that shows the helper fails on a wrong implementation.
5. Developer documentation (ASD-STE100) says where the library is, how a contract row names a strategy, the Hypothesis profile, and how to reproduce a failing example.

## Out of scope
Mutation testing (H6, not started); new product behaviour; any custom scanner or parser; changes to the catalog classes themselves (the orchestrator owns the catalog).
