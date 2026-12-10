# S13 ledger counts

Source: `harness/ledger.jsonl` rows with `"ticket": "S13"` (type finding). Accepted = vote_result ACCEPT. ANSWERER rows are product decisions and are not counted as accepted.

| Round | Raised | Accepted | Answerer | Rejected | Accepted by severity (ticket) | Accepted by tag |
|---|---|---|---|---|---|---|
| 1 | 7 | 6 | 1 | 0 | MINOR 6 | composition-order 1, hostile-input 4, spec-intent 1 |
| 2 | 14 | 13 | 1 | 0 | MAJOR 3, MINOR 10 | composition-order 2, doc-drift 1, hostile-input 5, registry-drift 1, spec-intent 2, test-gap 2 |
| 3 | 2 | 2 | 0 | 0 | MAJOR 1, MINOR 1 | hostile-input 1, registry-drift 1 |
| 4 | 10 | 8 | 0 | 2 | MAJOR 1, MINOR 7 | composition-order 1, doc-drift 1, hostile-input 1, spec-intent 1, test-gap 4 |
| 5 | 4 | 4 | 0 | 0 | MINOR 4 | hostile-input 1, test-gap 3 |
| Total | 37 | 33 | 2 | 2 | MAJOR 5, MINOR 28 | composition-order 4, doc-drift 2, hostile-input 12, registry-drift 2, spec-intent 4, test-gap 9 |

Implementor response of all S13 findings: decided 2, fixed 16, known_issue 17, rejected 2.
Origin of all S13 findings: INTRODUCED-BY-CORRECTION 4, PARTIAL 8, null 25.
Incident rows: 10.

Check: the vote_result of each row agrees with `python3 tools/tally.py reviews/S13-rN` for N = 1 to 5 (ANSWERER rows carry the Answerer decision). Mismatches: none.
