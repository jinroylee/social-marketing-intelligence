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
