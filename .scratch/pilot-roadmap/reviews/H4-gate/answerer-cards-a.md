## H4-L — Lane of H4
Situation: H4 adds a shared library of generated-input test helpers (Hypothesis) and tests that use it. It changes no product code, no database schema and no API.
Requirement: "The harness lane (H4, H5 and every later harness ticket) ... No holdout tests ... lenses L1 and L3 only. A maximum of 2 rounds." (harness v2.1 3.4)
Options:
  (a) Harness lane as written.
  (b) other: give the lane
Earlier decision: H5 ran on the harness lane.
Checked facts:
  - The contract expects 0 changed lines under src/.

## H4-Q1 — Time limits and example count for generated tests
Situation: Each generated test runs many examples. A per-example time limit can fail on a busy machine; more examples cost more time in every full check.
Requirement: "the full check runs the tests that use it ... with a fixed, documented Hypothesis profile (example count and deadline) so that the recorded run is repeatable." (H4 spec, requirement 1)
Options:
  (a) No per-example time limit; 100 examples per test.
  (b) 1-second limit per example; 100 examples.
  (c) No limit; 50 examples (faster, less coverage).
  (d) other: give the values
Proposal: Implementor (a): repeatable on a loaded serial run; 100 is the tool default.
Earlier decision: none

## H4-Q2 — Generated-test scratch files in the repository
Situation: The test tool may write a cache directory (.hypothesis/) into the repository. A file left behind makes the next recorded check refuse to run (dirty tree). Ignoring it needs one line in .gitignore, which is a protected file that you approve at close.
Requirement: "the full check runs the tests ... so that the recorded run is repeatable." (H4 spec, requirement 1)
Options:
  (a) Turn the cache off; if a directory still appears, add `.hypothesis/` to .gitignore (protected; your sign-off at close).
  (b) Turn the cache off and point the tool's storage at a temporary directory from the test library; no protected change.
  (c) Turn the cache off; if a directory still appears, stop and ask.
Proposal: Implementor (a).
Earlier decision: none
Checked facts:
  - .gitignore is a guard-protected name (tools/h1/git_inputs.py:148).

## H4-Q3 — Instructions file for the new test library
Situation: The repository rule asks for an AGENTS.md (with a CLAUDE.md link) in each new module with a distinct role. These names are protected, so adding them needs your sign-off at close.
Requirement: "When implementing a module or submodule with a substantial, distinct role, add an AGENTS.md in its directory." (CLAUDE.md)
Options:
  (a) Add tests/edge_cases/AGENTS.md and CLAUDE.md (sign-off at close).
  (b) Only developer docs, no AGENTS.md (breaks the repository rule).
  (c) other
Proposal: Implementor (a).
Earlier decision: none
Checked facts:
  - AGENTS.md and CLAUDE.md are guard-protected names (tools/h1/git_inputs.py:146).
