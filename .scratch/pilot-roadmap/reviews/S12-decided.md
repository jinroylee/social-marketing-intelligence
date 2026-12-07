# S12 decided points, known limits and expected guard result (do not re-report these)
Ticket base: 5460afeec3b5c26901d48767cdc8d208e706d04f (contract-merge commit; product code equals the closed S17 head a3f8623). Round 1 head: coord 1319fb5 (code head 0c9c029). Round 2 head: coord 9ad03c9e63efad5312d2faa0f943820d946a6233 (code head 6cc9225).

## Decided by the product owner and the Answerer
All lines of `S12-constraints.md` are binding (S12-Q1..Q10, S12-X1, S12-G1, G2, G3, G5, S12-E57, S12-E39, S12-GC1..GC4, S12-L). Owner approvals 2026-12-07: S12-Q11 (15 existing test files may change; only the calls of retired routes; the owner assertions stay); S17 closed.

## Expected guard result at the code head (not findings)
- PROTECTED_CHANGE for 5 AGENTS.md paths: src/smi_campaigns/AGENTS.md, src/smi_review/AGENTS.md, src/smi_review/api/AGENTS.md, src/smi_review/static/client/AGENTS.md, src/smi_tasks/campaigns/AGENTS.md (CLAUDE.md symlinks unchanged).
- TEST_CHANGE (48) and ASSERTION_CHANGE (199) lines, all in the 14 approved existing test files: tests/test_review.py, test_recommendations.py, test_ranked_recommendations.py, test_campaign_coverage.py, test_criteria_interpretation.py, test_current_comparisons.py, test_shortlist_curation.py, test_campaign_regeneration.py, test_operator_commands.py, test_pilot_configuration.py, test_monitoring_planning.py, test_workspace_http.py, tests/client/workspace.test.mjs, tests/client/http-integration.mjs. (tests/test_completion_inbox.py is approved and unchanged.) The check record stops at the guard; its test stages are `not run`. Any other guard diagnostic is a finding.

## Known limits (reported by the implementer; not findings unless the contract says otherwise)
- S12-GC4 scope: the R7 path is in `data.links.retry_discovery_admission` of the R5, R7 and R8 results; the R14 read has only the action name (AC9 and AC5 fix its `data` key set).
- Two first submissions of one new request ID to two different commands at the same moment can both save; within one owner table the unique key keeps one record.
- The request-identity check reads six tables by request ID and workspace; no index starts with `request_id` (acceptable at local-review size).
- The frozen-dataset comparison page moved to `GET /campaigns/{id}/dataset-comparison` (S12-Q1).
- 14 legacy routes are retired after the parity tests (AC15); planning (S30), inbox pages (S29), task progress screens (S13) are out of scope.

## Evidence staged next to this file
Check records for code head 0c9c029 (label S12-gf1) and the earlier record 9aaff6a (label S12-r1); full serial pytest run at 0c9c029: 5950 passed, 0 failed; Node 95 passed.

## Round 1 outcomes (do not re-report)
- Fixed: C1 (R4 replay and expected_head), C4, C5, C6, C7, C8 (R14 pages; data.criteria one time, added by gate fix 2), C9, C10.
- Decided, not defects: C2 (S12-R1-C2: R7 records no request ID), C3 (S12-R1-C3: "writes nothing" means no new row and no assessment; removal of expired content on reads stays).
- The R7 retry link is in data.links of the R5, R7 and R8 results; R14 has only the action name (AC9).
- Round 2 evidence: check records for 888ba6e (label S12-r1fix) and 6cc9225 (label S12-gf2); full serial pytest at 6cc9225: 5970 passed, 0 failed; Node 99 passed.

## Round 2 outcomes (do not re-report)
- Fixed: C2 and C3 (S12-R2-C2: a comparison or shortlist page stops before the response passes 1 MiB, holds at least one item, and `next_cursor` continues).
- Accepted MINOR, now known issues (no fix): R2-C1 long publication dates (about 180,000 fractional digits) can pass the page cap; R2-C4 native JSON owner loaders reached by R13/R14/R15 give 503 on an undecodable stored value; R2-C5 wrong-type criterion leaves stay readable in R9/R13/R14; R2-C6 the client splits product IDs on revise; R2-C7 the AC2 R7 wording.
- Round 3 head: coord 752cc2a48ac038742c20ec07567acada609622b9 (code head 42079b9). Check record 42079b9 (label S12-r2fix); full serial pytest: 5973 passed, 0 failed; Node 100 passed.

## Round 3 outcomes (do not re-report)
- Fixed by the correction after the step-back (one reply budget): C1, C2, C4, C5, and by the same rule C3, C6, C7, C9; C10 (docs).
- Accepted MINOR, now known issues (no fix): R3-C8 model text that cannot be stored leaves an interpretation `in_progress` (pre-existing); R3-C11 the client has no text for `candidate_identity_unreadable`.
- S12-R2-C1 (very long publication dates) is no longer a 500; the header values show as unreadable. It stays a known issue for display.
- Round 4 head: coord afca6a6 (code head 47ed054). Check record 47ed054 (label S12-r3fix); full serial pytest: 5989 passed, 0 failed; Node 101 passed.
