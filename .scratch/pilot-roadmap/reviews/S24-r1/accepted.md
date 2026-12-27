# S24 round 1 accepted findings (reviews/S24-r1/)

Tally: `python3 tools/tally.py reviews/S24-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts and the merge). Correction instructions are in reviews/S24-r1/validator-vote.md (read it; where it says "only if the tally accepts", the tally accepts) and the candidate text in reviews/S24-r1/candidates.md. Decision S24-D8 in reviews/S24-constraints.md binds (C2 clarification, C5 option B with entry T23, the C4/C5 class). Round 1 corrects every accepted finding, all MINOR.

| ID | Tally severity | Result |
|---|---|---|
| C1 | MINOR (3 REAL; synthetic) | fix: damaged judgments give `withheld`, not `not_assessable` |
| C2 | MINOR (2 REAL, 1 NOT REAL) | fix per S24-D8 (clarification of S24-G27/G28) |
| C3 | MINOR (3 REAL; synthetic; paging class pre-existing in older owners) | fix the S24 instance: a null `recorded_at` must not give 503 on the shift assessment list; list other S24 paging instances; older owners stay |
| C4 | MINOR (3 REAL; docs) | fix every instance of the class (S24-D8) |
| C5 | MINOR (3 REAL; docs) | fix by S24-D8 (ADR 0021 amendment, entry T23) |

Class rule: for each finding fix every instance of its class; list each instance in the report. The three non-blocking plan-gate intent questions (PG2 lone surrogate in request_id, PG4 MC8 route precedence, PG5 marker or null per damaged leaf) are backlog only: no change now.
