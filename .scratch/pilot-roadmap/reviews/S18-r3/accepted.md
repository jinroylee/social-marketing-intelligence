# S18 round 3 accepted findings (reviews/S18-r3/)

Tally: `python3 tools/tally.py reviews/S18-r3` (2 Claude-voter votes and 1 Validator vote for each candidate). C1 to C5 come from the round 3 review (Codex lead, 10 voters); C6 and C7 come from the Validator parity check (reviews/S18-r3/parity-vote.md, findings V1 and V2) and were voted by 2 fresh Claude voters in the extra task S18-r3-vparity; the Validator's parity report is its vote for C6 and C7. No Answerer decision in this round. Round 3 is the last round: every accepted MAJOR finding goes to the Implementor; accepted MINOR findings are known issues (reviews/S18-known-issues.md). Binding lines: reviews/S18-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MINOR | fix |
| C2 | MINOR | MINOR | known issue |
| C3 | MINOR | MINOR | known issue |
| C4 | MINOR | MINOR | known issue |
| C5 | MINOR | MINOR | known issue |
| C6 | MAJOR | MAJOR | fix |
| C7 | MAJOR | MAJOR | fix |
| P6 (parity V6) | MINOR | - (single Validator report) | fix by coordinator decision (owner test lines) |

C1: the tally severity is MAJOR (two Claude voters) and the Validator votes MINOR (one level); the tally severity binds. The candidate texts with reproductions are in reviews/S18-r3/candidates.md (C1 to C5) and candidate-C6.md, candidate-C7.md.

## Validator correction instructions (accepted MAJOR findings)

### C1 — Replay policy pages are left out of the aggregate metadata and frontier (a later lease deadline)

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: R10, S18-G14, S18-G15): the envelope of a replay with no failed page includes the `checked_at`, `display_valid_until` and `frontier` of each applied policy page (`restart_required` or `root_unavailable`, first or later page, seed or branch). Its key is `<target>:<page index>`, and the index is the number of pages that the replay applied for that target before it. The policy page still ends only its own target. A target that leaves the replay (S18-R1-C1) still takes its entries with it.
- Failing test first, in `tests/client/graph-state.test.mjs`: `S18-R3-C1 E109 E110 a policy page in a replay is in the replay envelope`.
  - Input: `new Session().start().expand('A')`, `revalidate`; answer A with a policy page that has 00:00:00, 00:00:30 and frontier `policy`; answer the seed with 00:00:05, 00:00:35 and frontier `seed`. Run it for `root_unavailable` and `restart_required`.
  - Expected: `replayResult.ok` is true, `checked_at` is 00:00:00, `display_valid_until` is 00:00:30, and the frontier has two entries, one with the key `<key of A>:0`.
  - Second case: A has two applied pages, and page 2 of the replay gives `restart_required`. Expected: entries `:0` and `:1` for A.
  - Control: collapse A after its policy page and before the seed page. Expected: only the seed entry.
- Checker: in the R10 oracle of `tests/client/graph-state-check.mjs`, remove the exclusion of the two policy statuses from the expected frontier count. Add one mutation that drops the policy metadata and must fail with R10.
- Scope: the policy branch of `replayStep`, the tests and the oracle. No change to `freshness.mjs`, the server, the `lease` effect or the policy removals.

### C6 — Governed values stay in page memory after a withhold (the label list of graph.mjs)

**CORRECTION INSTRUCTION (C6)**
- Behaviour: after a render, the relabel list holds only the elements that are on the screen. After a withhold, no reachable label function holds a governed value. A locale change still relabels every shown text.
- Failing test first, in `tests/client/graph.test.mjs`: `R9 a withheld screen keeps no label function of a governed row`. Input: the steps above. Expected: the detached element stays `''` after the locale switch. Control: before the withhold, a locale switch changes the text of the shown row to KO.
- Scope: the label bookkeeping of `graph.mjs` only. No reducer, catalog or text change.
- Non-binding: the region pattern with `drop()` that the other screens use.

### C7 — Reached entities are listed under "Entity matches"

**CORRECTION INSTRUCTION (C7)**
- Behaviour: the list calls only seed members entity matches. A reached entity and a relationship are not under that name. The AC10 row order (entities in keyboard order, then relationships by ID), the 50 rows per page and the row controls do not change.
- Failing test first, in `tests/client/graph.test.mjs`: `P31 P71 a reached entity is not listed as an entity match`. Input: a seed with A, Expand A brings n. Expected: the text of the list identifies A as a match and does not identify n or the relationship as one, in EN and KO.
- Scope: list text in `graph.mjs` and `graph.*` catalog keys in EN and KO.
- Non-binding: a neutral heading for the list and a match word in the row. This keeps the AC10 order; separate sections would change it.

### P6 (parity finding V6, MINOR, coordinator decision: fix) — rewritten assertions of tests/test_graph.py that cannot fail

The owner rule: no existing test check may become weaker. The S18-Q9 lines of tests/test_graph.py were rewritten for the new routes; the Validator found assertions that can no longer fail. The coordinator decides (owner delegation: the owner checks stay, no weaker check) that the Implementor strengthens exactly these lines; the sign-off pack lists the change for the product owner. The finding text and its instruction:

**P6 (MINOR)**: rewritten assertions that cannot fail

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

**CORRECTION INSTRUCTION (P6).**
- Behaviour: each listed assertion reads a page that would hold the value if the product were wrong.
- Change: assert `SECOND-SOURCE-LABEL` absent from `labelled`; read the `labelled` path before and after the revocation; in the journey test read a page that holds the handle (the seed page, or a branch from the content item) before and after the revocation; for `first.id`, read the support of an item and not the full body.
- Proof: each negative assertion has a positive control on the same path before the revocation or with no filter.
- Scope: only the lines that S18-Q9 lists in `tests/test_graph.py`. No product change.
