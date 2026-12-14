# S14 ledger counts

Source: `harness/ledger.jsonl` rows with `"ticket": "S14"` (type finding). Accepted = vote_result ACCEPT. ANSWERER rows are product decisions and are not counted as accepted.

| Round | Raised | Accepted | Answerer | Rejected | Accepted by severity (ticket) | Accepted by tag |
|---|---|---|---|---|---|---|
| 1 | 11 | 10 | 1 | 0 | MAJOR 4, MINOR 6 | behaviour-change 2, doc-drift 1, hostile-input 4, spec-intent 3 |
| 2 | 5 | 5 | 0 | 0 | MINOR 5 | composition-order 1, doc-drift 2, hostile-input 2 |
| Total | 16 | 15 | 1 | 0 | MAJOR 4, MINOR 11 | behaviour-change 2, composition-order 1, doc-drift 3, hostile-input 6, spec-intent 3 |

The Answerer row is S14-R1-C5 (tally severity BLOCKER, validator MAJOR, decision a). It was corrected in round 1, so round 1 corrected all 11 findings.

Implementor response of all S14 findings: fixed 11, known_issue 5.
Origin of all S14 findings: PARTIAL 3, null 13.
Incident rows: 12.

Check: the severity, validator severity, votes and vote_result of each row agree with `python3 tools/tally.py reviews/S14-rN` for N = 1 and 2 (the ANSWERER row carries the Answerer decision). Mismatches: none.
