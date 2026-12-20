# S16 retro notes (Retrospector, 2026-12-20)

Inputs read: `retro/S16-ledger-rows.jsonl` (38 finding rows, 9 incident rows) and `S16-ledger-counts.md`; `contracts/S16-contract.md`; `implementor/S16-plan-notes.md`, `S16-stepback.md`, `S16-r3fix-report.md`, `S16-r4fix-report.md` (parts); `reviews/S16-gate-cards.md`, `S16-contract-gaps.md`, `S16-r1` to `S16-r4` (accepted, candidates, parts of the votes); `~/smi-h2-holdout-reserved/S16/gate-1-classification.md`; the playbooks, catalog, backlog and `protected-change-requests.md`. I did not read holdout test bodies or product tests.

Deltas: `retro/S16-deltas.jsonl` (14 lines: 11 update, 3 add; no retire). The dry run of `tools/playbook_merge.py` accepted all 14 lines. Playbook cap: implementor, gate-examiner and holdout-author hold 20 active lessons, so they get updates only (3, 3, 4). Adds: hunter-L3 (7 to 8), review_lead (11 to 12), validator (6 to 7). IMPLEM-011 is now 127 words and IMPLEM-017, GATEEX-018 and HOLDOU-019 are above 65 words: shorten or split at the next checkpoint.

Limit of the evidence: the 115 holdout defects (gate-1 groups G8 to G28) have no ledger rows, so the holdout-author deltas cite gap and product rows (S16-H0-G1, S16-H0-G4, S16-H0-E90). See the backlog line on ledger rows for holdout defects.

## 1. First catch of each accepted MAJOR or BLOCKER (5 BLOCKER, 3 MAJOR)

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R1-C1 (BLOCKER) recovery read older than an applied read | implementor (checker) | The checker skipped `loadCurrent` and `keepMine` for an older read (`schedule-form-check.mjs:99`, `S16-r1/accepted.md` C1 "Checker change"). AC11 R1 and R9 already stated the rule. |
| R1-C2 (BLOCKER) oversized stored document reads unreadable, commands act on it | contract (row E12) | AC14 refuses commands on unreadable state, but E12 listed reads only and E24 tampered fields only. No row joined the byte-bound unreadable state to DC1, DC2, DC3 and tick (`S16-r1/candidates.md` C2 probe: owner-written 928,846 bytes). |
| R2-C1 (BLOCKER) damage test depends on the Python decoder depth | holdout test (gate fix G12) | G12 accepted a whole-document result for depth 10,000 on one decoder (`gate-1-classification.md` G12). The round 1 test copied the 3.12 result; 3.14 decodes the depth (`S16-stepback.md` decoder table). The verify step found it. |
| R2-C2 (BLOCKER; Validator MAJOR) explicit resend sends nothing after an edit | implementor (checker) | AC11 R3 says the resend sends the retained command, but the reducer compared the form with the payload text. The checker had only negative rules for R3 (`S16-stepback.md` form reducer). |
| R2-C3 (BLOCKER; Validator MAJOR) edit reverted to the stored value is replaced by a read | implementor | `apply()` guessed "edited since send" from text equality; IMPLEM-011 (S15) says to record the action as a fact. The step-back note then added the fact. The round 2 instruction named the phases but no end events (`S16-r2/accepted.md` C3). |
| R3-C1 (MAJOR; PARTIAL of R2-C3) | implementor (checker model) | The model copied the end points of the fact from the reducer, not from AC11 R7 (`S16-stepback.md` Round 3: with R7 end points the same budget finds depth 6 and 7). |
| R3-C6 (MAJOR; hunter MINOR) display schema lacks `supplementation_policy` | gate (E41) | E41 walks owner leaf values, but no row renders the key set of `route_authority` with the optional policies set (`contracts/S16-contract.md` E41; `S16-r3/accepted.md` C6). L4 found it. |
| R4-C4 (MAJOR; Validator MINOR; INTRODUCED-BY-CORRECTION of the E90 fix) recovery offered while a result is unknown | implementor (E90 correction) | The E90 fix kept the conflict for activate, deactivate and tick. No oracle compared the controls that `discovery.mjs` offers with the reducer guards (`S16-stepback.md` Round 4). Gap 8 (conflict with a lost command) was a gate row; the holdout E91 case ran the lost command alone. |

Result: 4 of 8 by the Implementor's checker or reducer (R1-C1, R2-C2, R2-C3, R3-C1), 1 by the Implementor's correction (R4-C4), 1 by the contract rows (R1-C2), 1 by the gate (R3-C6) and 1 by the holdout author (R2-C1). Hunters or the verify step found each one in the round after the fault: R1 L1, L2 and L3 found C1; L1 and L2 found C2; the verify step found R2-C1 and R2-C2; L1 found R2-C3; verify, L1 and L2 found R3-C1; L4 found R3-C6; L3 found R4-C4.

R3-C2 (tally MAJOR, ticket MINOR) is a known issue and is not in the table.

## 2. What worked

- The plan gate and the gap examination settled Q1 to Q13 and gaps 1 to 34 before code. The server side had one BLOCKER in round 1 (R1-C2) and one in round 2 (R2-C1, a test oracle), then one MAJOR (R3-C6, a display schema); the other BLOCKERs and MAJORs are in the client files.
- After round 2 the step-back note changed the method (a state fact, two positive oracles, a mutation per oracle). After round 3 it added the end points of the fact from the rule text. After round 4 it added `offers(state)` and an oracle for each control.
- The Validator marked its ways as non-binding and gave controls; the R4-C4 final check confirmed the single MAJOR.
- Round 3 started on a Claude lead (Codex at its usage limit): no continuation ticket and no lost cycle.

## 3. What failed

- **One module, four rounds.** `schedule-form.mjs` and `discovery.mjs` had accepted findings in rounds 1, 2, 3 and 4 (R1-C1, R2-C2, R2-C3, R3-C1, R3-C2, R4-C4). The S15 lesson (state model plus all-orders checker) was applied, and the checker still had four holes: an exemption (R1-C1), no positive oracle (R2-C2), fact end points copied from the reducer (R3-C1), no check of offered controls (R4-C4). The checker is a product test: each of its oracles needs a source in the contract text and one failing mutation.
- **Two files decided one rule.** The reducer decided when to act, the screen decided when to show a control, and no check compared them (R4-C4). The same shape as S15-R2-C3 (the active thread only).
- **A fix introduced a fault.** R3-C3 (allowance rule R1-C6 left the worker gate open, MINOR) and R4-C4 (E90 fix kept the conflict while a result is unknown, MAJOR). Both sat in a consumer or sibling file that the correction did not list; R3-C1 is a PARTIAL of R2-C3.
- **The holdout author.** 115 of 123 first-run failures were holdout defects (`gate-1-classification.md` G8 to G28): fixture infrastructure (G10 double world, G11 teardown on a closed screen, G23, G24 and G25 tables and components, G27 the freshness token), guessed layout and controls (G8, G14, G15, G22, G26), partial stub envelopes (G18, 39 tests), counts of unrelated requests (G16, G19), over-strong assertions (G13 key order, G17 empty body, G21 a negated sentence, G9 the page title), and one wrong decoder premise (G12, which later let R2-C1 escape). Lessons: HOLDOU-007 (smoke on real entry points; cite the contract clause), HOLDOU-019 (controls, envelopes, counts), HOLDOU-018 (text inside its element), HOLDOU-005 (decoder).
- **Decoder depth.** The result of a read depended on the Python minor version (R2-C1). It is caught by IMPLEM-004, GATEEX-007 and HOLDOU-005 now.
- **Model checker cost.** The default budget grew to about 5.85 million states, a 35 minute Node stage and 4.7 GB (17.3 GB before the compact store). The default had to hold each action (IMPLEM-017), so the cost lesson is a profile split (quick default, deep profile at step-back and final check), not a smaller alphabet.
- **A password in a staged log.** The psycopg traceback of a managed database test prints the connection string of its role. One such log was staged for round 4 and redacted afterwards (local test role on loopback). First occurrence: backlog, not preflight.
- **Intermittent tests.** `test_b3_r15_...` and `test_e70_dr3_...` fail at random in serial full runs (also in the S15 register line). They were recorded in `S16-known-issues.md` and not corrected.

## 4. Incidents

1. Mac restart 2026-12-18 about 20:44: it killed the second full managed run of the Implementor, left a stale lease and no agent tabs; about 23 hours lost. Further citation for the post-reboot and stale-lease lines.
2. Codex review lead: content notice in round 1; usage limit in rounds 2 and 4; round 3 ran on a Claude lead from the start. Codex stopped 3 of 4 rounds (the same count as S15).
3. Holdout author: 2 fix passes; gate 3 passed all 959 independent tests.
4. Password in a staged full-suite log (round 4); intermittent tests; checker budget (see section 3).

## 5. Retro summary

1. 38 finding rows: 36 accepted, 2 rejected; by ticket severity BLOCKER 5, MAJOR 3, MINOR 21 (19 in rounds, 2 in the parity check) and 7 unrated round 0 rows. Rounds 1 to 4: 13 fixed, 14 known issues (all MINOR), 2 rejected; the parity check adds 2 known issues.
2. Main cause: a client state machine in two files, with a checker that tested transitions but not its own oracles or the offered controls.
3. Main costs: a Mac restart (23 hours), Codex stopping 3 of 4 rounds, a 35 minute checker stage and 115 holdout defects in gate 1.
4. 14 deltas (11 update, 3 add); promotion proposals are in the Retrospector summary.
