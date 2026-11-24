## H5-L — Lane
Situation: H5 is a harness ticket (check speed, static tools). It changes tools/check.py, pytest config and agent docs. No product behaviour changes.
Options: (a) harness lane: review lenses L1+L3, at most 2 rounds, no holdout tests, owner sign-off at close; (b) standard lane.
Proposal: orchestrator: (a) (owner rule v2.1 section 3.4).

## H5-Q1 — Per-worker test databases
Situation: tests share one database and use database-wide locks, so parallel workers need one database each.
Requirement: "Run pytest in parallel with one test database for each worker."
Options: (a) the test setup creates and drops one database per worker; needs the CREATEDB right, fixed failure message without it; (b) operator provisions N databases listed in one variable; (c) one database, lock-using tests in one serial group.
Proposal: Implementor: (a).

## H5-Q2 — Worker count
Options: (a) automatic (CPU count); (b) fixed 8; (c) configurable variable, default automatic.
Proposal: Implementor: (a).

## H5-Q3 — Ruff baseline
Requirement: "Put the existing violations in a baseline. New violations fail."
Situation: ruff has no baseline file.
Options: (a) per-file ignores of the exact codes of files that have violations now (config only; known limit: a new violation of an already-listed code in that file passes); (b) add noqa comments to source lines (edits many files); (c) custom script that diffs ruff output with a baseline (spec forbids custom tools).
Proposal: Implementor: (a), the limit is recorded.

## H5-Q4 — Type checker
Requirement: "no new errors on changed files"
Options: (a) mypy on the changed files only, zero errors in them (installs from the lock file); (b) mypy plus a baseline package; (c) compare counts base vs head (slow); (d) pyright (downloads at run time: rejected).
Proposal: Implementor: (a).

## H5-Q5 — Coverage of changed lines
Requirement: "diff-cover, 90 % or more"
Options: (a) coverage in the full run, subprocess tests counted, diff-cover fail under 90 against the base (run is 20-40 % slower); (b) same without subprocess counting; (c) CI only.
Proposal: Implementor: (a).

## H5-Q6 — Secret and dependency scans
Requirement: "if they install from the lock file; if a tool does not install that way, leave it out and record it"
Situation: gitleaks is a Go binary (no lock install). pip-audit installs from the lock but needs network at run time.
Options: (a) leave both out, record as known limits; (b) pip-audit as a CI-only step; (c) pip-audit in the shared check.
Proposal: Implementor: (a).

## H5-Q7 — New check stages
Situation: the recorder pins its 7-stage list; one base test pins the same list.
Options: (a) new stages (types, imports, coverage) with an owner-approved edit of that base test; (b) hide the tools inside existing stages.
Proposal: Implementor: (a).

## H5-Q8 — Flaky timing tests
Requirement: "Make the flaky CPU-timing test stable, or measure it with a method that does not depend on load."
Options: (a) count work instead of time, in that test and in the similar template-depth test (both exist now, edits need owner approval); (b) keep timing, more repeats, looser bound; (c) run them serially in one group.
Proposal: Implementor: (a) for both.

## H5-Q9 — Duration metrics
Options: (a) the Implementor reports before/after record durations; the orchestrator writes the metrics row; (b) the Implementor writes the metrics row.
Proposal: Implementor: (a).

## H5-Q10 — Import rules
Requirement: "import-linter: contracts from the dependency rules in the AGENTS.md files."
Options: (a) forbidden-import contracts for each stated rule, with explicit exceptions (the two CLI entry points may import review configuration; monitoring may import the shared Responses transport); correct the one AGENTS.md sentence that conflicts with the real CLI import; (b) only contracts that need no exception.
Proposal: Implementor: (a).
