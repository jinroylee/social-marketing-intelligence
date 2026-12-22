# Vote C4 — claude-2

Vote: **REAL**. Severity: **MAJOR**. Input: **real** (posts published by the real owners, GC1 save, live PR route over loopback; the first case uses the untouched default filter panel). Not in S18-decided.md.

Requirements
- S18-contract.md:297 (E88): "First branch page with no item and a cursor" -> `graph.branch.noItemsMore`.
- S18-contract.md:391 (P37) and AC14 (:154): the empty text "No permitted relationships match these traversal filters in this bounded selection." At the baseline (`graph_views.py:176`) it shows only for `if not graph['relationships']`.
- docs/knowledge.md:514, branch page: "The root is not an item." `pages.py` `_walk` starts with `seen=[root]`, so `memberships` never holds the root.
Code: `graph.mjs:744` counts entity members; `:749` and `:750` test `members <= 1`, which is right only if the root is a member. `graph-state.mjs:305-307` copies the wire membership and adds no root.

Own probe (`OUT/voters/C4-2/test_probe_c4.py` + `client.mjs`; the mounted client GETs each page live from the route, only envelope times move to the fake clock):
`dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=OUT/voters/C4-2/tmp OUT/voters/C4-2/test_probe_c4.py` (run review-20261222104518-6041, 1 passed). Output, query strings cut:
```
one neighbor, defaults:     route status=ok member_entities=1 member_rels=1 root_in=false cursor=false
  screen edges=1 notices=["branch_empty: No permitted relationships match these traversal filters in this bounded selection."]
one neighbor then cursor:   route status=ok member_entities=1 member_rels=1 root_in=false cursor=true   (node_limit=2)
  screen edges=1 notices=["no_items_more: This page has no items. More items can be loaded.","more: Partial view: ... Shown: 1 entities, 1 relationships. ..."]
CONTROL two neighbors:      member_entities=2 member_rels=2 cursor=false -> screen edges=2 notices=[]
CONTROL zero, complete:     status=empty members 0/0 cursor=false -> notices=["branch_empty: ..."]
CONTROL zero, cursor:       status=empty members 0/0 cursor=true  -> notices=["no_items_more: ...","more: ..."]
```
Reasoning: an account with one post is ordinary input, and its branch says that no relationship matches while its edge is on the screen. The controls show that the two notices are correct for zero items and wrong only at exactly one; the committed client fixtures hide this because they put the root in the membership.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
