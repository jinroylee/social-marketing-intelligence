# S18-r2fix report (round 2 correction)

Goal: fix the accepted round 2 findings C1–C4 of `reviews/S18-r2/accepted.md`, each root cause and its class, with a failing test commit before each fix commit. The decision S18-R2-C2 (Answerer, option a) sets the C2 mechanism. Q2 answer: an ordinary page with `content_state` `withheld` uses F9; R8 does not change. C5 (rejected) and C6 (known issue) are not changed.

- Start: clean status; `git merge --ff-only coord/pilot-roadmap` to b9fef95d, then to 435a34af after the decision.
- Step-back note: `5a76f2be` (`.scratch/pilot-roadmap/implementor/S18-stepback.md`), committed before the first fix.
- Final code head: `3ee52161`. Not pushed.

## Commits

| Finding | Test commit | Fix commit |
|---|---|---|
| C3 | ffea7296 (+ 3ee52161, one more class instance) | d0577dbb |
| C4 | bb215c0a | 47f66712 |
| C2 | 8fdc4e4b | 569ba219 |
| C1 | 1648e1d5 | f169479a |

## Failing then passing (detached worktree, fast tests of each finding)

| Finding | Tests | At the test commit | At the fix commit |
|---|---|---|---|
| C3 | `^C3 (AC10\|controls)` in graph.test.mjs | ffea7296: 0 pass, 2 fail | d0577dbb: 2 pass, 0 fail |
| C4 | `^C4 (P37\|E88\|controls)` in graph.test.mjs | bb215c0a: 1 pass (the control), 2 fail | 47f66712: 3 pass, 0 fail |
| C2 | `^C2 (E105\|controls)` in graph-state.test.mjs | 8fdc4e4b: 1 pass (the control), 1 fail | 569ba219: 2 pass, 0 fail |
| C2 | `^C2 E105 AC7` in graph.test.mjs | 8fdc4e4b: 0 pass, 1 fail | 569ba219: 1 pass, 0 fail |
| C1 | `^C1 (AC7\|control:\|R15\|E63)` in graph.test.mjs | 1648e1d5: 1 pass (the control), 3 fail | f169479a: 4 pass, 0 fail |
| C1 | `^C1 AC7` in graph-state.test.mjs | 1648e1d5: 0 pass, 1 fail | f169479a: 1 pass, 0 fail |
| C1 | `^shorten` in freshness.test.mjs | 1648e1d5: 0 pass, 3 fail (`shorten is not a function`) | f169479a: 3 pass, 0 fail |

The C3 tests also pass at 47f66712 and 3ee52161. The C3 "controls" test fails at ffea7296 only on its near miss (the Select button inside the row), which is part of the fix.

Checker evidence:
- C2, full default profile on the unfixed reducer with the new oracles (8fdc4e4b): 460,162 states, 284.8 s, one rule broken, `R10 a replay with no failed page left the root of an open branch hidden` (60 times). Shortest path: answer(seed), expand(B), answer(B), expand(m), collapse(B), withhold, revalidate, answer(seed), answer(m).
- C1, `firstOnly` on the unfixed reducer with the new oracle (1648e1d5): depth 3, `R10 an applied ordinary page gave no lease effect with its envelope`. Path: answer(seed), expand(B), answer(B).
- After all fixes (3ee52161): 464,931 states, depth 10, 274.4 s, no violation. The count is higher than 460,162 because a withhold keeps the root values (C2), so more states differ.
- Mutations: `R2FIX_MUTATIONS` S18-R2-C1 (R10, depth 3), S18-R2-C2 hidden (R10, depth 10), S18-R2-C2 removed (R9, depth 6); each makes the checker fail with its rule (test `S18 round 2: each mutation of C1 and C2 ...`). All earlier mutations (R1–R15, gate fixes, round 1) still fail with their rules.

## Instances found by the class checks

### C1: every ordinary page read path against its display deadline

- Root cause: the reducer kept no page metadata, and only the replay envelope reached `createFreshness`.
- Fixed instances (one helper `lease` in `applyPage` of `graph-state.mjs`, one call site in `dispatch` of `graph.mjs`): the first page of Expand; Load more; Retry; Reload; the first pages that `filters` starts, also during a replay (the pending-read deadline of `shorten`); seed Load more, Retry and Reload after F11; an applied policy page (`restart_required`, `root_unavailable`); an ordinary page with `content_state` `withheld` (F9 through the view, E63).
- No `lease` effect: replay pages (they go to the R10 envelope); a stale page; the late page of a superseded read; an error; a lost read. The checker R10 oracle checks this for each response in every order of its model.
- `freshness.mjs`: one metadata check (`metadataDeadline`) now serves the read path and `shorten`. No other screen calls `shorten`; the other consumers keep their results (all client tests pass).
- Not changed: R8 (decision Q2), the R10 envelope, the server, the other screens. The screen has no timer of its own.

### C2: every recovery path that rebuilds a detached branch

- Root cause: `withhold` cleared `rootValue`, and no PR page gives the root as an item.
- Fixed instance: `withhold` keeps `rootValue` (hidden while F9 holds, because `visible` shows nothing then). This covers each F9 reason (`withheld`, `expired`, `invalid_metadata`, `unavailable`; the screen maps every other freshness reason to `unavailable`) and each recovery through a replay with no failed page.
- Removal paths (unchanged, now proved by the R9 oracle): a `root_unavailable` page (ordinary or replay) and a `restart_required` page that lists the root ID clear the value for good; the barrier of S18-R1-C2 stays. A failed replay keeps F9 and the hidden value.
- `filters` copies the root value to the new branch key (unchanged). The `finishReplay` step that takes a root value from a visible page after a policy removal stays (its comment now says why).
- Open, as the decision states: without a withhold, the root value stays the value from the time of Expand until a page with that ID applies (R1, the Validator's related fact). Option (a) does not change this.

### C3: every key and button inside a list row

- Root cause: the row handler treated a focused button inside a row as the row.
- Fixed instances: Enter and Space on the 7 entity-row action buttons (expand, pin, unpin, collapse, loadMore, retry, reload), on the entity Select button and on the relationship Select button. Each test checks `defaultPrevented === false`, the effect of the button and no row selection.
- Unchanged: Enter on an entity row, on a relationship row and on a canvas node selects; arrows, `e`, `p` and `c` from a row button keep the present behaviour (not decided); pointer clicks. Buttons of the targets panel and the inspector have no row ancestor.

### C4: every branch status text for one-neighbour and empty branches, EN and KO

- Root cause: `renderTargets` counted the root as a member, and test fixtures put the root in the branch membership, which the real PR route never does (E89).
- Fixed instances: `graph.branch.empty` and `graph.branch.noItemsMore` (count of entities other than the root plus relationships). A branch whose items the client bound cut shows no `graph.branch.empty`. The seed condition is unchanged. Tests in EN and KO.
- Fixture instances (root removed from the membership): `serve` of `graph-state-check.mjs`; two pages of `graph-parity.mjs`; the E88 test of `graph.test.mjs`; four pages of `graph-state.test.mjs` (E106, E131, E8, the 24-branch empty page); one page of `graph-layout.test.mjs` (E79).
- The checker R10 oracle had the same assumption: its held set got the root only from the membership. With real memberships, a replayed open root was reported as "not held". The held set now holds each open branch root (R1). This is the contract text, not a weaker oracle; the new C2 oracle now also requires that root to be visible. After this change and before C2 the state count was unchanged (460,162).

## Docs and contract

- Contract `S18-contract.md`: AC5 effects (`lease`), R1 and R9 (the S18-R2-C2 rule), AC7 (ordinary page deadline, S18-R2-C1), AC15 (new oracles and mutations).
- `src/smi_review/static/client/AGENTS.md`: `shorten`; the graph lease rule; the hidden root value; the empty notices; the row-button keys.
- ADR 0025: the root value in screen memory and the rejected options.
- `docs/local-review.md` D4: `shorten`. `docs/client-review-checklist.md`: Enter on a row button.

## Checks

- ruff (src, tests, tools): pass. mypy: no Python file changed in this round. Import contracts: 11 kept, 0 broken. check_docs: pass. check_client: pass (2,387 keys). Every AGENTS.md has its CLAUDE.md symlink.
- Guard at f169479a (`check_test_integrity.py --base 6ae04fc7`): 4 PROTECTED_CHANGE, 5 TEST_CHANGE, 42 ASSERTION_CHANGE, nothing else.
- Recorder (`--base 6ae04fc7 --label S18-r2fix`): run at the head that holds this report; the result file gives the record path, the status and the exit code.
- Node, all client tests at `3ee52161`: 581 tests, 581 pass, 0 fail, 0 cancelled, 0 skipped (3,167 s).
- Full suite, one serial managed run at `3ee52161`: 7,026 passed, 0 failed, exit 0 (2:08:40).

## Existing tests

- The only pre-S18 test file that changed is `tests/client/freshness.test.mjs`: three new tests for `shorten` were appended, as the C1 instruction asks. No existing line changed; the guard counts did not change.
- Lines changed in my own S18 test files: the fixtures without the root (C4), the R10 oracle held set (C4), the round 2 mutation test (one test for C1 and C2). Two of my new tests were corrected in their fix commit: the late-page case of the C1 reducer test (it answered the wrong read) and the poll interval of two `shorten` tests (the poll at 30 s renewed the lease).

## Lessons applied

IMPLEM-001 (fail-then-pass matrix; round 1 tests in the full runs), IMPLEM-011 (step-back note, fact table, structural oracles), IMPLEM-014 (AGENTS.md, ADR, local-review D4, checklist and contract in the fix commits), IMPLEM-017 (one positive oracle and one mutation for each new rule; states and seconds recorded), IMPLEM-019 (every sibling path of each class), IMPLEM-022 (fixtures copied from real PR output), IMPLEM-023 (one metadata predicate in `freshness.mjs`).
