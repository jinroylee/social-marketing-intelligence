# H5 known issues (accepted findings that were not corrected)

Source: review round 2 (the last round; harness v2.1 sections 4.2 and 4.4: MINOR findings in round 2 are recorded, not corrected; only MINOR open, so H5 closes as CLOSED WITH KNOWN ISSUES). Evidence: reviews/H5-r2/candidates.md, claude-votes.md, validator-vote.md, tally.txt.

- **H5-R2-C1 (MINOR, real input by a pyproject edit):** `tools/check.py:44`. mypy configuration diagnostics of a `[[tool.mypy.overrides]]` table (prefix `pyproject.toml: [module = "..."]:`) and file-level diagnostics (`pyproject.toml: <text>`) do not match the new pattern `^[^\n]+: \[mypy\]: `, so the types stage exits 0. An unknown key in an overrides table exited 2 at `1f65007` and exits 0 at the head (a regression from the C4 correction of round 1). No overrides table exists in the tree today. Same class as H5-R1-C4.
- **H5-R2-C2 (MINOR):** `docs/development.md:171-172`. The documented dependency-audit commands write `locked-requirements.txt` into the tree; the CI step writes under `$RUNNER_TEMP`. Same class as H5-R1-C8 (files written into the tree by documented commands).
- **H5-R2-C3 (MINOR):** `pyproject.toml:230-234`. A new Python file that nothing imports, in a new directory without `__init__.py`, is not part of the coverage source, so the coverage stage passes at 0 percent for it.
- **H5-R2-C4 (MINOR, PRODUCT DECISION by the Validator; two voters said NOT REAL):** `tools/h1/recording.py:18,216`. A record always runs the python stage serially and the docs do not say so. Reading (a) is a docs sentence; reading (b) is a follow-up ticket for a recorder `--parallel` pass-through (protected H1 files, owner sign-off).

Also open (decided points, not findings): see reviews/H5-decided.md (parallel default off on this machine, AC1/AC4 known limit; load-timing tests; test_h1_round6 ready-file race; ruff baseline; gitleaks not added; pip-audit CI only; resolve_cost_attribution statement not enforced).
