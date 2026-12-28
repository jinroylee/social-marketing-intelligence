# S29 round 1 accepted findings (reviews/S29-r1/)

Tally: `python3 tools/tally.py reviews/S29-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts and the merge). Correction instructions are in reviews/S29-r1/validator-vote.md (read it) and the candidate text with the reproductions is in reviews/S29-r1/candidates.md. The decisions in reviews/S29-constraints.md bind (S29-D1 to S29-D9; S29-D9(5), the floor and the page numbers of the inbox reducer, stays).

| ID | Tally severity | Result |
|---|---|---|
| C1 | BLOCKER (3 REAL; real input; the Validator says MAJOR) | fix: an inspector read answer changes nothing when a read with a higher number was already applied, or when its number is below the floor of the last receipt; each writing path (`show` in `openInspector`; success and `not_found` in `rereadInspector`); also the markRead then markUnread case |
| C2 | MINOR (3 REAL; synthetic) | fix: a saved receipt is returned only when each leaf has the form that its command writes; otherwise the existing rebuild from the current rows (status 200, no write) |
| C3 | MINOR (3 REAL; docs) | fix: the two sentences of docs/monitoring.md that state the retired inbox order |

Class rule: for each finding fix every instance of its class; list each instance in the report. Validator correction instructions are consistent with the Answerer decisions and with S29-D1 to S29-D9 (none is superseded). The Validator's non-binding notes (the lease check of `reread` after a 10 s read; an `event_id` equals the target check; applying the docs pattern to all AC21 documents) are optional; the report says what was done with each. Plan-gate residual questions and the coverage gap in reviews/S29-r1/plan-gate.md are backlog only.
