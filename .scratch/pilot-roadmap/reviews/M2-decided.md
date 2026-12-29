# M2 decided points, known limits and expected checks (do not re-report)

Review head `769909d8a1677194ab34a204585abc01ba13edc9`. The product change is two ranges: `5510b8e7..0c7c3b58` (part A) and `b2beb1b2..769909d8` (part B).

## Decisions (they bind; text in M2-constraints.md)

M2-C1 to C6, M2-Q1 to Q14, M2-G-Q1 to Q6, M2-G-C1 to C9. M2-C6 replaces the allowlist items of M2-C4 and of the contract.

- The owner wants to change the model with an environment variable and no code change (M2-C2). The mark `operator_declared` means that the product did not check the bounds and the weights.
- Protected edits, for approval at sign-off: the two `AGENTS.md` files (M2-C4), `.env.example` (M2-C3), the allowlist (M2-C6), `tests/test_s22_docs.py` (T1). Judge if an edit makes a check weaker.

## Holdout gate (facts only)

Hidden acceptance tests ran before this review. Do not look for them. This file gives no count and no content.

## Known limits and not findings

- A reply that is cut inside its headers arrives as an empty complete reply from `http.client` and gives `meter_failure`, not `transport_uncertain`. The liability stays held.
- The product cannot know the prices of another model. The documents tell the operator to make a new cost scope.
- An `in_progress` row of criteria, ranking or answer has a configuration when one of the two keys is present, so its reads show the model name earlier.
- `mypy` gives 9 errors in `tests/m2_support.py` and `tests/test_m2_configuration.py`. The types stage does not read test files.
- The guard stops at the approved files above before sign-off.
- Known failures at the base: `test_source_selection_gatefix2` depth10000 (3), and on Python 3.14 `test_graph_pages` (2), `test_task_status` (4), `test_role_worktrees_round3` (1). Lost database connections gave 228 errors in a first run; each file passed alone.
- One full recorded check runs for the group S28, M2, L1 and D1 before a ticket closes. The absence of a full run for M2 is not a finding.
- S28 round 1 corrections are not in this tree. Defects of S28 or D1 files that M2 does not change are out of scope.
- No live provider call was made in the tests.
