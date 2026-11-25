# H5 constraints (neutral; binding decisions of the plan gate)

- H5-L: Run H5 in the harness lane: review lenses L1 and L3, at most 2 rounds, no holdout tests, owner sign-off at close.
- H5-Q1: The test setup creates one database for each worker and drops it at the end; without the CREATEDB right the run stops with one fixed failure message.
- H5-Q2: Set the worker count automatically from the CPU count, with no new variable.
- H5-Q3: Record the existing violations as per-file ignores of the exact codes that each file has now, change no source lines, and record the known limit in the docs.
- H5-Q4: Run mypy, installed from the lock file, on the changed files only and fail when it reports any error in those files.
- H5-Q5: Measure coverage in the full run with subprocess tests counted, and fail when diff-cover against the base is below 90 %.
- H5-Q6: Leave gitleaks out and record it as a known limit; run pip-audit against the lock file as a CI-only step that fails on a finding, and keep it out of the shared check.
- H5-Q7: Add types, imports and coverage as named check stages, change only the stage list in the recorder and in the base test that pins it, and list that test edit for owner sign-off at close.
- H5-Q8: Measure a count of work instead of time in the CPU-timing test and in the template-depth test, change only the measurement method, and list both edits for owner sign-off at close.
- H5-Q9: The Implementor reports the record durations before and after; the orchestrator writes the metrics row.
- H5-Q10: Write a forbidden-import contract for each stated dependency rule with only the two named exceptions, and correct the one AGENTS.md sentence so that it agrees with the real CLI import.
