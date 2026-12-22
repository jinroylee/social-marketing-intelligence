# S18 round 2 — L2

## S18-R2-L2-1 — One-neighbor branches falsely say they have no relationships or no items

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

## Passed probes and coverage limits

The following database command completed serially through the managed wrapper (run `review-20261222102419-78245`, exit 0):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/l2-tmp /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_db.py
```

```text
stored_scope_cases_passed=60
header_empty_text_and_undecodable_time_cases_passed=6
.unicode_roundtrips_passed=22 malformed_commands_passed=4
.
2 passed, 1 warning in 5.26s
```

These SQL-tamper probes cover all three stored scope numeric fields with positive/negative 5,000-digit and 4,300-digit integers, non-finite JSON-number spellings, boolean, string, object, list, null and negative inputs; all six other scope fields with wrong JSON shapes; nesting at 5,000 and 10,000; empty producer/method text; and the four undecodable created-at values. GR1 gave 200 unreadable in every damaged case. GC1/GR1 preserved 22 Unicode, mixed CJK/Latin, composed/decomposed accent, full-width, case-fold, empty, whitespace, punctuation, emoji and exclusion/negation texts exactly. Malformed JSON, empty body, deeply nested body and a huge command integer were refused at the boundary (empty body uses the existing HTTP 413 rule). The text checks establish pass-through/round-trip behavior, not a new oracle for unchanged owner text matching.

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_client.mjs
```

```text
display_hostile_kind_values=22494 mounted_mutated_item_cases=99 numeric_rejections=14 long_or_hostile_urls=4 invalid_links=6
```

The client probe renders hostile values through every nested schema kind in EN/KO; mounts real transport, reducer, display and shared-inspector modules for nine item fields with eleven wrong-type/edge values each; rejects huge/noncanonical numeric form values; drops long/traversal/unstorable URL search keys; and rejects six invalid source links. No exception or unrelated candidate resulted.

Coverage limits: no full-suite rerun or real-browser session; mounted-client tests use the committed DOM shim. No new CLI parser or filesystem persistence is present in this product range: GC1 persists SQL state, and camera/geometry are memory-only, so there is no first filesystem-save boundary to exercise. Stored NULL/unknown producer-kind values blocked by actual schema constraints were not fabricated by disabling constraints. The known undecodable `KnowledgeGraph.read.created_at` instance was not re-reported. The exclusive DB slot was released after each completed serial probe group.
