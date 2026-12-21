# S18 round 1 accepted findings (reviews/S18-r1/)

Tally: `python3 tools/tally.py reviews/S18-r1` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex lead wrote the hunts, the merge and the votes for C1 to C5 and C6 claude-1; a Claude fallback lead ran the other 5 votes). Answerer decision: answers/S18-r1-ans-decisions.md (card in reviews/S18-r1-cards.md). Round 1 sends every accepted finding to the Implementor. Binding lines: reviews/S18-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | BLOCKER | MAJOR | fix |
| C2 | BLOCKER | MAJOR | fix |
| C3 | BLOCKER | MAJOR | fix |
| C4 | MINOR | MINOR | fix |
| C5 | MINOR | MINOR | fix |
| C6 | MINOR | MINOR | fix |
| C7 | MINOR (Validator) | MINOR | fix; decided (a) by the Answerer |
| C8 | MINOR | MINOR | fix |

SPREAD: C1, C2 and C3 are BLOCKER by the tally and MAJOR by the Validator (one level); the tally severity binds.

Answerer RULE lines (binding):
- S18-R1-C7: A `not_found` answer with the retry kind `same-read` shows the `retry` control, like every other `same-read` code, with no exception for `not_found`.

## Validator correction instructions

Every instruction line of C7 is `consistent` with the Answerer rule S18-R1-C7 (reading 1 of the Validator: `errorRetry` uses only `retry_kind`; the contract row E111 changes to `retry`; reading 2 is `superseded` by the decision). C1 to C6 and C8 have no Answerer decision. The own reproductions of the Validator are in reviews/S18-r1/validator-vote.md.

### C1 — Replay strands removed or replaced targets: tally BLOCKER, Validator MAJOR

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: AC5 F1, F2 and F10; R10; R15; AC7): during a replay, the replay entry of a target that `collapse` removes or that `filters` replaces with a new branch key leaves the replay. The entry counts as ended, with no pages, no failure and no F4 effect. After the change, the replay ends as soon as every remaining entry has ended, so `finishReplay` must run at the end of `collapse` and `filters`. The replay envelope goes to `createFreshness` (the `replayResult`), F9 and F4 end by the R10 and S18-GF15 rules for the targets that the replay still holds, and the next freshness trigger starts a new replay. The new first-page reads that `filters` starts stay ordinary branch reads, as R15 states; they do not join the running replay. Keep S18-GF11: a replay read gets its `abort` effect (`abortTarget` already does this for mode `replay`).
- Non-binding: delete the key from `replay.targets`, or set `done: true` and `removed: true`. Drop the `metas` entries of a removed target so that the frontier map holds only the targets that remain.
- Regression tests to commit first (failing at 4e3af7d8):
  1. `tests/client/graph-state.test.mjs`, `C1 R10 a collapse during a replay ends the replay entry of that branch`. Input: `new Session().start()`, `.expand('A')`, `send({type:'revalidate'})`, `send({type:'collapse', target: key('A')})`, `answer('seed')`. Expected: `state.replay === null`, `state.replayResult.ok === true`, and the next `send({type:'revalidate'})` returns 1 `read` effect (the seed). Near-miss control: without the collapse, the replay stays pending until A answers.
  2. The same file, `C1 R10 R15 a filter change during a replay ends the replay entries of the replaced branch keys`. Input: start, expand A, revalidate, `send({type:'filters', filters:{basis:['observed']}})`, then answer every read in flight. Expected: `state.replay === null`, and the next revalidate returns 2 `read` effects (the seed and the new key of A).
  3. `tests/client/graph.test.mjs`, a mounted-screen case. Collapse the list row of an open branch while its replay page is held, release the remaining reads, then dispatch `focus`. Expected: new `/pages` calls, and Expand is offered again.
  4. In `tests/client/graph-state-check.mjs`, add an R10 oracle: when `after.replay !== null`, at least one target with `done: false` has a pending read of mode `replay`. Add one mutation (`collapse` without the replay reconciliation) that fails with R10.
- Scope: `graph-state.mjs` (`HANDLERS.collapse`, `HANDLERS.filters`, `finishReplay` and `replayEnvelope` if the metas change) and the tests above. Do not change `offers`; collapse and filters stay offered during a replay (AC15). Do not change the generation rules (R5) or the abort rules (R6, S18-GF11).

### C2 — Older sibling or buffered replay pages restore policy-removed IDs: tally BLOCKER, Validator MAJOR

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

### C3 — Arrow navigation is ignored on every list row: tally BLOCKER, Validator MAJOR

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: AC10, S18-G35): with focus on an entity list row (`data-graph-row` `e:<id>`), an arrow key computes `arrowTarget(positions(state), <row entity>, key)` and moves the focus to that entity. With no candidate, the focus stays and nothing is announced. A relationship row (`r:<id>`) has no arrow target (S18-G35: "Relationships are selected in the inspector or in the list, not by arrow keys"). The Ctrl, Meta and Alt rule, the field rule and the withheld rule do not change.
- Non-binding: which element gets the focus. Use the list row of the target entity when it is on the current list page, else the canvas node (`focusNode`). The checklist step in `docs/client-review-checklist.md` should name the result.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C3 E130 arrows act with focus on an entity list row`. Input: `setup()`, settle, `[first, second] = rows()`, focus `row('e:'+first)`, key `ArrowDown`. Expected: `document.activeElement` is not that row, and it is the row or node of `second` (literal IDs, as in E130 and E83). Near-miss controls: `ArrowRight` from the same row leaves the focus and the live region unchanged (no candidate within 45 degrees); an arrow on a relationship row changes nothing.
- Scope: the `keydown` handler of `graph.mjs`, plus the checklist line if it names the row case. No reducer change.

### C4 — Unknown graph URL keys reserve the shared inspector: tally MINOR, Validator MINOR

**CORRECTION INSTRUCTION (C4)**
- Behaviour (binding: AC2, S18-G23, AC8, S18-Q6): on the graph screen, the URL keys `candidate`, `lineage`, `scope` and `turn`, with any value, take no inspector selection and start no read. The graph selection of `select` shows in the shared inspector exactly as without the key. The other screens keep their URL selection unchanged. Hard limits: `readSelection` of `workspace.mjs` does not change (AC8), and `workspace.mjs` imports no graph module (S18-Q6).
- Non-binding mechanism: `entry.mjs` passes an option to `mountWorkspace` for the graph shell (for example, URL selection off), and `route()` then calls `openInspector(null)`. Document the option in `src/smi_review/static/client/AGENTS.md`.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C4 AC2 S18-G23 workspace URL keys on a graph URL leave the graph inspector`. Input: `setup({path: '/knowledge/graph?search=<SEARCH>&select=e:<ID.A>&<key>=99999999-2222-4333-8444-555555555555'})` for each of `candidate`, `lineage`, `scope` and `turn`, and once with the value `x`. Expected: `inspector().getAttribute('data-inspector-kind') === 'graph_entity'`, no call outside `/graph/`, and the label of A shown. Control: the `utm=1` case gives the same result (E118). Also add a workspace test that a non-graph shell with `?candidate=<uuid>` still opens the candidate inspector.
- Scope: `entry.mjs`, a small option in `mountWorkspace` (no graph import), and the tests and AGENTS.md lines above.

### C5 — Out-of-range stored created_at causes GR1 503: tally MINOR, Validator MINOR

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding: AC4, AC13): for any stored `created_at` that cannot become a Python `datetime` in the session (`infinity`, `-infinity`, year 10000 or later, before year 1 after the zone shift), `KnowledgeGraph.header` returns `_unreadable_header(search_id, workspace_id, now)`. GR1 then gives 200 with `data` exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, never 503. For each value that decodes, the output does not change: `created_at` stays `row['created_at'].isoformat()` (E137 compares it literally).
- Non-binding mechanism: select a guarded column, for example `CASE WHEN created_at >= '0001-01-02 00:00:00+00' AND created_at < '9999-12-31 00:00:00+00' THEN created_at END`, or read `created_at::text` with `isfinite`, and treat null as unreadable. Choose bounds that stay safe for the session time zone.
- Regression tests to commit first:
  1. `tests/test_graph_owner_s18.py`, `test_c5_header_of_an_undecodable_created_at_is_unreadable`, parametrized with `'infinity'`, `'-infinity'`, `'10000-01-01 00:00:00+00'` and `'0001-01-01 00:00:00+14'`. Tamper with `UPDATE knowledge_graph_searches SET created_at=%s::timestamptz WHERE id=%s` through `execute`. The existing `tamper` helper has no cast; add one, or use `execute` directly. Expected: `set(header) == UNREADABLE_KEYS` and `status == 'stored_state_unreadable'`, with no row written.
  2. `tests/test_graph_screen.py`, `test_c5_gr1_undecodable_created_at_is_200_unreadable`, with the same values. Expected: HTTP 200, `content_state` `source_free`, unreadable keys.
  3. Control: an untampered row keeps the E137 literal header.
  Run the tests only through the managed wrapper.
- Scope: `KnowledgeGraph.header` in `src/smi_knowledge/graph/store.py` and the tests above. Do not change `search`, `read`, `page`, the PR route or `api/codes.py` (AC17).

### C6 — Back to no search leaves governed inspector values outside a lease: tally MINOR, Validator MINOR

**CORRECTION INSTRUCTION (C6)**
- Behaviour (binding: AC2 and S18-GF13, AC7, R9, and the F11 end events): when the graph state has no search (`popstate` with no valid `search`, or `close`), the shared inspector holds no graph value. A `graph_entity` or `graph_relationship` selection that the graph screen showed is cleared to the empty inspector. A workspace URL selection is left alone (`inspect` already returns false for it).
- Non-binding mechanism: in `renderInspector`, when `!state.search` and the inspector shows a graph kind, call `inspector.inspect(null)`. `inspect(null)` exists in `workspace.mjs` and shows the empty inspector.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C6 S18-GF13 a history jump from a selection to no search clears the graph inspector`. Input: `setup({path:'/knowledge/graph'})`, fill `text` and submit the search form, select A by its row, then `place.history.entries.pop(); place.history.back(events)` (a 2-entry jump). Expected: `inspector()` has no `data-inspector-kind`, the text `A@seed` is absent, and after a `focus` event and `time.tick(20*60*1000)` it is still absent. Add the same case for a selected relationship. Near-miss control: a single Back to `?search=<S>` shows the `none` inspector state.
- Scope: `renderInspector` in `graph.mjs` (and `close` if it uses the same path). No reducer change.

### C7 — not_found same-read errors offer Reload instead of Retry: tally -, Validator MINOR

**CORRECTION INSTRUCTION (C7).** This instruction is consistent with the Answerer rule S18-R1-C7 (reading 1 chosen; reading 2 is superseded).
- Behaviour: `errorRetry` uses only `retry_kind` (`same-read` gives `retry`, any other kind gives `reload`). Change contract row E111 to "404 `not_found` (`same-read`): `retry`". If reading 2 is chosen, change only the contract text: add the `not_found` exception to R8 and S18-G16. Do not change the code.
- Regression test to commit first: in `tests/client/graph-state.test.mjs`, replace the E111 expectation at line 120 with `C7 R8 a not_found same-read error offers retry`. Input: a branch Load more answered with `errorEnvelope('not_found', 'same-read')`, and a GR1 header answered with the same envelope. Expected: `retry` offered for the target and the seed, no `reload`. Control: `errorEnvelope('invalid_request', 'new-human-request')` gives `reload`.
- Scope: `errorRetry` in `graph-state.mjs`, the E111 tests in Node and Python, and the contract row. The checker's `offerRule` must follow the chosen reading.

### C8 — Missing required coded leaves disappear through record rendering: tally MINOR, Validator MINOR

**CORRECTION INSTRUCTION (C8, one engine defect covering every `required` graph code)**
- Behaviour (binding: AC12, AC13, S18-GF3, and the `graph-display.mjs` header doc): in a `record`, a field whose kind is `required` and whose key is missing renders as the unreadable text (`graph.code.unreadable`) with its field label, the same as for `null`. A missing optional field stays omitted, as now. The other screens' displays (`TASK_VIEW`, `RESEARCH_VIEW`, `CONVERSATION_VIEW`, `DISCOVERY_VIEW`) do not change, because no non-graph kind sets `required`.
- Also mark as `required` only the codes that the owner writes in every shape of their record (E90). Codes that only some shapes carry must stay `optionalCode` or become shape-conditional. Example: `specificity` exists only for products (`smi_knowledge/catalog.py:41`, `extraction.py:49`), so `catalogs[].reference.specificity` and `interpretation.value.specificity` must not show unreadable for a brand.
- Regression test to commit first: `tests/client/graph-display.test.mjs`, `C8 AC13 a missing required code in a record shows the unreadable text`. Input: `graphDisplay(GRAPH_DISPLAY.entity, {entity_id:'e', label:'x', basis:'observed', attributes:[{assertion_id:'a', subject_id:'s', field:'caption', value:'example caption', locator:'$.caption', reason:null}]})`, and an entity without `basis`. Expected, EN: the text contains `State: This value cannot be read.` and `Basis: This value cannot be read.` (KO: the `graph.label.state` and `graph.code.unreadable` KO texts). Near-miss controls: a missing optional `reason` stays omitted, and a brand reference without `specificity` shows no unreadable text. Add a screen assertion through the real inspector (`graph.test.mjs`) for the attribute case. Each every-item check also asserts a non-empty set (E91).
- Scope: `createDisplay` `record` in `catalogs.mjs` (only the missing-key branch for `required` kinds), the `required` marks in `graph-display.mjs`, and the tests. Do not change the other display views.
