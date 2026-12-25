# S30 round 1 accepted findings (reviews/S30-r1/)

Tally: `python3 tools/tally.py reviews/S30-r1` (2 Claude-voter votes and 1 Validator vote per candidate; the Codex Sol lead wrote the plan gate, the hunts, the merge and the 18 votes; the Validator voted in reviews/S30-r1/validator-vote.md with correction instructions). No PRODUCT DECISION vote; no Answerer decision is needed.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MINOR | fix (below-floor LR1 answers replace visible campaign data) |
| C2 | BLOCKER | MAJOR | fix (pending pre-receipt history reads swallow the receipt first-page refresh) |
| C3 | MINOR | MINOR | fix; the contract definition "Tolerant fetch rule" is edited in the same correction (it prescribes `isfinite` only, which cannot give the AC11 result) |
| C4 | MINOR | MINOR | fix |
| C5 | MINOR | NOT REAL | fix as the tally accepts (2 REAL, 1 NOT REAL): follow the Validator correction text where it names the checker event; the mutant that the checker must find is named in the candidate |
| C6 | MINOR | MINOR | fix |
| C7 | MINOR | MINOR | fix: four catalog codes escape, not three (also `invalid_product_specificity`) |
| C8 | MINOR | MINOR | fix |
| C9 | MINOR | MINOR | fix: the recovery text must also say that an LR1 read applies after the discard (discard and write again is not sufficient) |

Also in this correction: the known open item E179 of reviews/S30-decided.md (four concurrent calls: two LR3 reads, one LC2 command, one LR5 read; a lock conflict still gives 503 to the LR3 reads).

Round 1 corrects every accepted finding, MINOR included. Round 2 and 3 correct only MAJOR and BLOCKER. Follow the Validator correction instruction in validator-vote.md for each finding.
