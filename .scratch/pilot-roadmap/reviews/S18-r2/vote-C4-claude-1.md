# Vote C4 — claude-1
Vote: REAL. Severity: MAJOR. Input: REAL (F1 fixture posts made by the real owners, search saved through GC1, pages read through PR over loopback HTTP; the client's own default query for case 1).
Requirements: contract P37 (line 391): `graph.branch.empty` is the *Empty* text "No permitted relationships match ..." (AC14); the retired page showed it only for `if not graph['relationships']` (6ae04fc7 graph_views.py:176). Contract E88 (line 297): `noItemsMore` is for a "First branch page with no item and a cursor" (AC6). docs/knowledge.md:514: "The root is not an item."
Code: graph.mjs:744 sums `members.entities`, :749 and :750 test `members <= 1`. This assumes that the root is in the membership, but pages.py `page_ids` holds only returned nodes and omitted IDs.
Probe (own; files in voters/C4-1/):
 1. dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider -p conftest -c SRC/pyproject.toml --rootdir=SRC --basetemp=W/tmp W/test_v_c4.py  (run review-20261222104225-620, code 0)
  one_neighbour_A2 status ok nodes 1 rels 1 member_entities 1 root_in_membership False cursor False
  two_neighbours_A1 status ok nodes 2 rels 2 member_entities 2 root_in_membership False cursor False
  empty_A2_basis_human status empty nodes 0 rels 0 member_entities 0 root_in_membership False cursor False
  cursor_A1_nodes2 status ok nodes 1 rels 1 member_entities 1 root_in_membership False cursor True
 2. node W/client.mjs  (real mounted client on those pages; only the envelope times and the echoed generation are rebased; excerpt)
  one_neighbour_A2 edges 1 notices [["branch_empty","No permitted relationships match these traversal filters in this bounded selection."]]
  two_neighbours_A1 edges 2 notices []
  empty_A2_basis_human edges 0 notices [["branch_empty","No permitted relationships match ..."]]
  cursor_A1_nodes2 edges 1 notices [["no_items_more","This page has no items. More items can be loaded."],["more","Partial view: ... Shown: 1 entities, 1 relationships. ..."]]
Notes: cases 1 to 3 differ only in the count, so the defect is the `<= 1` limit. Case 4 used a page read with node_limit=2 (allowed by the filter panel); the harness click itself sent the default query. Two earlier runs of probe 1 failed on my import and fixture setup, not on the product.
Scope: both lines were already in the round 1 head cd2725b8, so the r1fix diff did not add them. S18-decided.md does not cover them.
Reasoning: an account with one post is an ordinary input, and with default settings the screen denies a relationship that it draws at the same time. This is a wrong result on input that the contract covers; the graph data itself is correct, so it is not a BLOCKER.
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
