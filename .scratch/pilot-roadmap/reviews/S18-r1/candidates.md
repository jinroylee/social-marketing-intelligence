# S18 round 1 candidates

Review head: `9b654802d08a214447fcd8669524eb43dbe3db52`. Scope: `6ae04fc7d86b72dc17950848e80fb9cbfa996219..4e3af7d857b2` over ticket product paths.

Four independent fresh hunters completed. Duplicate reports are merged below. No candidate is dropped as decided: each retained class has distinct new evidence or an uncovered binding requirement. The independent plan-gate questions remain in plan-gate.md; they are not implementation findings. Baseline evidence is in baseline-check.md. Candidate severities are proposals, not adjudications. No votes appear here.

## C1 — Replay strands removed or replaced targets

- Lens(es): L1, L3
- Tag (primary): composition-order
- Proposed severity: MAJOR
- PRE-EXISTING: no
- Baseline check: The graph reducer/screen do not exist at the baseline (git show exit 128). These replay interleavings have no baseline path.
- Decided-list check: No decided item permits orphan replay targets. GF11 addresses abort rules; GF15 addresses successful replay errors. The new evidence is offered Collapse/Filters leaving F10 pending with zero reads.

### Evidence S18-R1-L1-1

- Class: spec-intent, test-gap (C6.13).
- Locations: `src/smi_review/static/client/graph-state.mjs:522` (collapse), `:570` (filters), `:448` (finishReplay), `:587` (subsequent trigger ignored).
- Input: **real**. Collapse and Apply traversal filters remain offered during a focus/timer replay (AC15 explicitly preserves these controls). A slow branch answer is a normal network ordering.
- Expected: AC5 F10/R10 and S18-G15 require the replay to finish after its targets have finished; AC7 requires subsequent focus/timer revalidation through shared freshness. R13/AC15 allow Collapse and Filters while revalidating.
- Actual: both handlers abort an in-flight replay request and delete/replace its target, but leave its `replay.targets[oldKey].done` false. After every remaining request answers there are zero pending reads, yet F10 remains. Future freshness triggers start no read, and Expand/Load more/Retry/Reload remain suppressed. The screen can recover only through an unrelated lifecycle change such as eventual lease expiry; it does not finish this successful read cycle.
- Every confirmed instance: (1) collapse the branch whose replay answer is pending; (2) change filters while an open branch replay is pending, replacing its key. The same filter values also abort and replace that pending target without completing its replay entry.
- Test gap: the R10 oracle in `tests/client/graph-state-check.mjs` checks completion effects only if `before.replay !== null && after.replay === null`; it has no oracle for a replay with no pending/in-flight read and an unfinished orphan entry. Thus the all-green checker does not establish this F10 end rule.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs replay
```

Literal output:

```text
collapse offered= true
{"action":"collapse","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
filters offered= true
{"action":"filters","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
screen collapse offered= true branch replay pending= true
{"pending":0,"replay":true,"nextFocusReads":0,"expandAvailable":false}
```

The last two lines exercise `mountGraph`, real API transport, shared freshness, and the offered list-row Collapse button. The earlier lines exercise both reducer handlers independently.

### Evidence S18-R1-L3-1

- Class: composition-order
- Locations: `src/smi_review/static/client/graph-state.mjs:522`, `:570`, `:443`, `:587`.
- Expected: AC5 F10 ends when "every replay read of every target applied, ignored as a policy end (R10) or failed"; R10 says "The replay continues and ends when every target has ended." R15 permits filters to supersede branch reads and replace their memberships. AC7 requires the shared freshness triggers to revalidate the remaining open graph.
- Actual: Collapse and Filters remain offered during replay. Both abort a branch's replay read and delete/replace its target, but neither removes or ends its entry in `replay.targets`. After all remaining reads answer successfully, that old entry still has `done:false`. `finishReplay` cannot settle; the shared freshness read remains pending and further focus/timer triggers do not read. This stalls revalidation until an unrelated ending event, such as the preceding lease expiring and withholding the graph. This can unnecessarily remove the screen even though all its remaining reads succeeded.
- All instances found: (1) collapse a branch whose replay read is pending; (2) apply filters while any branch replay read is pending, including an unchanged filter digest. Both target mutations omit replay reconciliation.
- Reproduction is a real offered user path, driven through the tracked mounted-screen harness: real `graph.mjs`, API transport, shared inspector and `createFreshness`; the harness delays the existing model fixture's ordinary branch response. No invented reducer state or unproducible value is used. No actual browser or database is claimed.
- Probe: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L3.mjs`

Literal relevant output:

```text
screen collapse {"offered":true,"replayPending":true,"unfinishedTargets":1,"extraPagesOnNextFocus":0}
screen filters {"offered":true,"replayPending":true,"unfinishedTargets":1,"extraPagesOnNextFocus":0}
```

## C2 — Older sibling or buffered replay pages restore policy-removed IDs

- Lens(es): L1, L3
- Tag (primary): composition-order
- Proposed severity: BLOCKER
- PRE-EXISTING: no
- Baseline check: graph-state.mjs is absent at the baseline (git show exit 128).
- Decided-list check: New cross-target and buffered replay evidence, beyond GF1 own-target replacement and GF11 superseded-read abortion. No decided item permits removed IDs returning.

### Evidence S18-R1-L1-2

- Class: spec-intent, test-gap (C6.12/C6.13).
- Locations: `src/smi_review/static/client/graph-state.mjs:542` (per-target response match), `:375`–`:381` (page admission), `:257` (removal has no protection against outstanding sibling values).
- Input: **real**. Open A, start B, hold B's response that was computed before revocation, withdraw shared support, then Load more A. This is the documented overlapping-branch and out-of-order-response user path; the probe uses `serve`'s own withdrawal and cursor `restart_required` behavior, with no invented policy response.
- Expected: spec §Failure and recovery: “Policy response removes forbidden values immediately. Out-of-order, cancelled and expired-cursor results cannot repopulate them.” AC5 R9 requires immediate global removal; E69 requires a later older page containing n to be ignored. G9's separate generation counters must also hold.
- Actual: A's cursor response removes n and m, but the pre-withdrawal B response still matches B's pending token/generation, so it merges n/m and their relationships back into `visible(state)`. Policy increments only A's generation; B has no record that its values have since been forbidden. The canvas, list and inspector all read this restored visible map.
- Every confirmed instance: shared node n and shared branch-root candidate m both return from the older sibling first page. The admission path is shared by normal first/Load more/retry/reload responses; the demonstrated failure requires only a sibling first page, not a fabricated replay or malformed state.
- New evidence relative to the decided stale-page cases: existing E69/E107 tests supersede the *same* target (or explicitly change filters), so token/generation matching rejects its old page. This probe leaves the sibling read current while a real cursor policy response removes its shared entities. None of GF1–GF15 decides that this restoration is allowed.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs withdrawal
```

Literal output:

```text
n after real-world restart= false
n after old B first page= true
m after old B first page= true
```

### Evidence S18-R1-L3-2

- Class: composition-order
- Locations: `src/smi_review/static/client/graph-state.mjs:257`, `:375`, `:422`, `:430`, `:547`.
- Expected: S18-A02 requires that a governed withdrawal removes affected nodes immediately and that stale pages do not merge. AC5 R9: "No later response of an older generation adds a removed ID back." E69 explicitly requires: restart removes n, then a late older page containing n is ignored. R9 applies removals to "every membership and every governed value at once"; it also removes an unavailable root from all memberships.
- Actual: `removeIds` edits only applied target pages, not buffered `replay.targets[*].pages`, and it records no cross-target removal barrier. A sibling target's already computed response remains admissible because its pending token and own generation still match. It can restore just-removed governed nodes. Likewise a buffered replay page can restore an unavailable branch root after another replay target's `root_unavailable` response removed it. This also restores governed labels/support and makes the selected inspector available again.
- All instances found: (1) pending ordinary sibling branch response delivered after a cursor `restart_required` removal; (2) earlier buffered replay pages committed after a sibling replay's `root_unavailable` removal. Both are shown independently below. The ordinary path restores n and m; the replay path restores m.
- New evidence relative to decided GF1/GF11: these are cross-target response/buffer interleavings after the policy removal has already succeeded, not the decided behavior of replacing the policy target's own membership or allowing superseded ordinary reads to finish.
- Reproduction uses the tracked `Session` and `serve` fixtures without altering an envelope or injecting state. Real reachable input: overlapping branches and delayed successful PR responses computed before withdrawal, followed by ordinary policy responses computed after withdrawal. For (1), expand A, start its Load more, start B, compute B's response, withdraw support, deliver A's cursor restart, then deliver B's older response. For (2), apply both pages of A and expand its hop-2 root m; replay, buffer A's first page and compute its second response before withdrawal, withdraw support, deliver m's root-unavailable page, then deliver A's delayed page. No DB/browser execution is claimed.
- Probe: the same `node .../probe-L3.mjs` command above.

Literal relevant output:

```text
sibling after policy {"nVisible":false,"mVisible":false}
sibling after older response {"nVisible":true,"mVisible":true}
replay after root policy {"nVisible":true,"mVisible":false,"bufferedM":true}
replay after buffer commit {"nVisible":true,"mVisible":true,"replayPending":false}
```

## C3 — Arrow navigation is ignored on every list row

- Lens(es): L1
- Tag (primary): spec-intent
- Proposed severity: MAJOR
- PRE-EXISTING: no
- Baseline check: graph.mjs is absent at the baseline (git show exit 128).
- Decided-list check: G35 explicitly includes focus on list rows; no decided exception allows the early return.

### Evidence S18-R1-L1-3

- Class: spec-intent (C6.11/C6.13).
- Location: `src/smi_review/static/client/graph.mjs:1004`.
- Input: **real**. Keyboard focus on either of the two initial entity list rows, then ArrowDown toward the other row.
- Expected: AC10 and S18-G35 say keys act with focus on the canvas **or a list row**, and an arrow picks the nearest entity within 45 degrees (tie by lower ID). Equivalent list-only keyboard use is part of the objective and AC16 checklist.
- Actual: the arrow handler unconditionally returns for any list row before computing `arrowTarget`; focus stays on the original row even when a qualifying entity exists. Enter/e/c/p have list behavior, so this is specific to arrow navigation rather than a wholly unsupported row keyboard model.
- Every instance: ArrowUp, ArrowDown, ArrowLeft and ArrowRight all hit this same unconditional row return. Entity rows are affected; relationship rows properly need no entity arrow target under G35.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs keyboard
```

Literal output:

```text
{"start":"663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
```

## C4 — Unknown graph URL keys reserve the shared inspector

- Lens(es): L1, L2
- Tag (primary): hostile-input
- Proposed severity: MAJOR
- PRE-EXISTING: no
- Baseline check: Baseline entry.mjs mounts workspace with the earlier screens and workspace.mjs consumes these keys, but graph.mjs and graph inspector registration/integration are absent. This graph URL/selection regression is introduced by the new integration.
- Decided-list check: New mounted/deep-linked evidence; G23 requires isolation of unknown graph keys. L2 reproduces the production history callbacks and already-selected deep link.

### Evidence S18-R1-L1-4

- Class: spec-intent, behaviour-change (C3.5/C6.1).
- Locations: `src/smi_review/static/client/entry.mjs:37` (workspace and graph mounted together), `src/smi_review/static/client/workspace.mjs:696` (registered renderer refused while a workspace URL selection owns the inspector).
- Input: **real** public user URL: `/knowledge/graph?search=<valid>&select=e:<visible ID>&candidate=<UUID>` (and the three sibling key spellings below). No internal state injection is needed.
- Expected: AC2 / S18-G23 require the graph screen to ignore **each other key alone** and keep valid search/select; AC8 requires its selected visible graph entity in the shared inspector. Only search/select/locale are graph screen URL keys. The existing `readSelection` interface must stay unchanged; that does not waive graph URL isolation.
- Actual: the graph reducer retains the correct selected entity, but the separately mounted workspace consumes the otherwise-unknown key, issues an unrelated read, and refuses `inspect('graph_entity', ...)`. The inspector shows another selection kind/error rather than the graph selection. `readGraphUrl` alone is correct, so its unit tests do not cover the mounted result.
- Every confirmed instance: `candidate`, `lineage`, `scope`, `turn`. Each overrides the graph inspector and triggers its owner read. A malformed value of each also occupies the inspector as `invalid` and prevents graph rendering; the valid-key cases below suffice without relying on malformed input.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs url
```

Literal output:

```text
{"key":"candidate","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"candidate","extraRead":"GET /evidence/candidates/11111111-2222-4333-8444-555555555555"}
{"key":"lineage","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"task_lineage","extraRead":"GET /tasks/11111111-2222-4333-8444-555555555555/lineage?synthetic=false"}
{"key":"scope","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"scope_review","extraRead":"GET /proposals/11111111-2222-4333-8444-555555555555/evidence"}
{"key":"turn","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"conversation_turn","extraRead":"GET /conversation-turns/11111111-2222-4333-8444-555555555555"}
```

### Evidence S18-R1-L2-2

- Class: hostile-input (C3.5/C3.9), behaviour-change (C6.13)
- Locations: `src/smi_review/static/client/entry.mjs:36`, `src/smi_review/static/client/workspace.mjs:696`
- Expected: contract AC2/S18-G23 says to ignore each URL key other than valid `search`, `select`, and shell `locale`, retaining valid graph state. AC8 requires the selected graph entity or relationship to occupy the shared inspector.
- Actual: on a graph deep link with a valid `search` and `select`, each of the otherwise unknown `candidate`, `lineage`, `scope`, and `turn` keys is consumed by the simultaneously mounted workspace. It starts an unrelated read and reserves the inspector; `inspect('graph_entity', …)` returns false. The selected graph entity has no graph inspector. Selecting that same entity again does not help, because the reducer makes no new history entry for the existing selection.
- Reachability: real URL input and real client transport/freshness/workspace/graph modules, with the repository's DOM shim and simulated HTTP responses. The probe includes the production entry's pushState → screen.route callbacks. This is not a browser run. The URLs and selected entities are normal documented input; no damaged wire shape is needed.
- Every instance found: valid UUID values for each of `candidate`, `lineage`, `scope`, and `turn`. They respectively reserve inspector kinds `candidate`, `task_lineage`, `scope_review`, and `conversation_turn`. Choosing a *different* entity makes a clean graph URL and can recover; this finding concerns initial/deep-linked selection.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_client.mjs
```

Literal output:

```text
URL candidate SELECTION true INSPECTOR candidate GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /evidence/candidates/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL lineage SELECTION true INSPECTOR task_lineage GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL scope SELECTION true INSPECTOR scope_review GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /proposals/99999999-2222-4333-8444-555555555555/evidence","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL turn SELECTION true INSPECTOR conversation_turn GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /conversation-turns/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
HOSTILE_ENTITY_MATRIX 189
```

## C5 — Out-of-range stored created_at causes GR1 503

- Lens(es): L2
- Tag (primary): hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: yes
- Baseline check: Baseline store.py:375-376 SELECT * fetches the same created_at timestamp with psycopg, and :394 calls isoformat. The identical corrupt timestamp already fails driver decoding on the old owner read; new header/GR1 add the new manifestation and damage contract.
- Decided-list check: G8 and GF5 settle other stored/transport bounds, not driver timestamp decoding. New SQL-tamper evidence at the new header path; synthetic-only severity capped MINOR.

### Evidence S18-R1-L2-1

- Class: hostile-input (C3.7)
- Location: `src/smi_knowledge/graph/store.py:403`
- Expected: contract AC4 says every other damaged stored value gives the source-free `stored_state_unreadable` header, and “GR1 never … answers 503 for a stored value.” C3.7 requires checking driver decoding, including out-of-range stored times.
- Actual: GR1 selects `created_at` as a native timestamp. PostgreSQL accepts timestamps that psycopg cannot decode into Python's datetime. Decoding fails before the header validation and GR1 returns 503 `unavailable`.
- Reachability: real PostgreSQL SQL tamper followed by the real public owner and HTTP read. The corrupt values are synthetic corruption inputs; no normal producer is shown to write them, so severity is capped at MINOR.
- Instances: `created_at='infinity'`, `'-infinity'`, `'10000-01-01 00:00:00+00'`, and `'0001-01-01 00:00:00+14'` all fail in the same new header loader. No scope-field failure was found in the separate 126-case SQL matrix.
- Reproduction (all DB operations through the managed wrapper, one command):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_db.py
```

Literal output, managed run `review-20261221193338-15565` at pinned source SHA:

```text
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 RESULT unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 RESULT unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 RESULT unavailable
CREATED_AT 0001-01-01 00:00:00+14 OWNER DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP 503 RESULT unavailable
SCOPE_MATRIX 126 HTTP_FAILURES 0
1 passed, 1 warning in 10.40s
```

## C6 — Back to no search leaves governed inspector values outside a lease

- Lens(es): L2
- Tag (primary): behaviour-change
- Proposed severity: MAJOR
- PRE-EXISTING: no
- Baseline check: graph.mjs is absent at the baseline; the new renderInspector early return and graph popstate lifecycle have no baseline graph path.
- Decided-list check: New inspector evidence after GF13 closes the search: canvas is hidden but entity/relationship evidence remains after focus and expiry with no read.

### Evidence S18-R1-L2-3

- Class: hostile-input (URL state), behaviour-change (C6.12/C6.13)
- Location: `src/smi_review/static/client/graph.mjs:842`
- Expected: contract AC2/S18-GF13 says Back to a URL with no search closes the search and shows the empty form. The spec's failure/recovery rule says no offline evidence cache; AC7 and AC5 R9 keep source values under the graph freshness lease, and the graph module's documented contract says governed DOM values exist only while governed.
- Actual: `renderInspector` returns without clearing the shared inspector when `state.search` becomes null. Back to `/knowledge/graph` closes the freshness view and hides the canvas, but the selected entity's label, identity, support, and source links remain in the inspector. A focus event and expiration do not remove them because the view that would revalidate/withhold them is closed.
- Reachability: ordinary documented Back/popstate path using real client modules, repository DOM shim, simulated valid responses and fake clock. The production pushState → route callbacks are mirrored. This is not a browser run, and no synthetic malformed value is needed.
- Instances: entity and relationship inspectors share this early return; the probe demonstrates both, including unchanged relationship inspector text after ten minutes. `close()` also resets state through the same return. On normal full navigation the document disappears; the harmful reachable instance is popstate to no search, where the document stays.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_lifecycle.mjs
```

Literal output:

```text
BEFORE graph_entity true
AFTER_BACK SEARCH null CANVAS_HIDDEN true INSPECTOR graph_entity LABEL_REMAINS true
AFTER_FOCUS_AND_EXPIRY INSPECTOR graph_entity LABEL_REMAINS true CALLS 2
RELATIONSHIP_AFTER_BACK SEARCH null INSPECTOR graph_relationship UNCHANGED true LABEL_REMAINS true
```

## C7 — not_found same-read errors offer Reload instead of Retry

- Lens(es): L3
- Tag (primary): behaviour-change
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: graph-state.mjs is absent at the baseline. Baseline PR emits not_found/same-read, but the new graph reducer introduces the exception.
- Decided-list check: G16 explicitly binds controls to retry kind. No decided not_found exception exists.

### Evidence S18-R1-L3-3

- Class: behaviour-change
- Location: `src/smi_review/static/client/graph-state.mjs:325`.
- Expected: AC5 R8: "The control is `retry` when the retry kind is `same-read`, and `reload` for each other retry kind (S18-G16)." The installed PR mapping (`graph_routes.py:100`) and new GR1 mapping (`:203`) both emit `not_found` with `same-read` for an unknown/foreign search.
- Actual: `errorRetry` adds an undocumented exception for `not_found` and offers Reload. The real reachable unknown-search deep link therefore lacks the specified Retry control. Both operations happen to reread the header, so this is a minor recovery-contract mismatch rather than a data-loss claim.
- All instances found: GR1 missing-search failure and PR missing-search failure, both through `errorRetry`. `tests/client/graph-state.test.mjs:120` explicitly expects the undocumented exception and therefore cannot detect it.
- Reproduction: the same probe sends the exact real GR1 `not_found`/`same-read` envelope to a pending header token; no fabricated state or synthetic-only producer value.

Literal relevant output:

```text
not_found same-read {"retry":false,"reload":true}
```

## C8 — Missing required coded leaves disappear through record rendering

- Lens(es): L4
- Tag (primary): registry-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: Baseline catalogs.mjs:4555-4559 already filters missing record keys, but graph-display.mjs, graph required-code schemas and graph display owner are absent. The new required graph semantics and graph rendering path introduce this contract failure; the shared filter is inherited code.
- Decided-list check: New composed missing-key evidence beyond GF3 null-basis/direct-leaf behavior; synthetic-only severity capped MINOR.

### Evidence S18-R1-L4-1

- Class: registry-drift (C5.6), hostile-input (C3.5).
- Location: `src/smi_review/static/client/catalogs.mjs:5422`; graph use at `src/smi_review/static/client/graph-display.mjs:380` and `src/smi_review/static/client/graph.mjs:293`.
- Expected: S18 contract AC13 says a PR item with “a missing key renders each such leaf as its unreadable catalog text”; AC12 requires the total display function to render the schema leaves. The graph display contract at `graph-display.mjs:5` explicitly says a required coded field with a missing value gives `graph.code.unreadable`. Thus an assertion missing `state` should show `State: This value cannot be read.` (and its KO equivalent).
- Actual: the record renderer filters absent keys out before invoking the leaf renderer. Its new `required` handling at `catalogs.mjs:5386` consequently never sees this missing value. The inspector silently drops the state rather than reporting that it cannot be read. The assertions still show their other values. The GF3 test calls each undefined leaf directly (`tests/client/graph-display.test.mjs:132`), so it misses this composed path; its control at line 141 even accepts an omitted required basis in a record.
- New evidence relative to decided S18-GF3: this is an omitted key through an enclosing record and the actual inspector, rather than the already decided null-basis case. The null-basis correction does not fix this path.

Reproduction at pinned HEAD:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/l4-missing-code.mjs
```

The probe uses the repository's real screen harness and a page whose first entity has this attribute: `{assertion_id:'a', subject_id:'s', field:'caption', value:'example caption', locator:'$.caption', reason:null}`. It selects that entity and prints the assertions section in each locale. Literal output:

```text
en attributes=Assertions(Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
ko attributes=단언(단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
```

Every instance of the class: there is one common failing implementation, the record-field filter at `catalogs.mjs:5422`, used by all graph records. The probe enumerates every required-code leaf subject to this filter. Grouped schema paths (the applicability of an optional producer shape is preserved, e.g. product specificity):

- `page.status`, `header.status`, `header.producer.kind`, `command.status`.
- Both `entity` and `page.nodes[]`: `basis`; `attributes[].state`, `attributes[].kind`, `attributes[].value.kind`; `metrics[].precision`, `metrics[].kind`; `support[].publication_context.publication_producer.kind`; `catalogs[].reference.specificity`.
- Both `relationship` and `page.relationships[]`: `predicate`, `basis`; `interpretation.basis`, `interpretation.state`, `interpretation.review_status`, `interpretation.predicate`; `interpretation.value.interpretation`, `interpretation.value.specificity`, `interpretation.value.stance`; `support.publication_context.publication_producer.kind`.
- `page.traversal.direction`; `page.result_statement.decision`, `page.result_statement.market_coverage`, `page.result_statement.source_coverage.scope`.

Direct leaf reads and exact identity records already handle a missing coded leaf; this reproduction concerns the composite record path. Top-level missing page/header statuses may be refused before display, so the demonstrated screen symptom is the nested assertion state above.
