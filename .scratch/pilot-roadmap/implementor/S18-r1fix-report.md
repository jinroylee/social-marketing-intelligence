# S18 r1fix report (correction round 1)

Inputs: `reviews/S18-r1/accepted.md` (C1 to C8), `reviews/S18-constraints.md`, `contracts/S18-contract.md`, `reviews/S18-decided.md`,
the Answerer rule S18-R1-C7. Start: `coord/pilot-roadmap` at `cd2725b8` (fast-forward). Final code head: `e389df91`.

Contract first: `bd07f4b3` (rows E111, R8, R9, R10, F10 and two AC15 checker bullets; the step-back note "S18 r1fix" in
`implementor/S18-plan-notes.md`, IMPLEM-011).

## Commits

| Finding | Test commit | Fix commit |
|---|---|---|
| C1 | `ed8b1eec` | `d909b1e2` |
| C2 | `39ead4ad` | `49e825d9` |
| C3 | `5875c4bd` | `1fb5d1e1` |
| C4 | `4807d1c4` | `f050cca0` |
| C7 | `09aea892` | `41554bf3` |
| C6 | `ca3f6628` | `2b09ce6b` |
| C8 | `ede3ed58` | `c61f6c97` |
| C5 | `8d4c9a1f` | `ef66a038` |

Other commits: `df080cd7` (a mypy type for `EMPTY_SCOPE` in my own S18 test file), `e389df91` (the R9 mutation text names the new
`bar()` line of the C2 fix; the mutation still removes no ID; least depth 6, as before).

## Failing then passing

Node, rerun in a detached worktree at each commit (`node --test --test-name-pattern=<pattern> <file>`, the counts of `ℹ pass` and
`ℹ fail`):

| Finding, tests | At the test commit | At the fix commit |
|---|---|---|
| C1, `^C1 ` in graph-state.test.mjs | 1 pass, 3 fail | 4 pass, 0 fail |
| C1, `^C1 ` in graph.test.mjs (screen) | 0 pass, 1 fail | 1 pass, 0 fail |
| C1, the C1 mutation test | 0 pass, 1 fail | 1 pass, 0 fail |
| C2, `^C2 ` in graph-state.test.mjs | 1 pass, 4 fail | 5 pass, 0 fail |
| C2, the C2 mutation test | 0 pass, 1 fail | 1 pass, 0 fail |
| C3, `^C3 ` in graph.test.mjs | 0 pass, 1 fail | 1 pass, 0 fail |
| C4, `^C4 ` in graph.test.mjs | 0 pass, 2 fail | 2 pass, 0 fail |
| C7, `C7` in graph-state.test.mjs | 0 pass, 2 fail | 2 pass, 0 fail |
| C6, `^C6 ` in graph.test.mjs | 0 pass, 1 fail | 1 pass, 0 fail |
| C8, `^C8 ` in graph-display.test.mjs | 0 pass, 2 fail | 2 pass, 0 fail |
| C8, `^C8 ` in graph.test.mjs (screen) | 0 pass, 1 fail | 1 pass, 0 fail |

The test that passes at the C1 test commit is the control `C1 S18-G37 the replay announcement after a collapse counts only the
changes of the replay`; it keeps the announcement rule during the fix. The test that passes at the C2 test commit is the control
`C2 R9 open, close and popstate with no search end the barriers`.

First failures at the test commits: C3 `assert.notEqual` of the focused row; C4 `candidate=99999999-...` (the inspector kind was
`candidate`); C6 `entity: the inspector holds no graph kind` (actual `graph_entity`); C7 the E111 control was `reload`; C8 the
record text without `State: This value cannot be read.`

C5 (Python, managed wrapper, `-k c5`): at `8d4c9a1f` 10 failed (4 owner values, 2 edge controls at the outside step with
`psycopg.DataError: timestamp too large (after year 10K)`, 4 GR1 values); at `ef66a038` with `-k "c5 or e137 or e5"` 73 passed.

## Per finding

### C1: a collapse or a filter change during a replay

- Rule: the replay entry of a target that `collapse` removes or `filters` replaces leaves the replay with no pages and no failure;
  `finishReplay` runs at the end of both events (R10, R15, S18-G37).
- Class check: the table test `C1_ENTRIES` × `C1_EVENTS`: entry states (page 1 pending, a later page pending, done with its pages,
  done failed, done by a policy page) × events (collapse, filters, popstate with no search, open of another search, close).
- Instances found and fixed: `collapse`, `filters`. `open`, `close` and `popstate` with no search reset the whole state already
  (control rows).
- Checker: the R10 oracle "a running replay has no pending replay read"; the frontier oracle uses only metas of targets that remain.
  Mutation `S18-R1-C1` fails with R10 at depth 5.

### C2: pages answered before a policy removal

- Rule: a policy removal gives each removed ID a barrier (`barred`, the request counter at the removal). A page whose read was sent
  before the removal adds no removed ID (and no relationship with a removed end); its other items apply (R9, S18-G9 unchanged).
- Class check: the table test over the removals (`restart_required`, `root_unavailable`, late superseded `restart_required`) ×
  the admission paths (first, more, retry, reload) × the send time (before, after), with the generation checks of S18-G9 and an
  R12 assertion; a replay page for each status; the barrier ends at `open`, `close` and `popstate` with no search.
- Instances found and fixed: 4 layers. (a) an ordinary page of another target in `applyPage`; (b) buffered replay pages in
  `replaceWithReplay`; (c) the replay commit after a sibling `root_unavailable`; (d) the late restart path of `HANDLERS.response`.
- A relationship with a barred end is also dropped: without this, the checker found "R12 bound_reached without a cut" at depth 10.
- Checker: an old world (`answer(label@old)`) for reads in flight at a withdrawal, and the R9 oracle "a page answered before a
  policy removal added a removed ID". Mutation `S18-R1-C2` fails with R9 at depth 6.

### C3: arrow keys on list rows

- Class check: the key handlers of list rows. Enter, `e`, `c` and `p` acted already; the arrows returned early.
- Instances fixed: the four arrows on an entity row (focus moves to the row of the target, its node when that row is on another
  list page). A relationship row has no arrow target (S18-G35): the test checks all four arrows there and the Ctrl, Meta and Alt
  no-ops.

### C4: workspace URL keys on the graph URL

- Class check: every inspector URL key of the shared workspace, each with a valid UUID and a malformed value, and a `utm` control.
- Instances fixed: `candidate`, `lineage`, `scope`, `turn`. `mountWorkspace` has the option `urlSelection` (default true);
  `entry.mjs` sets it false for the graph shell. Every other shell keeps its URL selection (test for each key on `/`).
- The AC8 test (my own S18 file) now shows the candidate rule on a non-graph shell, because on the graph shell the key selects
  nothing.

### C5: an undecodable stored `created_at`

- Class check: the stored fields that the graph reads decode in Python.
  - GR1 (`header`): `id` and `query_result_id` (uuid), `scope` (text, checked), `producer_id` and `method_version` (text, checked),
    `producer_kind` (CHECK), `created_at` (timestamptz, not checked). Fixed: `created_at`.
  - PR (`page`): `scope::text` and the cursor `state::text` go through `_decode`; `expires_at` is compared in SQL; no timestamp is
    decoded in Python. No instance.
  - `read` (`SELECT *`, the agent tool `graph.read` and `search`) decodes `created_at` too. Not changed: the binding scope of C5
    says "Do not change `search`, `read`, `page`". Open instance for the review.
- Fix: the header query selects `created_at` as NULL when it is not finite or its year in the session time zone is not 1 to 9999
  (the range that the psycopg text loader decodes, read from its source); NULL gives the unreadable header.
- Controls: the first and the last instant that decodes in the session zone are echoed; one microsecond outside each is unreadable.

### C6: the inspector after the search closes

- Class check: the events that end the search: `popstate` with no search, `close`.
- Instances fixed: both. `renderInspector` clears a graph kind that the screen showed; a workspace URL selection stays.
- The test covers an entity and a relationship, a 2-entry history jump, focus and lease expiry, and a single Back as a control.

### C7: `not_found` with `same-read`

- Rule (Answerer S18-R1-C7, word for word): "A `not_found` answer with the retry kind `same-read` shows the `retry` control, like
  every other `same-read` code, with no exception for `not_found`."
- Instance fixed: `errorRetry` uses only `retry_kind`. Contract row E111, the E111 test (my own S18 file), AGENTS.md and
  local-review.md changed. The test covers a branch Load more, the GR1 header and a `new-human-request` control.

### C8: a missing required code in a record

- Class check: every record of `GRAPH_DISPLAY` with no keys, in EN and KO, against a literal list of 42 required code paths.
- Instance fixed: one engine branch (`createDisplay`, kind `record`): a missing required field shows its label and the unreadable
  text. No other display marks a field required.
- Owner shapes (E90): `specificity` exists only for a product (catalog reference and mention value), so it is optional. Real owner
  output shows no unreadable text (`test_c8_real_owner_values_...`, brand references without `specificity`).

## Checks

- ruff (src, tests, tools): pass. mypy on the 4 changed Python files: pass. Import contracts: 11 kept. check_docs: pass.
  check_client: pass.
- Checker default profile (depth 10): the AC15 test passed in 201 s in the full Node run (bounds: 2,000,000 states, 300 s). Alone,
  after the C2 fix: 460,162 states, 183 s, no violation.
- Node, all client tests at `e389df91`: 564 tests, 564 passed, 0 failed, 0 cancelled, 0 skipped. (A first run at `df080cd7` had
  1 failure: the R9 mutation text of the AC15 mutation test; fixed by `e389df91`.)
- Recorder at `e389df91`: CHECK_FAILED, exit 1, with 4 PROTECTED_CHANGE, 5 TEST_CHANGE and 42 ASSERTION_CHANGE (the S18 set).
  Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e389df915a6a-1797894617227339000-56a7d116f1e5410988a0469104cd3cbd.json`.
- Full suite (one serial managed run at e389df91, through dbtest_lock.sh --managed implementor): 7026 passed, 0 failed, 0 errors, 0 skipped, 6611.43 s (1:50:11), exit 0.

## Existing tests

No existing test line outside my own S18 files changed; the guard counts did not change. Lines changed in my own S18 test files:
the E111 expectation (C7), the AC8 candidate part (C4), two controls of `graph-display.test.mjs` and the GF3 nullable count (C8),
the type of `EMPTY_SCOPE`, the R9 mutation text.

## Lessons applied

IMPLEM-001 (the fail-then-pass matrix above), IMPLEM-011 (the step-back note, the class tables and the positive oracles R9 and R10),
IMPLEM-014 (AGENTS.md, ADR 0025, local-review.md, knowledge.md and the checklist in the fix commits), IMPLEM-017 (contract rows
first, one mutation for each new rule), IMPLEM-019, IMPLEM-022 (literal expected values, non-empty sets before `.every`),
IMPLEM-023.
