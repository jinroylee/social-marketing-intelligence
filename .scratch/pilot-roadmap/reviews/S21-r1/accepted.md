# S21 round 1 accepted findings (reviews/S21-r1/)

Tally: `python3 tools/tally.py reviews/S21-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts, the merge and the 16 votes; the Validator voted in reviews/S21-r1/validator-vote.md with correction instructions). C2 and C3 received a PRODUCT DECISION vote and went to the Answerer (answers/S21-r1-ans-decisions.md).

| ID | Tally severity | Result |
|---|---|---|
| C1 | MINOR | fix: the checker alphabet gets the `ended` event with reason `unavailable` and a named mutation that ignores it |
| C2 | MINOR (Answerer decision S21-R1-C2 a; the two Claude votes said BLOCKER, the Validator MINOR) | fix: the checker writes one line per distinct set of offered controls with the count of reached states; the check in each state and the totals stay |
| C3 | MINOR (Answerer decision S21-R1-C3 a) | no product change: a window imported at a clock value equal to the cursor read time counts as covered; add a test that fixes this behaviour; document the known limit in docs/monitoring.md and in the contract (History frontier definition and AC3) |
| C4 | MINOR (2 REAL votes, 1 NOT REAL) | fix as the tally accepts: follow the Validator correction instruction (roll back the series savepoint when any point of its result fails `valid_point`, keep the valid points; AC7 last bullet); the case of a write with valid points stays as it is |
| C5 | MINOR | fix (E66: an unknown status draws no number) |
| C6 | MINOR | fix (docs/local-review.md:666 against FR1 to FR3) |
| C7 | MINOR | fix (docs point lists `method_version`, which `valid_point` refuses) |
| C8 | MINOR | fix (client AGENTS.md omits the GF6b `data-monitoring-panel` exception) |

Round 1 corrects every accepted finding, MINOR included. Round 2 and 3 correct only MAJOR and BLOCKER. Follow the Validator correction instruction in validator-vote.md for each finding, and the Answerer rule for C2 and C3.

## Answerer rules (quoted word for word from answers/S21-r1-ans-decisions.md)

- S21-R1-C2: The history checker writes, for each class of state, one line for each distinct set of offered controls with the number of reached states that have it, keeps the check in each state and keeps the total per control.
- S21-R1-C3: A window imported at a clock value equal to the cursor read time counts as covered by the frontier, a test fixes this behaviour, and `docs/monitoring.md` and the contract (History frontier definition and AC3) state it as a known limit of the clock resolution.
