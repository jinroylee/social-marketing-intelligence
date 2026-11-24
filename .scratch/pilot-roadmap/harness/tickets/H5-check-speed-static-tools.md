# H5 — Check speed, then standard static tools

Harness ticket (harness v2.1 section 3.1). Does not count toward the 45 specs or the 10-ticket checkpoint.
Lane: harness (v2.1 section 3.4): no holdout tests; review lenses L1 and L3; at most 2 review rounds.
Expected to change `tools/check.py`, CI and agent configuration: close needs the product owner's sign-off (harness-v2 section 6).
Use configuration of existing tools only. If a requirement needs a custom scanner, a parser, or more than configuration and a small fixture, do not build it: record it as a known limit and continue (v2.1 section 3.3). If the contract has more than 40 edge-case rows, stop and tell the coordinator before the plan gate.

## Objective
Make the full check faster, then add standard static tools that fail on new problems only.

## Requirements
### Check speed
1. Run pytest in parallel (pytest-xdist) with one test database for each worker.
2. The recorded full run still runs every test and does not use `--maxfail=1`.
3. Make the flaky CPU-timing test (`test_c5_doubling_the_base_chain_depth_keeps_time_bounded`, H3 incident) stable, or measure it with a method that does not depend on load.
4. Target: a full check record in 15 minutes or less on this machine. Record the before and after durations (before: about 42 minutes) in the metrics row.
### Static tools (each with a tracked baseline or configuration; new violations fail)
5. ruff: add the rule sets B, S, UP, SIM and PERF. Put the existing violations in a baseline; new violations fail.
6. A type checker (pyright or mypy): no new errors on changed files.
7. import-linter: contracts from the dependency rules in the AGENTS.md files.
8. Coverage of changed lines (diff-cover): 90 % or more.
9. Secret and dependency scans (gitleaks, pip-audit) only if they install from the lock file. If a tool does not install that way, leave it out and record it.

## Out of scope
Mutation testing (H6, not started); the Hypothesis strategy library (H4); new product behaviour; any custom scanner or parser.
