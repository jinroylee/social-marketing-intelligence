# S22 retro notes (closing clerk, 2026-12-26)

Inputs read: `contracts/S22-contract.md` (counts), `implementor/S22-plan-notes.md`, `S22-r1-report.md`, `S22-r1corr-report.md` (heads); `reviews/S22-contract-gaps.md`, `S22-drift.md`, `S22-decided.md`, `S22-constraints.md`, `S22-r1-summary.md`, `S22-r1corr-summary.md`; `answers/S22-*`; `reviews/S22-r1` (plan-gate, candidates, claude-votes, validator-vote, accepted), `reviews/S22-r1check/validator-vote.md`; the `dispatch/S22-*.result.md` files and `git log` times; the playbooks, the catalog and the backlog. I did not open the holdout folder: the gate counts and classes come from the closing facts of the coordinator and from the decided list and constraints. I did not read holdout test bodies or product code.

Ledger: 22 rows for S22 (16 finding rows, 6 incident rows) appended to `harness/ledger.jsonl` (each line checked with `json.loads`; the earlier lines are unchanged). Counts of round 1 come from `python3 tools/tally.py reviews/S22-r1` (C1, C2, C4 ACCEPT with 3 REAL; C3 ANSWERER with 2 REAL and 1 PRODUCT DECISION). The 7 round 0 rows are: 3 decision or defect rows for the gate (S22-H0-GF1 and GF2 for 2 contract gaps decided by the coordinator, S22-H0-GF3 for the 1 product defect; GF4 is the second half of the GF3 decision) and 4 rows for groups of holdout-test defects (S22-H0-HD1 to HD4). The 5 round 1 rows are C1 to C4 and D2 (the IC1 503 question of the Validator vote, decided as S22-R1D2). The 4 rows of the focused check are S22-R1-V1 to V4 (round "check", known issues). There is no parity row: S22 had no separate parity check.

Deltas: 8 lines (4 update, 4 add, 0 retire) in `harness/retro/S22-deltas.jsonl`, merged with `tools/playbook_merge.py --ticket S22` (all 8 accepted). The roles implementor, holdout-author and gate-examiner are at the cap of 20 active lessons (as in S26 and S21), so they got updates only. Long lessons now: IMPLEM-015 (181 words), HOLDOU-007 (182), IMPLEM-023 (108), GATEEX-016 (102). Shorten or split them at the next checkpoint; the template limit is 35 words.

## 1. What cost time

| Phase | Time (2026-12-24 unless noted) | Note |
|---|---|---|
| Plan | 12:28 to 12:42 (14 min) | 2 questions: S22-Q1 (Answerer card, A) and S22-Q2 (coordinator) |
| Gap exam, 7 Answerer cards, gap merge | 12:42 to 12:59 (17 min) | 17 gaps (G1 to G17) and the list of ACs that could not be tested as written; 7 cards (G3, G4, G6, G8, G13, G14, G15), all the recommended option |
| Drift check | decisions at 02:23 on 2026-12-25 | 17 drift rows (D01 to D17) against the S20 head |
| Wait | 02:23 to 19:00 | the contract waited for the install of S21 and S26 (trust entry 18:42); the files give no other reason |
| Contract refresh | 19:00 to 19:08 | refreshed against S18 to S21, S26 and S30; decisions D2, D3 at 19:13 to 19:20 |
| Implement | 19:20 to 03:28 (8 h 8 min) | QUESTION S22-r1-Q1 at about 23:22 (an existing S21 test), a held continuation ticket (about 2 h), QUESTION S22-r1c-Q1 (merge of coord), decision S22-D5 at 02:49; one full serial run of 6,316.52 s |
| Holdout gates | 03:30 to 04:42 | Node 184 tests, 126 failures; Python 1,113 tests, 75 failures (gate 15 min, classifiers 50 min); all failures but one holdout defects |
| Gate fix 1 | 04:42 to 04:58 (16 min) | QUESTION S22-gf1-Q1 (a file that the other writer's ticket names), decision S22-GF4, continuation S22-gf1b; gate 2 clean |
| Round 1 | review ticket 05:05, validate ticket 06:36 (1 h 31 min, Codex Sol lead); votes to 06:51 | 4 candidates and one Validator question |
| Correction | 06:51 to 07:16 (25 min) | 5 failing-test commits, then 5 fix commits; 47 new test cases |
| Focused check | 07:21 to 07:35 (14 min) | 4 new MINOR findings |

About 43 h 7 min elapsed from the plan ticket to the focused check, 12 h 15 min from the implement ticket. The costs: the wait before the refresh (16 h 37 min after the drift decisions), the implement ticket (8 h 8 min), and the gates with the classification (1 h 12 min).

## 2. What the reviewers found

Round 1 (Codex Sol lead, no content notice, 4 hunts L1 to L4, 4 candidates, all proposed MINOR): C1, C2 and C4 had REAL and MINOR from both Claude voters and the Validator; C3 had REAL and MINOR from both Claude voters and PRODUCT DECISION from the Validator (8 Claude votes and 4 Validator votes). No BLOCKER and no MAJOR. The Validator added the IC1 503 question D2 outside the candidates. C1 (finite or infinite stored times that the driver cannot decode) and C2 (a structured policy reference that is unhashable) are hostile-input defects of the new damage paths; C3 is a grouping rule (loss beside damage in one alert); C4 is a documentation over-claim. The Validator correction instructions and the decisions S22-R1D1 and S22-R1D2 bound the correction, and the correction found 7 KB time columns, 8 places for the policy reference (1 needed a fix).

The focused check found 4 new MINOR findings (V1 to V4), all remainders of the round 1 classes with a damaged stored value that no product path writes: a wrong-typed KB policy value (the lax and the strict policy reader disagree), an uncastable policy of a promoted copy (a SQL cast in the dependency reconcile), a session zone that is not UTC (the same class as the S30 known issue 1), and two damaged forms that still count as loss (a topic query that is not text, a JSON null body). They stay known issues.

Gate result: Node gate 1 had 126 failures out of 184 tests, all holdout defects (the adapter call shape; the display group had 20). Python gate 1 had 75 failures out of 1,113 tests: 74 holdout defects (fixed-day fixtures against the real clock, helper request-ID reuse, wrong key names) and 1 product defect, AC4 / S22-G8: the lost support of one knowledge member was not found when the stored policy of another member was damaged. Two contract gaps were decided (GF1 older read answer, GF2 reply over 1 MiB). Gate 2 was clean (Node 229 of 229, Python 1,113 of 1,113). Sum: 200 holdout defects of 201 failing tests (99.5 percent).

Step that had to find each MAJOR-class event first (no accepted MAJOR or BLOCKER in review; the gate product defect is treated as a MAJOR-class finding found by the gate):

| Finding | Step that had to find it | First catch and why not earlier |
|---|---|---|
| S22-H0-GF3 (AC4, lost KB member beside a damaged one) | contract (edge rows) | Found by the holdout gate (the hidden AC4 test). The gap exam G8 and the decision S22-G8 gave the rule (lost support wins over damage) and E139 covered a lost recent dependency beside KB damage; no row named two members of one KB result. The review lead's plan gate (PG1) named the same missing rows only after the fix. |
| S22-R1-C1, C2 (503 for a damaged stored value) | contract (edge rows) and hunter | Found by hunters L1 and L2 in round 1. The catalog row C3.7 names the two offset values and "list and object in each field", but the plan did not map them to the new damage paths (psycopg.DataError at the savepoints; the unhashable policy reference). |
| S22-R1-C3 (loss beside damage in one alert) | contract | Found by L3; the rule was a product decision (S22-R1D1): AC4 spoke of the alert's aggregate values, not of a readable loss beside damage in one alert. |
| S22-R1-C4 (screen state documentation) | hunter L4 | The doc sentences said "screen state" for the reducer state; C4.8 covers absolute words, but no row asked what the screen memory holds after an open read. |
| S22-R1-V1 to V4 (known issues) | hunter | Remainders found only by the focused check: the hunts probed the session zone UTC and one time per column, the lax policy reader against the strict one was not compared, and the SQL cast of the policy was not probed. |

## 3. What worked

- The plan gate and gap exam settled 17 gaps and 8 Answerer cards before code; the 7 gap cards and the plan card all took the recommended option. Round 1 had no BLOCKER and no MAJOR.
- The holdout gate found the one product defect (AC4) before review; the second writer asked a QUESTION before it touched a file that the other writer's ticket named (S22-gf1-Q1), and the decision S22-GF4 limited the change to new lines.
- The contract refresh and the drift check (17 rows D01 to D17) found counts that had moved under S20, S21, S26 and S30 (53 M1 reasons, the route count 16 to 22, the new existing-test entries 18 to 22) before the implement ticket.
- The correction began with failing tests for each finding (5 test commits before the 5 fix commits); the revert check of the Validator showed that each new test fails without its fix (27 of 27, 12 of 12, 4 of 4, 3 of 3, 1 of 1).
- Codex Sol led round 1 without a content notice or a usage limit.
- The writer kept the S22 branch single-ticket (S22-D5), so the guard of the recorder showed only S22 entries (92 and 93 diagnostics, all in the 16 contract-table test files and 5 AGENTS.md files).

## 4. What failed

- **The holdout gates had 200 holdout defects in 201 failures** (6th ticket after S16, S18, S20, S26, S21). The causes: an adapter call shape that the installed client does not have (126 Node tests), fixed-day fixtures, helper request-ID reuse and wrong key names (74 Python tests). HOLDOU-007 had said "take each name from the contract or the installed code" and "give the host the clock of the world".
- **A combined result and the rule "loss wins over damage".** S22-G8 was decided for a lost recent dependency beside a damaged KB value; the same rule had to be decided again for two members of one KB result (GF3), two captures of one alert (R1D1) and two damaged forms that count as loss (V4). Each time the rows were written for the pair that the card named.
- **The damage paths used two readers.** The lax `policy_from_json` and the strict `readable_policy` disagreed (V1), the new `except` lists caught the wrong error class (C1, V2) and the session zone was never set (V3).
- **The second writer stayed busy with a background run while a QUESTION was open.** The continuation ticket was held about 2 h; the answer passed to a busy writer was not read and the writer made the approved edit from a ghost suggestion in its prompt line.
- **Second start problem of the second writer** (S26 and S22): `git merge --ff-only` failed because coord and the writer branch had diverged.
- **Lost database connections.** The full run of writer 2 had 5 failures and 51 errors (Docker port forwarder); it was not repeated after the gate fix and the correction.
- **A wait of 16 h 37 min** between the drift decisions and the contract refresh, which the files explain only through the S21 and S26 install.

## 5. Incidents

1. Holdout gates: 200 of 201 failures were holdout defects (S22 incident row 1).
2. The continuation ticket was held about 2 h by a background full run; the answer was not read (row 2).
3. The second writer stopped at the start line with QUESTION S22-r1c-Q1 (row 3); second ticket with this incident (S26 S26-GF2CONT).
4. The py-A classifier was denied editing the holdout folder by the permission classifier; the coordinator applied its copies (row 4).
5. The Python gate took 15 min and the classifiers 50 min (row 5).
6. Full run of the writer: 5 failures and 51 errors from lost database connections (row 6); third ticket with lost connections (S26, S21, S22).

Rows 2 and 4 have one source each (the coordinator brief and the dispatch files); the hold time of row 2 is the coordinator's count and no file names the end of the hold.

## 6. Lessons added (8 deltas)

| Role | Op | ID | Short form | Evidence |
|---|---|---|---|---|
| implementor | update | IMPLEM-023 | Decide lost versus damaged per member of a result; lost support wins; one damaged member never makes the whole result DAMAGED. | S22-H0-GF3, S22-R1-C3, S22-R1-V4 |
| implementor | update | IMPLEM-015 | One predicate decides damage for the read and the command with the strict type rules; catch the driver decode error alone; test a wrong-typed policy value and a non-UTC session zone. | S22-R1-C1, S22-R1-V1, S22-R1-V3 |
| holdout-author | update | HOLDOU-007 | Fixture dates from the clock of the world; a new request ID per helper call; read the adapter call shape from the installed client. | S22-H0-HD1 to HD4 |
| gate-examiner | update | GATEEX-016 | An AC that fixes rules but not the adapter call shape: report the shape as a contract gap. | S22-H0-HD1, S22-H0-GF1 |
| validator | add | VALIDA-010 | Name the strict reader of each field in a damaged-value instruction and require the lax path to agree (wrong types, times near the limits, non-UTC zone). | S22-R1-C1, S22-R1-V1, S22-R1-V3 |
| hunter-L2 | add | HUNTER-009 | Repeat each stored-time and policy probe with session zones America/New_York and Asia/Seoul and wrong-typed expires_at and revoked. | S22-R1-V1, V2, V3 |
| hunter-L4 | add | HUNTER-008 | A docs sentence about what a screen keeps names the object it covers; read the object after an open read. | S22-R1-C4 |
| answerer | add | ANSWER-017 | A decision "lost support wins over damage" lists in the RULE each dependency kind it covers. | S22-H0-GF3, S22-R1-C3 |

No lesson was added for the review lead, hunter L1 and hunter L3: the L1 and L3 finds repeat HUNTER-004 and IMPLEM-015, and the lead had no failure. The incidents of the second writer, the permission denial and the held ticket are coordinator and tool lessons (the backlog), not role lessons: no ledger finding ID carries them.

## 7. Promotion proposals

### (a) Catalog rows (classes in 2 or more tickets; applied in `edge-case-catalog.md`)

- C3.7: a damage path catches the driver decode error alone (a lost connection stays 503); a wrong-typed policy value is damage for every reader (one predicate for the read and the command), the SQL casts of a policy field too; each time row runs once with a session zone that is not UTC (S22-R1-C1, V1, V2, V3; S30 known issue 1). Class tickets now S02, S10, S13, S19, S20, S26, S22, S30.
- C4.8: a docs sentence about what a screen keeps in memory names the object it covers (S22-R1-C4; S13, S15, S16, S21). Class tickets now S13, S15, S16, S21, S22.
- Hold (S22 only; merge after a second ticket): a row "a decision that ranks one fact over another has one edge row for each pair of dependencies it covers" (S22-H0-GF3, S22-R1-C3, S22-R1-V4; the backlog line and ANSWER-017 carry it).

### (b) Backlog lines

Ten lines are in `harness/backlog.md`: the start line of the second writer (preflight proposal), the writer busy while a QUESTION is open, the permission denial of the classifier, the smoke gate citation, lost database connections (preflight proposal), the drift check after the last install, the pair rows of a decision that ranks facts, the non-UTC session zone in the shared fixture, the known issues, and the close line.

### (c) Preflight proposals

- The start line of the second writer: the ticket says if the branch merges coord, and the preflight checks the divergence before it dispatches (2 tickets: S26 incident SECOND WRITER FLOW and S22 incident THE SECOND WRITER STOPPED AT THE START LINE).
- A run with the signature `server closed the connection unexpectedly` at port 6543 is rerun by file before it counts, and writer 2 gets its own database (3 tickets: S26, S21, S22).

## 8. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. Further citation for S16 request 6, S18 request 4, S20 request 1 and the S26 and S21 lines: the holdout smoke gate. S22 had 200 of 201 gate failures in holdout files. Add to the smoke check: run each helper twice with the arguments of its callers (request IDs), run each date fixture against the clock of the world, and calibrate the adapter call shape on the installed client.
2. Second-writer ticket template (`tools/second_writer.py` and `render.py --writer2`): the start line merges coord or states that the branch stays single-ticket (S22-D5); the writer starts no long background run while a QUESTION is open.

## 9. Retro summary

1. 16 finding rows: round 0 has 7 (2 contract gaps decided by the coordinator, 1 product defect, 4 groups of holdout-test defects), round 1 has 5 (4 candidates and the IC1 question, all MINOR, all corrected), the focused check has 4 (MINOR, known issues).
2. Accepted: MAJOR 0, MINOR 9 (5 corrected, 4 known issues); the gate product defect counts as a MAJOR-class event. Rejected 0.
3. Main causes: a holdout with defects in 99.5 percent of its failing tests, a rule that ranks loss over damage and was written for one pair of dependencies, and damage paths with two readers and a UTC-only probe.
4. Main costs: the 16 h 37 min wait before the contract refresh, the implement ticket 8 h 8 min (a 2 h hold), the gates with their classification 1 h 12 min.
5. 8 deltas (4 update, 4 add); 10 backlog lines; 2 catalog rows changed; 2 protected change requests.
