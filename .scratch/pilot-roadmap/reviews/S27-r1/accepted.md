# S27 round 1 accepted findings (reviews/S27-r1/)

Tally: `python3 tools/tally.py reviews/S27-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts and the merge). Correction instructions are in reviews/S27-r1/validator-vote.md (read it) and the candidate text in reviews/S27-r1/candidates.md. Round 1 corrects every accepted finding, MINOR included. No BLOCKER and no MAJOR.

| ID | Tally severity | Result |
|---|---|---|
| C1 | MINOR (3 REAL) | fix (one class with C2: instants and stored scope checks) |
| C2 | MINOR (3 REAL; synthetic input) | fix with C1 |
| C3 | MINOR (3 REAL; synthetic input) | fix (a saved assertion or metric reference that the workspace does not have must read as unreadable support, not as available support) |
| C4 | MINOR (tally: 2 REAL, 1 NOT REAL; ACCEPT by the rule) | fix as the Validator's instruction for C4 says (a version text outside 1 to 200 characters reads as `task_value_unreadable`; the reply budget does not change) |
| C5 | MINOR (3 REAL; document drift) | fix |
| C6 | MINOR (3 REAL; document drift) | fix |

Class rule: for each finding fix every instance of its class (every place that parses an instant or decodes a stored scope, support reference or version text in the S27 read and admission paths; every document that states the same fact).
