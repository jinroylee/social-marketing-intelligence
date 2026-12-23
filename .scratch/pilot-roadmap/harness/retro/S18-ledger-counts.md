# S18 ledger counts

Source: `harness/retro/S18-ledger-rows.jsonl` (type finding, rounds 1 to 3 from `python3 tools/tally.py reviews/S18-rN`). Accepted = vote_result ACCEPT or ANSWERER (a PRODUCT DECISION vote that the tally sent to the Answerer; recorded, not rejected). Every candidate had votes of claude-1, claude-2 and the Validator. Round 3 includes C6 and C7 (Validator parity findings V1 and V2, voted by 2 fresh Claude voters in the extra task S18-r3-vparity). The Codex and Claude fallback split of the review leads is in the incident rows.

| Round | Raised | Accepted | Rejected | Accepted by severity (ticket) | Rejected by severity (proposed) | Accepted by tag |
|---|---|---|---|---|---|---|
| 1 | 8 | 8 | 0 | BLOCKER 3, MINOR 5 | none | behaviour-change 2, composition-order 2, hostile-input 2, registry-drift 1, spec-intent 1 |
| 2 | 6 | 5 | 1 | MAJOR 4, MINOR 1 | MINOR 1 | behaviour-change 1, composition-order 1, spec-intent 3 |
| 3 | 7 | 7 | 0 | MAJOR 3, MINOR 4 | none | composition-order 1, doc-drift 1, registry-drift 1, spec-intent 4 |
| Total | 21 | 20 | 1 | BLOCKER 3, MAJOR 7, MINOR 10 | MINOR 1 | behaviour-change 3, composition-order 4, doc-drift 1, hostile-input 2, registry-drift 2, spec-intent 8 |

Outcome per round (implementor_response):

| Round | Fixed | Known issue | Rejected | Fixed by severity | Known issues by severity |
|---|---|---|---|---|---|
| 1 | 8 | 0 | 0 | BLOCKER 3, MINOR 5 | none |
| 2 | 4 | 1 | 1 | MAJOR 4 | MINOR 1 |
| 3 | 3 | 4 | 0 | MAJOR 3 | MINOR 4 |
| Total | 15 | 5 | 1 | BLOCKER 3, MAJOR 7, MINOR 5 | MINOR 5 |

Rows outside the review rounds (not in the table above):

- Round 0 (holdout gates): 15 rows. Product defects G1, G2, G3 (ACCEPT, fixed in f5a7b4a5). Contract gaps G4 to G13 and K1, K2 (12 rows, DECIDED by the coordinator as S18-GF4 to GF15; G4, G7, G9, G10, G11, G13 and K2 changed code or docs, G5, G6, G8, G12 and K1 changed only the contract and the tests). Severity is not rated (null). The id G1 to G13 is the group number of `gate-1-classification.md`; K1 and K2 are the groups of `gate-2-classification.md`. The gate decision number is GFn with n = group number for G1 to G13, GF14 = K1, GF15 = K2. The gate-1 groups G14 to G39 and the gate-2 groups H1 to H4 and the 2 gate-3 failures are holdout-test defects: no row.
- Parity check: 4 rows (S18-P3 to S18-P6; the Validator findings V1 and V2 are the rows S18-R3-C6 and S18-R3-C7). All MINOR; P3, P4 and P5 are known issues, P6 is fixed by coordinator decision (commit 2b38fe70). The votes object holds only the Validator finding. `reviews/S18-known-issues.md` names P3 to P5 as S18-R3-P3 to P5; the rows use the S16 style `S18-Pn`.
- Incident rows: 10 (round 0: 6, round 1: 1, round 2: 3).

Notes:
- Round 1: all 8 accepted and fixed in S18-r1fix. C1, C2 and C3 are BLOCKER by the tally (Validator MAJOR). C7 went to the Answerer (tally ANSWERER: the Validator voted PRODUCT DECISION; both Claude voters NOT REAL; tally severity null, ticket severity MINOR as in the Validator vote); the Answerer chose option a (rule S18-R1-C7) and it was fixed. C5 is PRE-EXISTING (the old owner read decodes the same timestamp).
- Round 2: C1 to C4 fixed in S18-r2fix (all MAJOR; C1 tally MAJOR, Validator MINOR). C2 needed an Answerer decision (option a, rule S18-R2-C2): the correction instruction named a decision that did not exist yet, see the incident row. C5 is rejected (1 REAL, 2 NOT REAL; it is the same class as the known limit "KnowledgeGraph.read created_at" of S17: PRE-EXISTING). C6 is a known issue (MINOR, synthetic fixture).
- Round 3: C1 (MAJOR by the tally, Validator MINOR), C6 and C7 (MAJOR) fixed in S18-r3fix. C2 to C5 are known issues (MINOR). C6 and C7 were found by the Validator parity check (not by a hunter; raised_by validator, lens parity). No round 4.
- fix_commits lists the fix commit of each report (failing-test commits are not listed). Round 0 commits: f5a7b4a5 (GF1 to GF4, GF7, GF9 to GF11, GF13), 9902be0d (decision commit of GF5, GF6, GF8, GF12: no code change), a99ff413 (GF14 decision commit, no code change), 958ed493 (GF15). The commit 2b38fe70 of P6 is a test-only commit (no product change, so no failing step).
- Origin and escaped (soft, coordinator-unverified): R2-C3 PARTIAL of R1-C3 (Enter on a button inside a list row; the round 1 class check named the key handlers of list rows; regression_of_round 1); R1-C8 escaped from the gate item S18-H0-G3 (GF3 fixed the null coded field, but the record renderer dropped a missing key before the leaf rule ran; regression_of_round null, as S16-R2-C1 from S16-H0-G1). Considered and not marked: R2-C5 (same class as R1-C5, but rejected, so nothing escaped) and R2-C2 (candidate text: "new event-pair evidence, distinct from accepted C1 and C2"). No finding is INTRODUCED-BY-CORRECTION by the candidate texts.
- A rejected row has ticket_severity null and validator_severity null, as the S13, S15 and S16 rejected rows.
- Holdout gates: gate 1 had 110 failures (108 Python, 2 Node): 3 product defects, 20 contract-gap tests in 10 groups, 87 holdout-test defects. Gate 2 had 9 failures (5 contract-gap tests in 2 groups K1 and K2, 4 holdout defects). Gate 3 had 2 failures, both holdout defects. A fourth run of those 2 tests passed. Totals: 121 failures, 93 holdout-test defects (77 percent), 3 product defects, 25 contract-gap tests.
- No incident row for database connection drops between a holdout gate run and an Implementor full run: the gate logs hold no connection error and no S18 file records one. No incident row for the model checker budget: the default profile stayed within 166 to 284 s.

Implementor response of all S18 findings in rounds 1 to 3: fixed 15, known_issue 5, rejected 1.
Origin of the S18 findings in rounds 1 to 3: PARTIAL 1, null 20.

Verified against tools/tally.py: yes
Check: for N = 1 to 3 the vote_result, severity, validator_severity and votes of the ledger rows were taken from `python3 tools/tally.py reviews/S18-rN` by the generator script and re-checked by a second script (ids unique, key order equal to the S16 rows, evidence paths exist, every fix commit is in `git log`); the counts above are computed from the JSONL file.
