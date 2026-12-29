# S28-r1 implementor report: the supplementary detail route

## Identity

- Role: Implementor. Ticket: S28-r1, with the answer to S28-r1-Q1 (S28-G-Q15).
- Worktree: `/Users/makinarocks/smi-h2/sources/implementor/e1d07b3f77a94d10a867417780809382/tree`. Branch: `integration/pilot-roadmap`.
- Base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Code head: `79efeaa4abb02918c4c833222b350d8b3adf5592`. The report and the summary come after this head.
- No push and no merge.

## Commits

60 files changed, 5130 insertions(+), 154 deletions(-). Product code without the instruction files: 18 files, 828 insertions(+), 89 deletions(-).

- `7a3e7be8` test(S28): failing tests of the detail route, its policy and its mapper
- `c6b1cb98` feat(S28): the detail route, its policy kinds and its mapper (T1, T2)
- `5b501ed8` test(S28): tests of the plan step, reads, configuration, screens and documents
- `2c8b59d8` feat(S28): the detail step, its field support, cost binding, reads, screens and documents (T3 to T12)
- `a3545a04` test(S28): the base digests and the interpretation of detail members; type the installed profile helpers
- `79efeaa4` test(S28): permit the two S28 texts in the pinned development document (T13)

Each part has its test commit before its product commit. The second part is one large commit for the plan, the reads, the client and the documents.
In that part, some test expectations were corrected after the first run of the code. The corrections were faults of the tests: the form of the
failure value, the order of the metrics, the `Z` form of the window times, one installed label, and a digit check that matched a random UUID.

## Files

- Product files changed: `src/smi_costs/schema.sql`, `src/smi_costs/store.py`, `src/smi_ingestion/adapters/bright_data.py`, `src/smi_ingestion/adapters/capabilities.py`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`, `src/smi_review/configuration/readiness.py`, `src/smi_review/configuration/sources.py`, `src/smi_review/proposal_views.py`, `src/smi_review/static/client/catalogs.mjs`, `src/smi_review/static/client/tasks.mjs`, `src/smi_tasks/plans/__init__.py`, `src/smi_tasks/plans/codes.py`, `src/smi_tasks/plans/schema.sql`, `src/smi_tasks/plans/store.py`, `src/smi_tasks/status.py`, `src/smi_tasks/supplementation/__init__.py`, `src/smi_tasks/supplementation/policy.py`, `src/smi_tasks/worker.py`.
- Documents: `GLOSSARY.md`, `docs/adr/0016-explicit-bounded-profile-supplementation.md`, `docs/adr/0028-finite-acquisition-plans.md`, `docs/architecture.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/functional-requirements.md`, `docs/local-review.md`, `docs/roadmap.md`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/user-guide.md`.
- Contract: `.scratch/pilot-roadmap/contracts/S28-contract.md` (T13 and its two references).
- New test files: `tests/s28_support.py`, `tests/test_s28_route.py`, `tests/test_s28_plans.py`, `tests/test_s28_reads.py`, `tests/test_s28_review.py`, `tests/test_s28_docs.py`, `tests/client/s28-plan.test.mjs`, `tests/fixtures/s28/plans.json`.

### Protected paths changed (approval at sign-off)

`src/smi_costs/AGENTS.md`, `src/smi_ingestion/adapters/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`,
`src/smi_tasks/AGENTS.md`, `src/smi_tasks/plans/AGENTS.md`, `src/smi_tasks/supplementation/AGENTS.md`. Each `CLAUDE.md` is an unchanged symlink.
No change to `tools/`, `conftest.py`, `pyproject.toml` or CI.

### Edits of existing tests

The hunks are from `git diff -U0` against the base (`-` old lines, `+` new lines).

| Entry | File | Hunks |
| --- | --- | --- |
| T1 | `tests/test_source_capabilities.py` | `-19 +19`; `+63,7`; `+92,2`; `-93 +102`; `-96 +105`; `-106 +115`; `-206 +215` |
| T2 | `tests/test_s27_docs.py` | `-203 +203` |
| T3 | `tests/test_s27_reads.py` | `-28,2 +28,2`; `-676 +676,4` |
| T4 | `tests/test_task_parity.py` | `-375,2 +375,2`; `-406,2 +406,6` |
| T5 | `tests/client/task-plan-values.mjs` | `+5`; `+12,2`; `-34,2 +37,2`; `+44,8` |
| T6 | `tests/client/task-plan.test.mjs` | `+68,7`; `+136` |
| T7 | `tests/test_discovery_display.py` | `-232,4 +232,4` |
| T8 | `tests/client/research.test.mjs` | `+281` |
| T9 | `tests/test_s27_signoff_checks.py` | `-112,2 +112,2` |
| T10 | `tests/s22_support.py` | `-218 +218` |
| T11 | `tests/test_alert_investigations.py` | `-59 +59` |
| T12 | `tests/client/tasks.test.mjs` | `+662` |
| T13 | `tests/test_s22_docs.py` | `+271,5`; `-310 +315`; `-312 +317,2` |

T13 is the only edit under S28-G-Q15. The class rule was not used for another file.

## Evidence for each criterion

17 of 17 criteria have tests. 134 of 134 rows have evidence: 133 rows are named in the S28 test files, and E170 is the run of the installed suites.

| AC | Rows | Tests |
| --- | --- | --- |
| AC1 | E1, E4, E5 | `test_s28_route.py`, T1 |
| AC2 | E6 to E14, E16, E26, E196, E197, E202 | `test_s28_route.py`, `test_s28_plans.py`, `test_s28_review.py` |
| AC3 | E2, E3, E8, E15 to E19, E22 to E24, E96, E199 | `test_s28_plans.py`, `test_s28_review.py` |
| AC4 | E3, E20 to E22, E24, E25, E27, E44, E53, E185, E186, E189, E201 | `test_s28_route.py`, `test_s28_plans.py`, `test_s28_review.py` |
| AC5 | E2, E3, E43 to E49, E51, E52, E133, E180 to E184 | `test_s28_route.py`, `test_s28_plans.py`, `test_s28_reads.py` |
| AC6 | E2, E3, E40 to E42, E44, E50, E53, E60 to E63, E181, E184, E185, E187, E200 | `test_s28_route.py`, `test_s28_plans.py` |
| AC7 | E70 to E78, E187, E195 | `test_s28_plans.py` |
| AC8 | E25, E47 to E49, E84, E90 to E97, E189, E190, E192 | `test_s28_route.py`, `test_s28_plans.py`, `test_s28_reads.py` |
| AC9 | E80 to E87, E96, E97 | `test_s28_plans.py`, `test_s28_reads.py` |
| AC10 | E27, E100 to E104, E194, E196, E199 | `test_s28_reads.py`, `test_s28_plans.py`, `test_s28_review.py` |
| AC11 | E60 to E62, E94, E95, E101, E110 to E116, E185, E192, E197, E200 | `test_s28_reads.py`, `test_s28_plans.py`, `test_s28_review.py` |
| AC12 | E51, E113, E120 to E127, E185, E188, E198, E200, E203 | `s28-plan.test.mjs`, `test_s28_review.py` |
| AC13 | E2, E3, E130 to E134 | `test_s28_reads.py`, `test_s28_plans.py` |
| AC14 | E51, E140, E141 | `test_s28_reads.py`, `s28-plan.test.mjs` |
| AC15 | E12, E150 to E154, E163, E191, E193, E198 | `test_s28_review.py`, `test_s28_plans.py`, `test_s28_docs.py` |
| AC16 | E160 to E164 | `test_s28_docs.py` |
| AC17 | E9, E54, E62, E72, E103, E170, E171, E191 | `test_s28_plans.py`, `test_s28_review.py`, the installed suites |

The client tests read `tests/fixtures/s28/plans.json`. `test_e113_the_recorded_plans_of_the_client_are_real_responses` compares each plan of the
file with a new TR2 response. The file was written by a temporary recorder that is not in the repository. E194 uses the text of the base CHECK as a literal.

## Checks

- **Recorder** (label S28-r1, head `79efeaa4`): exit code 1, `CHECK_FAILED`, `valid: true`. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/79efeaa4abb0-1798510249777771000-3673fa40015d41d68644b59ecbc46a30.json`.
  It stopped at the guard. The diagnostics name only the 7 `AGENTS.md` files and the test files of T1 to T13. Its Python and Node stages did not run.
- **Full pytest**, one run at `79efeaa4` (`implementor-20261229111110-35894`): 12046 passed, 9 failed, 3 errors in 12555 s. Exit code 1.
  - 7 failures are on the ticket list of failures that occur only on Python 3.14: `test_graph_pages.py` (2), `test_task_status.py` (4) and
    `test_role_worktrees_round3.py` (1). I did not run them at the base.
  - `test_s20_monitoring_reads.py`: 1 failure (E24) and 3 errors (E24, E25, E26). The errors are
    `server closed the connection unexpectedly` on port 6543.
  - `test_edge_cases_library.py::test_e31_import_creates_no_repository_directory`: an ignored `.hypothesis` directory was in the worktree. It
    appeared during my own test sweep without a database, one hour before the full run. No S28 test uses Hypothesis. I removed the directory.
- **Second run of the two files** (`implementor-20261229144103-93355`), with three S28 test files: 390 passed, exit code 0. The directory did not come back.
- **Node stage**: 1134 tests, 1134 passed, 0 failed, 0 skipped. It ran at `a3545a04`; T13 changed no client file after it.
  An earlier partial run failed the 300 s limit of `graph-state.test.mjs` (384.5 s) under a high load that my own orphan processes made.
  The file passed in the full run.
- **Static stages**, run one by one against the ticket base: `lint`, `types` (14 changed files), `imports` (12 contracts kept), `docs` and
  `client_catalog` (5074 keys, 1813 references). Each exit code is 0.

## Known limits (for the sign-off pack)

- The match rule of `profile_metrics` accepts only the follower count. A response with no follower count can be paid for again by a later task.
- G24: after the first cost binding of `brightdata-tiktok-detail`, the migration of a build before S28 fails on the CHECK of
  `cost_route_controls` and changes no row. No rollback to such a build is possible.
- A person sees an earlier unknown detail result only in the plan after the approval.
- A change of the configured detail policy stops each active live schedule at its next tick, until a person activates it again.
- P1 to P4 of the contract stay provisional: no live probe row exists. All transports in the tests are in-process fakes with fake credentials.
- `bright_data.py` has four typing changes in installed code. The `types` stage checks each changed file as a whole, and seven errors of the
  base stopped it. The behaviour stays: the reason text and the refusal are the same for each input.
- The plan package keeps three Python files, because `tests/test_s27_docs.py` (E219) states them. The count function is in `plans/__init__.py`.

## Lessons applied

- IMPLEM-001, 002, 004, 007, 008, 010, 011, 014 to 017 and 019 to 023; catalog C1.5, C2, C3.5, C3.7, C3.12, C4, C5, C6 and C8.
- New: a test that pins a whole document must be in the search for "existing tests that change". A search for changed values did not find it.
