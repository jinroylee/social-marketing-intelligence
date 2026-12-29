# S28 round 1 accepted findings (reviews/S28-r1/)

Votes: 2 Claude voters and the Validator for each candidate; the Codex Sol lead made the plan gate, the hunts and the merge. The correction instructions in `validator-vote.md` bind, except the parts that it marks non-binding. The decisions in `reviews/S28-constraints.md` bind, also S28-D1 to D11.

| ID | Result (3 of 3 REAL, MINOR) | Fix |
| --- | --- | --- |
| C1 | accepted | An unreadable value under a key that the reader does not use causes no refusal. One rule for the collector and the mapper. The E48 refusals stay. The last value of a duplicate key counts (S28-D9). |
| C2 | accepted | Stored `field_support` is unreadable when `unsupported` is not the list of the capability entry of the route, or when `requested` is not the saved record bound (S28-D7). Only this member shows the marker. |
| C3 | accepted | A recovered `selected` step of a retired version stops with `capability_unavailable` before a request. A request that was already dispatched keeps the E93 result. |
| C4 | accepted | The sentence of `docs/source-integrations.md:215` states the empty list exception. |

Class rule: fix each instance of the class and list it in the report. The two E48 test inputs that the Validator names (`tests/test_s28_route.py`, `tests/test_s28_plans.py`) may change to a requested key for `post_history`; the expected values stay. Both files are new in S28.

Contract additions of this round: S28-D3 to D8 and D10 need the tests that they name. S28-D11 is a note for the sign-off pack.
