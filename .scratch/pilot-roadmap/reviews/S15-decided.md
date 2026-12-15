# S15 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S15-Q1 to Q9, Q11, S15-G1, G2, G4, G6, G8, G12, G13, G16, G18, G20, G23, G24, G26, G28, G32, S15-H1 and L: reviews/S15-constraints.md (binding). S15-G4 clarifies S15-Q4: the turn records are removed and the conversation row stays without prose.
- S15-Q10 (decided by the coordinator under the owner's delegation): the existing-test lines of the contract Risk flags may change (route calls, text source, the stated counts). The owner decides them at sign-off. Deviation: the probe form of tests/test_review.py 274-277 and tests/client/http-integration.mjs uses `/knowledge/search`, because their fixture app has no offline route.
- Contract gaps G1 to G34: reviews/S15-contract-gaps.md, merged into the contract.

## Known limits
- The answer `request_digest` of a turn answer is a sha256 that includes the question; it stays after deletion (S15-Q4).
- Expiry runs in each conversation command and in `smi-ingest expire-conversations`; the prose of a user who never returns stays until the next command or CLI run (S15-Q5).
- There is no rename command and no human override of the context (S15-Q11, S15-Q2).
- A draft save replay with the same request ID answers `duplicate` with the current draft version.
- The answer view links `/knowledge/results/{id}` without `?include_synthetic=yes`.
- E62 "server restart" and E95 "after return" are proved in Node as a fresh mount that reads the CR2 draft.
- `implementation-roadmap/traceability.md` and `gap-analysis.md` are generated planning snapshots.
- The human browser checklist is not executed (S25 and S35). `src/smi_ingestion/runner.py` is unchanged.

## Expected guard result (not findings)
- PROTECTED_CHANGE for the changed AGENTS.md files and the new conversations AGENTS.md/CLAUDE.md pair.
- TEST_CHANGE and ASSERTION_CHANGE on the lines of existing test files that the contract Risk flags list.
- `check.py --static` stops at the guard.

## Test evidence
- Check record (staged): recorded at f58455d6 (its product files equal the code head 0c57794b), exit 1 at the guard, `valid` true, test stages not run. Diagnostics: 7 PROTECTED_CHANGE (6 AGENTS.md files and the new CLAUDE.md link), 13 TEST_CHANGE, 26 ASSERTION_CHANGE.
- Full suite (staged log): one managed run at 7edc0cfd, 6545 passed and 1 failed (a client literal check, fixed in 56e7e748; the affected files passed in a targeted run). Node: 214 passed.
- Holdout gate 1 found 1 product defect and contract points; the corrections are in 0c57794b (the code head under review). Gate 3: all 394 independent tests pass. After the full run, product code changed in src/smi_assistant/conversations, src/smi_review/conversation_reads.py, src/smi_review/decisions/reply.py and the client; each change has focused test runs; there is no full run at the review head yet.

## Round 1 (reviews/S15-r1/)
- All 6 findings (C1 to C6) were accepted and corrected (reviews/S15-r1/accepted.md). Answerer rule S15-R1-C3: at send time the byte bound counts each listed turn at its size plus the largest number of bytes that its answer ID can add; at preparation no byte bound is applied again and only cancelled turns are omitted; a request over the port limit fails before any model call with a clear reason.
- Known limit: when the browser destroys the page while a draft save is in flight, no script runs after the response.

## Test evidence at the round 2 head (supersedes the list above)
- Check record S15-r1fix (staged): recorded at 97374a11 (code head 3f7c1f6b plus text-only commits), exit 1 at the guard, `valid` true, test stages not run. Diagnostics: 7 PROTECTED_CHANGE (6 AGENTS.md files and the new CLAUDE.md link), 16 TEST_CHANGE, 32 ASSERTION_CHANGE on the lines of the contract Risk flags.
- Full suite (staged log): one managed run at 3f7c1f6b, 6595 passed and 1 failed (`test_role_worktrees_round1::test_runtime_npm_config_isolation`: `npm ci` failed while the network was down; the test passes alone). Node: 220 passed.
