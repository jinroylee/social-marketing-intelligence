# S20 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S20-Q1 to Q10 and S20-G1 to G29 lines, S20-GF1 to GF5: reviews/S20-constraints.md (binding). The contract gaps G1 to G29 and the 9 items that could not be tested as written: reviews/S20-contract-gaps.md, merged into the contract.
- S20-Q1: W02 is accepted (product owner decision D8 of 2026-12-02; answers/OWNER-2026-12-02-W02-acceptance.md). The live-page method versions are enabled in both compositions by one separate commit (adf55e63) together with ADR 0019, ADR 0023, docs/monitoring.md and the decision status.
- S20-Q2: the topic, capture and assessment pages and their five form routes are retired; the window page and the two alert pages stay until S22. S20-Q4: pause and offline collection store no request ID and no person. S20-Q5: source policy and thresholds are read-only in M1. S20-Q6: snapshot investigations are a read-only list. S20-Q7: the configured monitoring operator activates and pauses in M1 after an explicit confirmation. S20-Q9: "at least" labels on the kept alert pages. S20-Q10: M1 refuses a resume on an interval that was already attempted.
- S20-Q8: the six AGENTS.md files and the existing-test entries listed in the contract Risk flags may change; the product owner decides them at sign-off. Nothing else existing changes.
- Gate decisions S20-GF1 to GF5: empty MC1 body gives 413; `openExisting` makes two MR2 reads; the enablement commit may add new test files; a control read older than `last_read` ends only its F7 check (it ends as `failed`, not `idle`; confirm in this review); producers named for hand-made SQL rows and exact list lengths in the new tests.

## Evidence at the review head
- Full serial pytest run implementor-20261224075458-81028 at the code head 3989a70f (Python 3.14.9): 7,592 passed, 7 failed. The 7 are the known interpreter failures (tests/test_graph_pages.py x2, tests/test_task_status.py x4, tests/test_role_worktrees_round3.py x1; they also fail at the ticket base on 3.14 and pass on 3.12; not S20; log: inputs/S20-full-suite.log). After that run only these changed: the r1fix commits (client file monitoring-form.mjs and S20 tests). Focused run after them: all tests/test_s20_*.py 572 passed; all client Node tests 660 passed; checker default profile 780,207 states to depth 8 and deep profile 7,937,271 states to depth 12, no violation.
- Check record S20-r1fix at da3067a4 (inputs/S20-check-record.json): guard stop only: 7 PROTECTED_CHANGE, 22 TEST_CHANGE, 54 ASSERTION_CHANGE; no other diagnostic. This is expected until the owner approves at sign-off.
- Holdout tests (written by separate authors, not shown to the Implementor): 1,601 Python and 73 Node tests; after the gate fixes, all pass at da3067a4 except one residual: the E94 rule (every list of a response that a test indexes also has its exact length asserted) flags `in data['limitations']` at tests/test_s20_monitoring_reads.py in `test_e102_e103_e150_lower_bounds_and_saturated_baselines` (a membership test of a list without its length). The coordinator corrects this in the first correction ticket; do not report it.

## Round 1 outcome and the correction (round 2 inputs)
- Round 1 ran with 12 candidates. Accepted and corrected in ticket S20-r1corr: C1 (MR2 key `blocking_attempt`, contract AC1/AC11/E20 amended), C2, C4 to C7, C9 to C11, the parity finding P1 (KO capability label). Decided by the Answerer: C3 (a), C8 (a), C12 (b: 53 reasons, `invalid_recent_x_policy` removed). See inputs/S20-r1-accepted.md and inputs/S20-r1corr-summary.md. The count of M1 reasons is now 53 everywhere.
- The gate residual (exact length of `limitations`) is fixed in `test_e68_e69_both_versions_stay_and_an_unknown_version_is_reported`.
- Check record S20-r1corr at the code head d60166b7: guard stop only: 7 PROTECTED_CHANGE, 25 TEST_CHANGE (the three C8 docstring edits are the new ones), 54 ASSERTION_CHANGE. No full pytest after round 1 (focused: 1,012 passed; Node client 664 passed; checker default 780,207 states). The full-suite log in inputs is from the earlier head 3989a70f.
- `src/smi_runtime/AGENTS.md:11` still has the old sentence about alert detect refusals; the change is protected and waits for owner approval at sign-off (do not report).
- Round 2 and 3 correct only MAJOR and BLOCKER findings; MINOR findings become known issues.

## Known limits
- No real browser was run; the screen is tested with a DOM shim and the real routes. The human checklist (S25) stays open; the M1 checklist in docs/client-review-checklist.md has the state "not run".
- implementation-roadmap/source/verify_plan.py fails (also without the enablement commit) and asserts that no decision is resolved; it is outside the S20 scope.
- The module docstrings of tests/test_s19_live_volume.py, tests/test_s19_live_semantic.py and tests/test_s19_r1_proofs.py said W02 is open; round 1 corrected them (docstrings only).
- `tests/test_h1_round6.py` ready-file race and intermittent database tests can fail at random in full runs and pass alone. They are not S20.
- Two small files outside "Interfaces touched" changed: src/smi_ingestion/stored_json.py and src/smi_tasks/schedules/stored.py (the S16 tolerant reader moved to the shared module).
