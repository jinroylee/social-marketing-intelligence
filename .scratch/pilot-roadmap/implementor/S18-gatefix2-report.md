# S18 gatefix2: implementor report

Ticket: S18-gatefix2. Pinned SHA: 3407bebc. Start: `git merge --ff-only coord/pilot-roadmap` to 5844e1e7.

Commits:

- `a99ff413` chore(scratch): the contract takes S18-GF14 and S18-GF15.
- `577715cb` test(client): the failing tests.
- `958ed493` fix(client): the code and docs fix.
- `4e3af7d8` test(client): two new checks require a non-empty set (the E91 guard found them).

## S18-GF15: a good replay ends F4

- Cause: `finishReplay` ended F9 but did not clear `targets[key].failed`. Only the seed before F11 lost its F4 (S18-GF4), per target, also in a failed replay.
- Fix: at the end of a replay with no failed page, `finishReplay` clears F4 of each target that the replay read. The per-target clear of S18-GF4 is removed, so a failed replay ends no F4.
- Reading of the decision: a policy page in a good replay also ends F4 of its target. The target keeps F3 and offers `reload`. Reason: the F4 cursor is older than the policy page, so a `retry` with it cannot give a current page. The contract states this (R8, the controls table).
- Tests (failed on 577715cb, pass on 958ed493):
  - State: `S18-GF15 a replay with no failed page ends the F4 of each target that it read ...`. It covers 6 F4 kinds (withheld, error `same-read`, lost, `stored_state_unreadable`, `page_unreadable`, expired cursor with `reload`) for the seed and for branch A. For each, it checks no Retry or Reload, and that the target members are visible again.
  - State: `S18-GF15 a failed replay keeps the F4 of each target, also of a target whose pages it applied` (6 kinds), then a good replay ends F4.
  - State: `S18-GF15 a withhold before F11 sets F4 of the seed; the replay ... ends it`.
  - Screen: `S18-GF15 a good replay ends the F4 of a branch`: the Retry of the row goes away, n shows again; a failed replay keeps Retry.
- Checker (R10): a good replay must leave no target that it read in F4; a failed replay must end no F4. Before the fix the checker found the defect in 5 steps (`answer(seed@first)`, `loadMore(seed)`, `lost(seed@more)`, `revalidate`, `answer(seed@first)`).
- Mutation: `GATE2_MUTATIONS` (S18-GF15, R10, depth 6) removes the clear; the checker fails with R10. A separate list keeps the S18-gatefix test, which asserts 5 entries, unchanged.
- Class sweep (F4 kind × end event): an applied `retry` or `reload` page (existing, `applyPage`), a good replay (new), `collapse` (removes the target), `filters` (new target with no F4), `open`, `close` and `popstate` with no search (reset). A failed replay, a withhold and a superseded page end no F4.

## S18-GF14: coordinates after relayout

- Contract: AC9, E65 and E127. No code change; the reducer already keeps existing unpinned positions until `relayout`.
- Tests (graph-layout.test.mjs):
  - `S18-GF14 E127 ...`: seed positions stay when A or B adds items; existing positions stay when the second branch opens; after `relayout` both orders give equal coordinates; after `collapse` the remaining positions stay.
  - `S18-GF14 E65 ...`: n keeps its position at the collapse before `relayout`; after `relayout` n has the coordinates of the same visible set built from one branch.
- I did not edit the existing E64 E65 and E127 tests. The new tests send `relayout` and assert the before-relayout rule.
- Docs: ADR 0025 and local-review.md state the rule.

## Checks

- Checker default profile (depth 10): 417,924 states, 164 s, no violation (measured, run alone).
- Node, the four graph test files (graph-state, graph, graph-layout, graph-display): 128 tests, 128 passed, 0 failed.
- check_client, check_docs, ruff: pass.
- Recorder (on 4e3af7d8): CHECK_FAILED with 4 PROTECTED_CHANGE, 5 TEST_CHANGE and 42 ASSERTION_CHANGE, the S18 set. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4e3af7d857b2-1797846882449887000-b2dac29893d4406493435b90af086f34.json`.
- No full pytest. No Python file changed.

## Existing tests

No existing test line changed. Lines changed in tests from earlier tickets: none. The import line of graph-state.test.mjs adds `GATE2_MUTATIONS`.

## Lessons applied

IMPLEM-001 (rerun the GF4 reproductions after the change of its clear), IMPLEM-011 (class sweep: each F4 kind and end event), IMPLEM-014 (AGENTS.md, local-review.md, ADR 0025), IMPLEM-017 (the controls table rows to tests), IMPLEM-019 (the sibling clauses R8, R10 and the controls table), IMPLEM-022 (expected values are literals and the contract rule), IMPLEM-023 (one F4 clear for the state and the screen).
