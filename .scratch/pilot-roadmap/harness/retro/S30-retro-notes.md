# S30 retro notes (closing clerk, 2026-12-26)

Inputs read: `contracts/S30-contract.md` (counts, E102, E124, E159, E160, E179, E195), `implementor/S30-plan-notes.md` (head), `S30-gf1-report.md`, `S30-r1-report.md` (summary), `S30-r1corr-report.md`, `S30-r1fix-report.md`, `S30-signoff-prep-report.md`; `reviews/S30-contract-gaps.md`, `S30-constraints.md`, `S30-decided.md`, `S30-known-issues.md`, `S30-r1-summary.md`, `S30-r1` (plan-gate, candidates, claude-votes, accepted), `S30-r1fix/accepted.md`, `S30-r1check`, `S30-r1check2`, `S30-r1check3` (validator votes); `answers/S30-*`; the `dispatch/S30-*.result.md` files and the dispatch folders of the managed writer and Validator (request and result files with their times); `git log` times; the playbooks, the catalog and the backlog. I did not open the holdout folder: the gate facts come from the decided list, the constraints and the gate fix report. I read no holdout test body and no product code.

Ledger: 35 rows for S30 (29 finding rows, 6 incident rows) appended to `harness/ledger.jsonl` (each line checked with `json.loads`; the earlier lines are unchanged). The 10 round 0 rows are 8 gate rows (S30-H0-GF1, GF2 and GF3, then GF4a to GF4e for the five items that the decision S30-GF4 binds) and 2 rows of the full run of the implement ticket (S30-H0-Q9 and Q10, existing-test pins). There are no rows for groups of holdout-test defects: the gate classification files are in the holdout folder, which I did not read, so the share of holdout defects among the gate failures is not confirmed. The 10 round 1 rows are C1 to C9 and S30-R1-E179 (the known open lock item that the correction carried). Counts come from `python3 tools/tally.py reviews/S30-r1` (9 ACCEPT; 18 Claude votes all REAL; 9 Validator votes, 8 REAL and 1 NOT REAL on C5). The 3 rows of the focused checks are S30-R1-V1 and V2 (check 1, known issues) and S30-R1-V3 (check 2, MAJOR, corrected); check 3 had no finding and has no row. The 6 post-review rows are S30-R1F-F1 (the defect of the sign-off prep full run), D2 and D3 (the spec conflict and the 12 other readers, both QUESTIONs of fix tickets) and K3 to K5 (known issues 3 to 5). There is no parity row: S30 had no separate parity check.

Deltas: 9 lines in `harness/retro/S30-deltas.jsonl` (7 lessons: 4 update and 3 add; 2 extra lines shorten the hunter L3 lesson, which I first wrote with 39 words and then 37; the limit is 35). Merged with `tools/playbook_merge.py --ticket S30` (all accepted). The implementor playbook is at the cap of 20 active lessons (as in S26, S21, S22), so it got updates only. Long lessons now: IMPLEM-011 (186 words), IMPLEM-023 (146), IMPLEM-015 (181), HOLDOU-007 (182), IMPLEM-001 (87). Shorten or split them at the next checkpoint; the template limit is 35 words.

## 1. What cost time

| Phase | Time (2026-12-25 unless noted) | Note |
|---|---|---|
| Plan | 05:48 to 06:01 (13 min) | 23 ACs, 153 edge rows, 46 parity items; Q1 to Q8 decided by the coordinator (option a where a question states options) |
| Gap exam and cards | 06:02 to 06:12 (10 min) | 45 gaps G1 to G45; 14 Answerer cards in two batches (S30-g1a G4, G6, G16, G23, G24, G27, G28; S30-g1b G32, G33, G38, G39, G41, G43, G44), all the recommended option; batch B was decided at 06:50 |
| Gap merge | 06:51 to 07:06 (15 min) | 199 edge rows E01 to E199 (46 new), 74 parity items (28 new); 45 of 45 gaps mapped |
| Wait | 07:07 to 09:57 (2 h 50 min) | the files give no reason |
| Implement | 09:57 to 15:31 (5 h 34 min) | writer 2; one full run of 6,303.64 s (13 failed, 282 errors); QUESTION S30-r1-Q1 (two scan tests, decisions Q9 and Q10) at 14:39; QUESTION S30-r1c-Q at the start line (coord had diverged); continuation S30-r1d 14:40 to 15:30 |
| Holdout gates and classification | 15:31 to 17:08 (1 h 37 min) | 8 differences, decided as S30-GF1 to GF4 |
| Gate fix 1 | 17:08 to 18:49 (1 h 41 min) | failing tests first (d4949dc0), then the fixes |
| Round 1 | review ticket 19:37, result 20:11 (34 min, Codex Sol lead); Validator vote and accepted list 20:28 | 9 candidates; the plan gate had 5 notes (PG1 to PG5) |
| Correction | ticket written 20:28, dispatched 21:32 (green record of S21 and S26), result 22:44 (1 h 12 min) | writer 1; 10 items with a failing-test commit before each fix |
| Focused check 1 | 22:50 to 23:11 (21 min) | 2 MINOR remainders (V1, V2), no lock finding |
| Sign-off prep 1 | 23:11 to 01:28 (2 h 17 min, 2026-12-26) | full run 6,987 s; QUESTION: test_e25 sees 3 validity calls (F1) |
| Fix tickets | r1fix2 01:33 to 02:39 (1 h 6 min, QUESTION spec conflict), r1fix3 02:40 to 04:16 (1 h 36 min, QUESTION 12 readers), r1fix4 04:17 to 05:32 (1 h 15 min), r1fix5 06:36 to 08:48 (2 h 12 min, QUESTION two cases) | decisions S30-D1 to D4 |
| Focused checks 2 and 3 | check 2 05:35 to 06:36 (1 h 1 min, S30-V3 MAJOR); check 3 08:51 to 09:34 (43 min, NO FINDINGS) | the vote file of check 3 was committed with the sign-off prep 2 ticket at 09:34 |

About 27 h 46 min elapsed from the plan ticket (05:48 on 2026-12-25) to the vote of the last focused check (09:34 on 2026-12-26); 8 h 2 min of it (01:32 to 09:34) went to the lock fix tickets and the two checks after sign-off prep 1 stopped. Beside the lock chain, the costs are the wait before the implement ticket (2 h 50 min), the implement run with its two full-suite hours, and the gates with the fix (3 h 18 min).

## 2. What the reviewers found

Round 1 (Codex Sol lead, no content notice, 4 hunts L1 to L4, 9 candidates after the merge; the lead's plan gate named PG1 to PG5 before the hunts): 18 Claude voter votes (all REAL: C1 MAJOR×2, C2 BLOCKER×2, the rest MINOR) and 9 Validator votes (C1 MINOR, C2 MAJOR, 6 REAL MINOR, C5 NOT REAL). The tally accepted all 9: C1 MAJOR, C2 BLOCKER, C3 to C9 MINOR; the Validator rated C1 and C2 one level lower (accepted.md writes both). No PRODUCT DECISION vote and no Answerer decision. C1 and C2 are client composition defects (the screen kept a record of the newest read beside the reducer; a receipt read joined a pending older read); C3, C4, C6 and C7 are hostile-input defects of the new tolerant reads (a finite time outside years 1 to 9999, an incomplete stored review body, a number shown as text, four unmapped catalog codes); C5 is a checker that never dispatched one of three reasons; C8 and C9 are documentation (a cut stated for the wrong fields, a recovery that omits the discard). The known open item E179 (four concurrent calls) was carried in the same correction.

The focused check 1 found 2 MINOR remainders (V1: the SQL guard of C3 itself overflows with a session zone that is not UTC; V2: the readers of a stored review body skip the text and number rules of the writer); both need a damaged stored value that no product path writes and stay known issues. The check 2 found S30-V3 (MAJOR, a lock upgrade after a retention loss). The check 3 found nothing (300 + 360 rounds of two calls, 184 owner tests, ruff and mypy on the changed files).

Gate result: 8 differences between the product and the contract: 6 product defects (GF1 manifest per key; GF2 request lock order of LC3; GF4a, b, c display and form notices; GF4d insert order of add_note), 1 contract gap (GF3, the receipt map: 18 maps) and 1 test-only gap (GF4e, E135 list lengths). The implement run added 2 existing-test pins (Q9, Q10). The share of holdout defects in the gate failures is not confirmed (see above).

Step that had to find each accepted MAJOR or BLOCKER first (ticket severity; the Validator rated C1 and C2 one level lower):

| Finding | Step that had to find it | First catch and why not earlier |
|---|---|---|
| S30-R1-C2 (BLOCKER; Validator MAJOR; receipt read swallowed by a pending read) | contract (edge rows) and the holdout test | Found by hunter L3 in round 1. E124 and E195 count the receipt reads by URL "after the screen settles" but only on a path with no read pending; catalog C6.13 (e) asks for one row per path that reaches the count and does not list a revalidation that is pending when the receipt arrives. The shared freshness controller returns the pending request for `refresh` (`freshness.mjs:77-78`); the plan named the controller as the S20 and S26 pattern and did not read its join rule. The model checker modelled the reducer, not the screen. Plan gate note PG5 named a revalidation beside a packet count, not a receipt behind a pending read. |
| S30-R1-C1 (MAJOR; Validator MINOR; screen shows a below-floor read) | holdout test (screen level) and the implementor's class check | Found by hunter L1 in round 1. E102 states the reducer fact (F6 holds) and the screen test E152 covers an old answer after a newer answer applied; no row delayed an answer past a receipt on the screen. The screen kept its own record of the newest read beside the reducer's. The screen checker (2,213 runs) that closes this layer was written in the correction. |
| S30-R1F-F1 (MAJOR; the ordered lock calls `validity` for every caller; graph pages see 3 calls) | implementor class check of the correction (callers of `KnowledgeQueries.read`), then the focused check of round 1 | Found by the full run of sign-off prep 1, 2 h after check 1. The correction ticket forbids the full suite and its report did not list graph pages as a caller of `read`; the contract row "each existing caller" (C6.1) covered `search` and the P1 paths. The check ran 320 rounds of four mixes on healthy support and the owner tests, not the graph tests. |
| S30-R1-V3 (MAJOR; Validator MAJOR; lock upgrade after a retention loss) | implementor class check of fix 4, and the contract row E179 | Found by the Validator in check 2. E179 named "LR5 and a retention revoke" from the start, but the barrier tests of fix 4 (and of the correction) ran on healthy support only (`tests/test_s30_lock_ask.py`); the class check of fix 4 listed readers, not data states or the lock mode transition that D3 introduced (shared, then `FOR UPDATE` in `_purge_withdrawn`). |
| S30-H0-GF2 and GF4d (gate product defects, first facets of the lock class; no rating) | contract (lock order) | Found by the gate. G6 (Answerer, a) put `request_holder` inside the campaign lock or the workspace advisory lock but did not order the request lock against the other lockers; the contract Risk flags said campaign lock then request lock for LC1 and LC2 and nothing for LC3 (plan gate note PG1 found the stale statement in round 1). The insert order of `add_note` and the sorted lock of LR3 were not compared. |

## 3. What worked

- The gap exam found 45 gaps and 14 Answerer cards (all the recommended option) before code; the contract grew from 153 to 199 edge rows and from 46 to 74 parity items. The review lead's plan gate named two classes before the hunts: PG2 (a finite time outside the years 1 to 9999, which became C3) and PG3 (the missing e3 reason in the checker, which became C5).
- The holdout gate found 6 product defects before review, with failing tests first (d4949dc0); the gate fix kept the check order of E160.
- Every correction began with a failing-test commit and each finding has a mutation or a "fails before the fix" count (E179 1 test; C3 12 cases; C4 23 cases; C6 64 leaves). The screen checker (2,213 runs, SM1 to SM3 found) closed the layer that the model checker did not model.
- Each of the four decisions D1 to D4 came from a writer QUESTION with a measured table and a recommended option; writer 1 returned QUESTION when its class check found two cases outside the scope (fix 5) instead of widening the change.
- The other writer (S22-gf1) stopped with a QUESTION before it touched `src/smi_knowledge/queries/store.py`, which fix 4 was editing (decision S22-GF4 limited the change to new lines).
- Codex Sol led round 1 without a usage limit or a content notice. The last focused check (fix 5) had NO FINDINGS and its probes were independent of the product tests (10 pairs of operations, 30 rounds each, no pause).

## 4. What failed

- **The lock class took five fix tickets.** Facets: lock order (GF2, GF4d, E179), a lock call with a side effect (F1), a decision that contradicted a contract row (D1 against E179), the lock mode (D3: 12 other readers) and the lock upgrade (V3), then two residual cases (known issues 4 and 5). The class check of each ticket listed the readers of the last failure; none listed the data states (healthy, lost retention, first purge, member order not ID order) or the lock modes. No catalog row names this class yet (see section 7).
- **The correction passed focused checks and failed the full run.** The ticket forbids the full suite, so F1 waited for sign-off prep 1. The approval commit `f442d632` was built before the run ended and became obsolete.
- **A decision against a contract row.** S30-D1 ("only LR3, LR5 and LC2 ask for the ordered lock") contradicted E179 for `record` and LC3; the writer found it by measurement (fix 2).
- **Composition in the client.** C1 and C2 were two cases of one gap: the screen layer had its own state (the record of the newest read; the join rule of the freshness controller) beside a checked reducer.
- **Lost database connections.** The implement run had 13 failed and 282 errors and the sign-off prep run 10 failed and 258 errors (port 6543); 4th ticket with this incident (S26, S21, S22, S30).
- **The start line of the second writer.** S30-r1c stopped at `git merge --ff-only` and the decision text of Q9 (a count of 7 to 8) no longer fitted coord (3rd ticket: S26, S22, S30).
- **Two preflight holds** (a background shell of a writer; the accepted-rules check on a post-review fix ticket), both short as far as the files show.
- **A wait of 2 h 50 min** between the gap merge result and the implement ticket; the files give no reason.

## 5. Incidents

1. The lock class of S30 took five fixes and two Validator checks (S30 incident row 1).
2. Sign-off prep 1 stopped with a product defect; the approval commit `f442d632` was made obsolete by the fixes and was never installed (row 2).
3. The dispatch preflight held a ticket for a writer that was idle at its prompt but ran a background shell, a retry script (row 3; 2nd ticket after S22). Source: the coordinator brief only; the files give no date, ticket or hold time.
4. The accepted-rules preflight held the correction ticket S30-r1fix (row 4): the ticket names no `reviews/<round>/accepted.md`; the file was written at 01:33 and the ticket was dispatched again as S30-r1fix2. The files show one minute between the two requests; that check 7 was the cause is from the coordinator brief.
5. Full runs of the writers: lost database connections again (row 5; 4th ticket).
6. The second writer stopped at the start line with QUESTION S30-r1c-Q (row 6; 3rd ticket).

## 6. Lessons added (7 lessons, 9 delta lines)

| Role | Op | ID | Short form | Evidence |
|---|---|---|---|---|
| implementor | update | IMPLEM-011 | For a lock fix list each facet before the fix: lock order, lock mode, each caller and reader, each data state; run each barrier pair on each state. | S30-R1-E179, S30-R1F-F1, S30-R1F-D3, S30-R1-V3 |
| implementor | update | IMPLEM-001 | A correction that changes a shared owner read or lock greps each caller and runs each caller's test file even if the ticket forbids the full suite. | S30-R1F-F1 |
| implementor | update | IMPLEM-023 | A screen applies a read answer only when its reducer applied it; read a producer-validated stored shape with the producer's own text and number checks. | S30-R1-C1, S30-R1-C4, S30-R1-V2 |
| hunter-L2 | update | HUNTER-009 | Probe each SQL guard that compares a stored time in the session zone (`AT TIME ZONE` overflows near the limits). | S30-R1-V1, S22-R1-V3 |
| hunter-L3 | add, 2 updates | HUNTER-012 | Delay each read answer past a receipt and a pending focus read; report each fact the reducer refuses and each receipt read that joins a pending read. | S30-R1-C1, S30-R1-C2 |
| validator | add | VALIDA-011 | A lock fix needs each concurrent pair on healthy support, after a loss, at the first purge, with member order not ID order, and names each lock mode change. | S30-R1-V3, S30-R1F-D3, S30-R1-E179 |
| answerer | add | ANSWER-018 | A decision that adds a check inside a lock or limits a lock to listed callers names the lock, its place among other lockers and each contract row with a pair. | S30-H0-GF2, S30-H0-GF4d, S30-R1F-D2 |

No lesson was added for the review lead, hunter L1, hunter L4, the gate examiner or the holdout author: the review lead had no failure (its plan gate named two classes early), the L1 and L4 finds repeat existing lessons, and the gate classification files are in the holdout folder, which I did not read. The coordinator decision D1 against E179, the preflight holds and the second-writer start line are coordinator and tool lessons (the backlog), not role lessons.

## 7. Promotion proposals

### (a) Catalog rows (classes in 2 or more tickets; applied in `edge-case-catalog.md`)

- C6.13: the screen applies a read answer only when its reducer applied it; a receipt starts its own first-page read when a focus or timer read of that page is pending; one row per receipt kind with an older read pending (S30-R1-C1, S30-R1-C2; class tickets now S15, S16, S18, S20, S21, S26, S30).
- C5.1: each refusal code of each constructor, parser or reader that a handler wraps is listed from its source and tested (S30-R1-C7 beside S10, S12, S15).
- C5.5: a reader of a stored shape uses the producer's own checks field by field (S30-R1-C4, S30-R1-V2 beside S13, S14, S16).
- C4.8 (S30-R1-C8, a cut or limit sentence names the fields it covers; class tickets add S30), C4.5 (S30-R1-C9, a recovery step is run as written on the real client module) and C6.7 (S30-H0-Q9, S30-H0-Q10, a scan test that counts call sites or reads literals; S30 is a further ticket).
- C3.7 already names S30 (known issue 1 and V1); no change.
- Hold (S30 only; merge after a second ticket): a row "for each lock fix, name the lock order, the lock mode, each caller and reader of the rows and each data state; a lock upgrade (shared, then update, on one row) is a finding" (S30-R1-E179, S30-R1F-F1, S30-R1F-D2, S30-R1F-D3, S30-R1-V3; the backlog line, IMPLEM-011 and VALIDA-011 carry it). It would join C6.10 (check then write: the owner lock).

### (b) Backlog lines

Twelve lines are in `harness/backlog.md`: the lock class, the callers and test files of a correction, the sign-off prep order (full run before the manifest), the held ticket for a writer with a background shell (2nd ticket), the accepted-rules hold for a post-review fix, lost database connections (4th ticket), the second-writer start line (3rd ticket), the decision against a contract row, the idle time before the implement ticket (3rd ticket), the replay cases for the escaped defects, the known issues, and the close line. The earlier line on the pre-existing deadlock (known issue 3) is unchanged.

### (c) Preflight proposals

- Lost connections: a run with the signature `server closed the connection unexpectedly` at port 6543 is rerun by file before it counts, and writer 2 gets its own database (4 tickets: S26, S21, S22, S30).
- The start line of the second writer: the preflight checks the divergence of coord and the writer branch before it dispatches (3 tickets: S26, S22, S30).
- The held ticket for a writer with a background shell: `dispatch.sh` prints "writer busy" with the command name (2 tickets: S22, S30).

## 8. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. REVIEW.md or the Validator template: for a correction of a lock or concurrency class the Validator check lists the data states and the lock modes that it ran (healthy support, after a loss, first purge, member order not ID order; shared, update, upgrade). VALIDA-011 holds the same text as a lesson; one more ticket with a late lock facet would justify the template.
2. `replay/` (protected, v2 section 8): one case each for S30-R1F-F1 (the extra validity call that passed the focused check of round 1) and S30-R1-V3 (the lock upgrade that passed the tests of fix 4). I wrote no replay file.
3. `tools/preflight.py` check 7 and the ticket template for a post-review fix: allow a ticket without a review round (see the backlog line); the preflight is a protected tool.

## 9. Retro summary

1. 29 finding rows: round 0 has 10 (8 gate rows: 6 product defects, 1 contract gap, 1 test-only gap; 2 existing-test pins of the implement run), round 1 has 10 (9 candidates and the known lock item E179), the focused checks have 3 (2 MINOR known issues, 1 MAJOR corrected), the post-review set has 6 (F1 MAJOR, 2 decisions, 3 known issues). 6 incident rows.
2. Accepted in review: BLOCKER 1 (C2, tally; Validator MAJOR), MAJOR 1 (C1, tally; Validator MINOR), MINOR 7; plus 2 MAJOR post-review defects (F1, S30-V3), all corrected; MINOR 2 known issues from check 1; 3 further known issues from the lock chain (item 3 pre-existing, items 4 and 5 by decision S30-D4). Rejected 0.
3. Main causes: a lock class whose class check named only the facets of the last failure and ignored data states and lock modes; client layers (screen, freshness controller) that the checked reducer did not model; a correction that changes a shared read and may not run the full suite.
4. Main costs: the lock chain (8 h 2 min after sign-off prep 1 stopped, about 12 h from the correction), the wait before the implement ticket (2 h 50 min), two full-suite runs of about 1 h 45 min each, the gates with the fix (3 h 18 min).
5. 7 lessons (4 update, 3 add); 12 backlog lines; 6 catalog rows changed; 3 protected change requests.
