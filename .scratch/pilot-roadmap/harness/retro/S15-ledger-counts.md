# S15 ledger counts

Source: `harness/ledger.jsonl` rows with `"ticket": "S15"` (type finding). Accepted = vote_result ACCEPT. Round 1 votes: Codex voters for C1 to C3, Claude voters for C4 to C6. Rounds 2 to 4: the Claude fallback review lead voted (claude-1, claude-2).

| Round | Raised | Accepted | Rejected | Accepted by severity (ticket) | Rejected by severity (tally) | Accepted by tag |
|---|---|---|---|---|---|---|
| 1 | 6 | 6 | 0 | BLOCKER 1, MAJOR 2, MINOR 3 | none | composition-order 1, doc-drift 2, hostile-input 1, spec-intent 2 |
| 2 | 7 | 7 | 0 | MAJOR 3, MINOR 4 | none | composition-order 4, hostile-input 2, spec-intent 1 |
| 3 | 10 | 9 | 1 | MAJOR 1, MINOR 8 | MINOR 1 | behaviour-change 4, composition-order 3, hostile-input 1, registry-drift 1 |
| 4 | 1 | 1 | 0 | MAJOR 1 | none | composition-order 1 |
| Total | 24 | 23 | 1 | BLOCKER 1, MAJOR 7, MINOR 15 | MINOR 1 | behaviour-change 4, composition-order 9, doc-drift 2, hostile-input 4, registry-drift 1, spec-intent 3 |

Outcome per round (implementor_response):

| Round | Fixed | Known issue | Rejected | Fixed by severity | Known issues by severity |
|---|---|---|---|---|---|
| 1 | 6 | 0 | 0 | BLOCKER 1, MAJOR 2, MINOR 3 | none |
| 2 | 4 | 3 | 0 | MAJOR 3, MINOR 1 | MINOR 3 |
| 3 | 1 | 8 | 1 | MAJOR 1 | MINOR 8 |
| 4 | 1 | 0 | 0 | MAJOR 1 | none |
| Total | 12 | 11 | 1 | BLOCKER 1, MAJOR 7, MINOR 4 | MINOR 11 |

Notes:
- Round 1: C1 to C6 accepted and fixed in S15-r1fix. C3 followed the Answerer rule S15-R1-C3.
- Round 2: C1, C2, C3, C6 fixed in S15-r2fix (C6 and C1 share the fix commit fc882b55). C4, C5, C7 are known issues.
- Round 3: C1 fixed in S15-r3fix (partial, commit 6b6d48c1) and S15-r4fix (0844f71a). C2 to C8 and C10 are known issues. C9 rejected (tally 2 NOT REAL of 3). C8 was accepted 2 of 3 (the Validator voted NOT REAL); its tally severity is MINOR and its validator_severity is null.
- Round 4: C1 fixed in S15-r4fix (0844f71a), the PARTIAL of round 3 C1.
- A rejected row has ticket_severity null and validator_severity null, as the S13 rejected rows.
- fix_commits lists the "fix" column commits of implementor/S15-rNfix-report.md (failing-test commits are not listed). Round 1 C1 and C2 also list the shared docs commit 08ec555a and the contract commit 97374a11; C3 lists the contract commit 9172201d, because the report names them in the fix column of the finding or in a row for C1 and C2. The round 2 docs commit 3164a1f9 and contract commit a9a34f7e name no finding in the report and are not listed. The checker commit badbc5f5 (round 3) changes only the checker and is not listed.
- Findings with status fixed and an empty fix_commits list: none.
- Line numbers of the round 2 findings C1 (no line), C2, C3, C5, C6 (no line) and C7 are "about" values or function names in the candidates file.

Implementor response of all S15 findings: fixed 12, known_issue 11, rejected 1.
Origin of all S15 findings: IN-SCOPE-ACCEPTED-CLASS 1, INTRODUCED-BY-CORRECTION 1, PARTIAL 3, null 19.
Incident rows: 9 (round 1: 3, round 2: 2, round 3: 2, round 4: 2).

Verified against tools/tally.py: yes
Check: for N = 1 to 4 the count by (result, severity) of the ledger rows equals the count that `python3 tools/tally.py reviews/S15-rN` gives, and the severity, validator severity, votes and result of each row agree with it. Mismatches: none.
