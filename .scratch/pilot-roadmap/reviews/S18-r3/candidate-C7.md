## C7 — reached items show as "Entity matches"

Source: a focused parity check of the whole S18 change (not a hunter). Proposed severity: MAJOR. PRE-EXISTING: no (the graph screen is new in S18).

- Base: `graph_views.py:161-164` lists only the search matches under H2 "Entity matches". Reached entities have their own section, H2 "Reached entity details" (`graph_views.py:192-194`).
- New: `graph.mjs:806` writes one H3 `graph.list.seed` ("Entity matches" / "엔티티 일치 항목") above all rows. The rows are every visible entity in layout order and then every relationship. No heading, state word or row text separates a match from a reached entity. The catalog key `graph.list.relationships` exists, and no code in `graph.mjs` uses it.
- Requirement: P31 puts the seed rows under this heading. P71 puts the reached entities in the list view and does not call them matches. No decision drops the difference.
- Reproduction: a seed with one match, `MATCH-A`; then Expand:
  ```
  LIST h3: [ 'Entity matches' ]
  ROWS: MATCH-A (Account) | NEIGHBOUR-X (Content) | SECOND-HOP (Account) | 2 relationship rows
  ```
  Each Expand that brings an item gives this result, in EN and KO. A search for accounts then shows a content item as an entity match.
