# S17 round 3 — Validator blind vote (third voter)

role: validator · generation: 8697088c88bc476bbd0df0d12f5a9309 · dispatch_id: S17-r3-validate
Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/8697088c88bc476bbd0df0d12f5a9309/tree; `git rev-parse HEAD` = 7f6eba911ffa78dcf6b999001e16687ab8367856 (equals the pinned SHA); `git branch --show-current` = (empty, detached HEAD).
Own probe: `/private/tmp/claude-501/s/452553173953/scratchpad/s17r3_probe.py` (outside the tree; uses the tree's test helpers `F1`, `Builder`, `get`, `running` and the `stack` fixture). Managed runs: `validator-20261207013025-26605` (C2, C4, C6, C3) and `validator-20261207013104-27124` (C1), both source_sha 7f6eba9, wrapper exit 0. `git status --short` was empty after both runs. I did not rerun the full suite: the check record (a3f8623, 2 PROTECTED_CHANGE) and the log (5682 passed) exist.
Round rule: this is round 3 of 3. An accepted MINOR becomes a known issue, so I give the correction instructions for completeness. No two candidates have the same root cause.

Votes: REAL 5 (all MINOR), NOT REAL 1 (C2), PRODUCT DECISION 0.

---

## C1 — capture-time metadata bypasses the page response budget — REAL, MINOR (own_repro)

Evidence (run validator-20261207013104-27124). The scope comes from `scope_from_form`, the same parser that the form handler `src/smi_review/app.py:631` calls. `server.py:88` admits form bodies up to 1,048,576 bytes, and `queries/scope.py:22` `timestamp` puts no limit on the fractional-second length. So the input is REAL (a public form and producer path; no SQL).
```
C1 captured_from date_bytes 300026 seed 4096 owner ok items_bytes 785726 time_window_bytes 300065 page_bytes 1088919 HTTP 500 response_too_large raw 360
C1 captured_from date_bytes 300026 branch 786432 owner ok items_bytes 785726 time_window_bytes 300065 page_bytes 1089597 HTTP 500 response_too_large raw 360
C1 captured_to   date_bytes 300026 seed 4096 ... page_bytes 1088919 HTTP 500 response_too_large      (all 8 long-date rows: 500)
C1 captured_from date_bytes 25     seed 4096 owner ok items_bytes 785726 time_window_bytes 64 page_bytes 788918 HTTP 200 None raw 789258   (near-miss control)
```
Cause: `pages.py:591` copies the raw `self.scope.captured_from` and `captured_to` into `result_statement.time_window`. No byte or ID accounting covers it.
Severity: AC9 says "every page, a seed page with oversize items and a near-cap item included, answers HTTP 200 at every `byte_limit` from 4,096 to 786,432", and S17-R2-C1 says "the page response is always at most 1,048,576 bytes". Both fail, but only when a capture date is about 260 KB or longer. That is a rare reachable input, not synthetic, so the result is MINOR. The partial-correction rule (REVIEW.md, checkpoint 10) does not raise it, for two reasons:
- The tally severity of R2-C1 was MINOR (S17-r2-accepted.md), so R2-C1 is not an "accepted MAJOR".
- This is a different class (an unbounded scope echo) from the ID-list class that R2-C1 fixed.

**CORRECTION INSTRUCTION C1**
- Behaviour (binding: AC9, S17-R2-C1). For any scope that the public `GraphScope`/form path accepts, every seed and branch page response is at most 1,048,576 bytes and answers HTTP 200 at every `byte_limit` from 4,096 to 786,432. Item admission and the oversize rule stay as they are.
- Change `_result` in `src/smi_knowledge/graph/pages.py` (:591) only. `time_window` must echo a bounded value. Non-binding choice: the normalized instant `timestamp(v).isoformat()`, using `timestamp` from `smi_knowledge.queries.scope` (it exists at :22), or `None` when the value is absent. Do NOT bound the length in `GraphScope` or `QueryScope`: AC10 requires `search` and `read` to return the baseline results for the same inputs.
- Test first: `test_r3_c1_long_capture_timestamp_page_fits_the_api_response_cap` in `tests/test_graph_pages.py`.
  - Setup: `Builder(stack, catalog=None)`; post `('near','near-author','n'*784000)`.
  - Scope: `scope_from_form({key:[stamp],'kinds':['content'],'entity_limit':['1']})` for each key in `captured_from` (stamp `'2026-01-01T00:00:00.'+'0'*300000+'+00:00'`) and `captured_to` (the same stamp with `2027`).
  - Search with `SERVER`. GET the seed page and the branch page (`root=source('account','near-author')`) at `byte_limit` 4096, 262144 and 786432.
  - Expected: HTTP 200, `len(raw) <= 1_048_576`, `data.status == 'ok'`, and the seed page `nodes == [near]`.
  - Near-miss control: a 25-byte stamp gives the same nodes, and `time_window` holds the same instant.
- Scope: `pages.py` `_result`, the new test, and the "ID-list cap" arithmetic sentence of `docs/knowledge.md` (it must also count the time window; wording non-binding). Do not change `MAX_BYTES`, `api/codes.py`, `ITEM_CAP`, `ID_BUDGET`, `GraphScope`, `QueryScope`, `search` or `read`.

## C2 — byte-only stop reports `traversal_coverage.truncated: false` with a cursor — NOT REAL (own_repro)

Evidence (run validator-20261207013025-26605): F1 with a 5,000-character C1 caption, root A1, `max_hops=3`, `byte_limit=4096`. The observed behaviour is as claimed:
```
C2 page 0 nodes ['C2'] rels 1 bytes {'limit': 4096, 'actual': 2813, 'reached': True} cursor True truncated False ...
C2 page 7 nodes [] rels 1 bytes {... 'reached': False} cursor False truncated True ... 'hop_limit_reached': True
C2 control relationship_limit=1: cursor True truncated True
```
The requirement the candidate cites does not say that a byte stop sets this flag:
- AC9 lists the observable states, and its truncated state is "`traversal_coverage.truncated: true` and a cursor". E36 exercises it with `relationship_limit=1`, which passes (control above).
- No AC says that a cursor implies `truncated: true`. Page 7 shows the converse: `truncated: true` with no cursor (hop limit).
- AC7 reports bytes "independently" in `bounds.bytes` (`reached` = "an item was not added because of the byte rule"). Every byte-stopped page shows `bytes.reached: true` and a non-null cursor.
- `docs/knowledge.md:396` defines `truncated` as the combination of the `traversal_coverage` bounds, and bytes is not one of them. `store.py:392` (`read`) uses the same formula.
So the "false completeness signal" does not happen: the cursor and `bytes.reached` both show that the page is incomplete. If the owner wants a page-level "more remains" flag, that is a new product request. If it were ruled REAL, I would rate it MINOR, because no AC sentence fails.

**CORRECTION INSTRUCTION C2 (only if accepted; everything here goes beyond the contract and is non-binding)**
- Behaviour: a branch page that the byte rule stops with a cursor reports `traversal_coverage.truncated: true`.
- Change `_walk` in `src/smi_knowledge/graph/pages.py:705`: `coverage['truncated'] = any(...) or bytes_reached`. Do not change `store._traverse` or `read` (AC10). State the byte stop in the `truncated` sentence of `docs/knowledge.md:396` and in the page subsection.
- Test first: `test_r3_c2_byte_stop_reports_truncated` with the F1 input above. Every page with `bounds.bytes.reached` true and a cursor has `truncated` true. Near-miss: the last page (hop limit, no cursor) still has `truncated` true. A page with no stop and no limit has `truncated` false.

## C3 — nested member `versions.interpretation_ids` escapes the page boundary — REAL, MINOR (synthetic; own_repro)

Evidence (run validator-20261207013025-26605). F1 is built by public producers. The only tamper is `versions = versions || jsonb_build_object('interpretation_ids', <v>)` on the ordinal-0 O1 member.
```
C3 null seed RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
C3 null branch RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
C3 HTTP null 503 source_free unavailable None
C3 42 seed/branch RAISED TypeError 'int' object is not iterable; HTTP 503
C3 [{}] seed/branch RAISED TypeError cannot use 'dict' as a dict key; HTTP 503
C3 "TAMPER-SENTINEL" seed status ok / branch status ok; HTTP 200 governed ok   (wrong shape accepted silently)
```
Cause: `_project` (`pages.py:278`) calls `_projection` (`store.py:230-231`) outside `_stored`/`_WRONG_SHAPE`.
Severity: AC6 says "member `versions` that the owner read cannot use ... fails closed ... No driver, loader or projection exception leaves `page`", and this fails. But only a SQL tamper can produce the input, so it is synthetic and MINOR at most. It is new evidence relative to R2-C2 (a different path: projection) and to R1-C4 (a nested field, not the whole object).

**CORRECTION INSTRUCTION C3**
- Behaviour (binding: AC6, S17-G08, S17-G08b). A used member whose stored `versions` makes a manifest entry's `interpretation_ids` something other than a list of strings gives exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`. No row is written and no stored value is shown. The route answers 200 with `content_state` `source_free`.
- In `src/smi_knowledge/graph/pages.py` `_project`:
  - Before `_projection`, check that each `manifest` entry's `interpretation_ids` is a `list` of `str`; otherwise `raise _Unreadable(self.now)`.
  - Map the `_WRONG_SHAPE` exceptions of `_projection` to `_Unreadable`, as `_stored` does.
  - Do not change `smi_knowledge.queries`, `store._projection` or `read`.
- Test first: `test_r3_c3_nested_member_interpretation_ids_fail_closed`, parametrized over `null`, `true`, `42`, `[{}]`, `{}`, `"TAMPER-SENTINEL"` and `[null]`, with the tamper above.
  - Seed page and branch page (root A1): the 4 keys, status `stored_state_unreadable`, no `TAMPER-SENTINEL` or `alpha-handle` in the result, `page_rows` unchanged.
  - HTTP branch page for `null`: 200, `source_free`, `data` with the 4 keys.
  - Near-miss: an untampered F1 gives `ok`.
- Scope: `_project` and the test.

## C4 — first branch page with no item but a cursor reports `empty` — REAL, MINOR (own_repro)

Evidence (run validator-20261207013025-26605): F1, root C1, `max_hops=1`. The input is REAL: public producers and documented traversal keys.
```
C4 control (no kind filter, default work_limit): status ok neighbours in order ['P', 'A1', 'B']
C4 page 0 status empty cursor True nodes [] rels 0 truncated True        (kinds=('account','brand'), work_limit=1)
C4 page 1 status ok cursor True nodes ['A1'] rels 1 truncated True
C4 page 2 status ok cursor True nodes ['B'] rels 1 truncated True
C4 near-miss (same filter, default work_limit): status ok nodes ['A1', 'B']
```
Cause: `pages.py:514` `empty = not manifest and not returned_nodes and not returned_edges and not omitted` ignores the `cursor` that `:513` computes.
Severity: AC9/E36 define "`empty` (root available, no eligible edge)", and `docs/knowledge.md:443` says "a first branch page with no eligible edge". Here the root has eligible edges, which later pages return. The input needs a `work_limit` smaller than the number of filtered edges ahead of the first eligible edge, which is rare, so the result is MINOR. Test gap: `test_e36_e37_route_states_and_exact_edge_support` (tests/test_graph_pages.py:1164) checks `empty` only with no eligible edge.

**CORRECTION INSTRUCTION C4**
- Behaviour (binding: AC9/E36, `docs/knowledge.md:443`). `empty` only on a first branch page that returns no item and has no cursor. A first page that the work budget stops before the first eligible edge is `ok`, with `truncated: true` and a cursor.
- Change `src/smi_knowledge/graph/pages.py:514` to add `and cursor is None`. Non-binding: the `node_limit=1` edge (no item, no cursor) stays `empty`. Its meaning ("no returnable edge") is not covered by E36, so leave it.
- Test first: `test_r3_c4_first_branch_page_with_a_cursor_is_not_empty`.
  - Setup: F1, root C1. Read the first neighbour of C1 from an unfiltered `max_hops=1` page. Then use `GraphTraversal(max_hops=1, work_limit=1, kinds=<the other two neighbours' kinds>)`.
  - First page: `status == 'ok'`, `cursor` set, `nodes == []`, `traversal_coverage.truncated is True`. Following the cursors returns both other neighbours.
  - Near-miss: E36 `predicates=('catalog_brand',)` on A1 is still `empty` with `cursor` null.
- Scope: `pages.py:514`, the test, and optionally "and no cursor" in `docs/knowledge.md:443`. No new status or code.

## C5 — KN §Graph still states a 100-member projection bound — REAL, MINOR (own_repro: grep plus tree tests)

Evidence: `grep -n "existing bounds of 100 members" docs/knowledge.md` gives `368:` ("The transient projection is finite under the existing bounds of 100 members ...") and `411:` ("The projection still has the existing bounds of 100 members ..."). Neither sentence names `read` or the page exception. The page subsection (KN, `projection_member_limit` 1–1,000) and the tree tests disagree with both:
- E09, `tests/test_graph_pages.py`: `projection_members == {limit:150, actual:150, reached:true}`.
- E49: 1,000 projected members.
The 5682-passed log covers both tests.
Severity: the sentences are doc drift that misstates installed behaviour, so the result is MINOR. AC11 ("state the installed page behavior, bounds") and catalog C4.3 ("each sentence in a touched section that states an old-version rule names its version or carries the exception") apply.

**CORRECTION INSTRUCTION C5**
- Behaviour (binding: AC11, C4.3). `docs/knowledge.md:368` and `:411` name `read` (a projection of at most 100 members) and give the page exception: a branch projection holds up to `projection_member_limit` (1–1,000, default 500), and a seed page projects the usable members of one ordinal (at most `member_limit`). The other bounds in the sentences stay.
- Test first: `test_r3_c5_projection_bound_sentences_name_their_mode`. In KN §Graph, every sentence that contains "100 members" also names `read`, and the section states "1–1,000". Near-miss: the page subsection sentence on `projection_member_limit` still holds.
- Scope: the two sentences and the doc test. No code change.

## C6 — branch page with omitted traversal ignores the saved `neighbor_limit` — REAL, MINOR (own_repro)

Evidence (run validator-20261207013025-26605): F1, search through `scope_from_form({'neighbor_limit':['1']})` with `SERVER`.
```
C6 read relationships 1 traversal_coverage {... 'node_limit_reached': True, 'relationship_limit_reached': True, ... 'truncated': True}
C6 HTTP page 200 relationships 4 bounds.relationships {'limit': 50, 'actual': 4, 'reached': False} bounds.nodes {'limit': 51, 'actual': 3, 'reached': False} cursor None
```
Cause: `pages.py:334` uses `GraphTraversal()` and does not apply the saved `neighbor_limit` (compare `store.py:390`).
The contract does not fix the page default for an omitted traversal (AC1: "`traversal`: `None` or `GraphTraversal`"), so the code value is not an AC failure. But two things are wrong:
- The human input "Maximum immediate relationships (1–50)" is silently replaced by a default, which is a REVIEW.md failure class.
- The owner instruction `src/smi_knowledge/graph/AGENTS.md:9` says, without naming a mode, "Omitted traversal preserves the original direct neighborhood". That is false for `page`, and the KN page subsection never states the page default. This is doc drift under C4.3 and AC11.
Severity: the input is real, but only the per-page size differs (the union over pages is not widened). No AC fails, so the result is MINOR.

**CORRECTION INSTRUCTION C6**
- Behaviour (binding: AC11, C4.3). The docs state the installed branch-page default for an omitted `traversal`: the `GraphTraversal()` defaults (`max_hops` 1, `node_limit` 51, `relationship_limit` 50, `work_limit` 5,000), without the saved `neighbor_limit`. Put this in the KN "Branch and seed pages" subsection and the page route paragraph of `docs/local-review.md`. Qualify `src/smi_knowledge/graph/AGENTS.md:9` so that its omitted-traversal sentence names `read` (protected file: owner sign-off).
- Non-binding (needs an Answerer decision): derive the omitted branch traversal from `neighbor_limit` as `read` does. That changes the traversal digest and branch IDs, so it is not in this instruction.
- Test first: `test_r3_c6_omitted_branch_traversal_default_is_stated`.
  - F1 with `GraphScope(neighbor_limit=1)`: `page(root_id=B)` with no traversal gives `bounds.relationships.limit == 50`, `bounds.nodes.limit == 51` and 4 relationships.
  - Doc assertion: the KN page subsection states the omitted-traversal default, and the AGENTS.md sentence names `read`.
  - Near-miss: `read(entity_id=B)` gives 1 relationship with `truncated` true.
- Scope: the docs, AGENTS.md and the test. No code change in this instruction.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"NOT REAL","severity":"n/a","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
