# S18 parity check: Validator findings

Source: detached HEAD 560e3546009ce1631f95d864cb803bcaa43f0309 (`git branch --show-current` is empty). `src`, `tests` and `docs` equal the code head 3ee52161. Base: 6ae04fc7.

Counts: BLOCKER 0, MAJOR 2, MINOR 4. None is pre-existing. None needs hand-edited stored data.

| ID | Check | Severity | Finding |
|---|---|---|---|
| V1 | 2 Secrecy | MAJOR | Governed values stay in the memory of the screen after a withhold, and the retained set grows with each render |
| V2 | 1 Parity | MAJOR | The list puts reached entities and relationships under the heading "Entity matches"; nothing identifies the real matches |
| V3 | 1 Parity | MINOR | The "partial view" note does not show when only the hop bound truncates the traversal (P30) |
| V4 | 1 Parity | MINOR | "Relationships within 2 hops" lists only the direct relationships of the selected entity (P36) |
| V5 | 1 Parity | MINOR | The predicate filter accepts only codes that the screen does not show |
| V6 | 3 Tests | MINOR | Six rewritten negative assertions in `tests/test_graph.py` cannot fail, and three positive ones match an echo of the request (S18-Q9 "weaken no assertion") |

## V1 (MAJOR): governed values stay after a withhold

- Code: `src/smi_review/static/client/graph.mjs:363-364`. The `text` helper adds `[node, fn]` to `labels` for each element. The comment at line 362 says that only static labels are there, but `renderHeader`, `renderStatus`, `renderTargets`, `renderList`, `entityRow` and `relationshipRow` use the same helper at each render. Nothing removes an entry. Line 1061 runs every entry on a locale change.
- Effect: each list row and branch title that was ever drawn stays reachable, with a closure over its governed value, after F9, a policy removal, a collapse and the close of the search.
- Requirement: R9 (`withhold` after F11 "clears every governed value at once"). S18-R2-C2 permits one exception only, the branch root value. The other client screens drop their labels when a region clears (`tasks.mjs:119`, `research.mjs:109`, `conversations.mjs:111`, `discovery.mjs:97`, `workspace.mjs:165`).
- Reproduction (Node, real modules, harness `tests/client/graph-screen.mjs`): expand A, keep a reference to the name element of the row of n (a non-root entity), send a `withheld` replay, set the text of that detached element to `''`, switch the locale to `ko`:
  ```
  F9 reason: withheld | label visible: false | old node connected: false
  still F9: withheld | text written into the detached node by the locale switch: "n@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: n"
  1,000 pan steps, 5-row graph: heap after gc +42.2 MiB
  locale switch after it: 131 ms
  ```
- Limit of the finding: the value is not visible on the page. It is in page memory. The heap figure is from the DOM shim, not from a browser.

Correction instruction, if accepted:
- Behaviour: after a render, the relabel list holds only the elements that are on the screen. After a withhold, no reachable label function holds a governed value. A locale change still relabels every shown text.
- Failing test first, in `tests/client/graph.test.mjs`: `R9 a withheld screen keeps no label function of a governed row`. Input: the steps above. Expected: the detached element stays `''` after the locale switch. Control: before the withhold, a locale switch changes the text of the shown row to KO.
- Scope: the label bookkeeping of `graph.mjs` only. No reducer, catalog or text change.
- Non-binding: the region pattern with `drop()` that the other screens use.

## V2 (MAJOR): reached items show as "Entity matches"

- Base: `graph_views.py:161-164` lists only the search matches under H2 "Entity matches". Reached entities have their own section, H2 "Reached entity details" (`graph_views.py:192-194`).
- New: `graph.mjs:806` writes one H3 `graph.list.seed` ("Entity matches" / "엔티티 일치 항목") above all rows. The rows are every visible entity in layout order and then every relationship. No heading, state word or row text separates a match from a reached entity. The catalog key `graph.list.relationships` exists, and no code in `graph.mjs` uses it.
- Requirement: P31 puts the seed rows under this heading. P71 puts the reached entities in the list view and does not call them matches. No decision drops the difference.
- Reproduction: a seed with one match, `MATCH-A`; then Expand:
  ```
  LIST h3: [ 'Entity matches' ]
  ROWS: MATCH-A (Account) | NEIGHBOUR-X (Content) | SECOND-HOP (Account) | 2 relationship rows
  ```
  Each Expand that brings an item gives this result, in EN and KO. A search for accounts then shows a content item as an entity match.

Correction instruction, if accepted:
- Behaviour: the list calls only seed members entity matches. A reached entity and a relationship are not under that name. The AC10 row order (entities in keyboard order, then relationships by ID), the 50 rows per page and the row controls do not change.
- Failing test first, in `tests/client/graph.test.mjs`: `P31 P71 a reached entity is not listed as an entity match`. Input: a seed with A, Expand A brings n. Expected: the text of the list identifies A as a match and does not identify n or the relationship as one, in EN and KO.
- Scope: list text in `graph.mjs` and `graph.*` catalog keys in EN and KO.
- Non-binding: a neutral heading for the list and a match word in the row. This keeps the AC10 order; separate sections would change it.

## V3 (MINOR): no "partial view" note for a hop bound

- Base: `graph_views.py:159-160` shows "Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view." for each truncated traversal.
- New: `graph.mjs` shows `graph.branch.more` only inside `if (item.cursor)`. A traversal that only the hop bound stops has `truncated: true` and `cursor: null`. This is usual with the default of one hop.
- Requirement: P30 keeps the item as "`graph.branch.more` with the reached bound". AC6 requires the note for a page with a cursor and does not settle the case with no cursor.
- Reproduction with the real PR route (default traversal from a content item): `'hop_limit_reached': True, 'truncated': True ... 'cursor', None`. In the screen with that page: `hop-truncated notices: []`.
- Why MINOR: the coverage part still shows "Hop bound reached: Yes" and "Truncated: Yes". Only the note is missing. The parity fixture has only `node_limit_reached` with a cursor (`tests/client/graph-parity.mjs:52`), so the test does not see this case.

Correction instruction, if accepted:
- Behaviour: a branch whose page has `traversal_coverage.truncated` true and no cursor shows a partial-view note with the reached bound. The note does not say that more items can be loaded, and Load more is not offered.
- Failing test first, in `tests/client/graph.test.mjs`: `P30 a hop-bound page with no cursor shows the partial view note`. Input: `hop_limit_reached` true, `truncated` true, `cursor` null. Expected: the note names the hop bound in EN and KO. Control: `truncated` false shows no note.
- Scope: `renderTargets` and one catalog text in EN and KO. The existing text of `graph.branch.more` is wrong for this case.

## V4 (MINOR): the relationship heading of the inspector names more hops than the list holds

- Base: `graph_views.py:172-188` lists every traversed relationship below "Traversed relationships" when the hop count is more than 1.
- New: `graph.mjs:868-871`. The heading takes the hop count from the filter panel, but the list holds only relationships that have the selected entity as an end.
- Requirement: P36, "`graph.inspector.relationships` with the hop count".
- Reproduction: `max_hops` 2, A selected, two edges on the canvas (n to A, n to m):
  ```
  inspector h4: [ 'Relationships within 2 hops', ... ]  related: 1 item (n - A)  edges on screen: 2
  ```
- Why MINOR: it needs a filter above the default, and the second edge is on the canvas and in the list.

Correction instruction, if accepted:
- Behaviour: the heading and its list agree.
- Failing test first, in `tests/client/graph.test.mjs`: `P36 the inspector heading and its relationships agree at two hops`. Input: the case above. Expected: the list holds each relationship that the heading claims.
- Scope: `renderInspector` and, if necessary, the catalog text. The choice between a longer list and a heading for direct relationships is not settled by P36.

## V5 (MINOR): the predicate filter needs codes that the screen does not show

- Base: `graph_views.py:181` shows the predicate code in each edge row (`→ author_account (observed) →`), so a user could copy it into "Relationship predicates (comma separated)".
- New: AC12 correctly shows no raw code, but the field (`graph.mjs:100` and `:211`) still accepts only the codes. No text of the screen names them. The guides that I searched (`docs/user-guide.md`, `docs/local-review.md`) do not list them. "Neighbor kinds" has the same problem, mainly in KO. The field for the bases names its codes in its label.
- Reproduction:
  ```
  code author_account shown anywhere: false
  predicate "Written by" -> new reads 0 | error: This filter value is outside the allowed range or format. Nothing was sent.
  predicate "author_account" -> new reads 1
  ```
- Why MINOR: P50 and P51 name only the labels, so the contract does not state this need directly.

Correction instruction, if accepted:
- Behaviour: a user can set each of the 4 predicates and 4 kinds from what the screen shows, in EN and KO. The PR query keys and values do not change.
- Failing test first, in `tests/client/graph.test.mjs`: `P50 P51 each predicate and kind can be chosen from the shown texts`. Expected: each choice sends its code in one read.
- Scope: the filter panel of `graph.mjs` and its catalog texts.
- Non-binding: check boxes, as in the search form (P07).

## V6 (MINOR): rewritten assertions that cannot fail

A branch page of PR never holds its root. The rewritten tests use the shared account as the root and then assert that the label of that account is absent. The base page showed the label, so the base assertions could fail.

| Line in `tests/test_graph.py` | Base line | Why it is empty now |
|---|---|---|
| 528 `'SECOND-SOURCE-LABEL' not in page` | 508 | The label is absent also with no observation filter. The base line proved the source filter |
| 544 `'SECOND-SOURCE-LABEL' not in neighbor` | 524 | The neighbor page now has status `empty` and no item |
| 559, 560 (`FIRST` and `SECOND` `not in hidden`) | 539, 540 | Neither label is on this page before the revocation |
| 299 `'graph-handle' not in detail` | 287 | The label is not on this page before the revocation |
| 550 `'FIRST-SOURCE-LABEL' not in error` | 530 (positive) | A 400 body holds no label. The changed route explains this, but the line proves nothing |
| 540, 543, 554 `first.id in ...` | 520, 534 (label), 543 unchanged in text | PR echoes the ID in `traversal.observation_ids`, so the assertion passes also for an empty or unavailable page |

- Reproduction (managed run `validator-20261222193000-96580`, 2 passed):
  ```
  selected_path (before revoke)                 FIRST False  SECOND False
  selected_path WITHOUT observation filter      FIRST False  SECOND False
  neighbor_path                    empty        nodes []     first.id True, outside the traversal echo False
  labelled                                      FIRST True   SECOND False
  labelled WITHOUT observation filter           FIRST True   SECOND True
  selected_path (after revoke)  root_unavailable             first.id True, outside the traversal echo False
  before revoke: graph-handle in detail False
  ```
- Requirement: S18-Q9, "weaken no assertion".
- Why MINOR: the product is correct in each case that I read. The page with the label (`labelled`) drops the second label with the filter and both labels after the revocation. Other assertions in these tests (`visible caption`, `example.test`, the status) can still fail.
- For the sign-off pack: the statement that no assertion of the base became weaker is not correct until this is corrected.

Correction instruction, if accepted:
- Behaviour: each listed assertion reads a page that would hold the value if the product were wrong.
- Change: assert `SECOND-SOURCE-LABEL` absent from `labelled`; read the `labelled` path before and after the revocation; in the journey test read a page that holds the handle (the seed page, or a branch from the content item) before and after the revocation; for `first.id`, read the support of an item and not the full body.
- Proof: each negative assertion has a positive control on the same path before the revocation or with no filter.
- Scope: only the lines that S18-Q9 lists in `tests/test_graph.py`. No product change.

## Checked with no finding

- Parity literals: I rendered the base `graph_views` and `views.error_message` from 6ae04fc7. All six `BASE_VIEWS` pages are equal to the real base output.
- Dropped items P53 and P55 to P59 each have their decision.
- GC1 and GR1: the header probe `support_references` runs only `SELECT`; `header` writes nothing. GC1 gives only a status and an ID. GR1 gives no label, support or coverage of a member. Errors echo no submitted value.
- Routes: 303 for each UUID spelling with no lookup and no old key; 404 for other paths and for both POSTs, with no row.
- Withheld screen: no governed text is visible, and only the camera controls are offered.
- Source links: the base rule holds for `javascript:`, user information and other schemes.
- `tests/test_decisions_commands.py` and `tests/test_graph_pages.py`: only the changes that the Risk flags list. `tests/client/freshness.test.mjs`: additions only.
- Test runs: 152 passed (`tests/test_graph.py`, `test_graph_parity.py`, `test_graph_screen.py`, and the changed test of `test_graph_pages.py` and of `test_decisions_commands.py`; managed run `validator-20261222193047-97401`). Node: 116 of 116 (`graph`, `graph-display`, `graph-layout`, `freshness`). I did not run the full suite.

## Observations, not counted

- P01 names the page title in KO. The `<title>` of the shell stays English on every screen; this is shared shell behaviour from before S18. The H1 is translated.
- AC14 asks for one parity test for each retired page. One set of tests covers the form, the detail page and the error page together, and each page is in it.
- `BASE_VIEWS` has no page with "Source link unavailable" (P69). The client test `AC8 E123 E90` covers that text.
- No real browser was used.
