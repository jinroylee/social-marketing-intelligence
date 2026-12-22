# C4 — One-neighbor branches falsely say they have no relationships or no items

Lens: L2. Tag: behaviour-change. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: graph_views.py:176–177 tests absence of relationships; a one-edge branch does not get the notice. The new graph client is absent at baseline.
- Class: `behaviour-change` (C6.11), with C8 fixture realism evidence.
- Severity: **MAJOR**.
- Input classification: **real**. The reproduction creates F1 with the real ingestion, canonical, knowledge and publication owners, saves through GC1, and reads PR over the loopback HTTP route. An account with one published post, or a first page bounded to one neighbor, is producible through documented callers.
- Location: `src/smi_review/static/client/graph.mjs:749` and `:750` (the `members <= 1` conditions; count computed at `:744`).
- Expected: contract AC14/P37 reserves “No permitted relationships match these traversal filters in this bounded selection” for the empty-relationships state. Contract E88 reserves `graph.branch.noItemsMore` for a first branch page **with no item** and a cursor. PR excludes the root from returned nodes and memberships (`src/smi_knowledge/graph/pages.py:515-522`; graph AGENTS.md says “returning the root as an item” is an antipattern). A page with one neighbor and one relationship must show those results without either empty notice.
- Actual: `renderTargets` sums branch `membership.entity_ids`, then treats counts zero **and one** as empty. Both a complete branch containing one relationship and a cursor-bearing branch containing one relationship display a false empty notice. The edge is visible at the same time.
- Every confirmed product instance: (1) the completed branch at line 749 (`branch_empty`), and (2) the first cursor-bearing branch at line 750 (`no_items_more`). They are the two sibling conditions with the same root-count assumption.
- Supporting test defect: the committed model world includes the root in branch membership (`tests/client/graph-state-check.mjs:52-56`, emitted at `:89`), and the rich parity world also does so (`tests/client/graph-parity.mjs:49-55`). The real PR producer does not include it. This explains why their one-neighbor cases do not expose the conditions.
- This is new evidence, not a decided round-1 finding: it uses real producer memberships and concerns the two empty notices, not C1–C8.

Reproduction artifacts: `probe_l2_db.py::test_l2_capture_one_neighbor_pages`, `l2-real-pages.json`, and `probe_l2_one_neighbor.mjs`, all beside this report. The Node probe feeds the captured real PR data unchanged except for the echoed request generation; it rebases only the envelope checked-at/lease timestamps to the fixed harness clock. All node, relationship and membership data are the actual route output.

Run the real producer capture:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/l2-tmp /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_db.py -k capture_one_neighbor
```

Literal probe output (managed run `review-20261222102600-79879`, exit 0):

```text
real_PR ended nodes=1 relationships=1 membership_entities=1 root_in_membership=False cursor=False
real_PR cursor nodes=1 relationships=1 membership_entities=1 root_in_membership=False cursor=True
.
1 passed, 2 deselected, 1 warning in 2.03s
```

Run the real mounted client:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_one_neighbor.mjs
```

Literal output:

```text
ended visible_edges=1 notices=[["branch_empty","No permitted relationships match these traversal filters in this bounded selection."]]
cursor visible_edges=1 notices=[["no_items_more","This page has no items. More items can be loaded."],["more","Partial view: more items can be loaded. Shown: 1 entities, 1 relationships. A bound was reached: Node bound reached."]]
```
