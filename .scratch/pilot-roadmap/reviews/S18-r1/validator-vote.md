# S18 round 1 — Validator vote (blind third voter)

role: validator · generation: a43d77bce2da4a6aab0bec751e7cf572 · dispatch_id: S18-r1-validate

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/a43d77bce2da4a6aab0bec751e7cf572/tree`; `git rev-parse HEAD` = `9b654802d08a214447fcd8669524eb43dbe3db52` (equals the pinned SHA); `git branch --show-current` = (empty: detached HEAD). The product files equal `4e3af7d8`.

Method: I read the spec, the contract (AC1–AC18, rows E01–E138), the constraints, the decided list, the summary, REVIEW.md and voter.md. I did not open any vote, hunt, candidate-C*, plan-gate or isolation file. I reproduced every candidate with my own probes. They are in the session scratchpad (temporary, outside the tree and OUT):
- `/private/tmp/claude-501/s/147986073156/scratchpad/s18v/probe-state.mjs`: reducer level, C1, C2 (sibling) and C7. It uses the tracked `Session`, `serve` and `errorEnvelope` of `tests/client/graph-session.mjs`.
- `/private/tmp/claude-501/s/147986073156/scratchpad/s18v/probe-c2-replay.mjs`: C2, the replay instance.
- `/private/tmp/claude-501/s/147986073156/scratchpad/s18v/probe-screen.mjs`: C3, C4 and C6 through `setup()` of `tests/client/graph-screen.mjs`. It uses the real `mountGraph`, `mountWorkspace`, `createApi` and `createFreshness`, the DOM shim and a fake fetch.
- `/private/tmp/claude-501/s/147986073156/scratchpad/s18v/probe-c8.mjs`: C8, through `graphDisplay(GRAPH_DISPLAY.entity, …)`.
- `/private/tmp/claude-501/s/147986073156/scratchpad/s18v/probe_c5_db.py`: C5. It ran through the managed wrapper, run `validator-20261221195904-41478`.

I did not rerun the full suite. The check record (S18-gatefix2 at 4e3af7d8, guard stop only) and the run log (7007 passed) are present and nothing contradicts them.

Root causes: each candidate has its own root cause. C1 (target removal during a replay) and C2 (no barrier against out-of-order pages after a policy removal) are both in `graph-state.mjs`, but they are different defects with different corrections. C1 covers two handlers (`collapse`, `filters`). C2 covers every page-admission path. C8 is one engine defect, `createDisplay` `record` in `catalogs.mjs`, and it affects every `required` graph code.

---

## C1 — Replay strands removed or replaced targets

**Vote: REAL · Severity: MAJOR · own_repro: true**

Evidence (`graph-state.mjs`): `collapse` (HANDLERS.collapse) deletes `draft.targets[key]`, and `filters` replaces each branch key. Neither changes `draft.replay.targets[key]`, so the entry keeps `done: false`. `finishReplay` returns while any entry has `done: false`. `revalidate` returns at once while `draft.replay !== null`. The AC15 table ("Revalidating: as the state before, without `loadMore`, `retry`, `reload`, `expand`") keeps `collapse` and `filters` offered during a replay. Probe output:
```
C1a collapse offered during replay = true
C1a after seed answer: replay= true unfinished= 1 pendingReads= 0 inflight= 0
C1a next revalidate read effects = 0 expand offered for seed B = false
C1b filters offered during replay = true
C1b after all answers: replay= true unfinished= 1 pendingReads= 0
C1b next revalidate read effects = 0
```
Severity: MAJOR. AC5 F10 ends only when "every replay read of every target applied, ignored as a policy end (R10) or failed", and R10 says "The replay continues and ends when every target has ended". After a collapse or a filter change during a replay, F10 never ends, no later trigger reads (AC7), and `expand`, `loadMore`, `retry` and `reload` stay suppressed. The input is real: an offered Collapse or Apply filters while a focus or timer replay runs. This is a wrong result on a reachable input that the contract covers. It is not BLOCKER: no data is lost, and an unrelated lifecycle event (withhold, open, close) recovers the screen.

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: AC5 F1, F2 and F10; R10; R15; AC7): during a replay, the replay entry of a target that `collapse` removes or that `filters` replaces with a new branch key leaves the replay. The entry counts as ended, with no pages, no failure and no F4 effect. After the change, the replay ends as soon as every remaining entry has ended, so `finishReplay` must run at the end of `collapse` and `filters`. The replay envelope goes to `createFreshness` (the `replayResult`), F9 and F4 end by the R10 and S18-GF15 rules for the targets that the replay still holds, and the next freshness trigger starts a new replay. The new first-page reads that `filters` starts stay ordinary branch reads, as R15 states; they do not join the running replay. Keep S18-GF11: a replay read gets its `abort` effect (`abortTarget` already does this for mode `replay`).
- Non-binding: delete the key from `replay.targets`, or set `done: true` and `removed: true`. Drop the `metas` entries of a removed target so that the frontier map holds only the targets that remain.
- Regression tests to commit first (failing at 4e3af7d8):
  1. `tests/client/graph-state.test.mjs`, `C1 R10 a collapse during a replay ends the replay entry of that branch`. Input: `new Session().start()`, `.expand('A')`, `send({type:'revalidate'})`, `send({type:'collapse', target: key('A')})`, `answer('seed')`. Expected: `state.replay === null`, `state.replayResult.ok === true`, and the next `send({type:'revalidate'})` returns 1 `read` effect (the seed). Near-miss control: without the collapse, the replay stays pending until A answers.
  2. The same file, `C1 R10 R15 a filter change during a replay ends the replay entries of the replaced branch keys`. Input: start, expand A, revalidate, `send({type:'filters', filters:{basis:['observed']}})`, then answer every read in flight. Expected: `state.replay === null`, and the next revalidate returns 2 `read` effects (the seed and the new key of A).
  3. `tests/client/graph.test.mjs`, a mounted-screen case. Collapse the list row of an open branch while its replay page is held, release the remaining reads, then dispatch `focus`. Expected: new `/pages` calls, and Expand is offered again.
  4. In `tests/client/graph-state-check.mjs`, add an R10 oracle: when `after.replay !== null`, at least one target with `done: false` has a pending read of mode `replay`. Add one mutation (`collapse` without the replay reconciliation) that fails with R10.
- Scope: `graph-state.mjs` (`HANDLERS.collapse`, `HANDLERS.filters`, `finishReplay` and `replayEnvelope` if the metas change) and the tests above. Do not change `offers`; collapse and filters stay offered during a replay (AC15). Do not change the generation rules (R5) or the abort rules (R6, S18-GF11).

---

## C2 — Older sibling or buffered replay pages restore policy-removed IDs

**Vote: REAL · Severity: MAJOR · own_repro: true**

Evidence (`graph-state.mjs` `removeIds`, `admit`, `applyPage`, `replaceWithReplay`): `removeIds` edits only the applied pages and records no barrier. It does not touch the buffered pages in `replay.targets[*].pages`. A sibling's pending read still matches its own token and generation (S18-G9), so a page computed before the withdrawal merges the removed IDs back. Probe output:
```
C2 after restart: n visible = false m visible = false A status restart_required
C2 after older B page: n visible = true m visible = true
before: m visible true X open 2
after m root_unavailable: m visible false X status root_unavailable buffered A pages hold m true
after A replay commit: m visible true replay pending false checked_at A2 2026-10-01T00:00:00+00:00
```
The first two lines: A Load more gets `restart_required [n, m]`, then B's first page (computed before the withdrawal) arrives late. The last three lines: a replay where m's branch gives `root_unavailable`, then A's buffered pages from before the withdrawal commit.

Severity: MAJOR. S18 §Failure and recovery says "Policy response removes forbidden values immediately. Out-of-order, cancelled and expired-cursor results cannot repopulate them", and the contract Objective says "A policy response removes forbidden values at once". Here, withdrawn governed values come back on the canvas, in the list and in the inspector until the next good replay. The input is real (overlapping branches, a withdrawal, and normal out-of-order delivery). It is a timing window, but the spec names out-of-order results explicitly, so this is a covered reachable input and not a rare one. It is not BLOCKER: the S18-A02 test as written passes (filters plus a slow page, and the removal itself is immediate), and the next good replay corrects the screen. Note: the R9 sentence "No later response of an older generation adds a removed ID back" is narrower than the spec, because B's generation is current under S18-G9. The spec sentence still binds, and no constraint permits the restoration.

**CORRECTION INSTRUCTION (C2, one class over all page-admission paths)**
- Behaviour (binding: S18 §Failure and recovery; contract Objective; AC5 R9 "every membership and every governed value at once"; S18-A02; S18-G9 and S18-GF1 unchanged): after a policy page applies (`restart_required` or `root_unavailable`, including a late superseded `restart_required` page under R6 and S18-G12), no page that was answered before that removal may add a removed ID to any target. This covers 4 layers:
  (a) a pending ordinary page of another target (first, more, retry, reload) in `applyPage` and `admit`;
  (b) replay pages buffered in `replay.targets[*].pages` that `replaceWithReplay` commits later;
  (c) the replay commit after a sibling `root_unavailable` (S18-GF1);
  (d) the late superseded restart path in `HANDLERS.response`.
  The other items of such a page still apply. No generation other than that of the policy target changes (S18-G9). A removed ID can come back only through a read sent after the removal (a later replay, `reload`, Load more or Expand).
- Non-binding mechanism: give each removal a barrier `{entities, relationships, token}`, where `token` is the request-token counter value when the removal applied. In `admit` and `replaceWithReplay`, drop a barred ID from any page whose read token is lower than the barrier token. In `removeIds`, also filter the buffered replay pages. Clear the barriers on `open`, `close` and `popstate` with no search. A `checked_at` comparison is an alternative. Either way, write the rule in `src/smi_review/static/client/AGENTS.md` and in ADR 0025 if the state shape changes.
- Regression tests to commit first:
  1. `tests/client/graph-state.test.mjs`, `C2 R9 a sibling page sent before a policy removal adds no removed ID`. Input: `start()`, `.expand('A')`, `loadMore(A)` held, `send({type:'expand', id: ID.B})` held. Answer A's held read with `serve({withdrawn:true}, read)` (`restart_required [n, m]`), then B's read with `serve({withdrawn:false}, read)`. Expected: `ID.n` and `ID.m` not in `visible(state).entities`, the B root visible, A in F3 with `reload`. Near-miss control: a B page whose read is sent after the removal applies, with all its items.
  2. The same file, `C2 R10 S18-GF1 buffered replay pages add no root that a sibling root_unavailable removed`. Input as in `probe-c2-replay.mjs`: A with 2 applied pages, X expanded on m, revalidate, answer seed and A page 1. A page 2 is answered from the world before the withdrawal; the m read is answered after it (`root_unavailable`) and delivered first. Expected after the commit: `ID.m` not visible, and the replay ends.
  3. `tests/client/graph-state-check.mjs`: extend the R9 oracle so that an ID removed by an applied policy page does not become visible through a response to a read sent before that removal. The model world already has this interleaving (withdrawal of n and m, lost and late answers). Add one mutation (no barrier) that fails with R9.
- Scope: `graph-state.mjs` (`removeIds`, `admit`, `applyPage`, `replayStep` and `replaceWithReplay`, `HANDLERS.response`), the tests above, and docs only if the state shape changes. Do not change the R6 token and generation matching, the S18-GF11 no-abort rule or the R5 generations.

---

## C3 — Arrow navigation is ignored on every list row

**Vote: REAL · Severity: MAJOR · own_repro: true**

Evidence: in the `keydown` handler, `graph.mjs:1004` returns unconditionally for any list row before it calls `arrowTarget`. Probe output (`setup()`, two seed rows):
```
C3 row ArrowDown: focus stays on start row = true focus on other node/row = false
C3 row ArrowUp: focus stays on start row = true focus on other node/row = false
C3 row ArrowLeft: focus stays on start row = true focus on other node/row = false
C3 row ArrowRight: focus stays on start row = true focus on other node/row = false
C3 control: canvas ArrowDown moves first->second = true
```
Severity: MAJOR. AC10 and S18-G35 say "Keys act only when the focus is on the canvas or on a list row … An arrow key moves the focus to the nearest entity whose direction from the focused entity is within 45 degrees". AC16 requires keyboard-only and list-only traversal. The input is real and common (a keyboard user on a list row). The contract covers it, and the result is wrong for all four arrows.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: AC10, S18-G35): with focus on an entity list row (`data-graph-row` `e:<id>`), an arrow key computes `arrowTarget(positions(state), <row entity>, key)` and moves the focus to that entity. With no candidate, the focus stays and nothing is announced. A relationship row (`r:<id>`) has no arrow target (S18-G35: "Relationships are selected in the inspector or in the list, not by arrow keys"). The Ctrl, Meta and Alt rule, the field rule and the withheld rule do not change.
- Non-binding: which element gets the focus. Use the list row of the target entity when it is on the current list page, else the canvas node (`focusNode`). The checklist step in `docs/client-review-checklist.md` should name the result.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C3 E130 arrows act with focus on an entity list row`. Input: `setup()`, settle, `[first, second] = rows()`, focus `row('e:'+first)`, key `ArrowDown`. Expected: `document.activeElement` is not that row, and it is the row or node of `second` (literal IDs, as in E130 and E83). Near-miss controls: `ArrowRight` from the same row leaves the focus and the live region unchanged (no candidate within 45 degrees); an arrow on a relationship row changes nothing.
- Scope: the `keydown` handler of `graph.mjs`, plus the checklist line if it names the row case. No reducer change.

---

## C4 — Unknown graph URL keys reserve the shared inspector

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence: `entry.mjs:36-37` mounts `mountWorkspace` beside `mountGraph`. The workspace `route()` turns `candidate`, `lineage`, `scope` or `turn` into an inspector selection (`openInspector`) and starts its owner read. After that, `inspect()` returns false (`inspected !== null`, `workspace.mjs:696`). Probe output (`/knowledge/graph?search=<S>&select=e:<A>&<key>=<uuid>`):
```
C4 candidate: selection=true inspectorKind=candidate extra=["GET /evidence/candidates/99999999-2222-4333-8444-555555555555"]
C4 lineage: selection=true inspectorKind=task_lineage extra=["GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false"]
C4 scope: selection=true inspectorKind=scope_review extra=["GET /proposals/99999999-2222-4333-8444-555555555555/evidence"]
C4 turn: selection=true inspectorKind=conversation_turn extra=["GET /conversation-turns/99999999-2222-4333-8444-555555555555"]
C4 utm: selection=true inspectorKind=graph_entity extra=[]
```
The `utm` line is the control. A non-UUID value of `scope`, `turn` or `lineage` gives `invalid`, which also takes the inspector (`readScope`, `readTurn`, `readLineage`).

Severity: MINOR. AC2 says "The screen ignores each other key alone and keeps the valid keys", and AC8 requires the selected graph item in the shared inspector. Here the graph selection is not shown. The input is reachable, because a user can type or keep any URL (gap 23: "bookmarks carry extra keys"). But no link, form or document in the tree makes a graph URL with one of these four workspace key names, so this is a rare reachable input.

**CORRECTION INSTRUCTION (C4)**
- Behaviour (binding: AC2, S18-G23, AC8, S18-Q6): on the graph screen, the URL keys `candidate`, `lineage`, `scope` and `turn`, with any value, take no inspector selection and start no read. The graph selection of `select` shows in the shared inspector exactly as without the key. The other screens keep their URL selection unchanged. Hard limits: `readSelection` of `workspace.mjs` does not change (AC8), and `workspace.mjs` imports no graph module (S18-Q6).
- Non-binding mechanism: `entry.mjs` passes an option to `mountWorkspace` for the graph shell (for example, URL selection off), and `route()` then calls `openInspector(null)`. Document the option in `src/smi_review/static/client/AGENTS.md`.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C4 AC2 S18-G23 workspace URL keys on a graph URL leave the graph inspector`. Input: `setup({path: '/knowledge/graph?search=<SEARCH>&select=e:<ID.A>&<key>=99999999-2222-4333-8444-555555555555'})` for each of `candidate`, `lineage`, `scope` and `turn`, and once with the value `x`. Expected: `inspector().getAttribute('data-inspector-kind') === 'graph_entity'`, no call outside `/graph/`, and the label of A shown. Control: the `utm=1` case gives the same result (E118). Also add a workspace test that a non-graph shell with `?candidate=<uuid>` still opens the candidate inspector.
- Scope: `entry.mjs`, a small option in `mountWorkspace` (no graph import), and the tests and AGENTS.md lines above.

---

## C5 — Out-of-range stored created_at causes GR1 503

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence: `store.py` `header` selects `created_at` as a native timestamptz. psycopg raises `DataError` while it decodes the row, before the header checks run, and GR1 maps the error to 503. Managed run `validator-20261221195904-41478` at the pinned SHA:
```
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 RESULT unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 RESULT unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 RESULT unavailable
CREATED_AT None OWNER ok HTTP 200 RESULT ok
1 passed, 1 warning in 7.05s
```
The `None` line is the control: an untampered row.

Severity: MINOR. AC4 says "Each other stored value … gives 200 … `stored_state_unreadable` … GR1 never cuts an echo and never answers 503 for a stored value", so the sentence fails. But the input is synthetic: an SQL tamper. `created_at` is written by the database default, and no producer in the tree writes such a value. The REVIEW cap therefore makes it MINOR at most. It is not pre-existing for this contract: `header` and the GR1 rule are new in S18, although the old `search` and `read` paths decode the same column.

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding: AC4, AC13): for any stored `created_at` that cannot become a Python `datetime` in the session (`infinity`, `-infinity`, year 10000 or later, before year 1 after the zone shift), `KnowledgeGraph.header` returns `_unreadable_header(search_id, workspace_id, now)`. GR1 then gives 200 with `data` exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, never 503. For each value that decodes, the output does not change: `created_at` stays `row['created_at'].isoformat()` (E137 compares it literally).
- Non-binding mechanism: select a guarded column, for example `CASE WHEN created_at >= '0001-01-02 00:00:00+00' AND created_at < '9999-12-31 00:00:00+00' THEN created_at END`, or read `created_at::text` with `isfinite`, and treat null as unreadable. Choose bounds that stay safe for the session time zone.
- Regression tests to commit first:
  1. `tests/test_graph_owner_s18.py`, `test_c5_header_of_an_undecodable_created_at_is_unreadable`, parametrized with `'infinity'`, `'-infinity'`, `'10000-01-01 00:00:00+00'` and `'0001-01-01 00:00:00+14'`. Tamper with `UPDATE knowledge_graph_searches SET created_at=%s::timestamptz WHERE id=%s` through `execute`. The existing `tamper` helper has no cast; add one, or use `execute` directly. Expected: `set(header) == UNREADABLE_KEYS` and `status == 'stored_state_unreadable'`, with no row written.
  2. `tests/test_graph_screen.py`, `test_c5_gr1_undecodable_created_at_is_200_unreadable`, with the same values. Expected: HTTP 200, `content_state` `source_free`, unreadable keys.
  3. Control: an untampered row keeps the E137 literal header.
  Run the tests only through the managed wrapper.
- Scope: `KnowledgeGraph.header` in `src/smi_knowledge/graph/store.py` and the tests above. Do not change `search`, `read`, `page`, the PR route or `api/codes.py` (AC17).

---

## C6 — Back to no search leaves governed inspector values outside a lease

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence: `graph.mjs:842` `renderInspector` returns when `state.search` is null and leaves the inspector content as it was. The S18-GF13 popstate path resets the state (`HANDLERS.popstate`) and the freshness view closes. A single Back step does not show the defect: the entry before `?search&select` is `?search`, whose popstate clears the selection first. My single-step probe showed `label shown= false`. A one-step jump of 2 entries (`history.go(-2)`, or the browser's Back-button history menu) does reproduce it:
```
C6 before back: href= /graph?search=11111111-…&select=e%3Aa7b2fa1c… kind= graph_entity label shown= true
C6 after go(-2): href= /graph search= null selection= null canvas hidden= true kind= graph_entity label shown= true
C6 after focus + 20 min: label shown= true new calls= 0
```
Severity: MINOR. AC2 and S18-GF13 say "A `popstate` event to a URL with no valid `search` closes the open search … and the screen shows the empty form". F11 ends on "`popstate` with no search". R9 and AC7 keep governed values under the freshness lease. Here the label, identity and support of the closed search stay in the inspector with no lease and no revalidation. The input is real but rare: one jump of two or more history entries from a selected state to the empty form. Ordinary single-step Back does not reach it, so I vote below the hunter's MAJOR.

**CORRECTION INSTRUCTION (C6)**
- Behaviour (binding: AC2 and S18-GF13, AC7, R9, and the F11 end events): when the graph state has no search (`popstate` with no valid `search`, or `close`), the shared inspector holds no graph value. A `graph_entity` or `graph_relationship` selection that the graph screen showed is cleared to the empty inspector. A workspace URL selection is left alone (`inspect` already returns false for it).
- Non-binding mechanism: in `renderInspector`, when `!state.search` and the inspector shows a graph kind, call `inspector.inspect(null)`. `inspect(null)` exists in `workspace.mjs` and shows the empty inspector.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C6 S18-GF13 a history jump from a selection to no search clears the graph inspector`. Input: `setup({path:'/knowledge/graph'})`, fill `text` and submit the search form, select A by its row, then `place.history.entries.pop(); place.history.back(events)` (a 2-entry jump). Expected: `inspector()` has no `data-inspector-kind`, the text `A@seed` is absent, and after a `focus` event and `time.tick(20*60*1000)` it is still absent. Add the same case for a selected relationship. Near-miss control: a single Back to `?search=<S>` shows the `none` inspector state.
- Scope: `renderInspector` in `graph.mjs` (and `close` if it uses the same path). No reducer change.

---

## C7 — not_found same-read errors offer Reload instead of Retry

**Vote: PRODUCT DECISION · Severity (if accepted): MINOR · own_repro: true**

Evidence: `graph-state.mjs:325` `errorRetry` returns `reload` for `not_found` even when `retry_kind` is `same-read`. PR (`graph_routes.py:99-100`) and GR1 (`graph_routes.py:203`) both send `not_found` with `RETRY_SAME_READ`. Probe output:
```
C7 branch not_found same-read: retry = false reload = true
C7 GR1 not_found same-read: retry = false reload = true
```
Two binding texts conflict for this input:
- Reading 1, AC5 R8 and S18-G16: "The control is `retry` when the retry kind is `same-read`, and `reload` for each other retry kind" (card G16: "the envelope retry kind decides the control"). Under this reading the code is wrong.
- Reading 2, contract row E111: "PR answers … 404 `not_found` … | 400 and 404: `reload` offered, no `retry`" (gap 16 calls 404 "non-retryable"). Under this reading the code is right. The code follows E111, and `tests/client/graph-state.test.mjs:120` asserts it.

The owner must say which text governs. Either control re-reads the missing search or root, so the effect is small.

**CORRECTION INSTRUCTION (C7, only if reading 1 is chosen)**
- Behaviour: `errorRetry` uses only `retry_kind` (`same-read` gives `retry`, any other kind gives `reload`). Change contract row E111 to "404 `not_found` (`same-read`): `retry`". If reading 2 is chosen, change only the contract text: add the `not_found` exception to R8 and S18-G16. Do not change the code.
- Regression test to commit first: in `tests/client/graph-state.test.mjs`, replace the E111 expectation at line 120 with `C7 R8 a not_found same-read error offers retry`. Input: a branch Load more answered with `errorEnvelope('not_found', 'same-read')`, and a GR1 header answered with the same envelope. Expected: `retry` offered for the target and the seed, no `reload`. Control: `errorEnvelope('invalid_request', 'new-human-request')` gives `reload`.
- Scope: `errorRetry` in `graph-state.mjs`, the E111 tests in Node and Python, and the contract row. The checker's `offerRule` must follow the chosen reading.

---

## C8 — Missing required coded leaves disappear through record rendering

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence: `catalogs.mjs:5420-5422` (`createDisplay`, `case 'record'`) filters fields with `Object.hasOwn(value, key)` before `display()`. The `required` rule at `:5386` therefore never sees a missing required code. Probe output:
```
C8 missing state EN: Entity ID: e; Label: x; Basis: Observed in the source; Assertions: ((Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None))
C8 missing state KO: 엔티티 ID: e; 레이블: x; 근거: 출처에서 관측됨; 단언: ((단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음))
C8 control null state EN: … Field: Caption; State: This value cannot be read.; Value: example caption; …
C8 entity without basis EN: Entity ID: e; Label: x
```
The `null` line is the control.

Severity: MINOR. AC13 says a PR item with "a missing key renders each such leaf as its unreadable catalog text", and the `graph-display.mjs:5` doc says "null or a missing value gives `graph.code.unreadable`". Instead the leaf silently disappears. The input is synthetic: the owner (`store.py` `_projection`) always writes `state` and `basis`, and no file or user path produces the missing key. So the REVIEW cap makes it MINOR at most.

**CORRECTION INSTRUCTION (C8, one engine defect covering every `required` graph code)**
- Behaviour (binding: AC12, AC13, S18-GF3, and the `graph-display.mjs` header doc): in a `record`, a field whose kind is `required` and whose key is missing renders as the unreadable text (`graph.code.unreadable`) with its field label, the same as for `null`. A missing optional field stays omitted, as now. The other screens' displays (`TASK_VIEW`, `RESEARCH_VIEW`, `CONVERSATION_VIEW`, `DISCOVERY_VIEW`) do not change, because no non-graph kind sets `required`.
- Also mark as `required` only the codes that the owner writes in every shape of their record (E90). Codes that only some shapes carry must stay `optionalCode` or become shape-conditional. Example: `specificity` exists only for products (`smi_knowledge/catalog.py:41`, `extraction.py:49`), so `catalogs[].reference.specificity` and `interpretation.value.specificity` must not show unreadable for a brand.
- Regression test to commit first: `tests/client/graph-display.test.mjs`, `C8 AC13 a missing required code in a record shows the unreadable text`. Input: `graphDisplay(GRAPH_DISPLAY.entity, {entity_id:'e', label:'x', basis:'observed', attributes:[{assertion_id:'a', subject_id:'s', field:'caption', value:'example caption', locator:'$.caption', reason:null}]})`, and an entity without `basis`. Expected, EN: the text contains `State: This value cannot be read.` and `Basis: This value cannot be read.` (KO: the `graph.label.state` and `graph.code.unreadable` KO texts). Near-miss controls: a missing optional `reason` stays omitted, and a brand reference without `specificity` shows no unreadable text. Add a screen assertion through the real inspector (`graph.test.mjs`) for the attribute case. Each every-item check also asserts a non-empty set (E91).
- Scope: `createDisplay` `record` in `catalogs.mjs` (only the missing-key branch for `required` kinds), the `required` marks in `graph-display.mjs`, and the tests. Do not change the other display views.

---

## Votes by kind

REAL: C1 (MAJOR), C2 (MAJOR), C3 (MAJOR), C4 (MINOR), C5 (MINOR), C6 (MINOR), C8 (MINOR). PRODUCT DECISION: C7 (MINOR if accepted). NOT REAL: none.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
