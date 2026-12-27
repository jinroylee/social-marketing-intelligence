# S23 round 1 accepted findings (reviews/S23-r1/)

Tally: `python3 tools/tally.py reviews/S23-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts and the merge). Correction instructions are in reviews/S23-r1/validator-vote.md (read it) and the candidate text in reviews/S23-r1/candidates.md. Decision S23-D11 in reviews/S23-constraints.md binds (ratio domain and the contract text edits of the plan-gate rows). Round 1 corrects every accepted finding, MINOR included.

| ID | Tally severity | Result |
|---|---|---|
| C1 | MAJOR (3 REAL; real input; a second trigger of the same guard, a lost body, also hides `metric_value_missing`) | fix every trigger of the guard (class rule: every place where an unrelated unknown-time capture or lost body suppresses a required limitation) |
| C2 | MINOR (3 REAL; synthetic) | fix (unreadable method name, significance or uncertainty makes the comparison unreadable) |
| C3 | MINOR (3 REAL; synthetic) | fix (a malformed notification `created_at` must not raise `psycopg.DataError`; the whole `/inbox` page must not give 503) |
| C4 | MINOR (3 REAL; rare input) | fix (page-boundary deadline reports waiting=0 although engagement work is unread) |
| D11 | decision | ratio domain and contract text edits as S23-D11 says |

Class rule: for each finding fix every instance of its class; list each instance in the report.
