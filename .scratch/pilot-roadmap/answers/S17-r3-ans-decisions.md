# S17 round-3 Answerer decisions

## S17-R3-C6
DECISION: (a).
RULE: When a branch page request has no traversal keys, the page uses its own default bounds (at most 50 relationships and 51 nodes) and not the saved `neighbor_limit`; keep the code, and record a known issue that the branch-page section of the docs must state these defaults.
WHY: A page is an explicit "show more" step after a truncated read, the contract does not tie it to the search form, and a docs change is the cheapest to change later.
