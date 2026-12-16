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

## Round 2 (reviews/S15-r2/)
- Accepted and corrected in round 2: C1 (a send receipt does not give the stored draft; the next save or send must not overwrite a draft of another tab), C2 (AR3 read again when the answer ends), C3 (page leave reaches every thread in memory), C6 (conflict caused by the same lost send ends with its receipt). The corrections are in the contract rows E112 to E118 and AC14 ("or null while the stored draft is not known").
- Known issues, not to be reported again: R2-C4 (damaged query, publication and evidence rows give 503 on CR2, CR3, CR4), R2-C5 (damaged non-null question_removed_at), R2-C7 (rail keeps old rows when the cursor conversation is removed), a false conflict message after a lost CC5 or CC2 response with no other tab (S15-G18 stops saves on every conflict).
- Known limits: when the browser destroys the page while a CC5 or the CR2 read after a receipt is in flight, the newer text is not saved; when the one extra CR2 read fails, the text stays in the box until the next CR2 read.

## Test evidence at the round 3 head (supersedes the earlier lists)
- Check record S15-r2fix (staged): recorded at a9a34f7e, exit 1 at the guard, `valid` true, test stages not run. Diagnostics unchanged: 7 PROTECTED_CHANGE, 16 TEST_CHANGE, 32 ASSERTION_CHANGE (the lines of the contract Risk flags).
- Full suite (staged log): one managed run at a9a34f7e, 6596 passed, 0 failed. Node: 237 passed.

## Round 3 (reviews/S15-r3/)
- Accepted and corrected: C1 (choosing "Load the stored draft" together with a send emptied the stored draft of the other tab; fixed in `sendAccepted`, two orders with the CR2 result before the CC2 receipt).
- Known issues, not to be reported again: R3-C2 (a text put back to the saved text during a CC5 is not saved) and its two siblings, R3-C3 (page leave during the "Keep my text" CR2 read has keepalive false), R3-C4 (a conflict action that finds the thread gone does not clear it), R3-C5 (false head conflict on a quick second send), R3-C6 (late delete refusal of thread A clears thread B), R3-C7 (`cost_scope_not_found` has no catalog text), R3-C8 (duplicate CC2 receipt state `accepted`), R3-C10 (damaged selected_support_ids gives 503).
- Test evidence at the final head: check record S15-r3fix (staged) at badbc5f5: exit 1 at the guard, `valid` true, diagnostics unchanged (7 PROTECTED_CHANGE, 16 TEST_CHANGE, 32 ASSERTION_CHANGE). Full suite (staged log): one managed run at badbc5f5, 6596 passed, 0 failed. Node: 239 passed. This supersedes the round 3 evidence.
