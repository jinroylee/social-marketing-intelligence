# S20 retro notes (closing clerk, 2026-12-25)

Inputs read: `contracts/S20-contract.md` (head and gap lines), `implementor/S20-plan-notes.md`, `S20-r1-report.md`, `S20-r1fix-report.md`, `S20-r1corr-report.md`, `S20-r2corr-report.md`; `reviews/S20-contract-gaps.md`, `S20-constraints.md`, `S20-decided.md`, `S20-known-issues.md`; `answers/S20-*`; `reviews/S20-r1` and `S20-r2` (candidates, accepted, parts of the votes, `parity-vote.md`); the four gate-1 classification files in `~/smi-h2-holdout-reserved/S20/` and the three gate logs; the dispatch `result.md` files (first lines) and `git log` times; the playbooks, the catalog and the backlog. I did not read holdout test bodies or product code.

Ledger: 40 rows for S20 (31 finding rows, 9 incident rows) appended to `harness/ledger.jsonl`. Counts were taken from `python3 tools/tally.py reviews/S20-r1` and `reviews/S20-r2`. The round 1 and round 2 rows carry the tally votes and severities. The 11 round 0 rows are new in one way: 4 of them (S20-H0-HD1 to HD4) are groups of holdout-test defects, which answers the S16 and S18 backlog line that no holdout-author delta could cite a defect.

Deltas: 10 lines (6 update, 4 add, 0 retire) in `/private/tmp/claude-501/s/053420427986/scratchpad/S20-deltas.jsonl`, merged with `tools/playbook_merge.py --ticket S20` (all 10 accepted). The roles implementor, gate-examiner and holdout-author are at the cap of 20 active lessons (5th ticket in a row), so they got updates only. Six lessons are long: IMPLEM-017 (127 words), HOLDOU-019 (131), GATEEX-018 (137), IMPLEM-015 (98), IMPLEM-020 (83), HOLDOU-007 (80). Shorten or split them at the next checkpoint. The four adds are 30 to 32 words.

## 1. What cost time

| Phase | Time (2026-12-24 unless noted) | Note |
|---|---|---|
| Plan | 02:24 to 02:36 | 10 owner questions; the Answerer decided 8 cards, all the recommended option |
| Gap exam and gap merge | 02:37 to 03:00 | 29 gaps and 9 items that could not be tested as written; 22 Answerer decisions, all the recommended option |
| Implement | 03:31 to 09:59 (6 h 28 min) | two full serial runs: 7,591 passed with 8 failed, then 7,592 passed with 7 failed (7 old tests fail on Python 3.14.9) |
| Holdout gate 1 | run 10 min 22 s, classification to 11:08 | 716 of 1,602 Python tests and 57 Node tests failed |
| Gate fix (S20-r1fix) | 11:09 to 11:59 | decisions GF1 to GF5 |
| Gate 2 | run 19 min 29 s, ended 12:22 | 1 failure (E94) |
| Round 1 | review 12:28 to 13:02; validation and parity check to 13:35; correction 13:36 to 14:37 | Claude lead |
| Gate 3 | ended 15:11 (20 min) | 6 failures after the round 1 corrections |
| Round 2 | Codex lead 14:48 to about 15:08, then stopped; continuation 22:36 to 23:06; validation to 00:46; correction to 01:26 | the stop is the largest wait of the ticket |
| Focused check | 01:31 to 02:10 (2026-12-25) | no findings |

About 24 hours elapsed from the plan ticket to the focused check. The three costs: the implement ticket (6.5 h), gate 1 with its fix (about 2 h, because 99 percent of the failures were holdout defects), and the Codex stop in round 2. The coordinator counts about 90 minutes lost before the Claude continuation. The files show the last Codex file at 15:08 and the continuation ticket at 22:36; I cannot tell from the files how much of that gap was idle time.

## 2. What the reviewers found

Round 1 (Claude lead, 4 hunters, 12 candidates, all proposed MINOR): the voters rated C2 MAJOR. All 12 were accepted (9 by vote, 3 by the Answerer) and corrected, with the parity finding P1. Six of the 12 are doc drift (C5, C6, C8, C9, C10, C11), two are registry drift (C7, C12), two are spec intent (C1, C2), one is hostile input (C4) and one is a behaviour change (C3). The parity check found one MINOR (the KO view showed an English registry label) and no missing fact of the nine retired pages (P01 to P114).

Round 2 (7 candidates): C1 MAJOR (the topic keys `constructor` and `__proto__` on a plain object) was corrected. C3, C4, C5 and C7 are MINOR known issues. C2 and C6 were rejected. C3 is the one escape: the Answerer decision 54 to 53 (C12) left the number 54 in contract AC16.

| Finding | First catch | Why it was not earlier |
|---|---|---|
| R1-C2 (MAJOR) an accepted new-topic save makes two MR2 reads | gate (holdout) | The holdout counted reads of the reducer effects (`s20C_form.test.mjs` R13) and not the requests of the screen after the navigation. The gate decision GF2 then took the two-read answer for `openExisting` only. |
| R2-C1 (MAJOR) topic keys that name an `Object.prototype` member | hostile-input hunter, round 2 | The key grammar `[a-z0-9_-]{1,80}` admits two such names. No catalog row, plan note, gap or holdout case names them. The four round 1 hunters did not probe them. |

Gate results: gate 1 had 773 failures: 767 holdout-test defects (99 percent), 3 product defects (E91 and E94 scans of the Implementor's tests, and an older read that replaced the form) and 3 contract gaps (E35 empty body, E115 enablement files, the `openExisting` read count). The product defect "older read" is the only product code defect of the gate.

## 3. What worked

- The plan gate and the gap exam settled 29 gaps before code. Round 1 found no BLOCKER and one MAJOR, and round 2 one MAJOR. This is a lower count than S18 (3 BLOCKER, 7 MAJOR).
- The model checker and the step-back method of S16 and S18 held: the monitoring form reducer had its all-orders checker from the first commit, and the GF4 defect (a late read) was found by a holdout checker and not by a reviewer.
- The Validator parity check after round 1 (a S18 request) found P1 in one pass. No later round found a parity gap.
- The round 2 verify step caught the partial correction R1-C12 as `PARTIAL`. REVIEW-008 worked.
- The Claude fallback lead continued round 2 with the finished Codex files and lost no hunt.

## 4. What failed

- **Holdout gate 1 had 767 holdout defects in 773 failures.** Four causes: a World helper that migrated one schema before the others (469 tests), a browser host with a real-time clock beside a fixed world clock (about 53), a stub rule that reached the real server (3), and invented names (about 70). HOLDOU-007 already named migration; the text did not stop the other three. This is the 3rd ticket (S16, S18, S20). The smoke gate (S18 PROTECTED CHANGE REQUEST 4) is still the remedy.
- **The Implementor treated E91 and E94 as process rows.** A holdout scan then found 6 INSERT statements and 10 tests. One list stayed open after the first correction (E94 residual), because the correction named one function and the failing test was in another.
- **The correction round changed counts and key lists, and the holdout stayed old.** Gate 3 had 6 failures; 5 had this cause (54 to 53, the new MR2 key, the three docstring edits).
- **Docs and AGENTS.md drifted again.** Six round 1 findings are stale sentences after a page retirement or an interface change. IMPLEM-014 and the catalog C4 rows exist. The hits were in `docs/user-guide.md`, `docs/local-review.md`, two AGENTS.md files and three test docstrings.
- **The screen layer and the reducer layer disagreed on a read count (R1-C2).** The holdout counted effects, the screen made the extra navigation read.
- **The Codex lead stopped at a content notice with no result file** (4th ticket with a content notice: S14, S15, S16, S20).

## 5. Incidents

1. Holdout gate 1: 767 of 773 failures were holdout defects (S20 incident row 1).
2. Gate 3 after the round 1 corrections: 6 failures; the coordinator brief records six holdout updates and one product test fix (row 2).
3. Codex lead stopped at an OpenAI content notice in round 2 (row 3).
4. Preflight has no phase for a gate-fix ticket (row 4; coordinator brief only).
5. The agent banner expect pattern `Opus 5.5` failed for Opus 5.6 (row 5; coordinator brief only).
6. The second writer X1 is a light, unmanaged worktree (row 6; coordinator brief only).
7. The holdout hash base was not set at implement time for a parallel ticket (row 7; coordinator brief only).
8. The first full run had one test that read the real clock (row 8).
9. The E94 residual was named by the wrong function (row 9).

Rows 4 to 7 come from the coordinator brief. I could not verify them in the files, and the ledger rows say so.

## 6. Lessons added (10 deltas)

| Role | Op | ID | Short form | Evidence |
|---|---|---|---|---|
| implementor | update | IMPLEM-020 | A screen fact that searches a capped list needs a test with the item beyond the cap. | S20-R1-C1 |
| implementor | update | IMPLEM-015 | An object indexed by a user key has no prototype; test each admitted key that names an `Object.prototype` member. | S20-R2-C1 |
| implementor | update | IMPLEM-017 | A contract process rule that a holdout scan enforces (producer comment, list length) gets the same scan over your own tests before handoff. | S20-H0-GF5a, GF5b, E94R |
| holdout-author | update | HOLDOU-007 | The browser host uses the world clock; a stub never reaches the server; every name comes from the contract or the installed code. | S20-H0-HD1 to HD4 |
| holdout-author | update | HOLDOU-019 | An exact read count is counted by URL on each path that reaches it; two reads only where the contract says two. | S20-R1-C2, S20-H0-GF2 |
| gate-examiner | update | GATEEX-018 | Run the real shared parser on an empty, an oversize, a forged-key and a non-canonical-ID input; list row pairs that count one event differently. | S20-H0-GF1, GF2 |
| review_lead | add | REVIEW-014 | Run the Validator parity check in round 1; vote it like hunter candidates. | S20-P1, S18-R3-C6, S18-R3-C7 |
| hunter-L2 | add | HUNTER-007 | Probe each admitted key that names an `Object.prototype` member. | S20-R2-C1 |
| answerer | add | ANSWER-014 | A decision that removes a code or changes a count lists each place that repeats the old value. | S20-R1-C12, S20-R2-C3 |
| validator | add | VALIDA-009 | A gate residual names the failing holdout test ID and the log line, and the correction reruns that test. | S20-H0-E94R |

No lesson was added for hunters L1, L3 and L4 and for the Answerer on gap decisions. Their S20 findings repeat existing lessons (HUNTER-009 of L1, IMPLEM-014).

## 7. Promotion proposals

### (a) Catalog rows (classes in 2 or more tickets; applied in `edge-case-catalog.md`)

- C3.7: a tolerant decoder that returns a marker (DAMAGED) runs through each caller of the shared reader and each replay decode before the duplicate lookup (S20-R1-C4, S20-R2-C5; class tickets S16, S17, S19, S20).
- C4.4 and C4.6: retired page names, old interface names and `is open` phrases in docs, comments and test docstrings; a number that an Answerer decision changes is searched everywhere (S20-R1-C5, C8, C9, C12, S20-R2-C3; S17).
- C6.11: each link from a kept page to a retired route has a row; each registry text has a catalog key in each language (S20-R1-C3, S20-P1; S13, S14, S18).
- C6.13: rows (d) a late read changes only the end of its own check, per read purpose, and (e) exact read counts per path (S20-H0-GF4, S20-R1-C2, S20-H0-GF2; S15, S16, S18).
- C8.1, C8.3, C8.5: a producer scan over your own tests; exact list length; a correction that changes a count lists the holdout tests it changes (S20-H0-GF5a, GF5b, E94R, S20 gate 3).
- Hold (S20 only; merge after a second ticket): C3 row "a key that names an `Object.prototype` member in each client dictionary" (S20-R2-C1); C6 row "a value that a screen derives by searching a capped list" (S20-R1-C1).

### (b) Backlog lines

Nine lines are in `harness/backlog.md` (the five from the coordinator brief, the holdout smoke gate citation, the ledger rows line, the gate residual line and the S20 known issues).

### (c) Preflight proposals

- Gate-fix phase (backlog line 2) and the banner pattern (backlog line 3): preflight changes, one ticket each, proposed in the backlog only.

## 8. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. Further citation for S16 request 6 and S18 request 4: the holdout smoke gate. S20 gate 1 had 767 of 773 failures in holdout files. Add to the smoke check: one clock for host and world, no stub rule that reaches the server, and every name from the installed code.
2. `harness-v2.1.md` section 4.5 (further citation for S13 request 6, S14 request 5, S15 request 6, S16 request 5, S18 request 6): the standing Claude fallback. In S20 the Codex lead stopped at a content notice in round 2 with no result file, and the restart waited for the coordinator.
3. Validator template: a gate residual names the test ID and the log line (VALIDA-009 carries it until the template changes).

## 9. Retro summary

1. 31 finding rows: round 0 has 11 (3 decided contract gaps, 4 product defects, 4 holdout-defect groups), round 1 has 12 candidates and 1 parity finding (all corrected), round 2 has 7 (1 MAJOR corrected, 4 known issues, 2 rejected).
2. Accepted: MAJOR 2, MINOR 16. Corrected 14, known issues 4, rejected 2.
3. Main causes: a holdout with defects in 99 percent of its failures, a screen layer that the reducer-level holdout did not count, six stale doc sentences after a retirement, one plain-object dictionary with two unsafe keys.
4. Main costs: implement 6.5 h, gate 1 and its fix about 2 h, the Codex stop in round 2.
5. 10 deltas (6 update, 4 add); 9 backlog lines; 8 catalog rows changed; 3 protected change requests.
