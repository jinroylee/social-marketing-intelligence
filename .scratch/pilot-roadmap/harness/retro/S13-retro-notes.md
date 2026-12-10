# S13 retro notes (Retrospector, 2026-12-10)

Inputs read: `implementor/S13-plan-notes.md`, `implementor/S13-r1-report.md`, `S13-r1fix-report.md` to `S13-r4fix-report.md`, `implementor/S13-stepback.md`, `reviews/S13-r{1,2,3,4,5}/candidates.md`, `reviews/S13-r{1,2,3,4}/accepted.md`, the round 5 votes, `reviews/S13-decided.md`, `reviews/S13-constraints.md`, `reviews/S13-contract-gaps.md`, `reviews/S13-known-issues.md`, the holdout classifications `~/smi-h2-holdout-reserved/S13/gate-1-classification.md` and `gate-2-classification.md`, `answers/OWNER-2026-12-09-s12-signoff.md` (S13-Q3 to S13-Q5), `answers/S13-g1-ans-decisions.md` (G1), the contract Risk flags, AC4, AC11 and AC12, `harness/harness-v2.1.md` sections 4.2 to 4.5, `tools/tally.py`, the S13 rows of `harness/ledger.jsonl`, the playbooks, the catalog, the backlog and `protected-change-requests.md`. I did not read the holdout test bodies or the S13 tests.

Deltas: `harness/retro/S13-deltas.jsonl` (18 lines: 11 update, 7 add; no retire).

**Precondition for `tools/playbook_merge.py`:** the ledger holds 37 S13 finding rows (S13-R1-C1 to S13-R5-C4) and 10 S13 incident rows. A dry run (`--dry-run`) accepted all 18 lines. Then the merge ran from the repository root: `python3 .scratch/pilot-roadmap/tools/playbook_merge.py .scratch/pilot-roadmap/harness/retro/S13-deltas.jsonl --ticket S13`. Result: 11 updated (IMPLEM-011, IMPLEM-014, IMPLEM-021, IMPLEM-022, IMPLEM-023, GATEEX-013, GATEEX-016, GATEEX-017, HOLDOU-010, VALIDA-004, REVIEW-004) and 7 added (HOLDOU-017, HOLDOU-018, ANSWER-011, VALIDA-006, HUNTER-007 in hunter-L1, HUNTER-006 in hunter-L3, REVIEW-009). No line was rejected. S17-R1-C6 is an older ledger ID (same class as the S13 existing-test pins).

**Playbook cap:** implementor.jsonl and gate-examiner.jsonl hold 20 active lessons, so S13 uses updates only for these roles (fourth ticket in sequence). The adds go to holdout-author (16 to 18 active), answerer (10 to 11), validator (5 to 6), hunter-L1 (6 to 7), hunter-L3 (5 to 6) and review_lead (8 to 9).

**Word limit:** the 7 adds are at most 35 words. The 11 updates are 49 to 90 words, because each update keeps the content of the existing lesson and adds the S13 part (as in S17 and S12). IMPLEM-014 (87 words) and GATEEX-013 (90 words) are the longest; the orchestrator can shorten them at the checkpoint.

## 1. First catch of each accepted MAJOR

Round 1 accepted 7 MINOR findings (all corrected). No BLOCKER was accepted in S13.

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R2-C7 (MAJOR) | implementor | The contract wire table names TR2 `supplementation` with no sub-keys. The read took `status`, which the supplementation owner never writes (`supplementation/__init__.py` writes `state` and `decision`). The client stub used an invented `status: 'not_requested'` (`tests/client/tasks.test.mjs:309`), so the test passed. GATEEX-016 asks for the real producer of hand-installed fixtures, not of each projected key. |
| R2-C10 (MAJOR by tally) | contract | AC4 says "`historical_coverage` holds the stored counts"; S13-G1 says "the read still shows the committed publication". No row names the coverage field, and E44 asserts only `state` and `publication_ids`. The G1 DECISION line said "(a)" (`published`) while its RULE said `recoverable`. |
| R2-C12 (MAJOR by tally) | gate | AC11 says "Every text uses `task.*` catalog keys". E23 and E24 name phases and event codes on the timeline only. No row renders the status, outcome and origin codes at the filter, list and fact sites in KO. Round 1 hunters did not open T1 in KO. |
| R3-C1 (MAJOR, PARTIAL of R2-C12) | process (step-back after round 2) | The R2-C12 instruction named its sites one by one (filter options, list rows, five facts, inspector stages). The r2fix class check found more raw sites, and the decided list kept them as "no map covers" known limits, which was wrong for several. Harness v2.1 4.2 asks for the step-back note after round 2; it came after round 3 and counted 16 raw sites. |
| R4-C1 (MAJOR) | implementor | The S10 rule exists (`src/smi_review/api/AGENTS.md:13`: request time from the owner transaction), and the 3 other `compose_governed` callers pass `request_time`. TR4 did not. The round 3 full run showed a one-off `KeyError: 'stages'`; 5 reruns did not reproduce it, and it was recorded as a known limit. |

Result: 2 of 5 had to be found at the plan gate or in the contract (R2-C10, R2-C12), 2 by the Implementor (R2-C7, R4-C1) and 1 by the process (R3-C1). Hunters and the verify step found every class. The round 4 test-strength findings R4-C9 and R4-C10 (tally MAJOR, ticket MINOR, synthetic) and their round 5 residuals R5-C1 and R5-C3 show that the structural tests of the step-back did not first match their own test plan.

### 1a. What worked

- The plan gate and the gap examination settled 27 gaps (G1 to G27) and 8 owner questions before the implementation. The gap merge made each untestable AC testable (`S13-plan-notes.md`, gap merge table).
- The step-back note closed the display class by construction: one display schema `TASK_DISPLAY`, one total display function, a walk test over every code in EN and KO, a schema-against-owner test and a static guard. After round 3 no raw code was found on real input.
- Each correction had a failing test before the fix commit, a class check and a full serial run. Round 4 ended with 6315 passed and 0 failed at `7cc96c9`.
- The verify step compared the round 3 tests with the step-back test plan and found the two weak layers (R4-C9, R4-C10).
- The Implementor asked QUESTION before each unapproved existing-test edit and made no such edit by itself. The holdout classifier separated holdout defects from product defects in both gates.

### 1b. What failed

- 5 review rounds against the v2.1 maximum of 3 (round 4 by the 4.4 rule after the method change; round 5 by the owner decision S13-Q5).
- The display class took three rounds (R2-C12, R3-C1, R4-C9 and R4-C10) because each correction listed sites.
- The stored-value class C3.7 stays open: 4 findings corrected in round 1 and 7 known issues (R2-C1, R2-C2, R2-C6, R2-C11, R3-C2, R4-C4, R5-C4). Per-field guards did not close it.
- The structural tests of rounds 3 and 4 were weaker than their plan: the walk subtracted the expected text (R4-C9), the owner sets were typed literals (R4-C10), the event fixtures had `outcome` null (R5-C1), and the mutation copy failed in a read-only checkout (R5-C3).

### 1c. Process slips

1. **The step-back after round 2 was skipped.** After round 2 three MAJOR findings were open (R2-C7, R2-C10, R2-C12). Harness v2.1 4.2 asks for the note "when accepted findings are open after round 2". The coordinator sent a site-by-site correction, and round 3 found R3-C1. The note came after round 3, when the series rule applied. This repeats the S12 slip (S12 protected change request 2). (ledger incident STEP-BACK NOTE SKIPPED AFTER ROUND 2, DONE AFTER ROUND 3)
2. **The review lead ran on Codex only in rounds 1 to 3 and hit the OpenAI content notice two times.** Round 1: during the votes, after 3 of 14 votes. Round 2: at the start of the hunt, after the verify step. Each time the Claude fallback lead did the rest. At the round 3 step-back dispatch the Codex quota was below the preflight limit; the classifier denied the `roles.json` edit, and the owner approved the fallback (S13-Q4). Round 4 also needed an owner confirmation (S13-Q4b).
3. **The waiter falsely matched the quota panel text.** `wait_role.sh` reported USAGE LIMIT two times, each within seconds of a dispatch, because it matched "5h limit ... 95% left" in the Codex pane. The coordinator then waited on the result.md files. This is the same class as the S17 exit 7 false positive (third ticket).
4. **Five rounds of owner approvals for existing tests.** The contract Risk flags listed the `git grep -n /tasks -- tests` hits only. The owner then approved S13-Q3, S13-Q3b (route calls in 3 more files, the table count 92 to 93, the route count and route set, 12 assertion lines), S13-Q3c (8 visible-text literals after R2-C12), S13-Q3d (1 literal after R3-C1) and S13-Q3e (a module list that `tests/client/task-coverage.mjs` copies). The coordinator allowed `tests/test_graph_pages.py:1265` alone; the owner decides it at sign-off. Each approval stopped the Implementor.
5. **The holdout author's first pass had 9 defect groups.** Gate 1 gave 108 failures and errors and 0 product defects: 9 HOLDOUT_DEFECT groups (98 cases) and 4 CONTRACT_AMBIGUITY groups (11 cases); 51 tests stopped in fixture setup. The causes were helpers and fixtures that had not run before: a default byte limit above the 10 MiB route bound, a `psycopg.connect` patch still active at the `stack` teardown, bytes compared with text, a wrong TR2 key set, an S12 fixture without a task owner, and `verification_clock.advance`, which does not move database time. Gate 2 gave 7 more holdout defects (a source-call counter that counted the setup worker, and a task-row tamper that expected a change in a separate event row).
6. **A one-off failure was recorded as a known limit.** The round 3 `KeyError: 'stages'` was the database clock lead of R4-C1.
7. **A sed typo in the round 1 merge instruction** gave a baseline SHA that does not resolve; the review lead found it and asked.
8. **Two severity rules.** Harness v2.1 4.3 says "use the lower severity"; `tools/tally.py` uses the most common one. R2-C10 and R2-C12 went to correction as MAJOR by the tally, with the Validator's MINOR (protected change request 8).

### 1d. Classes of the round 2 to round 4 MAJOR findings

| Class | Findings | What the correction needed |
|---|---|---|
| Key mismatch against the owner emitter | R2-C7 | A projection of the keys the owner writes (`state`, `decision`), closed owner sets, and a real-producer test. |
| Raw column against the owner view in one body | R2-C10 | Take `historical_coverage` and `interpretation` from the owner read, as `progress` already did. |
| Per-site translation | R2-C12, R3-C1 (then R4-C9, R4-C10, R5-C1, R5-C3 in the tests) | A method change: one display schema, one total display function, a walk test, a schema-against-writer test. |
| Clock comparison | R4-C1 | Pass the owner `checked_at` as `request_time`, as the S10 rule and the other governed reads do, with a static test over every `compose_governed` call. |

## 2. Lessons touched, by S13 teaching

| S13 teaching | Lessons | Why update and not add |
|---|---|---|
| (1) A projection read a key that the owner never writes, and a test stub used the same invented key (R2-C7) | IMPLEM-022, GATEEX-016, HOLDOU-010 (update) | All three already ask for real producers or independent oracles; they did not name projected keys or stubs. |
| (2) One body mixed a raw column with the owner view of the same object (R2-C10) | IMPLEM-023, HOLDOU-010 (update); answerer add (ANSWER-011) | IMPLEM-023 already asks for one predicate for one state; it now covers fields in one body. The answerer add is new: the G1 option letter and RULE disagreed, and the RULE named no field. |
| (3) A rule for every text was corrected site by site (R2-C12, R3-C1) | IMPLEM-011, VALIDA-004, REVIEW-004, GATEEX-017 (update); holdout-author and hunter-L1 adds (HOLDOU-018, HUNTER-007) | IMPLEM-011, VALIDA-004 and REVIEW-004 already hold the one-boundary method; they now name the display schema and the trigger "a MAJOR that breaks a rule for every item". GATEEX-017 already covers client code maps. No holdout or L1 lesson renders each code in each locale. |
| (4) A database time compared with the process clock (R4-C1); a test clock that does not move database time (holdout gate 1 G13) | IMPLEM-021 (update); holdout-author, hunter-L3 and review_lead adds (HOLDOU-017, HUNTER-006, REVIEW-009) | IMPLEM-021 already reuses existing rules; it now checks each sibling call. No lesson covers clock sources or one-off failures. |
| (5) Existing tests pinned the table count, the route set, visible text and a copied module list (S13-Q3b to Q3e; S17-R1-C6) | IMPLEM-014, GATEEX-013 (update) | Both already git grep counts in docs; they now git grep `tests/` and ask once. |
| (6) Structural tests weaker than their plan (R4-C9, R4-C10, R5-C1, R5-C3) | IMPLEM-022 (update); validator add (VALIDA-006) | IMPLEM-022 already asks for independent oracles and non-empty sets; it now asks for non-null coded fixtures and one mutation per test. No validator lesson covers test-only corrections. |

Other S13 observations, no lesson:
- The stored-value class C3.7 (R1-C1, C3 to C5, R2-C1, C2, C6, C11, R3-C2, R4-C4, R5-C4) is covered by HUNTER-004 and HUNTER-005 (L2), GATEEX-007 and HOLDOU-005; L2 found each one. The catalog row C3.7 gets the S13 membership sentence, and the backlog line for the S17 stored-JSON schema validator gets the citations.
- R2-C5 (free-text request ID) was a product decision; the Answerer kept it as a known issue.
- R4-C5 and R4-C6 were rejected by the votes.
- The holdout fixture defects have no finding IDs, so they go to the backlog (holdout self-check line), not to a playbook delta.

## 3. Promotion proposals

### 3a. Backlog lines (written to `harness/backlog.md`)

13 S13 lines and 21 sub-lines:
- PREFLIGHT-ELIGIBLE, further citation (third ticket) for the S17 waiter exit 7 line: the quota panel false match.
- Further citation (fourth ticket) for the content-notice line: rounds 1 and 2.
- Further citation for the quota preflight and `review-lead --switch` lines: the step-back dispatch hold, S13-Q4 and S13-Q4b.
- PREFLIGHT-ELIGIBLE (S12, S13): the round close refuses the next correction ticket while an accepted MAJOR is open and no step-back note exists.
- PREFLIGHT-ELIGIBLE (S11, S13): contract lint for existing-test pins in the Risk flags (catalog C4.7).
- Further citation (sixth ticket) for the holdout self-check line, with the S13 fixture smoke items.
- Further citation for the S11 flaky-test register: the round 3 `KeyError: 'stages'`.
- Incident once: the baseline SHA typo.
- Tool: a shared display-schema walk helper (catalog C5.6).
- Tool: a shared `ast` reader of writer literals, writable in a read-only checkout.
- Extension of the S17 stored-JSON schema validator idea (C3.7 citations).
- Playbook cap, fourth ticket.
- One header line "S13 known issues" with 21 sub-lines: 18 known issues (R2: 11, R3: 1, R4: 2, R5: 4), the parity-check items S13-PC-F1 and S13-PC-F2, and the round 2 class-check known limits.

### 3b. Catalog rows (written to `harness/edge-case-catalog.md`)

- C3.7 (update): a list or object in each field that a closed-set membership test reads gives null, never `unhashable`; cover the owner loaders that the read reaches. (S13-R1-C3, R1-C4, R1-C5, R2-C1, R2-C6, R2-C11, R4-C4, R5-C4)
- C4.7 (new; S11, S17, S13): git grep `tests/` for each count, route set, code set, visible text and copied module list that the ticket changes; one Risk flags line per hit.
- C5.6 (new; S12-R3-C11, S13-R2-C12, R3-C1, R4-C9, R5-C1): a display that must be total over a schema, with the walk rows.
- C6.7 (new, S13 only): one owner view per body (S13-R2-C10).
- C6.8 (new, S13 only): clock source rows, database time against process time (S13-R4-C1, holdout gate 1 G13).
- C8.6 (new, S13 only): each projected or stubbed key names its owner emitter line (S13-R2-C7).

The S12 proposals that were held (C6.7 request IDs, C2.11 cursors) did not enter the file; if a later ticket confirms them, they take the next free number.

## 4. PROTECTED CHANGE REQUESTS (written to `harness/retro/protected-change-requests.md`, section "S13")

1. Contract Risk flags: list each existing test that pins a value the ticket changes; one owner approval at the plan gate.
2. Guard (`tools/check.py`): decide whether a route-call-only edit of an existing test needs per-line approval (proposal: ROUTE_CALL_CHANGE, one approval per retired route).
3. Sign-off: the 5 AGENTS.md files in the S13 diff and the coordinator-only line `tests/test_graph_pages.py:1265`.
4. `harness-v2.1.md` 4.2: a mechanical step-back trigger after round 2, and at once for a MAJOR that breaks a rule for every item (extends S12 request 2, theme D).
5. Validator template: the display-class method (extends S12 request 3, S17 request 2).
6. `harness-v2.1.md` 4.5: a standing rule for the Claude fallback when the Codex quota is below the preflight limit or the content notice repeats.
7. Lenses L1 (render in each locale) and L3 (clock lead probe).
8. `harness-v2.1.md` 4.3 against `tools/tally.py`: lower severity or most common severity.

## 5. Retro summary

1. S13 closed with known issues after 5 review rounds (round 4 after the method change, round 5 by the owner decision S13-Q5). 35 findings were accepted (R1: 7, R2: 14, R3: 2, R4: 8, R5: 4); 5 were MAJOR by ticket severity and all were corrected. 18 MINOR findings are known issues (R2: 11, R3: 1, R4: 2, R5: 4), plus 2 parity-check items.
2. The main cost was the display class: one AC sentence ("Every text uses `task.*` catalog keys") failed at 16 sites. Two site-by-site corrections did not close it; the step-back method did, and two more rounds then fixed the strength of its tests.
3. 2 of 5 MAJOR findings had to be found at the plan gate or in the contract, 2 by the Implementor and 1 by the process (the step-back skipped after round 2).
4. Process slips: the skipped step-back, two content notices and a quota hold on the Codex review lead, the waiter's false match on the quota panel, five owner approval rounds for existing-test lines that the Risk flags missed, a holdout first pass with 9 defect groups, a one-off failure recorded as a known limit, and a SHA typo.
5. 18 deltas (11 update, 7 add) merged with no rejection; 13 backlog lines with 21 sub-lines; 5 new catalog rows and 1 updated row; 8 protected change requests.
