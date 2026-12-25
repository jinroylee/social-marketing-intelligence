# S26 retro notes (closing clerk, 2026-12-25)

Inputs read: `contracts/S26-contract.md` (counts), `implementor/S26-plan-notes.md`, `S26-r1-report.md`, `S26-gf1-report.md`, `S26-gf2-report.md`, `S26-r1corr-report.md`; `reviews/S26-contract-gaps.md` (head), `S26-g1-cards.md`, `S26-gf1-cards.md`, `S26-constraints.md`, `S26-decided.md`, `S26-r1-summary.md`, `S26-r1corr-summary.md`; `answers/S26-*`; `reviews/S26-r1` (candidates, claude-votes, validator-vote, accepted, plan-gate); the Node and Python gate classification files and logs in `~/smi-h2-holdout-reserved/S26/`; the `dispatch/S26-*.result.md` files, the Validator result of `S26-r1-check` (in `~/smi-h2/outputs/validator/`) and `git log` times; the playbooks, the catalog and the backlog. I did not read holdout test bodies or product code.

Ledger: 29 rows for S26 (21 finding rows, 8 incident rows) appended to `harness/ledger.jsonl` (each line checked with `json.loads`). Counts of round 1 come from `python3 tools/tally.py reviews/S26-r1`. The 14 round 0 rows are: 9 decision rows for the gate (S26-H0-GF1 to GF7; GF5 has the parts a to c) and 5 rows for groups of holdout-test defects (S26-H0-HD1 to HD5). The 7 round 1 rows carry the tally votes and the correction commits. There is no parity row: S26 had no separate Validator parity check (see section 3).

Deltas: 10 lines (7 update, 3 add, 0 retire) in `harness/retro/S26-deltas.jsonl`, merged with `tools/playbook_merge.py --ticket S26` (all 10 accepted). The roles implementor, holdout-author and gate-examiner are at the cap of 20 active lessons (6th ticket in a row), so they got updates only. Long lessons now: IMPLEM-015 (about 140 words), IMPLEM-017 (127), HOLDOU-019 (131), GATEEX-018 (137), IMPLEM-019 (about 105), HOLDOU-007 (about 100). Shorten or split them at the next checkpoint.

## 1. What cost time

| Phase | Time (2026-12-24 unless noted) | Note |
|---|---|---|
| Plan | 15:07 to 15:24 | 6 questions (Q1 to Q6), all decided by the coordinator with the recommended option; 110 edge rows, 31 parity rows |
| Gap exam and 13 Answerer cards | 15:24 to 15:40 | 45 gaps (G1 to G45) and 12 items that could not be tested as written; 13 cards, all the recommended option a |
| Wait | 15:40 to 22:35 (6 h 55 min) | the files give no reason |
| Gap merge | 22:35 to 22:47 | contract now 22 ACs, 161 edge rows, 60 parity rows |
| Holdout author | files written 00:43 to 01:06 (2026-12-25) | three groups A, B, C; the start time is not in the files |
| Implement | 01:06 to 05:46 (4 h 40 min) | one serial full run of 6,024.63 s: 7,781 passed, 6 failed, 109 errors (lost database connections); Node 700 of 700 |
| Gate 1 (Node) | run at 05:48 (6.8 s), classification to 05:55 | 22 failures: 21 holdout defects, 1 contract gap |
| Gate fix 1 | 06:02 to 06:46 (44 min) | decision S26-GF1 (Answerer); the model checker world grew to two file changes |
| Gate 2 (Python) | head 3e06d306 at 06:46; classification files 07:16 to 07:38 | 172 failures in groups A (39), B1 (50), B2 (83) |
| Gate fix 2 | 07:38 to 08:28 (50 min), QUESTION; continuation 08:29 to 09:13 (44 min) | GF2 to GF5 done or decided; GF6 and GF7 after two QUESTIONs; the first continuation ticket also stopped at the start check |
| Gate 3 | Node 09:14 (165 tests, 0 failures); Python 09:24 (635 tests, 10 min 39 s, 1 failure) | the one failure was the E76 holdout helper, updated by 09:56 |
| Round 1 | readers respawned 10:01; review 10:02 to 10:29 (27 min, Codex Sol lead); Validator vote to about 10:34; accepted and correction ticket 10:35 | 7 candidates |
| Correction | 10:35 to 13:11 (2 h 36 min) | 7 failing-test commits, then 7 fix commits; the class checks found extra instances |
| Focused check | 13:13 to 13:31 (18 min) | NO FINDINGS |

About 22 h 24 min elapsed from the plan ticket to the focused check, 12 h 25 min from the implement dispatch. The costs: the wait before the gap merge (6 h 55 min), the implement ticket (4 h 40 min), the gates with their two fix tickets (about 3 h 40 min from 05:48 to 09:24, partly the Python run and the classification), and the correction (2 h 36 min).

## 2. What the reviewers found

Round 1 (Codex Sol lead, no content notice, 4 hunts L1 to L4, 7 candidates, all proposed MINOR): every candidate had REAL and MINOR from both Claude voters and the Validator (14 + 7 votes). No BLOCKER and no MAJOR. Four are hostile-input (C1 finite times outside the years 1 to 9999 gave 503 in the tolerant reads and in an SC1 replay; C2 a lone surrogate cursor gave 400 with reason null; C3 the tolerant `max_units` did not use the decimal domain of the producer; C4 the tolerant identity columns did not use the text rule) and three are doc-drift (C5 the client instructions said 25 mutations; C6 `docs/costs.md` said eight tables; C7 the SC1 receipt omitted `request_id`). C1, C3 and C4 are one class: a tolerant read that lets the driver or the type reader decide instead of the producer bound. The Validator correction instruction named every layer, and the correction found 7 time columns and 5 identity columns, with 28 and 27 new failing cases. The focused check of the correction had no findings.

| Finding | First catch | Why it was not earlier |
|---|---|---|
| R1-C1 (7 time columns) | hostile-input hunters L1 and L2, round 1 | The holdout damage tests used infinity and NaN. No row named a finite time outside the years 1 to 9999; the catalog C3.7 names the two offset values, and the plan did not map them to the tolerant selectors. |
| R1-C2 (lone surrogate cursor) | L2, round 1 | The catalog C3.12 row covers stored text; no row covered the decoded cursor. |
| R1-C5 to C7 (counts and key list) | L3 and L4, round 1 | Doc sentences that state a count or a key list were not in the plan grep. IMPLEM-014 and C4.6 covered numbers of contract rows, not instruction counts. |

Gate results: Node gate 1 had 22 failures (21 holdout defects, 1 contract gap). Python gate 2 had 172 failures: 148 holdout defects, 20 failing tests of 5 product differences from the contract (GF3, GF5a to GF5c, GF6 and GF7 cover them with the gap decisions) and 4 failing tests of 3 contract gaps (E76, E15, E59). Sum: 169 holdout defects (87 percent), 20 product and 5 contract-gap tests. The product differences were names and keys (`spending.code.*`, `GUARD_REASONS`, the module of `apply_cost_definition`, the AC12 view keys) and one logic defect (a blocked reason over an unreadable list).

## 3. What worked

- The second-writer flow worked end to end: plan, gap, holdout, implement, two gate fixes, a Codex review, a correction and a focused check, while writer 1 ran S20 and S21. The holdout hash base was set at implement time (the S20 backlog line), and the review of S26 then used the coord head after the merge of `integration/pilot-roadmap-b`.
- The gate classification ran as parallel subagent groups (Node, A, B1, B2), each with a fix list, and the classification files name the class of every failure. This is why 169 holdout defects did not delay the product fixes: the 5 product differences and 3 contract gaps were on one list.
- The plan gate and gap exam settled 45 gaps before code (13 Answerer cards, all option a). Round 1 had no BLOCKER and no MAJOR.
- The Codex Sol lead ran round 1 without a content notice or a usage limit; 14 votes, plan gate and merge came from it in 27 minutes.
- The correction began with failing tests for each finding (7 test commits before the 7 fix commits), and the correction instruction named all layers (VALIDA-001). The focused check found nothing.
- The model checker of the scope form reducer (default depth 8, deep depth 12) found the GF1 gap in its extended world at depth 8 before the fix.

## 4. What failed

- **The holdout gates had 169 holdout defects in 194 failures (87 percent)** (4th ticket after S16, S18, S20). New causes beside the four of S20: a gate copy without the browser host file `tests/s26B_browser.mjs` (26 tests), a helper default that did not fit its callers (`executed(units='3')` with `max_units='1'`: 15 tests) and a classifier with one marker (62 tests). HOLDOU-007 had said "smoke each helper on the real entry points" and did not stop them.
- **Contract names against product names.** Four of the six product differences were names the contract fixed and the code spelled differently; two became QUESTIONs in gate fix 2 (GF6 would break import contract I10, GF7 would break existing S26 tests). The plan notes did not list them as questions.
- **A decision moved a value and the holdout stayed old.** After S26-GF2 (`current_digest` in `data`) the last Python run failed on the E76 helper. Same cause as 5 of 6 failures of S20 gate 3.
- **The second-writer flow had two start problems.** The continuation ticket failed at `git merge --ff-only` because coord and the writer branch had diverged, and it re-used a dispatch ID (the first result was kept by hand).
- **Lost database connections.** The full run of the Implementor had 115 failures and errors with "server closed the connection unexpectedly" while another writer ran database tests; the correction runs and two Validator runs had set-up errors from the same cause. All reran green, but the one full run was not repeated after the gate fixes.
- **A wait of 6 h 55 min** before the gap merge ticket, with no reason in the files.

## 5. Incidents

1. Holdout gates: 169 of 194 failures were holdout defects (S26 incident row 1).
2. The second-writer ticket S26-gf2cont stopped at the start check, branches diverged (row 2).
3. The dispatch ID S26-gf2cont was used twice (row 3).
4. The clean-worktree preflight blocks on a live record log (row 4; coordinator brief and orchestration-state.md only).
5. Gate fix 2 returned QUESTION for two of six items (row 5).
6. The last Python gate run still had the E76 holdout failure (row 6).
7. Full suite: 6 failed and 109 errors from lost database connections (row 7).
8. The gap merge ticket waited about 7 hours after the decisions (row 8).

Row 4 comes from the coordinator brief and the state file. I could not verify the failed check in a file, and the ledger row says so.

## 6. Lessons added (10 deltas)

| Role | Op | ID | Short form | Evidence |
|---|---|---|---|---|
| implementor | update | IMPLEM-014 | Grep the count of mutations, routes and tables and each documented key list when the ticket adds one. | S26-R1-C5, C6, C7 |
| implementor | update | IMPLEM-015 | A tolerant read lists every column of the class, decodes times as text and gives the marker for a time outside years 1 to 9999 and for a value the producer bound refuses. | S26-R1-C1, C3, C4 |
| implementor | update | IMPLEM-019 | Compare each contract-fixed name with the code before handoff; the contract name wins, or return QUESTION. | S26-H0-GF5a, GF5b, GF6, GF7 |
| holdout-author | update | HOLDOU-007 | Helper defaults fit callers; classify by all markers; the gate copy has the host files. | S26-H0-HD1 to HD4 |
| gate-examiner | update | GATEEX-017 | Each contract name of a map, namespace or function needs a named module; report a name without a home. | S26-H0-GF5a, GF5b, GF6 |
| validator | update | VALIDA-001 | Name each column or call site of the class in the correction instruction. | S26-R1-C1, C3, C4 |
| hunter-L2 | update | HUNTER-005 | Use the real driver for a finite time outside the years 1 to 9999 and a lone surrogate cursor. | S26-R1-C1, C2 |
| hunter-L4 | add | HUNTER-006 | After a ticket adds a table, a mutation or a response key, compare each doc count and key list with the schema and emitter. | S26-R1-C6, C7 |
| hunter-L3 | add | HUNTER-010 | After a ticket adds a mutation or a route, grep each AGENTS.md and CLAUDE.md for the old count. | S26-R1-C5 |
| answerer | add | ANSWER-015 | A decision that lets a newer server fact replace an older one lists each reason and row of the older fact and what stays. | S26-H0-GF1 |

No lesson was added for the review lead and for hunter L1: the S26 findings of L1 repeat HUNTER-004 and IMPLEM-015, and the lead had no failure. The second-writer start problems are coordinator and tool lessons (section 8 and the backlog), not role lessons.

## 7. Promotion proposals

### (a) Catalog rows (classes in 2 or more tickets; applied in `edge-case-catalog.md`)

- C2.10: when the budget cannot hold the worst page, each capped list is cut on its own, never the whole object into the marker (S26-H0-GF3; S17).
- C3.7: a tolerant read lists every column of the class, decodes times as text, and gives the marker for a finite time outside the years 1 to 9999 and for a value that the producer bound refuses (S26-R1-C1, C3, C4; S02, S10, S13, S19, S20).
- C3.12: a lone surrogate in a decoded cursor gives the named reason at each decode position (S26-R1-C2; H2, S12).
- C4.6: counts of mutations, routes and tables and documented key lists are searched in instruction files and docs (S26-R1-C5 to C7; S17, S20).
- C6.13: an applied read that changes the fact an open conflict names replaces the conflict and keeps the draft, one row per conflict reason and read purpose (S26-H0-GF1; S15, S16, S18, S20).
- C8.5: a decision that moves a value lists each holdout test that reads the old place (S26-H0-GF2; S17, S20).
- Hold (S26 only; merge after a second ticket): C5 row "each name that the contract fixes (catalog namespace, export, module, view keys) has a home in the plan and the product uses it" (S26-H0-GF5a, GF5b, GF6, GF7). C8 row "a holdout helper default fits each caller" (S26-H0-HD2).

### (b) Backlog lines

Ten lines are in `harness/backlog.md`: second-writer start line, dispatch ID reuse, live record log in the preflight, host files in the gate copy, the smoke gate citation, contract names, decision moves a value, the shared database of writer 2, the 7 hour wait, and the S26 close line.

### (c) Preflight proposals

- Refuse a dispatch ID that already has a result (backlog line 2); ignore a live record log in the clean-worktree check (backlog line 3).

## 8. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. Further citation for S16 request 6, S18 request 4 and S20 request 1: the holdout smoke gate. S26 had 169 of 194 gate failures in holdout files. Add to the smoke check: call each helper once with the arguments of its callers (default bounds), classify a page or response by all markers, and copy the host files (`tests/*.mjs`) into the gate copy.
2. Second-writer ticket template (`tools/second_writer.py` and `render.py --writer2`): the start line merges coord and does not fast-forward; the dispatch ID of a restart carries a suffix; the coordinator merges the writer branch into coord before it sends the next ticket.
3. Gate-fix ticket template: list and update each holdout test that reads a value the decision moves, before the gate rerun.

## 9. Retro summary

1. 21 finding rows: round 0 has 14 (1 contract gap decided by the Answerer, 5 decisions by the coordinator, 3 product defects, 5 groups of holdout-test defects), round 1 has 7 candidates (all MINOR, all corrected).
2. Accepted: MAJOR 0, MINOR 7. Corrected 7, known issues 0, rejected 0.
3. Main causes: a holdout with defects in 87 percent of its failures, four contract names that the product spelled differently, one class of tolerant reads (finite out-of-range time, decimal bound, identity text) and three stale counts in docs.
4. Main costs: a 6 h 55 min wait before the gap merge, implement 4 h 40 min, the gates with two fix tickets, the correction 2 h 36 min.
5. 10 deltas (7 update, 3 add); 10 backlog lines; 6 catalog rows changed; 3 protected change requests.
