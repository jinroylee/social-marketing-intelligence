# S16 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S16-Q1 to Q13, S16-Q10b, S16-L and S16-G1 to G8: reviews/S16-constraints.md (binding).
- Contract gaps 1 to 21 and the 7 criteria that could not be tested as written: reviews/S16-contract-gaps.md, merged into the contract.
- S16-Q10 (decided by the Answerer): the existing-test lines of the contract Risk flags may change (route calls, text source, stated counts). The owner decides them at sign-off. After the holdout gate: an import-only change at `tests/test_schedule_allowance.py` base line 337 (now lines 340-341) is allowed (coordinator decision under the owner's delegation).
- Fixed error order of the save command (S16-G2): request shape, document bound, keyword limit, keyword rules, time and timezone. Row E29 was changed to this order (300,000 trailing spaces give `schedule_document_too_large`; 250,000 give `invalid_keyword_schedule`).
- Row E69 was changed to the reachable facet combinations (an enabled route reads activated; a route that is not enabled reads disabled). The four facets still show as four separate labelled values.
- The planning snapshot of the old implementation-sequence statement is a note in `implementation-roadmap/gap-analysis.md`.
- E90: while a read blocks the save, "keep mine" stays offered and sends nothing; the conflict ends at the first applied read that allows the save.

## Known limits
- E65 (the docs command check through the control `.venv`) is not executed by the Implementor; the independent test runs it.
- E36 is evidenced by the guard record; E64 by the unchanged `tasks.test.mjs`.
- The human browser checklist is not executed (S25 and S35).
- The screen offers the lineage button without `?synthetic=true`; a lineage of a synthetic task needs that query key (UX gap, not a contract row).
- DR3 has no interval field; the stale bound is 3 × the runtime interval from the shell attributes plus the revalidation interval.
- `src/smi_ingestion/runner.py` is unchanged (S11 known issues R2-C1 and R2-C3 stay open).

## Expected guard result (not findings)
- PROTECTED_CHANGE for the changed AGENTS.md files, `tools/docs_freshness_allowlist.toml` (entry D1 removed) and `tools/registry_literal_exceptions.toml` (entry for `schedule-form.mjs`, literal `conflict`).
- TEST_CHANGE and ASSERTION_CHANGE on the lines of existing test files that the contract Risk flags list.
- `check.py --static` stops at the guard.

## Test evidence
- Check record (staged, S16-r1): recorded at 1c073196, exit 1 at the guard, `valid` true. Product code changed after it only in the gatefix commits (7b91a852 is the code head under review).
- Full suite (staged log): run 2 at f8f60279, 6,805 passed and 1 failed (a schema-less `pg_indexes` query in a test; fixed in 1c073196 and rerun alone: 70 passed). Node at the head: 311 passed.
- Holdout gate 1 (101 failed, 22 errors) and gate 2 (6 failed) found 2 product defects (damaged-value reads, tick with a deep `route_authority`), one reducer defect (E90) and 5 contract points; all corrected in 7b91a852. Gate 3: all 959 independent tests pass.

## Round 1 (reviews/S16-r1/)
- All 7 findings (C1 to C7) were accepted and corrected (reviews/S16-r1/accepted.md). Answerer rules: S16-R1-C2 (a current document above 262,144 bytes is unreadable state for save, live activation and tick: refused with `schedule_state_unreadable`), S16-R1-C3 (a malformed authority object reads as unreadable in every schedule read), S16-R1-C4 (a tick with a head that has no version row refuses with `schedule_state_unreadable`), S16-R1-C6 (a stored allowance outside 1 to 100,000 reads as unreadable and commands treat it as unreadable state).
- The committed state-model checker for the form lost its exemption for rejected recovery reads (C1).

## Test evidence at the round 2 head (supersedes the list above)
- Check record S16-r1fix (staged): recorded at d315d9f9 (one test-only commit after the full run), exit 1 at the guard, `valid` true. Diagnostics: 7 PROTECTED_CHANGE (the AGENTS.md paths and the two tools/*.toml entries), TEST_CHANGE and ASSERTION_CHANGE on the contract Risk flag lines.
- Full suite (staged log): one managed run at 7ecf4df3, 6,820 passed, 0 failed. Node: 331 passed.

## Round 2 (reviews/S16-r2/)
- Accepted and corrected in round 2: C1 (a damaged document field nested 10,000 deep reads as only that field unreadable on every supported Python; one decoder `stored.bounded_loads`), C2 (an explicit resend after an edit sends the retained command), C3 (an edit made after a save was sent is never replaced by a later read; the `edited_since_send` fact). The implementor step-back note is implementor/S16-stepback.md (the method changed: the checker proves R3 and R7 with oracles and mutations).
- Known issues, not to be reported again: reviews/S16-known-issues.md (S16-R2-C4 to C8).

## Test evidence at the round 3 head (supersedes the list above)
- Check record S16-r2fix (staged): recorded at 4fc773fc, exit 1 at the guard, `valid` true. Diagnostics: 7 PROTECTED_CHANGE (5 AGENTS.md and 2 tools/*.toml), 5 TEST_CHANGE, ASSERTION_CHANGE on the contract Risk flag lines.
- Full suite (staged log): one managed run at 4fc773fc, 6,823 passed, 0 failed. Node: 350 passed. Holdout gates 4 and 5: all 959 independent tests pass.

## Round 3 (reviews/S16-r3/)
- Accepted and corrected in round 3: C1 (the "edited since the send" fact ends only at the events of R7; a read that started before the receipt, a stale read and a new command after the receipt never replace an edit or lower the base version; the checker has the new oracles and mutations), C6 (the D1 display schema shows every recorded key of a live route authority, for example `supplementation_policy`, in EN and KO). Round 4 is an extra round: the step-back note changed the method (harness v2.1 4.4).
- Known issues, not to be reported again: reviews/S16-known-issues.md (S16-R3-C2, C3, C4, C7, C8 and the parity findings S16-P1, S16-P2). Rejected in round 3: C5 and C9.

## Test evidence at the round 4 head (supersedes the list above)
- Check record S16-r3fix (staged): recorded at 2e0c487b, exit 1 at the guard, `valid` true. Diagnostics: 7 PROTECTED_CHANGE (5 AGENTS.md and 2 tools/*.toml), 5 TEST_CHANGE, 24 ASSERTION_CHANGE on the contract Risk flag lines.
- Full suite (staged log): one managed run at 2e0c487b, 6,822 passed, 2 failed and 1 error: `tests/test_decisions_regeneration.py::test_b3_r15_...` (HTTP 503 and a closed database connection) and `tests/test_discovery_rows.py::test_e70_...` (a tick timing race after SIGSTOP). Both pass alone (run implementor-20261220100203-94910); they use no file of the round 3 correction. Known flaky tests: do not report them. Node: 365 passed.

## Round 4 (reviews/S16-r4/)
- Accepted and corrected after round 4: C4 (while a command result is unknown, the screen offers only the check of the saved state and the resend; `loadCurrent`, `keepMine` and `reload` are not offered and the reducer ignores them; one rule `offers(state)` decides every control). Known issues, not to be reported again: S16-R4-C1, C2, C3, C5 in reviews/S16-known-issues.md.
- Test evidence: check record S16-r4fix at the final code head bcad34a8; Node stage and checker as in the report. The last full serial run is the run of round 3 (2e0c487b); a final full run at the sign-off head follows.
