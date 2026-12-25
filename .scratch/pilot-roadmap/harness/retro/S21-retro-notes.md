# S21 retro notes (closing clerk, 2026-12-25)

Inputs read: `contracts/S21-contract.md` (counts), `implementor/S21-plan-notes.md`, `S21-r1-report.md`, `S21-gf1-report.md`, `S21-r1corr-report.md`; `reviews/S21-contract-gaps.md` (head), `S21-g1-cards.md`, `S21-gate-cards.md`, `S21-constraints.md`, `S21-decided.md`, `S21-drift.md`, `S21-r1-summary.md`, `S21-r1corr-summary.md`; `answers/S21-*`; `reviews/S21-r1` (candidates, claude-votes, validator-vote, accepted, plan-gate); the Node and Python gate classification files and logs in `~/smi-h2-holdout-reserved/S21/`; the `dispatch/S21-*.result.md` files, the times of the dispatch directories of the Implementor, Review and Validator generations in `~/smi-h2/outputs/` and `git log` times; the playbooks, the catalog and the backlog. I did not read holdout test bodies or product code.

Ledger: 29 rows for S21 (20 finding rows, 9 incident rows) appended to `harness/ledger.jsonl` (each line checked with `json.loads`; the file has 747 lines). The 12 round 0 finding rows are: 7 decision rows for the gate (S21-H0-GF1 to GF6 and GF6b) and 5 rows for groups of holdout-test defects (S21-H0-HD1 to HD5). The 8 round 1 rows carry the tally votes and the correction commits. There is no parity row: S21 retires no page (S21-G30), so there was no separate Validator parity check.

Deltas: 12 lines (7 update, 5 add, 0 retire) in `harness/retro/S21-deltas.jsonl`, merged with `tools/playbook_merge.py --ticket S21` (all 12 accepted). The roles implementor, holdout-author and gate-examiner are at the cap of 20 active lessons (7th ticket in a row), so they got updates only. Long lessons now: IMPLEM-017 (169 words), IMPLEM-019 (159), HOLDOU-007 (151), GATEEX-017 (139). Shorten or split them at the next checkpoint.

## 1. What cost time

| Phase | Time (2026-12-24 unless noted) | Note |
|---|---|---|
| Plan | 10:14 to 10:26 (12 min) | 6 questions (Q1 to Q6), Q5 by the coordinator; 172 edge rows, 17 ACs |
| Plan-gate cards and gap exam | 10:26 to 10:36 (10 min) | the Answerer decided 5 cards; the examiner found 32 gaps (G1 to G32) |
| 17 gap cards | 10:36 to 10:38 (2 min) | 16 the recommendation, 1 changed (G15: newest usable) |
| Gap merge | 10:38 to 10:49 (11 min) | the contract has the gap rules |
| Wait | 10:49 to 06:50 on 2026-12-25 (about 20 h) | holdout files 11:23 on 12-24 to 00:46; drift check 00:47 (S20 had to close); refresh ticket 01:33 to 01:39; then 5 h 11 min with no reason in the files |
| Implement | 06:50 to 12:19 (5 h 29 min, 3 dispatches) | 6 min (QUESTION D2, D3), 3 h 11 min (QUESTION D4, D5), 2 h 9 min; one full run at code head 5e7433cf: 8,108 passed, 7 failed (the 7 known Python 3.14.9 failures), 7,226 s; Node 762 of 762 |
| Gate 1 | Node 12:21 (106 of 160 failed); Python 12:32 (10 min 58 s: 26 failed, 245 errors); classification until 13:36 | 105 Node holdout defects and 1 product defect; Python groups A (34) and B (12): all holdout defects |
| Gate fix 1 | 13:36 to 14:17 (41 min) | GF2, GF3, GF6; GF6b decided at 14:20 |
| Gate 3 | Node 14:20 (166 tests, 1 failure: the panel attribute test, GF6b); Python 14:33 (13 min 19 s, 630 passed, 86 connection errors, 0 failures) | |
| Round 1 | review 14:38 to 15:15 (37 min, Codex Sol lead); Validator vote 15:16 to 15:22 (6 min); tally and Answerer cards 15:24; accepted and correction ticket 15:25 | 8 candidates |
| Correction | 15:25 to 16:13 (48 min) | failing tests first for each finding (9 test commits), then the fixes |
| Focused check | 16:15 to 16:21 (5 min) | NO FINDINGS |

About 30 h 7 min elapsed from the plan ticket to the focused check, 9 h 31 min from the implement dispatch. The costs: the wait before the implement ticket (about 20 h, the S20 dependency included), the implement ticket (5 h 29 min with two QUESTION round trips), the gates and gate fix (2 h 14 min from 12:19 to 14:33), and the review with its correction (about 1 h 40 min).

## 2. What the reviewers found

Round 1 (Codex Sol lead, no content notice, 4 hunts L1 to L4, 8 candidates: 7 proposed MINOR and C2 proposed BLOCKER): C1, C5, C6, C7 and C8 had REAL and MINOR from both Claude voters and the Validator. C4 had 2 REAL and 1 NOT REAL (the Validator: synthetic only) and the tally accepted it. C2 and C3 had 2 REAL and 1 PRODUCT DECISION; the Answerer decided both with option a. No BLOCKER and no MAJOR was confirmed: both Claude voters rated C2 BLOCKER for a missing printed table with a correct product, the Validator rated it PRODUCT DECISION and MINOR, and the Answerer decided MINOR (the severity rule: a BLOCKER for a missing report needs the Validator and the Answerer). Two findings are checker gaps (C1 the event `ended` with reason `unavailable` that S21-GF2 added; C2 the output form of AC16), one is the clock boundary of the history frontier (C3, a known limit), two are hostile input (C4 a registered series that writes and returns a refused point; C5 an unknown status that still draws a number) and three are doc-drift (C6 a docs sentence that omits the 400 exception, C7 a point shape that the validator refuses, C8 the client instructions that omit the GF6b exception). The Validator correction instructions gave one root fix for each; the correction began with failing tests for each finding (9 test commits for 8 findings). The focused check of the correction had no findings.

| Finding | First catch | Why it was not earlier |
|---|---|---|
| R1-C1 (checker lacks `ended unavailable`) | hunters L1 and L3, round 1 | The gate decision S21-GF2 named four reasons; the checker was written before it and the committed alphabet had three. No gate step compares the checker alphabet with the event list. |
| R1-C2 (offered controls per state) | L3, round 1 | AC16 asks for the controls offered per reached state; the checker counted one total per control and nobody read the printed output against the AC line. |
| R1-C8 (client AGENTS.md omits the second exception) | L4, round 1 | GF6 fixed the AGENTS.md for `data-value`; GF6b allowed `data-monitoring-panel` 20 minutes later and no step listed the statements of the rule. |
| R1-C6, C7 (docs sentences) | L3 and L4, round 1 | The new docs state absolute results (a failed read removes nothing; a callback returns a point); no row compared them with the 400 path and with the real validator. |

Gate results: Node gate 1 had 106 failures: 105 holdout defects (67 with guessed event names or fields, 23 with marker position, style or cell reading, 15 with fixtures and checks) and 1 product defect (the `data-` attribute rule, GF6). Python had 46 failures after the classification (group A 34 in 8 groups, group B 12): all holdout defects, 0 product defects. Sum: 151 holdout defects of 152 failures (99 percent), 1 product defect, and 5 contract gaps that the coordinator decided (GF1 to GF5, with 2 of the 7 decisions changing code). Environment: 245 errors in Python gate 1 and 86 in gate 3 from lost database connections.

## 3. What worked

- The holdout gate classification ran as parallel groups (Node, A, B), each with a fix list and a count per class. The 151 holdout defects did not delay the product: the one product defect and the five contract gaps were on one list at 12:55.
- The holdout hash base was set at implement time (the S20 backlog line), and the review of S21 used the coord head after the merge of the writer 1 branch and the S30 partial merge.
- The plan gate and the gap exam settled 5 + 17 questions before code (all the recommendation but one). Round 1 had no confirmed BLOCKER or MAJOR, and all 8 findings were corrected.
- The Codex Sol lead ran round 1 without a content notice or a usage limit in 37 minutes (plan gate, 4 hunts, merge and 16 votes).
- The drift check at 00:47 found 12 rows between the contract and the final S20 code, and the refresh ticket (6 min) fixed them before the implement ticket; only the table count (S26) and the settings of the pinned revision came back as QUESTIONs.
- The correction began with failing tests for each finding, and the correction instruction named the layer for each finding (VALIDA-001). The focused check found nothing.
- The model checker of the history reducer (146,654 states, depth 9, no violation) exhausted before and after the gate fix and the correction,, and each rule has a named mutation that it finds.

## 4. What failed

- **The holdout gates had 151 holdout defects in 152 failures** (5th ticket after S16, S18, S20, S26). The causes: 67 of 105 Node defects came from event names and fields that the installed reducer does not have (HOLDOU-007 said "take each name from the installed code"); 23 read the corner of a shape as the marker position or colours as attributes; the metadata fixtures were envelopes that `api.mjs` refuses as a bad answer.
- **The contract and the holdout were written against the S20 code before the S20 corrections.** The drift check listed 12 rows; the implement ticket still returned QUESTION for the settings of the pinned revision and for the table count after S26.
- **A second QUESTION at the first full run.** Two existing tests (route count, heading list) were missed by the plan and the refresh (D4); the E47 target length needed a decision (D5). The existing-test entries grew from 6 to 11. Catalog C4.7 (existing-test pins) is now a 4th-ticket class.
- **A decision rule had two shared exceptions.** GF6 allowed `data-value`; the panel also carries the S20 marker `data-monitoring-panel` (GF6b), and the client AGENTS.md named only the first until C8. The rule and its statements were not listed together.
- **The checker did not follow the interface decision.** GF2 named four lease-end reasons; the checker had three (C1), and the AC16 output form was not read against the printed output (C2).
- **Lost database connections** in both Python gate runs (245 and 86 errors); the full run of the Implementor had none.
- **The two-writer merge of S30 into coord had 2 textual conflicts** (the static list in `http.py` and the route union in `tests/test_decisions_commands.py`).
- **The first accepted list paraphrased the Answerer rules**; the preflight demands them word for word (a second commit).
- **A wait of 5 h 11 min** before the implement ticket with no reason in the files.

## 5. Incidents

1. Holdout gates: 151 of 152 failures were holdout defects (S21 incident row 1).
2. Lost database connections in the Python gates (row 2).
3. The contract was written against the S20 code before its corrections: 12 drift rows and a refresh ticket (row 3).
4. The implement ticket returned QUESTION twice; the first full run found two existing-test pins the plan missed (row 4).
5. The two-writer merge of S30 into coord had two textual conflicts (row 5; the coordinator brief and the merge commit message).
6. The accepted list had to quote every Answerer rule word for word (row 6; the coordinator brief and the commits; the failed check is not in a file).
7. The recorder range of the correction had 26 findings from S26 and S30 commits (row 7).
8. The implement ticket waited 5 h 11 min after the refresh (row 8).
9. Node 839 of 840 in the correction: the flaky S14 test (row 9; already a backlog line).

## 6. Lessons added (12 deltas)

| Role | Op | ID | Short form | Evidence |
|---|---|---|---|---|
| implementor | update | IMPLEM-019 | For a contract rule over a class of names (attribute prefix), list each name the code emits, including shared names and host markers; QUESTION when they disagree; update every statement of the rule together. | S21-H0-GF6, GF6b, S21-R1-C8 |
| implementor | update | IMPLEM-017 | Each reason of each event that an interface decision names is in the checker alphabet with one named mutation; print each AC output in the stated form. | S21-R1-C1, C2 |
| holdout-author | update | HOLDOU-007 | Calibrate the adapter on the installed reducer; marker at the centre of the shape; colours from the stylesheet; whole metadata envelopes. | S21-H0-HD1, HD2, HD3 |
| gate-examiner | update | GATEEX-017 | The contract lists each reducer event with its fields and an unknown-event row; a naming rule over a class states each shared exception (git grep). | S21-H0-GF2, GF3, GF6, GF6b |
| review_lead | update | REVIEW-013 | Copy each Answerer RULE word for word into accepted.md. | S21-R1-C2, C3 |
| validator | update | VALIDA-008 | A missing printed report with a correct product is PRODUCT DECISION and MINOR, never BLOCKER. | S21-R1-C2 |
| hunter-L3 | update | HUNTER-007 | List each event and reason of the interface, run the checker against a reducer that ignores one, compare the printed output with the AC. | S21-R1-C1, C2 |
| hunter-L3 | add | HUNTER-011 | Do not propose BLOCKER for a missing report with a correct product; quote the AC sentence. | S21-R1-C2 |
| hunter-L2 | add | HUNTER-008 | Register a callback that writes and returns each kind of refused value; compare the stored rows. | S21-R1-C4 |
| hunter-L1 | add | HUNTER-010 | For each comparison of two times of one clock, probe equal values and one microsecond apart. | S21-R1-C3 |
| hunter-L4 | add | HUNTER-007 | Call the real validator with a value that follows the docs literally; compare an AGENTS.md rule with the code that emits the exceptions. | S21-R1-C7, C8 |
| answerer | add | ANSWER-016 | A decision that fixes an output form or accepts a known limit is one stand-alone RULE sentence naming the form, the test and each place that states it. | S21-R1-C2, C3 |

No lesson was added for the review lead beyond REVIEW-013 and none for hunter L1 beyond the clock lesson: the lead had no failure.

## 7. Promotion proposals

### (a) Catalog rows (classes in 2 or more tickets; applied in `edge-case-catalog.md`)

- C5.2: a client that draws a quantity gives a row with an unknown status no number, no marker and the unreadable text in each place that the number shows (S21-R1-C5; S10).
- C6.8: a rule that compares two times of one trusted clock gets rows at equal values and one microsecond apart; the contract says which side covers the equal value, a test fixes it, the docs state the limit (S21-R1-C3; S13).
- C4.8: a docs sentence about a failure result or a returned shape is checked against each exception in the code and against the real validator (S21-R1-C6, C7; S13, S15, S16).
- C6.13: the checker alphabet holds each reason of each event that an interface decision names; an AC output is written in the stated form (S21-R1-C1, C2; S15, S16, S18, S20, S26).
- C8.5: a decision that adds an exception to a rule over names lists each statement of the rule and each holdout test that checks it (S21-H0-GF6, GF6b, S21-R1-C8; S17, S20, S26).
- Hold (S21 only; merge after a second ticket): C3 row "a registered callback that writes and then returns a refused value leaves no write" (S21-R1-C4).
- Not promoted again: the contract names win over product names (S26 hold row); the `data-` attribute rule is the second instance of that class, as a rule over a class of names. The coordinator may merge it into the C5 hold row of S26 at the next close.

### (b) Backlog lines

Ten lines are in `harness/backlog.md`: the two-writer merge rule, the holdout smoke gate citation (5th ticket), the drift check for a ticket that depends on a ticket in review, the existing-test pins (4th ticket), the recorder base, the accepted-list quoting, the severity rule for a missing report, the lost database connections, the 5 h 11 min wait, and the S21 close line.

### (c) Preflight proposals

- Generate the "Answerer rules" section of `accepted.md` from the decision file (backlog line 6). Use the merge base of the ticket paths as the recorder base (backlog line 5).

## 8. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. Further citation for S16 request 6, S18 request 4, S20 request 1 and S26 request 1: the holdout smoke gate. S21 had 151 of 152 gate failures in holdout files. Add to the smoke check: run each adapter once against the real reducer with one event of every type that the contract names, and run each position or style helper on one real DOM node.
2. Second-writer ticket template (`tools/second_writer.py`, `render.py --writer2`): the start line merges coord and does not fast-forward (S26 request 2); registration lists that two writers edit (`http.py` static list, `tests/test_decisions_commands.py` route union) are one entry per line.
3. Ticket template for a ticket that depends on a ticket in review: a step "drift check against the final head" before the implement ticket, with the reason count and the table count as rows.
4. Preflight or `tools/answerer_ticket.py`: copy the RULE lines of the Answerer decision file into `accepted.md`.

## 9. Retro summary

1. 20 finding rows: round 0 has 12 (5 contract gaps decided by the coordinator, 2 rows for the one product defect, 5 groups of holdout-test defects), round 1 has 8 candidates (all accepted, all MINOR after the decisions).
2. Accepted: MAJOR 0, MINOR 8. Corrected 8, known issues 0, rejected 0.
3. Main causes: a holdout with defects in 99 percent of its failures (guessed event names, marker position), a contract written before the correction of its dependency, a data-attribute rule with two shared exceptions, and a checker that did not follow the interface decision.
4. Main costs: the wait of about 20 h before the implement ticket, implement 5 h 29 min with two QUESTION round trips, the gates with one fix ticket (2 h 14 min), the correction 48 min.
5. 12 deltas (7 update, 5 add); 10 backlog lines; 5 catalog rows changed; 4 protected change requests.
