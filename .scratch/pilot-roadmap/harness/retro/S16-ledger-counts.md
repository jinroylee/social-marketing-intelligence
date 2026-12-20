# S16 ledger counts

Source: `harness/retro/S16-ledger-rows.jsonl` (type finding, rounds 1 to 4 from `python3 tools/tally.py reviews/S16-rN`). Accepted = vote_result ACCEPT or ANSWERER (a PRODUCT DECISION vote that the tally sent to the Answerer; recorded, not rejected). Every candidate had votes of claude-1, claude-2 and the Validator. The Codex and Claude fallback split of the review leads is in the incident rows.

| Round | Raised | Accepted | Rejected | Accepted by severity (ticket) | Rejected by severity (proposed) | Accepted by tag |
|---|---|---|---|---|---|---|
| 1 | 7 | 7 | 0 | BLOCKER 2, MINOR 5 | none | behaviour-change 1, doc-drift 2, hostile-input 3, spec-intent 1 |
| 2 | 8 | 8 | 0 | BLOCKER 3, MINOR 5 | none | behaviour-change 2, doc-drift 2, hostile-input 1, spec-intent 2, test-gap 1 |
| 3 | 9 | 7 | 2 | MAJOR 2, MINOR 5 | MINOR 2 | behaviour-change 1, composition-order 1, doc-drift 1, registry-drift 2, spec-intent 1, text-unicode 1 |
| 4 | 5 | 5 | 0 | MAJOR 1, MINOR 4 | none | composition-order 1, hostile-input 1, registry-drift 1, spec-intent 2 |
| Total | 29 | 27 | 2 | BLOCKER 5, MAJOR 3, MINOR 19 | MINOR 2 | behaviour-change 4, composition-order 2, doc-drift 5, hostile-input 5, registry-drift 3, spec-intent 6, test-gap 1, text-unicode 1 |

Outcome per round (implementor_response):

| Round | Fixed | Known issue | Rejected | Fixed by severity | Known issues by severity |
|---|---|---|---|---|---|
| 1 | 7 | 0 | 0 | BLOCKER 2, MINOR 5 | none |
| 2 | 3 | 5 | 0 | BLOCKER 3 | MINOR 5 |
| 3 | 2 | 5 | 2 | MAJOR 2 | MINOR 5 |
| 4 | 1 | 4 | 0 | MAJOR 1 | MINOR 4 |
| Total | 13 | 14 | 2 | BLOCKER 5, MAJOR 3, MINOR 5 | MINOR 14 |

Rows outside the review rounds (not in the table above):

- Round 0 (holdout gates): 7 rows (the gap row G5 was merged into the E90 row): product defects G1, G2 (ACCEPT, fixed in cf67a4ab); contract gaps G3, G4, G6, G7 (DECIDED by the coordinator, fixed); E90 reducer defect (ACCEPT, fixed in 13f0597f). Severity is not rated (null). G5 and S16-H0-E90 describe the same E90 behaviour: G5 is the contract question, S16-H0-E90 is the reducer defect.
- Parity check: 2 rows (S16-P1, S16-P2), both MINOR, known issues; the votes object holds only the Validator finding.
- Incident rows: 9 (round 0: 2, round 1: 1, round 2: 1, round 3: 2, round 4: 2, no round: 1).

Notes:
- Round 1: all 7 accepted and fixed in S16-r1fix. C2 went to the Answerer (tally ANSWERER: the Validator voted PRODUCT DECISION); C3, C4 and C6 passed by vote and the Answerer decided the open product question of each (rules S16-R1-C2, C3, C4, C6). C3, C4 and C6 are marked PRE-EXISTING by the hunters.
- Round 2: C1, C2, C3 fixed in S16-r2fix. C4 to C8 are known issues (MINOR, v2.1 4.2). C1 and C2 came from the verify step of round 1, not a hunter (raised_by verifier). Tally severity: C2 and C3 BLOCKER, Validator MAJOR.
- Round 3: C1 (MAJOR, PARTIAL of R2-C3) and C6 (MAJOR) fixed in S16-r3fix. C2, C3, C4, C7, C8 are known issues. C4 had a PRODUCT DECISION vote (tally ANSWERER) and was recorded as a known issue without a card. C5 and C9 are rejected (2 NOT REAL of 3). C1 came from verify-r2 and L1 and L2.
- Round 4: C4 (MAJOR by tally, Validator MINOR) fixed in S16-r4fix and confirmed by the Validator final check. C1, C2, C3, C5 are known issues.
- A rejected row has ticket_severity null and validator_severity null, as the S13 and S15 rejected rows.
- fix_commits lists the fix commit of each report (failing-test commits are not listed). Round 0 commits: cf67a4ab (G1, G2), 73b5699c (G3, G4), 13f0597f (G5, E90), b457d9ab (G6, decision commit), 26d65c22 (G7).
- Origin and escaped (soft, coordinator-unverified): R3-C1 PARTIAL of R2-C3 (regression_of_round 2); R3-C3 INTRODUCED-BY-CORRECTION of R1-C6 (the round 1 allowance rule made the worker gate pass); R4-C4 INTRODUCED-BY-CORRECTION of the round 0 E90 fix (the conflict kept for activate, deactivate and tick); R2-C1 escaped from the holdout gate (G12 accepted a whole-document result on one decoder, escaped_from names G1, the damaged-field class).

Implementor response of all S16 findings in rounds 1 to 4: fixed 13, known_issue 14, rejected 2.
Origin of the S16 findings in rounds 1 to 4: INTRODUCED-BY-CORRECTION 2, PARTIAL 1, null 26.

Verified against tools/tally.py: yes
Check: for N = 1 to 4 the vote_result, ticket_severity, validator_severity and votes of the ledger rows were taken from `python3 tools/tally.py reviews/S16-rN` by the generator script; the counts above are computed from the JSONL file.
