# S15 retro notes (Retrospector, 2026-12-17)

Inputs read: the S15 rows of `harness/ledger.jsonl` (24 finding rows, 9 incident rows; extract in the scratchpad) and `retro/S15-ledger-counts.md`; `contracts/S15-contract.md` (AC13, AC14, rows E71 to E118); `implementor/S15-plan-notes.md`, `S15-gatefix-report.md`, `S15-r1fix-report.md`, `S15-r2fix-report.md`, `S15-r3fix-report.md`, `S15-r4fix-report.md`, `S15-stepback.md`, the S15 r1 and r1fix summaries; `answers/S15-*.md` and the S15 line of `answers/OWNER-2026-12-09-s12-signoff.md`; `reviews/S15-r1` to `S15-r4` (accepted, candidates, parts of the votes, `verify-r3.md`), `reviews/S15-known-issues.md`, `S15-constraints.md`, `S15-decided.md`, `S15-contract-gaps.md`, the gate cards, `~/smi-h2-holdout-reserved/S15/gate-1-classification.md`; the playbooks, the catalog, the backlog and `protected-change-requests.md`. I did not read the holdout test bodies or the S15 product tests.

Deltas: `harness/retro/S15-deltas.jsonl` (12 lines: 9 update, 3 add; no retire). Playbook cap: implementor.jsonl, gate-examiner.jsonl and holdout-author.jsonl hold 20 active lessons, so S15 uses updates only for these roles (3, 3 and 2 updates). The 3 adds go to review_lead (10 to 11), hunter-L3 (6 to 7) and answerer (11 to 12). The dry run of `tools/playbook_merge.py` accepted all 12 lines; the real merge ran once after it.

## 1. First catch of each accepted MAJOR or BLOCKER

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R1-C1 (BLOCKER by tally; Validator MAJOR) | contract | AC13/AC14 and rows E71, E90, E95 each take one event (a leave, a save, a send). No row puts a leave during a save in flight. Gaps G15 and G20 are single-event cases (`S15-contract-gaps.md`). |
| R1-C2 (MAJOR) | contract | E89 (exact resend) and E90 (save in flight) were each tested alone; no row pairs them (catalog C2.9 feature pairs; GATEEX-015 names flags, not events). |
| R1-C3 (MAJOR; Validator MINOR) | contract (plan gate) | S15-Q2 says "byte bound applied newest first" but no evaluation time. The send counted input bytes and preparation counted them again with answer IDs. The Answerer ruled at round 1 (`S15-r1-ans-decisions.md`). |
| R2-C1 (MAJOR; Validator BLOCKER) | contract | Plan note 9 and AC14 took the draft version of the send receipt as the stored draft. Two server states give one receipt (`S15-stepback.md` section 2). The round 1 fixes added a branch in `sendAccepted`. |
| R2-C2 (MAJOR) | contract | E75 and E86 start with a complete turn, and design point 1 reads AR3 once per answer. No row ends an answer that was in progress at the first read. |
| R2-C3 (MAJOR; escaped; in-scope accepted class) | implementor | The round 1 fix of R1-C1 listed 5 instances, all for the active thread (`S15-r1fix-report.md` C1). A page leave did not reach a thread that was not active. IMPLEM-019 asks for siblings but names no event target. |
| R3-C1 (MAJOR) | implementor | The round 2 checker had no conflict choice in its default budget (`acts` 0) and its `apply` set `chosen` for both actions (`S15-r3/accepted.md`). The step-back note 3.5 listed the choice as open. |
| R4-C1 (MAJOR; PARTIAL of R3-C1) | validator instruction, then implementor | The round 3 trial way compared the box text with the sent text. Equal text hid the load. The round 3 report called this a limit of AC14; the AC14 equal-text rule applies only with no load action (`S15-r4fix-report.md`). The checker gave tabs A and B different texts. |

Result: 4 of 8 had to be found in the contract (R1-C1, R1-C2, R2-C1, R2-C2), 1 at the plan gate (R1-C3), 2 by the Implementor (R2-C3, R3-C1) and 1 by the Validator instruction and the Implementor (R4-C1). The hunters found each of them: R1 L1, L2 and L3 found C1; L1 found C2; L3 found C3; round 2 L3 found C1 and C2 and L1 found C3; round 3 L3 found R3-C1; the round 4 verify step found R4-C1.

### 1a. What worked

- The plan gate (Q1 to Q11) and the gap examination (G1 to G34) settled the context rule, retention, deletion and the send and prepare split before the code. The server side had no MAJOR finding after round 1 (R1-C3 only).
- The step-back note after round 2 changed the method: an observed draft pair, one gate for saves and a committed all-orders checker (`tests/client/composer-check.mjs`; 665,482 states in the default budget). It moved the draft state from 3,536 violating states to 0 on the cases that it modelled.
- Each correction had a failing test commit before the fix commit. The r4fix report shows 5 mutations that the tests catch and an instance table (accepted and duplicate receipts, each order, each first response).
- A round 4 verify step with a focused probe found the equal-text case that the voters of round 3 did not see.
- The round 2 and 3 Validator instructions marked the way as non-binding and gave controls. The round 4 instruction recorded the load as a fact.

### 1b. What failed

- **One file, four rounds.** The draft state in `composer.mjs` failed in R1-C1, R1-C2, R2-C1, R2-C6, R3-C1, R3-C2, R3-C5 and R4-C1. The series rule fired after round 2. The method that it asked for (state model and checker) is a method for the first code, not for the third round.
- **A receipt is not an observation.** AC14 took the draft version of a send receipt as the stored draft. The same receipt comes from two server states.
- **Comparing text to infer an action.** R3-C1 (compare box text with sent text) was fixed by a comparison, and R4-C1 failed for equal text. The action ("load the stored draft") has to be recorded as a fact.
- **A checker that masked the defect.** Default budget `acts` 0, `chosen` set for both actions, and different texts in the two tabs hid R3-C1 and R4-C1. The checker is also a product test: each action and each equality has to be enabled.
- **A limit that was a defect.** The r3fix report named the equal-text case as permitted by AC14. It was not.
- **A sibling by target.** The leave fix reached the active thread only (R2-C3).
- **Stale holdout tests.** Three holdout tests held the old byte-bound value after the R1-C3 decision. The author updated them by hand.
- **No real browser.** The composer and the screen run only with the real client modules and a stub server. The human checklist is not executed (`S15-decided.md`).

### 1c. Process slips and incidents of S15

1. **Codex usage limit or content notice in 3 of 4 rounds.** Round 1: usage limit during the votes (Codex voters C1 to C3, Claude fallback C4 to C6). Round 2: content notice after the verify step and hunts L1, L2 and L4. Round 3: usage limit after the verify step and hunts L1 and L2. The Claude fallback lead finished each round.
2. **Validator brief race, 5.5 hours lost (round 4).** The Validator answered the role brief and stopped; the coordinator waited from 2026-12-16 18:25 to 23:59. The waiter did not see an idle pane with no result file.
3. **Preflight hold for an uncommitted review folder (round 2).** The Validator dispatch was held, 45 minutes lost.
4. The Implementor stopped on a network error in the S15-r1fix correction and resumed after a message (once).
5. Three holdout tests were stale after the R1-C3 decision (the second ticket after S11 and S17 with this incident).
6. `tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support` failed in the r4fix full run (6,595 passed, 1 failed; inspector `unavailable`). It failed on 2026-12-03 with `stale`. It passes alone 15 of 15 times; the cause is not known.
7. The four full runs (r1, r2fix, r3fix, r4fix) took 1:50 to 2:00 each. Holdout gate 1 had 19 failures: PRODUCT DEFECT 1 (G6, expiry skipped on a refused body), HOLDOUT DEFECT 12, CONTRACT GAP 6.

## 2. Lessons touched, by S15 teaching

| S15 teaching | Lessons | Why update and not add |
|---|---|---|
| (1) State model and all-orders checker before the first code; record an action as a fact (R1-C1, R1-C2, R2-C1, R2-C6, R3-C1, R4-C1) | IMPLEM-011 (update), IMPLEM-017 (update), GATEEX-015 (update), HOLDOU-019 (update), hunter-L3 (add HUNTER-007) | The three roles at the cap use updates. IMPLEM-011 already holds the step-back method; it now says when to build the model. |
| (2) A checker and its default budget are tests: enable each action, equal and different texts (R3-C1, R4-C1) | IMPLEM-017, HUNTER-007, REVIEW-011 (add) | IMPLEM-017 is the row-to-assertion lesson; a checker rule is one more assertion. |
| (3) A trial correction that compares values to infer an action (R3-C1, R4-C1) | VALIDA-001 (update) | VALIDA-001 already requires controls and probes. |
| (4) A page-wide event reaches every open object (R2-C3) | IMPLEM-019 (update) | IMPLEM-019 holds the sibling search for one AC clause. |
| (5) View freshness for an object that ends (R2-C2) | GATEEX-012 (update), HOLDOU-019 | S14-R1-C3 started the per-view rule. |
| (6) A bound checked at two steps (R1-C3) and a stale holdout value | GATEEX-018 (update), HOLDOU-013 (update) | The two-check lesson covers a second evaluation time. |
| (7) A stop after a failure signal needs its false-signal causes (R2-C6, R3-C5) | ANSWER-012 (add) | No answerer lesson covers a stopped automatic action. |

No change for hunters L1, L2 and L4: round 1 hunters found each accepted class and R2-C3 came from L1.

## 3. Promotion proposals

### 3a. Catalog rows (classes seen in 2 or more tickets; the orchestrator merges them)

1. **C6.12 (new; view freshness; S14-R1-C3, S15-R2-C2, S15-R2-C7, S15-R3-C4, S15-R3-C6).** For each view that shows data from a read (inline log, inspector, list page, standalone page), one row where the served object changes after the first read (an answer in progress ends, a thread is deleted, a cursor row is removed, a source is withdrawn). Fire focus and the timer. Expected: the view shows the new state with no page load, one extra read for each change and no other poll, an older response never replaces a newer one, and a late refusal of thread A never clears thread B.
2. **C4.8 (new; docs over-claim; S13-R2-C8, S15-R1-C5, S15-R1-C6).** Each docs sentence with an absolute word (every, all, never, bounds, immutable) about a bound or set that the ticket touches gets one row with the counterexample from the code (a count that the limit does not bound; the exception to "immutable") and the corrected sentence. Check ADRs that the ticket's own change makes false.
3. **C5.1 (update).** Add S15-R3-C7 to the origin: the installed answer reason `cost_scope_not_found` had no catalog text (third ticket for the pattern `*_not_found`).
4. **C3.7 (update).** Add S15-R1-C4, S15-R2-C4, S15-R2-C5 and S15-R3-C10 (stored times and `selected_support_ids` in the K1 reads and the removal path); a removal command that reads a damaged time must still remove the prose (R2-C5).
5. Held until a second ticket (one ticket only): the draft state of a client reducer with several event sources (S15-R1-C1, R1-C2, R2-C1, R2-C6, R3-C1, R4-C1); a bound checked at two steps with a growing size (S15-R1-C3).

### 3b. Backlog lines (not tickets; the orchestrator adds them to `harness/backlog.md`)

- S15 retro, tool: a shared checker kit for client reducers (events, lossy network, second tab, `acts` budget on by default, equal and different texts), a mutation self-test per rule and a lint that a client reducer with 8 or more event types has a committed checker test. (S15-R1-C1, S15-R1-C2, S15-R2-C1, S15-R2-C6, S15-R3-C1, S15-R4-C1)
- S15 retro, tool: a client test helper that holds a request and releases it in each order (held CC5, CC2, CR2) against a stateful stub server of AC4 and AC9, so that a new screen test has no ad hoc stub. (S15-R1-C1, S15-R1-C2, S15-R3-C1)
- S15 retro, further citation for the SERIES lint line: the draft-state series ran 4 rounds (R1-C1, R1-C2, R2-C1, R2-C3, R2-C6, R3-C1, R4-C1) although the step-back came after round 2. Add: a step-back with a checker must list the checker budget and each excluded action.
- S15 retro, PREFLIGHT-ELIGIBLE (3 tickets now: S10, S11, S15; extends the S10 round 0 line): the dispatch step commits the new review folder before the Validator dispatch, or fails within a minute with the paths that block it, and the waiter does not start after a HOLD. (S15 VALIDATOR DISPATCH HELD BY PREFLIGHT: THE NEW REVIEW FOLDER WAS UNCOMMITTED, 45 min; S10 round 0 chained dispatch, 25 min each batch; S11 PREFLIGHT HOLD: ROLES.JSON NOT COMMITTED)
- S15 retro, PREFLIGHT-ELIGIBLE (3 tickets: S10, S11, S15; extends the S11 idle-waiter line): `wait_role.sh` reports within 10 minutes when the pane is idle and the result file is missing, also when the role answered the role brief and then stopped. S15 lost 5.5 hours (2026-12-16 18:25 to 23:59); S11 lost about 6 hours. (S15 VALIDATOR ANSWERED THE ROLE BRIEF AND STOPPED; S11 WAITER DID NOT DETECT A TURN THAT ENDED WITHOUT A RESULT; S10 CLAUDE USAGE LIMITS)
- S15 retro, further citation (6 tickets now: S11, S17, S12, S13, S14, S15) for the S17 content-notice PREFLIGHT-ELIGIBLE line: the notice stopped the Codex lead after the verify step and hunts L1, L2 and L4 in round 2. (S15 CODEX CONTENT NOTICE AFTER THE VERIFY STEP AND HUNTS L1, L2 AND L4)
- S15 retro, further citation for the S12 "Quota preflight" extension: the Codex usage limit stopped the lead in S15 rounds 1 (during the votes) and 3 (after hunts L1 and L2). Together with the notice, Codex stopped 3 of 4 rounds. Start the round on the Claude fallback when the preflight shows that the window is below the round estimate. (S15 CODEX USAGE LIMIT DURING THE VOTES; S15 CODEX USAGE LIMIT AFTER THE VERIFY STEP AND HUNTS L1 AND L2)
- S15 retro, further citation (3 tickets now: S11, S17, S15) for the S17 `holdout_check.py --stale` line: three holdout tests held the old byte-bound value after the Answerer rule S15-R1-C3. The check lists each holdout assertion that holds a literal the rule changes. (S15 THREE HOLDOUT TESTS STALE AFTER THE ROUND 1 C3 BYTE-BOUND DECISION; S15-R1-C3)
- S15 retro, tool (extends the S11 flaky-test register): `tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support` failed in two full runs (implementor-20261203140351-27084: `stale`; implementor-20261216161715-12395: `unavailable`) and passes alone. First step: print the withhold reason when the assertion fails; the register sends the traceback to the next hunt as a probe (REVIEW-009). (S15 INTERMITTENT FAILURE OF test_real_modules_show_and_then_remove_revoked_support)
- S15 retro, incident once: the Implementor stopped on a network error (API unreachable) in the r1fix correction and resumed after a message. (S15 IMPLEMENTOR STOPPED ON A NETWORK ERROR)
- S15 retro, playbook cap (6th ticket): implementor.jsonl, gate-examiner.jsonl and holdout-author.jsonl stay at 20 active lessons; S15 used updates only (3, 3, 2). Five updates are above 65 words. Retire, merge or shorten at checkpoint 20.
- S15 known issues (2026-12-16, `reviews/S15-known-issues.md`; all MINOR; candidate follow-up ticket for the composer and the K1 reads):
  - S15 retro, known issue (C3.7 stored value): S15-R2-C4, damaged values in query, publication and evidence rows give 503 on CR2, CR3 and CR4 (partly pre-existing).
  - S15 retro, known issue (C3.7 stored time): S15-R2-C5, a damaged non-null `question_removed_at` lets deletion and expiry keep the question words (introduced by the round 1 correction of R1-C4).
  - S15 retro, known issue (C6.12 view freshness): S15-R2-C7, the rail keeps old rows when the cursor conversation is removed.
  - S15 retro, known issue (draft state): S15-R3-C2, a text put back to the saved text while a CC5 is in flight is not saved; two siblings found by the checker (after a lost CC5 response and after a lost accepted-CC2 response).
  - S15 retro, known issue (draft state, keepalive): S15-R3-C3, a page leave during the "Keep my text" CR2 read is lost.
  - S15 retro, known issue (C6.12): S15-R3-C4 (a CR2 read of a conflict action on a deleted thread does not clear the conflict) and S15-R3-C6 (a late delete refusal of thread A clears thread B and its unsent text).
  - S15 retro, known issue (draft state): S15-R3-C5, a false "another window" head conflict on a quick second send.
  - S15 retro, known issue (C5.1): S15-R3-C7, `cost_scope_not_found` has no catalog text.
  - S15 retro, known issue (receipt state): S15-R3-C8, a duplicate CC2 receipt always has state `accepted` (the Validator voted NOT REAL; tally 2 of 3).
  - S15 retro, known issue (C3.7): S15-R3-C10, a damaged `selected_support_ids` gives 503 on CR2, CR3 and CR4 (pre-existing line).
  - S15 retro, known limits (not findings): a false conflict message after a lost CC5 or CC2 response with no other tab (S15-G18 stops saves on every conflict); tab B empties its draft between the CR2 read of a load and the CC2, so the box keeps the old text with no conflict; no row names the order of a load with a send; the page destroyed by the browser during a CC5 loses the newest text; no real browser run.

### 3c. PROTECTED CHANGE REQUESTS (the orchestrator adds a section "S15" to `harness/retro/protected-change-requests.md`)

1. **PROTECTED CHANGE REQUEST, sign-off pack (S15).** The owner approves or rejects: (a) the 7 PROTECTED_CHANGE diagnostics (the changed AGENTS.md files and the new `src/smi_assistant/conversations` AGENTS.md and CLAUDE.md pair); (b) the existing-test edits that the coordinator decided under the delegation (S15-Q10; the recorder shows 16 TEST_CHANGE and 32 ASSERTION_CHANGE at the final head, 13 test files, two of them use the kept legacy form `/knowledge/search`); (c) the full run at the final code head `0844f71a` (6,595 passed, 1 failed, the intermittent test above); (d) no real browser run of the composer and the screen, so the human checklist stays open.
2. **PROTECTED CHANGE REQUEST, Validator template (extends S14 request 3 and S13 request 5).** A correction instruction never offers a non-binding way that infers a user action from a comparison of two values; it states the action as a fact to record and requires a test with equal values. (S15-R3-C1, S15-R4-C1)
3. **PROTECTED CHANGE REQUEST, lens L3 (extends S13 request 7).** Add the probe: "for a client reducer with a committed checker, run it at its widest budget with each user action enabled and with equal and different texts in two tabs" (HUNTER-007 holds it as a lesson; the lens carries it as a required step). (S15-R3-C1, S15-R4-C1)
4. **PROTECTED CHANGE REQUEST, holdout tests (extends S17 request 1 on stale values).** Each holdout value that an Answerer rule can change comes from one shared constant that cites the contract row; the gate preflight runs `holdout_check.py --stale <old literal>` after each decision. A reducer holdout test must not assert a premise that the contract text does not state (a save after `sendAccepted` with no observation). (S15-R1-C3, S15-R2-C1)
5. **PROTECTED CHANGE REQUEST, `harness-v2.1.md` section 4.2 (extends S13 request 4).** A step-back note that adds a checker names its default budget and each action that the budget leaves out, and the next round brief carries that list as a probe. (S15-R3-C1, S15-R4-C1)
6. **PROTECTED CHANGE REQUEST, `harness-v2.1.md` section 4.5 (further citation for S13 request 6 and S14 request 5).** The standing Claude fallback: in S15 Codex stopped 3 of 4 rounds (usage limit in rounds 1 and 3, content notice in round 2). Each time the coordinator moved on by hand. (S15 incidents CODEX USAGE LIMIT DURING THE VOTES, CODEX CONTENT NOTICE AFTER THE VERIFY STEP AND HUNTS L1, L2 AND L4, CODEX USAGE LIMIT AFTER THE VERIFY STEP AND HUNTS L1 AND L2)

## 4. Retro summary

1. S15 closed with known issues after 4 review rounds plus a gate fix. 24 findings were raised: 23 accepted, 1 rejected (R3-C9). 12 are corrected (BLOCKER 1, MAJOR 7, MINOR 4) and 11 are MINOR known issues.
2. Of 8 MAJOR or BLOCKER findings, 4 had to be found in the contract, 1 at the plan gate, 2 by the Implementor and 1 by the Validator instruction and the Implementor.
3. The main cause: the draft composer needed a state model and a model checker from the first code. The same file failed in four rounds, with three wrong premises (a receipt is an observation, a leave reaches the active thread only, a text comparison tells what the person did).
4. The main process costs: Codex stopped 3 of 4 rounds, the Validator brief race (5.5 hours), the held dispatch (45 minutes) and 4 full runs of about 2 hours.
5. 12 deltas (9 update, 3 add); 2 new catalog rows and 2 updated rows; 11 backlog lines plus 11 known issue lines; 6 protected change requests.
