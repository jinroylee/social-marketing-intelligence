# S22 round 1 accepted findings (reviews/S22-r1/)

Tally: `python3 tools/tally.py reviews/S22-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts and the merge). Correction instructions are in reviews/S22-r1/validator-vote.md (read it) and the candidate text in reviews/S22-r1/candidates.md. Decisions S22-R1D1 and S22-R1D2 in reviews/S22-constraints.md bind (they settle C3 and the question outside the candidates). Round 1 corrects every accepted finding, MINOR included.

| ID | Tally severity | Result |
|---|---|---|
| C1 | MINOR (Validator: also `metric_observations.measured_at`, which the candidate does not list; fix every stored timestamp decoded in the S22 damage paths) | fix |
| C2 | MINOR | fix (a structured stored policy reference must not crash the damage predicate) |
| C3 | MINOR after decision (tally: 2 REAL, 1 PRODUCT DECISION) | fix as S22-R1D1 says |
| C4 | MINOR (document drift) | fix (the screen-state documents must say what the code does about source-free retention) |
| D2 | MINOR (outside the candidates) | fix as S22-R1D2 says: a new IC1 with a damaged KB row gives 409 `monitoring_state_unreadable`, no row, instead of 503 |

Class rule: for each finding fix every instance of its class (every place that decodes a stored timestamp or policy in the S22 damage paths; every place that decides damaged versus lost; every document that states the same fact).
