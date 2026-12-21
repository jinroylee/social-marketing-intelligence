# S18 gatefix: implementor report

Ticket: S18-gatefix. Pinned SHA: f4826b40. Start: `git merge --ff-only coord/pilot-roadmap` to 37a3e62e.

Commits:

- `9902be0d` chore(scratch): the contract takes S18-GF1 to S18-GF13.
- `165658df` test(client): the failing tests for S18-GF1 to S18-GF13.
- `f5a7b4a5` fix(client): the code and docs fixes.

The order is test first. The tests of `165658df` failed on the code of that commit, with the failures listed below. The fix commit makes them pass.

## Items

### S18-GF1 (AC5 R10, E61): replay `root_unavailable` removes every item that no replayed membership holds

- Cause: `replayStep` marked a target done at a policy page and kept its old pages. `applyPage` removed only the root.
- Fix: a policy page replaces the membership of its target with the pages that the replay applied before it (`replaceWithReplay`), then applies the R9 removals again.
- Tests: `S18-GF1 E61 a replay where the branch of m gives root_unavailable ...`, `S18-GF1 a restart page 2 inside a replay ...` (graph-state.test.mjs); the screen test `S18-GF1 E61` (graph.test.mjs). Checker: the world withdraws n and the root m together; the R10 oracle requires that each visible ID is in a replayed membership. Gate mutation `S18-GF1` (R10, depth 10).
- Class sweep: every replay status goes through `replayStep`. `applied` and the last page replace the pages (unchanged). `root_unavailable`, `restart_required`, `unreadable`, `failed` and an expired cursor end the target through `applyPage`: a policy outcome now uses `replaceWithReplay`; a failure fails the replay and keeps the old membership (E75, unchanged). The rule holds for the seed and for each branch, because the code is per target key.

### S18-GF2 (E20, AC5 R12): client bound notices

- Fix: `clientBoundNotices(state)` gives `branches` (24 open branches) and `targets` (a held cut, or a cursor at 8 pages). `offers` uses the same `pageBound` predicate. The screen shows `graph.notice.clientBound` in the targets panel and in the target section.
- Tests: `S18-GF2 E20 24 open branches and 8 pages ...`, `S18-GF2 a cut of a held set ...` (state); `S18-GF2 E20` (screen).
- Class sweep: branches (notice, no Expand), pages (notice, no Load more), held entity IDs and held relationship IDs (the cut sets `bound`, notice), list page (stops no offer; no notice, as the contract R12 says).

### S18-GF3 (E34, AC11): a null coded field shows `graph.code.unreadable`

- Fix: the display engine gives the unreadable text for a `required` kind with null or a missing value. In `graph-display.mjs` every `code` leaf is required; only the attribute `reason` and the `error.reason` root use the optional kind.
- Tests: `S18-GF3 E34 a null coded field ...` (graph-display.test.mjs: every code leaf, nullable count 3); `S18-GF3 E34` screen test (edge label, row, inspector); `test_gf3_real_owner_output_holds_null_only_in_the_nullable_coded_fields` (test_graph_display.py, real owner output).
- Class sweep: each code leaf of the page, entity, relationship, header and command roots. The real owner output holds null only in `attributes.[].reason`.
- Existing test lines changed: E34 in graph-display.test.mjs expected "None" for a null basis; it now expects the unreadable text (S18-Q9 lines; the decision changes the expected value). Three `includes('This value cannot be read')` lines take the final period.

### S18-GF4 (R8, R9, AC15, E37, E47, E111, E112, P72): the first seed read failure is F4, not F9

- Fix: the state fact `shown` (F11). A replay with no failed page sets it; open, close and popstate with no search clear it. Before F11 a withhold keeps the seed failed (F4) and does not start F9; retry or reload of the seed starts the replay (generation + 1). The screen shows the error title, the code text and the seed control; the click calls `view.refresh('explicit')`, so the freshness view keeps its lease rule.
- Tests: two state tests `S18-GF4 ...`; screen tests `S18-GF4 P72 ...` and `S18-GF4 after F11 ...`. Checker: R5 (retry of the failed first seed read starts the replay), R9 (withhold before and after F11). Gate mutation `S18-GF4` (R9).
- Class sweep: each first-read failure (lost read, 503, 404, 400, `stored_state_unreadable`, withhold) gives F4 with retry or reload by its retry kind.

### S18-GF5 (E31, E32): transport fails the whole read

- No code change. Screen test `S18-GF5` sends a raw page that is too deep, has a bad number and is too large; each fails the target with retry, keeps the members and offers Retry.

### S18-GF6 (E124): `display_name:not_returned`

- No code change. The existing `test_e124_*` in tests/test_graph_display.py holds it.

### S18-GF7 (R13): a control event without its target

- Fix: `controlTarget` returns a sentinel for a non-control event; an undefined target returns at once. `failureOnly` ignores an envelope that is not a plain object.
- Tests: `S18-GF7 each control event without its target ...` (state); checker R13 fires each target control with no target in each state. Gate mutation `S18-GF7` (R13).
- Class sweep: expand, collapse, loadMore, retry, reload, select, pin, unpin, drag.

### S18-GF8: number field trim, then digits

- No code change; `graph.mjs` already trims and uses `/^[1-9][0-9]{0,3}$/`. Screen test `S18-GF8` covers the form and the filter panel.

### S18-GF9 (AC3 order)

- No code change. `test_gf9_gc1_checks_the_envelope_then_the_writer_rule_then_payload_keys` (6 cases).
- Docs: local-review.md and src/smi_review/AGENTS.md state the order.

### S18-GF10 (E120)

- No code change. `test_gf10_post_knowledge_graph_is_404_with_a_valid_token_and_a_body_after_the_shared_checks`: a form body with a valid token gives 404; a JSON body gets the shared 415 refusal first; no row and no owner call.

### S18-GF11 (R6): a superseded page read is not aborted

- Fix: `abortTarget` emits `abort` only for a replay read or with `end` (open of another search, close, popstate with no search). Header and command reads keep their abort.
- Tests: `S18-GF11 ...` (state); checker R6 (`dropped`). Gate mutation `S18-GF11` (R6). The R6 mutation of AC15 moved to the new text.
- Existing test lines changed: E62 (rewritten under S18-Q9), E63 and E66 (the abort assertion is now "no abort").
- Checker cost: a superseded read with no cursor can only be ignored. The checker sends its answer and its loss once and then drops it from the model, so the default profile stays in budget.

### S18-GF12: one GC1 at a time

- No code change. State and screen tests `S18-GF12`.

### S18-GF13 (AC2 History): Back to a URL with no search

- Fix: `popstate` with no valid search aborts the command, the reads and the header, and resets the state.
- Tests: `S18-GF13 ...` (state, screen); checker R2. Gate mutation `S18-GF13` (R2).

## Checker

- Default profile (depth 10): 422,365 states, 166.8 s, no violation (measured on this machine, run alone). The budget is 300 s.
- `GATE_MUTATIONS`: five entries; each fails with its rule. AC15 mutations R1 to R15 pass; the R10 mutation needs depth 6 now, because a withhold before F11 does not start F9.

## Checks

- Node: all `tests/client/*.test.mjs` in sorted order, 537 tests, 537 passed, 0 failed (2,209 s).
- Recorder (`check_record.py --base 6ae04fc7 --label S18-gatefix` on f5a7b4a5): CHECK_FAILED with 4 PROTECTED_CHANGE, 5 TEST_CHANGE and 42 ASSERTION_CHANGE, the S18 set. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/f5a7b4a5c4b2-1797841606142523000-40edc070cbda4fd596fbf29d08f7086f.json`.
- `node tools/check_client.mjs`, `tools/check_docs.py`, ruff, lint-imports: pass. Client literal scan: `[]`.
- Focused managed pytest: tests/test_graph_screen.py, tests/test_graph_display.py, tests/test_graph_parity.py: 133 passed after the GF10 assertion fix (one run, then the GF10 test alone).
- No full pytest (the ticket forbids it).

## Deviations

- GF4: Retry and Reload of the seed before F11 go through the replay (freshness view), not a direct page read. Reason: the freshness lease rule.
- GF11: `abort` stays for the reads of a search that ends (open, close, popstate with no search).
- The checker world withdraws n and m together.
- The nullable code list has three paths; the real-output test proves it.
- GF10: my first test expected 404 for a JSON body. The shared router gives 415 first. I corrected the new test.

## Lessons applied

IMPLEM-001, IMPLEM-004, IMPLEM-011, IMPLEM-014, IMPLEM-017, IMPLEM-019, IMPLEM-022, IMPLEM-023.
