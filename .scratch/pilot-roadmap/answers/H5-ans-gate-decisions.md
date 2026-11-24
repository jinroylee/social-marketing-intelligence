## H5-L
DECISION: (a)
RULE: Run H5 in the harness lane: review lenses L1 and L3, at most 2 rounds, no holdout tests, owner sign-off at close.
WHY: No product behaviour changes, and the owner rule names this lane for harness tickets.

## H5-Q1
DECISION: (a)
RULE: The test setup creates one database for each worker and drops it at the end; without the CREATEDB right the run stops with one fixed failure message.
WHY: It meets the requirement text with no manual step for the developer.

## H5-Q2
DECISION: (a)
RULE: Set the worker count automatically from the CPU count, with no new variable.
WHY: It is the smallest behaviour; a variable can be added later if a machine needs a cap.

## H5-Q3
DECISION: (a)
RULE: Record the existing violations as per-file ignores of the exact codes that each file has now, change no source lines, and record the known limit in the docs.
WHY: A config-only baseline keeps product files untouched, and the remaining hole is narrow and visible.

## H5-Q4
DECISION: (a)
RULE: Run mypy, installed from the lock file, on the changed files only and fail when it reports any error in those files.
WHY: It needs no extra package and no slow comparison; a baseline can be added later if old errors block small changes.

## H5-Q5
DECISION: (a)
RULE: Measure coverage in the full run with subprocess tests counted, and fail when diff-cover against the base is below 90 %.
WHY: Without subprocess counting, tested lines look untested; a CI-only gate lets a local pass hide a failure.

## H5-Q6
DECISION: (b)
RULE: Leave gitleaks out and record it as a known limit; run pip-audit against the lock file as a CI-only step that fails on a finding, and keep it out of the shared check.
WHY: pip-audit installs from the lock file, so the requirement includes it; the shared check must still work without a network.

## H5-Q7
DECISION: (a)
RULE: Add types, imports and coverage as named check stages, change only the stage list in the recorder and in the base test that pins it, and list that test edit for owner sign-off at close.
WHY: Named stages show what failed; tools hidden in old stages make a failure hard to read.

## H5-Q8
DECISION: (a)
RULE: Measure a count of work instead of time in the CPU-timing test and in the template-depth test, change only the measurement method, and list both edits for owner sign-off at close.
WHY: A work count does not depend on machine load, and parallel runs make every timing test unstable.

## H5-Q9
DECISION: (a)
RULE: The Implementor reports the record durations before and after; the orchestrator writes the metrics row.
WHY: The party that makes the change must not write its own score.

## H5-Q10
DECISION: (a)
RULE: Write a forbidden-import contract for each stated dependency rule with only the two named exceptions, and correct the one AGENTS.md sentence so that it agrees with the real CLI import.
WHY: Every stated rule becomes a check, and the exceptions are written down instead of hidden.
