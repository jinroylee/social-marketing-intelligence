# S13 decided points, known limits and expected guard result (do not re-report these)
Ticket base: 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 (the closed S12 code head). Round 1 head: coord 2a5c811178236ba1f67e072b0707b5336f97aeda (code head 1e76572).

## Decided by the product owner and the Answerer
All lines of `S13-constraints.md` are binding (S13-Q1, Q2, Q4 to Q8, G1 to G27, S13-L). Owner approvals 2026-12-09: S13-Q3 (the existing tests that call the retired task pages /tasks, /tasks/{id}, /tasks/{id}/lineage may change; only the route calls; the assertions stay) and S13-Q3b (the test_keyword_discovery, test_supplementation, test_tasks route-call edits; the table count 92 to 93 in test_graph_pages.py line 1833; the route count and route set in test_decisions_commands.py lines 404 and 405; the 12 listed ASSERTION_CHANGE lines). S12 is closed.
The edit of tests/test_graph_pages.py line 1265 ('all 92 installed tables' to 'all 93 installed tables') was allowed by the coordinator only. The owner approves or rejects it at sign-off.

## Expected guard result at the code head (not findings)
- PROTECTED_CHANGE for 5 AGENTS.md paths: src/smi_review/AGENTS.md, src/smi_review/api/AGENTS.md, src/smi_review/static/client/AGENTS.md, src/smi_tasks/AGENTS.md, src/smi_tasks/lineage/AGENTS.md (CLAUDE.md symlinks unchanged).
- TEST_CHANGE (29) and ASSERTION_CHANGE (16) lines, all in these existing test files: tests/client/task-coverage.mjs tests/test_automated_interpretation.py tests/test_campaign_coverage.py tests/test_cost_admission.py tests/test_cost_reconciliation.py tests/test_decisions_commands.py tests/test_discovery_history.py tests/test_graph_pages.py tests/test_keyword_discovery.py tests/test_live_discovery.py tests/test_schedule_allowance.py tests/test_schedules.py tests/test_supplementation.py tests/test_task_concurrency.py tests/test_task_lineage.py tests/test_tasks.py 
- The check record stops at the guard; its test stages are `not run`. Any other guard diagnostic is a finding.

## Known limits (reported by the implementer; not findings unless the contract says otherwise)

- E06 uses 1,044 owner-written waiting events plus 205 worker events for the head of 1,250: the offline route caps `max_records` at 100.
- E41 uses `evidence.revoke` as the policy owner's change: there is no public operation that sets only `can_display` false on a task observation.
- E75, E77 and E11 name real saved observations in `publication_support` by SQL, as the contract allows for tamper rows.
- "The reply-budget test lists the S13 shapes" is done in the new `tests/test_task_reply_budget.py`, not by an edit of `test_decisions_reply_budget.py` (an unapproved existing-test edit).
- TR4 has one extra data key, `support_visible` (the `CappedList` count); `support_truncated` follows it. TR4 withheld reason is `unavailable`.
- TR4 caps `publications` at 20 after `TaskLineage.read` reads all publications of the task.
- E76: the support validity port reads the real time (its module is not in the `verification_clock` list of `conftest.py`, which this ticket may not edit), so the test uses a 4-second real expiry. After the expiry, TR4 leaves the support item out (`support_restricted` 1). The publication `availability` from `KnowledgePublications.read` still says `available` at that time; that owner's expiry rule is outside S13 and the test does not assert it.
- E56: the three `implementation-roadmap` lines are kept: the roadmap files are generated from `source/plan_source.json` and say nothing about built behaviour (reason in the docs agent check; no roadmap regeneration in this ticket).
- `docs/user-guide.md` also changed: its section 20.2 sent the reader to the retired lineage page.
- T1 gained two facts that the retired task page showed (`status`, `outcome`); the inspector links a publication only when its current availability is `available` (the retired lineage page rule).
- Full-suite run 1 (`da3e892`) had 6 failures: one H3 registry literal (fixed in `cff0f8a`); three tests that read the retired task page, two of them because of parity gaps (fixed in `96990af`, then the S13-Q3b route-call edits); the table count and the API route set (S13-Q3b edits). All are in `65076e8`.
- The full-suite evidence is run 2 at `65076e8` (1 failed, 6254 passed) plus the focused rerun of the one failure at `1e76572` (2 passed). There is no full run at the final code head, by the coordinator's decision.
- The `tests/test_graph_pages.py:1265` edit is allowed by the coordinator only; the owner approves or rejects it at sign-off. If the owner rejects it, the doc phrase and the C6 test cannot both hold.
- TR2 `historical_coverage` keeps only the counts and the two closed statements. Other stored coverage values (`input_coverage`, `issues`, missing-field lists, `latest_captured_at`) stay out of TR2, as the contract closed projection says; the retired page showed them inside a whole JSON object.
- S11 R2-C1/R2-C3 needed no change: `runner.py` is unchanged.

## Evidence staged next to this file
Check record for code head 1e76572 (label S13-r1). Full serial pytest: run 2 at 65076e8 (1 failed, 6254 passed; the one failure fixed in 1e76572 and passes in a focused rerun); Node 132 passed. No full run exists at the final code head 1e76572 (it changes no product code, only a doc phrase pin in one test).

## Round 1 outcomes (do not re-report)
- Fixed: C1 (TR2 progress of a wrong type), C3 and C4 (set membership on an unchecked stored value), C5 (the shared reader tolerates wrong-type scope, schedule, supplementation and support; S13-R1-C56), C6 (one closed projection for the TR2 scope and the TR4 authority; S13-R1-C56), C7 (TR4 validity call split per derivation).
- Decided, not defects: C2 (S13-R1-C2: an event identity is kept only while its event is retained; no schema change; the contract AC1 and the docs say so).
- Known limits after the correction: an operator route_version, subject_id or platform value with non-identifier characters (for example a space or Korean text) reads as null in TR2 and TR4. The projections TR2 supplementation.status and reason, discovery_history and daily_allowance were outside the round 1 candidates and keep their earlier shape.
- Round 2 head: code head 4f7940209f9f8f9e35a2237abddce9d968c36969. Check record 4f79402 (label S13-r1fix); full serial pytest at 4f79402: 6301 passed, 0 failed; Node 132 passed.

## Round 2 outcomes (do not re-report)
- Fixed (MAJOR): C7 (TR2 supplementation carries the owner state and decision), C10 (TR2 historical_coverage and interpretation use the owner coverage after the G1 adoption), C12 (T1 status, outcome, origin, execution, progress and the inspector stages through catalog keys, EN and KO). Existing-test lines approved by the owner for it: S13-Q3c (8 lines in test_task_lineage.py and test_tasks.py).
- Accepted MINOR, now known issues (no fix): R2-C1 Prepared-publication recovery: a tampered `coverage` makes TR2 and TR4 answer 503; R2-C2 Supplementation support entries that pass `_support_entry` still make TR2 and TR4 answer 400 or 404; R2-C3 The closed identifier form `_IDENTIFIER` accepts URL-scheme values; TR2 `scope` and TR4 `authority` echo them; R2-C4 Stored text columns copied as stored into public bodies: TR2/TR4 `scope_version` and TR3 `events[].phase/status/outcome`; R2-C5 TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy free text entered at approval; R2-C6 A tampered `ingestion_runs.waiting` makes TR4 answer 503; R2-C8 Stale prose: `docs/local-review.md:401` says task details show discovery freshness, policy, query/processing context and capture metadata; R2-C9 TR2 `waiting.resumable` is true for a wait that `runnable()` excludes as `runtime_wait_unreadable`; R2-C11 Campaign-discovery task: a wrong-type stored `scope` makes TR2 answer 503 through `CompletionInbox.read_task`; R2-C13 The E30 no-write oracle runs at only 6 of the 10 T1 states; R2-C14 Depth-10,000 JSON decodes in the managed runtime: existing E71 tests fail, and the reads keep nested values that E71 says must be empty or unreadable.
- Decided: R2-C5 is a known issue by the Answerer decision S13-R2-C5 (the approval request ID shows free text).
- Class-check instances that the Implementor found and did not change (listed in implementor/S13-r2fix-report.md): scope.schedule.operator_id is never written; live_discovery_request_too_large reads as unclassified_wait; TR2 publication_ids reads the table in the owner conflict branch; some inspector facts (recorded phases, run status, waiting code, counts, discovery decision, allowance enforcement) show codes that no map covers. These are known limits unless a hunter shows a contract row that fails with a real input.
- Round 3 head: code head ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb. Check record ab2c07e (label S13-r2fix); full serial pytest at ab2c07e: 6307 passed, 0 failed; Node 135 passed.

## Round 3 outcomes (do not re-report)
- Fixed (MAJOR): R3-C1 (T1 and the task_lineage inspector showed coded values as raw text). Method change from the step-back note (implementor/S13-stepback.md): one display schema `TASK_DISPLAY` and one total render function `taskDisplay`; `taskValue` and `JSON.stringify` removed; a Node walk test over every code of every owner set in EN and KO; a schema-against-owner Python test; a static guard. Existing-test lines approved by the owner for it: S13-Q3d (tests/test_tasks.py:917) and S13-Q3e (tests/client/task-coverage.mjs:12).
- Accepted MINOR, now a known issue (no fix): R3-C2 (see reviews/S13-r3/candidates.md).
- Known limit: one run showed a single `KeyError: 'stages'` at the TR4 read that was not reproduced in 5 reruns.
- Round 4 head: code head 2ba4b0059850 (full SHA in git). Check record 2ba4b00 (label S13-r3fix). Full serial pytest at 0f46f25: 6308 passed, 2 failed (both fixed later in aa2436e and 2ba4b00; focused reruns of the affected modules passed: 395, 1030, 1854, 665); Node 137 passed. There is no full run at the final code head.

## Round 4 outcomes (do not re-report)
- Fixed (MAJOR): R4-C1 (TR4 now passes the owner `checked_at` as the request time to `compose_governed`, as the other governed reads do). Narrow fixes: R4-C3 (docs), R4-C7, C8, C9, C10 (S13-new tests). Owner decision S13-Q5: one more narrow review round.
- Known issues (no fix): R4-C2 (the TR4 G27 facts use `task.lineage.*` labels, not `task.fact.*`), R4-C4 (an out-of-range stored timestamp makes TR1 to TR4 answer 503; synthetic input). R4-C5 and R4-C6 were rejected by the votes.
- Round 5 head: code head 7cc96c9efbeb1ce9b158e8fead289be231c24490. Check record 7cc96c9 (label S13-r4fix); full serial pytest at 7cc96c9: 6315 passed, 0 failed; Node 138 passed.
