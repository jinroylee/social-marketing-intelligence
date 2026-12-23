# S18-r3fix report (round 3 correction)

Goal: fix the accepted round 3 findings C1, C6, C7 and P6 of `reviews/S18-r3/accepted.md`, each root cause and its class, with a failing test commit before each fix commit. C2 to C5 and P3 to P5 are known issues (`reviews/S18-known-issues.md`) and are not changed.

- Start: clean status; `git merge --ff-only coord/pilot-roadmap` to cf2855ea.
- Step-back note: section "After round 3" added (2f515464). The two method changes: an oracle names the binding line of each exemption; the render-site list includes the references that stay in screen memory.
- Final code head: 2b38fe70. Not pushed.

## Commits

| Finding | Test commit | Fix commit |
|---|---|---|
| C1 | 8fb87949 | 4cbf31ea |
| C6 | fc379a7a | ecd26309 |
| C7 | ad6a11c7 | 62a3199f |
| P6 | 2b38fe70 (tests only; no product change, so no failing step) | - |

## Failing then passing (detached worktree)

| Finding | Tests | At the test commit | At the fix commit |
|---|---|---|---|
| C1 | `^S18-R3-C1` in graph-state.test.mjs | 8fb87949: 1 pass (the control), 1 fail | 4cbf31ea: 2 pass, 0 fail |
| C6 | `^(R9 a withheld screen keeps\|C6 R9)` in graph.test.mjs | fc379a7a: 0 pass, 2 fail | ecd26309: 2 pass, 0 fail |
| C7 | `^P31 P71` in graph.test.mjs | ad6a11c7: 0 pass, 1 fail | 62a3199f: 1 pass, 0 fail |

Failure output at the test commits:
- C1: `root_unavailable` case, `checked_at` actual `2026-10-01T00:00:05+00:00`, expected `2026-10-01T00:00:00+00:00`.
- C6: the detached name element of n after the withhold and the locale switch held `n@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: n` (expected `''`). After a policy removal, 11 detached elements got KO text, the rows of A, B, n, m and q, three relationship rows, the seed section title and two branch titles.
- C7: EN, the list headings held `Entity matches` (expected none).

The fix commit of C6 adds one more instance to the class test: the inspector name of n, kept before a collapse (it passed before the fix, because the workspace region drops its labels at each `inspect`).

Checker evidence for C1:
- Unfixed reducer with the new oracle (8fb87949), `firstOnly`: 13,777 states, depth 7, `R10 the replay frontier does not have one entry for each applied page`. Path: answer(seed@first), loadMore(seed), answer(seed@more), revalidate, answer(seed@first), withdraw(n), answer(seed@more), that is a later seed page of a replay that gives `restart_required`.
- After the fix (4cbf31ea): 466,587 states, depth 10, 189.8 s, no violation. All reducer tests: 74 of 74, the default profile (192 s) and every earlier mutation included.
- Mutation S18-R3-C1 (drops the metadata of a replay policy page): the checker fails with R10 at depth 7.

## Instances found by the class checks

### C1: every replay path that applies a page

- Root cause: the policy branch of `replayStep` ended its target and added no metadata; the R10 oracle copied this exemption.
- Fixed: one function `replayMeta` builds the entry of each applied replay page, the `ok` and `empty` pages and the policy pages. Instances: `restart_required` and `root_unavailable` as the first page of a branch; `restart_required` as a later page of a branch (key `:1`, test); `restart_required` as a later page of the seed (the checker path); the seed has no root, so PR gives it no `root_unavailable` (the same reducer branch would apply). A target that leaves the replay after its policy page (`collapse`, `filters`) takes its entries with it (control test, unchanged `leaveReplay` filter).
- Unchanged: the removals and barriers of the policy page, the `lease` effect, `freshness.mjs`, the server.

### C6: every place of `graph.mjs` that registers a label function

- Root cause: one helper `text` registered every element, also the elements of the dynamic regions that `render` builds again.
- Fixed: `labels.push` is now in one helper, `staticText`, used only by the 22 elements that the mount builds once (form, filter panel, camera panel, error title, new-search link). `text` registers nothing. Dynamic regions that used `text`: `renderFormStatus` (4 calls), `renderStatus` (5), `renderHeader` (10), `renderCanvas` (3), `controlButton` (1), `renderTargets` (8), `renderList` (5), `entityRow` (2), `relationshipRow` (2).
- Other retained references checked: the live region (`announcement` holds only counts and catalog keys); the canvas labels (set with `textContent`, no closure); the inspector (the workspace region `clear` drops its labels at each `inspect`; `renderInspector` calls `inspect` at each render); the event listeners of dynamic elements (on the detached element only).
- Events tested: withhold (`withheld` replay), policy removal (`root_unavailable` replay page of the branch of m), collapse, close of a search (Back to a URL with no search). Control: a shown row follows the locale before and after the change. The branch root value of S18-R2-C2 is in the reducer state, not in a label function.

### C7: every text that names the list rows

- Root cause: one heading `graph.list.seed` ("Entity matches") stood over all rows.
- Fixed: the list heading is `graph.list.items` (EN "Entities and relationships", KO "엔티티와 관계"); the row of a seed member has the word `graph.list.seed` (EN "Entity match", KO unchanged "엔티티 일치 항목"), from the seed membership. The unused key `graph.list.relationships` is removed.
- Other texts that name the rows: `graph.list.title` ("Graph items as a list", neutral, unchanged); `graph.seed.title` ("Entity matches") is the title of the seed section of the targets panel, which holds only the seed target, so it stays. The AC10 order, 50 rows a page and the row controls do not change (all AC10 and E84 tests pass).
- Contract P31 and AC10, `docs/user-guide.md` and the client AGENTS.md changed. The parity row P31 (`keep('noSelection', 'graph.list.seed')`) still holds: the word shows on the seed rows.

### P6: the listed S18-Q9 lines of `tests/test_graph.py`

A probe through the managed wrapper (a temporary test file, deleted after the run) read each page first:
- selected path (root: the shared account): no label with or without the filter (PR never holds its root);
- labelled path (the branch of the content item, outgoing): FIRST with the filter, FIRST and SECOND with no filter; after the revocation `root_unavailable` and no label;
- the branch of the content item, incoming: `empty`; in both directions: as the labelled path;
- the seed page of the journey test holds the handle before the revocation.

| Line (base) | Change |
|---|---|
| 528 (508) | `SECOND-SOURCE-LABEL` absent from `labelled`; control: the same path with no observation filter holds it |
| 544 (524) | absent from the branch of the neighbor in both directions; control: the same path with no filter holds it |
| 559, 560 (539, 540) | read the labelled path after the revocation; control: the same path holds FIRST before the revocation (in the same app), and SECOND with no filter |
| 299 (287) | the seed page holds no handle after the revocation; control: the json.dumps check of the same path before it |
| 550 (530) | the 400 body holds no submitted observation ID; control: the request path holds it |
| 540, 543, 554 | `first.id` in the observation IDs of the item support (`supports`), not in the full body |

Result: the 2 tests pass (managed run). No other line changed.

## Checks

- ruff (src, tests, tools): pass. mypy `tests/test_graph.py`: no issues. Import contracts: 11 kept, 0 broken. check_docs: pass. check_client: pass (2,387 keys). Every AGENTS.md has its CLAUDE.md symlink.
- Python graph tests after C7 (`test_graph_parity.py`, `test_graph_display.py`, `test_graph_screen.py`): 138 passed.
- Guard (`check_test_integrity.py --base 6ae04fc7 --head 2f515464`): 4 PROTECTED_CHANGE, 5 TEST_CHANGE (unchanged), 46 ASSERTION_CHANGE. The 4 new entries are the base lines 287, 508, 523 and 524 of `tests/test_graph.py`: the P6 lines 299, 528, 543 and 544, which kept their text in round 2 and now change. All TEST_CHANGE and ASSERTION_CHANGE entries are in the approved S18-Q9 and S18-Q10 files.
- Recorder: run at the report commit, after this file was committed. The result file gives the record path, the status and the exit code.
- Node, all client tests: 587 tests, 587 pass, 0 fail, 0 cancelled, 0 skipped, exit 0 at 2f515464 (3,257 s).
- Full suite: one serial managed run at 2f515464. 7026 passed, 0 failed, exit 0 (8,611 s).

## Existing tests

- Only `tests/test_graph.py` (the P6 lines, as the ticket permits). No other existing test changed. My own S18 test files: `graph-state.test.mjs`, `graph-state-check.mjs` (the R10 frontier count), `graph-state-mutations.mjs`, `graph.test.mjs`.

## Lessons applied

IMPLEM-001 (fail-then-pass matrix; all earlier reproductions in the full runs), IMPLEM-011 (step-back section; the oracle and the screen memory), IMPLEM-014 (contract, AGENTS.md and user guide in the fix commits; git grep of each changed text), IMPLEM-017 (one positive oracle and one mutation for C1; states and seconds), IMPLEM-019 (each sibling path of each class), IMPLEM-022 (P6 expectations from real PR output, read by a probe).
