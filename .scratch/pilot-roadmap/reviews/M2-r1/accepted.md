# M2 round 1 accepted findings (reviews/M2-r1/)

Votes: two voters of the review lead and the Validator for each candidate. The Codex Sol lead made the plan gate, the hunts, the merge and the C1 and C2 votes; the Claude Opus fallback lead made the C4 votes. C3 has four reviewer votes (`C3-vote-rule.md`). The correction instructions in `validator-vote.md` bind, except the parts that it marks non-binding. The decisions in `reviews/M2-constraints.md` bind.

| ID | Result | Fix |
| --- | --- | --- |
| C1 | accepted, 3 of 3 REAL, MINOR | During one `compose`, each variable that `model_env` or `endpoint_env` names is read one time. The checked value is the value in the route, the transport and the digest. |
| C2 | accepted, 3 of 3 REAL; BLOCKER, BLOCKER, MAJOR. MAJOR counts (harness v2.1 4.3, the lower severity); `tools/tally.py` prints BLOCKER, because it takes the most common one. PRE-EXISTING, but M2 AC11 names the behaviour and M2 extends its reach | `timeout_seconds` limits the full reply, also when the status line, a header, a `100 Continue` reply, a chunk-size line or a trailer arrives in pieces. |
| C3 | not accepted: 2 REAL, 2 NOT REAL, Validator NOT REAL | None. Known limit: MR8 shows a damaged stored `endpoint` string as it is stored, as the neighbour text fields do. |
| C4 | accepted, 3 of 3 REAL, MINOR | The six sentences that the Validator lists are gone, or they name the two marks. |

Class rule: fix each instance of the class and list it in the report.

After the focused check (`focused-check.md`, no findings): C1, C2 and C4 are corrected at `0adadb77`. The ticket M2-r1fix changes only the time limit of one C2 test and two texts (M2-C9).
