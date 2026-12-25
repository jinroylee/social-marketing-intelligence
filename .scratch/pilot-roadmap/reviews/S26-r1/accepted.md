# S26 round 1 accepted findings (reviews/S26-r1/)

Tally: `python3 tools/tally.py reviews/S26-r1` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex Sol lead wrote the plan gate, the hunts, the merge and the 14 votes; the Validator voted in reviews/S26-r1/validator-vote.md with correction instructions).

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MINOR | MINOR | fix (synthetic input; pre-existing class; Validator correction instruction names every layer) |
| C2 | MINOR | MINOR | fix |
| C3 | MINOR | MINOR | fix (synthetic input; pre-existing class) |
| C4 | MINOR | MINOR | fix (synthetic input; pre-existing class) |
| C5 | MINOR | MINOR | fix |
| C6 | MINOR | MINOR | fix |
| C7 | MINOR | MINOR | fix |

Round 1 corrects every accepted finding, MINOR included. Round 2 and 3 correct only MAJOR and BLOCKER. No Answerer decision is needed (no PRODUCT DECISION vote). Coordinator decision: for C1, C3 and C4 (a stored value that SQL damaged and that the S26 tolerant reads must show as the unreadable marker), follow the Validator correction instruction in validator-vote.md for the class; the old strict code that the base shared is changed only where the S26 tolerant interface (the reads SR1 to SR4 and the saved claim of SC1) reads the value; no other owner behavior changes and no existing test is edited (if one must change, return QUESTION first).
