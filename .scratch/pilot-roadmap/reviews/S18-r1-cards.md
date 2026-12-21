# S18 round 1 cards (product decisions). Decide. Short rules in ASD-STE100.
Ticket S18: the interactive graph screen for a saved knowledge-graph search. When a graph read fails, the server names a retry kind: `same-read` (the same read may work again) or another kind. Earlier decision (binding, S18-G16): the screen shows the `retry` control when the retry kind is `same-read`, and `reload` for each other retry kind.

## S18-R1-C7 — A search that is not found
Problem found: the server answers an unknown or foreign search ID with the code `not_found` and the retry kind `same-read`. The screen offers `reload` for this code (an exception that the rule above does not list), not `retry`. Both controls read the search header again.
(a) Follow the rule: `not_found` with `same-read` shows `retry`, like every `same-read` code.
(b) Keep the exception: `not_found` shows `reload`; the rule text and the tests name this exception.
Proposal: (a).
