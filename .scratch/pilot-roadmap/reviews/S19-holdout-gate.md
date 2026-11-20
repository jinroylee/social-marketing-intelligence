# S19 holdout gate (coordinator note; no test content)

Head under test: `f1b2749` (implementation `94e2ad9`; product tree identical to coord `357833f`). Holdout set: 7 files, 211 test functions, 357 cases, authored from the final contract by a fresh Claude subagent; hash base `b1f744d`. Run in a temporary detached checkout through the project's database wrapper (legacy global lock).

- Run 1: 129 passed, 228 failed. 225 failures were one defect in the holdout support helper (it patched the opener with an unbound `SimulatedX` method); 3 were docs-phrase tests that demanded fixed words (`unrecorded`, `not_live`, `not enabled`) where rows R26, R27 and R28 require a meaning.
- Fix (author only, in the holdout directory): helper patched with a plain function like `tests/test_live_recent.py`; the three docs tests now check the requirement. No other assertion changed.
- Run 2: 357 passed in 103.7 s.
- Product defects found by the gate: none. Holdout-test defects: 2 (helper misuse; over-specific phrases), both corrected before any finding was raised.
- Rows not executable: R19, R24 (fact checks). Partly executable: AC10/R8/R61 builder (no name in the contract), AC4 "no second definition", AC12 process checks, AC13 writing rule.
