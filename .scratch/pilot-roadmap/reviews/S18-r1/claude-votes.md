# S18 review round 1 — Claude blind votes, C1 to C8

Two fresh blind voters per candidate, 16 votes in all. C1 to C5 and C6 claude-1 come from the earlier lead session (copied from inputs/prior/). C6 claude-2, C7 claude-1, C7 claude-2, C8 claude-1 and C8 claude-2 come from this continuation (S18-r1-cont). Each section below is the vote file verbatim.

---

## vote-C1-claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Independently reproduced at pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`; no database or provider calls, no source changes.
- AC5 F10/R10 require replay completion; AC7 requires focus/timer revalidation through shared freshness. AC15 explicitly keeps Collapse and Filters offered while replaying. GF11 permits aborting superseded replay reads, but does not permit leaving F10 stranded.
- `graph-state.mjs:522–526` deletes a collapsed target and `:570–584` replaces filtered targets without reconciling `replay.targets`. `:447` consequently cannot finish; `:587` ignores later triggers. Unchanged filters also reproduce.
- Real user path: open graph, expand A, focus with A's replay response delayed, then use the offered Collapse or Apply filters control. Independent probe uses tracked `Session` and mounted-screen harness with real graph/API/freshness/inspector modules; no invented reducer state. DOM shim, not an actual browser.
- After the held response and all remaining responses settle, F10 stays active with one unfinished entry and zero pending reads; Expand/Load more/Retry/Reload stay suppressed. Lease expiry can eventually end this state; it does not complete the successful read cycle.
- Reproduce: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C1-claude-1.mjs`
- Literal output:
```text
reducer collapse {"inflight":0,"pending":0,"replayActive":true,"unfinished":1,"result":null,"nextTriggerReads":0}
reducer filters-changed {"inflight":0,"pending":0,"replayActive":true,"unfinished":1,"result":null,"nextTriggerReads":0}
reducer filters-same {"inflight":0,"pending":0,"replayActive":true,"unfinished":1,"result":null,"nextTriggerReads":0}
screen collapse {"offered":true,"pending":0,"replayActive":true,"unfinished":1,"nextFocusReads":0,"blockedReadControls":true}
screen filters-changed {"offered":true,"pending":0,"replayActive":true,"unfinished":1,"nextFocusReads":0,"blockedReadControls":true}
screen filters-same {"offered":true,"pending":0,"replayActive":true,"unfinished":1,"nextFocusReads":0,"blockedReadControls":true}
```
Severity follows REVIEW.md's BLOCKER category for failed acceptance criteria AC5 and AC7 on an offered user path.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C1-claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- At pinned HEAD 9b654802d08a214447fcd8669524eb43dbe3db52, independently reproduced through the tracked mounted-screen harness, real graph.mjs, api.mjs and shared createFreshness.
- Real documented user path: open search, Expand A, focus while holding A's replay response, then use the offered Collapse or Apply traversal filters; release the response and let all other responses settle. Model pages and DOM shim simulate network/UI only; no fabricated reducer state, browser, database or provider call.
- AC5 F10/R10 requires the replay to end when its targets have ended; AC15 explicitly keeps Collapse and Filters available while revalidating. AC7 requires freshness-triggered revalidation. This reachable failure of the acceptance criterion is BLOCKER under REVIEW.md.
- graph-state.mjs:522 and :570 abort/remove or replace the target without finishing its replay entry; :448 waits forever for that entry and :587 rejects later revalidation. graph.mjs:524 consequently cannot resolve the shared freshness replay.
- S18-GF11 allows aborting superseded replay reads; it does not permit retaining an unfinished replay entry after that target's read has ended. No decided point permits the stall.
- Command: node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C1-claude-2.mjs
- Literal output:
```text
{"action":"collapse","offered":true,"pending":0,"replay":true,"unfinished":1,"oldReplayEntryDone":false,"replayResult":null,"nextFocusReads":0,"expandAvailable":false}
{"action":"filters-changed","offered":true,"pending":0,"replay":true,"unfinished":1,"oldReplayEntryDone":false,"replayResult":null,"nextFocusReads":0,"expandAvailable":false}
{"action":"filters-unchanged","offered":true,"pending":0,"replay":true,"unfinished":1,"oldReplayEntryDone":false,"replayResult":null,"nextFocusReads":0,"expandAvailable":false}
```
- All three independent mounted-screen probes asserted these states and exited successfully. Existing green checks do not refute this reachable interleaving.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C2-claude-1

Vote: REAL
Severity: BLOCKER
Evidence:
- Independently reproduced both claimed interleavings at pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`; own_repro=true.
- Spec §Failure and recovery forbids out-of-order results repopulating policy-removed values; contract AC5 R9 and E69 require removal followed by rejection of the older page. This acceptance requirement fails (REVIEW.md BLOCKER scale).
- Real reachable path: expand A, start Load more A and first page B, compute B before withdrawal, withdraw, deliver A restart, deliver delayed B. All envelopes come unchanged from tracked `serve`; no state injection or database command.
- Replay reproduction: apply A's two pages, expand m, revalidate, buffer A page 1 and compute page 2, withdraw, deliver m root_unavailable, then delayed A page 2.
- `graph-state.mjs:258` edits only applied target pages; `:375`/`:377` admits the still-pending sibling response; `:422`/`:430` commits replay pages retained before removal. `graph.mjs:471`–`:488` dispatches read answers directly to this reducer.
- G9/GF1/GF11 preserve target-local generations and replay progress; they do not authorize restoration of policy-removed values. This is distinct from ignoring a superseded response of the same target.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C2-claude-1.mjs`
Literal output (exit 0):
```text
ordinary after restart: {"n":false,"m":false,"edges":0}
ordinary after delayed sibling: {"n":true,"m":true,"edges":3}
replay after root unavailable: {"n":true,"m":false,"edges":2,"bufferedM":true}
replay after delayed buffer commit: {"n":true,"m":true,"edges":3,"replayPending":false}
```
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C2-claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, independently reproduced both C2 interleavings using tracked `Session`/`serve`; no envelope changes, injected reducer state, database, or browser execution.
- This is a documented user path: expand overlapping branches, delay a response computed before withdrawal, and deliver a policy response first. The replay variant uses the existing multi-page replay and an expanded hop-2 root.
- S18 §Failure and recovery requires: “Out-of-order, cancelled and expired-cursor results cannot repopulate them.” AC5 R9 requires removal from every membership and every governed value; AC7 requires removal of withdrawn inspector values. These acceptance requirements fail, hence BLOCKER under REVIEW.md.
- `graph-state.mjs:257` removes applied pages/root values only; `:375` admits an older sibling page whose pending token still matches; `:422` commits buffered replay pages without applying another target's removal to that buffer. `:542` matches only the target's own request/generation.
- G9 preserves sibling generations; GF1 specifies own-target replacement and GF11 superseded-read behavior. None permits cross-target restoration of removed values. The probe preserves all these decisions.
- Actual owner `pages.py:488`–`:502` emits the same restart/root-unavailable cases; screen `graph.mjs:486` dispatches read responses directly and `:542` renders `visible(state)`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C2-claude-2.mjs`

Literal output:
```text
sibling after withdrawal response {"n":false,"m":false}
sibling after delayed B response {"n":true,"m":true}
replay after root-unavailable response {"n":true,"m":false}
replay after delayed A commit {"n":true,"m":true,"finished":true}
```

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C3-claude-1

# C3 — REAL

Severity: BLOCKER. Own reproduction: true.

Evidence:
- AC10 explicitly requires arrow navigation with focus on a list row; S18-G35 confirms this and has no canvas-only exception.
- `src/smi_review/static/client/graph.mjs:1004` returns on every list row before computing the arrow target, affecting all four arrows.
- Entity rows are reachable keyboard targets (`entityRow` assigns `tabindex="0"`). This is an ordinary documented user path, not an invented unsupported state.
- Independent probe mounts the real screen through the repository's Node harness. The initial entities have dx=0, dy=90, so the other entity is uniquely eligible for ArrowDown/ArrowUp. No database or provider is used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C3-claude-1.mjs` (exit 0).
- Literal output:
```text
{"case":"list-row ArrowDown","delta":{"x":0,"y":90},"expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
{"case":"list-row ArrowUp","expected":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","actual":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
{"case":"canvas-node ArrowDown control","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
```
- The positive canvas control reaches the expected entity with the same geometry; both row cases stay on their starting row. AC10 therefore fails (BLOCKER under REVIEW.md).

```jsonl
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
```


---

## vote-C3-claude-2

# C3 — REAL

Severity: BLOCKER

Evidence:
- Evaluated pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52` independently; no database command was run.
- AC10 explicitly applies the keys with focus on the canvas **or a list row**, then requires arrows to move focus to the nearest entity within 45 degrees. Binding S18-G35 repeats this; the decided list provides no exemption.
- `src/smi_review/static/client/graph.mjs:1004` returns immediately for every list row inside the shared four-arrow branch. Entity rows are focusable (`tabindex=0`) and ordinary user keyboard input reaches this branch. Relationship-row arrows need no target.
- My probe mounts the real screen/transport/freshness modules using the tracked `graph-screen.mjs` harness and its normal two-entity seed. For both directions, the canvas control moves to the qualifying entity while the same key from its entity list row leaves focus unchanged. This is real reachable UI input; the test harness supplies valid page data and does not change product code.
- This fails AC10, hence BLOCKER under REVIEW.md's acceptance-criterion rule. The shared early return affects ArrowUp, ArrowDown, ArrowLeft and ArrowRight.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C3-claude-2.mjs`
- Literal output:
```text
{"key":"ArrowDown","start":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","fromRow":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","fromCanvas":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
{"key":"ArrowUp","start":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","expected":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","fromRow":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","fromCanvas":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
```

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C4-claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- At pinned HEAD 9b654802d08a214447fcd8669524eb43dbe3db52, independently reproduced every claimed URL-key instance with the real transport, freshness, workspace and graph modules through the repository DOM harness.
- Contract AC2 and binding S18-G23 require the graph screen to ignore each key other than search/select/locale while keeping valid graph keys; AC8 requires the selected graph entity in the shared inspector. This is a direct acceptance failure under REVIEW.md's BLOCKER rule.
- Input is a reachable public graph deep link with valid search/select and one extra UUID query key; the probe does not inject internal state. HTTP responses are simulated, and no browser or database was run.
- entry.mjs:37 mounts workspace before graph; workspace.mjs:696 refuses registered graph rendering when its route has consumed candidate/lineage/scope/turn. The graph entity remains selected and visible.
- The new workspace docstring and graph.test.mjs test intentionally assert this precedence, but do not override approved AC2/G23; preserving readSelection itself does not require applying workspace URL keys on the graph screen.
- Reproduction: node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C4-claude-1.mjs
Literal output:
```text
{"key":"control","selectedVisible":true,"inspector":"graph_entity","extraReads":[]}
{"key":"candidate","selectedVisible":true,"inspector":"candidate","extraReads":["GET /evidence/candidates/99999999-2222-4333-8444-555555555555"]}
{"key":"lineage","selectedVisible":true,"inspector":"task_lineage","extraReads":["GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false"]}
{"key":"scope","selectedVisible":true,"inspector":"scope_review","extraReads":["GET /proposals/99999999-2222-4333-8444-555555555555/evidence"]}
{"key":"turn","selectedVisible":true,"inspector":"conversation_turn","extraReads":["GET /conversation-turns/99999999-2222-4333-8444-555555555555"]}
```
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}


---

## vote-C4-claude-2

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, AC2 explicitly says the graph screen ignores each key other than `search`, `select`, and shell `locale` while retaining valid keys; binding S18-G23 repeats that requirement. AC8 requires the graph entity inspector. Keeping `readSelection` unchanged does not authorize unknown graph URL keys to override that inspector.
- `entry.mjs:36-37` mounts workspace and graph together. `workspace.mjs:675-685` consumes the four keys; `workspace.mjs:696` refuses the graph renderer while that URL selection owns the inspector. `graph.mjs:857` consequently cannot show the selected visible entity.
- Independent reproduction: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C4-claude-2.mjs`. Uses repository DOM harness with real transport, freshness, workspace and graph; fake HTTP responses, no database or browser. Initial deep-link failure requires no history callback. The input is a public URL with valid normal graph selection and one extra key, not an impossible internal state. Selecting the already-selected entity also leaves the failure unchanged.
- Literal output:
```text
{"key":"control","visible":true,"selected":true,"inspectorBefore":"graph_entity","inspectorAfterSameSelection":"graph_entity","graphInspector":true,"unrelatedReads":[]}
{"key":"candidate","visible":true,"selected":true,"inspectorBefore":"candidate","inspectorAfterSameSelection":"candidate","graphInspector":false,"unrelatedReads":["GET /evidence/candidates/99999999-2222-4333-8444-555555555555"]}
{"key":"lineage","visible":true,"selected":true,"inspectorBefore":"task_lineage","inspectorAfterSameSelection":"task_lineage","graphInspector":false,"unrelatedReads":["GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false"]}
{"key":"scope","visible":true,"selected":true,"inspectorBefore":"scope_review","inspectorAfterSameSelection":"scope_review","graphInspector":false,"unrelatedReads":["GET /proposals/99999999-2222-4333-8444-555555555555/evidence"]}
{"key":"turn","visible":true,"selected":true,"inspectorBefore":"conversation_turn","inspectorAfterSameSelection":"conversation_turn","graphInspector":false,"unrelatedReads":["GET /conversation-turns/99999999-2222-4333-8444-555555555555"]}
```
- MAJOR: wrong inspector result on reachable URL input explicitly covered by the contract. The DOM shim limits evidence to module/event behavior; the selected-entity failure occurs before any browser-specific layout behavior.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}


---

## vote-C5-claude-1

# C5 — claude-1

Vote: **REAL**
Severity: **MINOR**
Own reproduction: **true**

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, `src/smi_knowledge/graph/store.py:401-403` selects native `created_at`; psycopg decoding raises before stored-header validation.
- Contract AC4 requires damaged stored values to produce HTTP 200 with the source-free `stored_state_unreadable` header and explicitly says GR1 never answers 503 for a stored value. C3.7 includes driver decoding and out-of-range time conversion.
- Independent probe `probe-C5-claude-1.py` saves through the real graph owner, verifies a normal HTTP GR1 response, tampers only `created_at` using PostgreSQL, calls the owner and real loopback HTTP route, then restores the time and verifies success.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C5-claude-1.py`
- Managed run `review-20261221194939-26322`; literal probe output:
```text
CONTROL HTTP 200 STATUS ok
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 CODE unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 CODE unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 CODE unavailable
CREATED_AT 0001-01-01 00:00:00+14 OWNER DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP 503 CODE unavailable
RESTORED HTTP 200 STATUS ok
1 passed, 1 warning in 2.02s
```
- SQL corruption is synthetic: no normal documented producer writes these values, so MINOR applies. The old `read` also selected this timestamp, but the new `header` and GR1 expose a new path with AC4's explicit damage-handling requirement; G8/GF5 do not exempt it.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## vote-C5-claude-2

# C5 — REAL

Severity: MINOR. own_repro=true.

Evidence:
- AC4 explicitly requires a source-free `stored_state_unreadable` result and says “GR1 never cuts an echo and never answers 503 for a stored value.” G8/GF5 do not exempt stored `created_at` driver failures.
- At `src/smi_knowledge/graph/store.py:403`, `header` fetches native `created_at`; psycopg raises before the stored-value checks can run.
- Independent probe: `probe_C5_claude_2.py` saves through the public owner, SQL-tampers only `created_at`, then calls both public `header` and loopback HTTP GR1. No hunter probe was used.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_C5_claude_2.py`
- Managed run `review-20261221195139-28416` confirmed source SHA `9b654802d08a214447fcd8669524eb43dbe3db52`, exit 0. Literal output:
```text
CONTROL HTTP=200 status=ok
VALUE='infinity' OWNER=DataError: timestamp too large (after year 10K): 'infinity' HTTP=503 code=unavailable
VALUE='-infinity' OWNER=DataError: timestamp too small (before year 1): '-infinity' HTTP=503 code=unavailable
VALUE='10000-01-01 00:00:00+00' OWNER=DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP=503 code=unavailable
VALUE='0001-01-01 00:00:00+14' OWNER=DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP=503 code=unavailable
1 passed, 1 warning in 1.92s
```
- These timestamps require synthetic SQL corruption; no documented producer path was shown to create them, so the REVIEW.md synthetic-input cap makes severity MINOR.
- The old `read` path also decoded `created_at`, but GR1/header are new and expressly promise the damage result; this is a new covered surface.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## vote-C6-claude-1

# C6 — claude-1
Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, `graph.mjs:842` returns without clearing the shared inspector when the search ends; `syncView` closes its freshness view and ignores the resulting `closed` withhold.
- AC2/S18-GF13 requires popstate without search to close the search and show the empty form; AC5 F11 ends on that event. The spec §Failure and recovery forbids an offline evidence cache, and AC7 governs graph values through the shared freshness view.
- Independent probe starts on the empty form, submits GC1, selects an entity (or expands and selects a relationship), then models native `history.go(-2)` by applying the existing empty-form history entry and dispatching its single popstate. Production `entry.mjs` pushState route callbacks are mirrored.
- This is a documented URL/history user path with valid response shapes, not malformed synthetic input. A direct jump to the older entry is significant: it does not visit the intermediate unselected-search entry. DOM harness proof, not a browser execution or database test.
- Both selected labels survive with no search and no active graph lease, including after focus and expiration. The same early return affects explicit `close()`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C6-claude-1-history.mjs`

Literal output:
```text
entity: history.go(-2) search=null canvasHidden=true inspector=graph_entity labelRemains=true
entity: afterFocusAnd600s inspectorUnchanged=true additionalCalls=0
relationship: history.go(-2) search=null canvasHidden=true inspector=graph_relationship labelRemains=true
relationship: afterFocusAnd600s inspectorUnchanged=true additionalCalls=0
```

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}


---

## vote-C6-claude-2

# Vote C6 (claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- Requirement: contract AC5 fact table, F11 "values shown (a lease held values)" ends at "`popstate` with no search"; AC2 History / S18-GF13: Back to no `search` closes the search and shows the empty form; spec Failure and recovery: "No offline evidence cache"; graph.mjs module doc: governed values exist in the DOM only while governed.
- Code: `src/smi_review/static/client/graph.mjs:842` `if (!inspector || !state.search) return;` so once `state.search` is null the shared inspector is never re-rendered or cleared; the freshness view is closed, so no `withhold` ever reaches it.
- Own probe 1 (OUT/probe-C6-claude-2/probe.mjs, real harness `tests/client/graph-screen.mjs`, real history pushes, one-step Back twice):
  URL3 ...?search=1111... search 1111... sel null   (selection cleared first -> inspector shows source-free `none`)
  URL4 .../knowledge/graph STATE_SEARCH null CANVAS_HIDDEN true FORM_HIDDEN false
  INSPECTOR_AFTER_BACK_SAME false LEN 52
  => the ordinary one-step Back path does NOT leak: it passes through `?search=X` which clears the selection.
- Own probe 2 (OUT/probe-C6-claude-2/probe2.mjs): the same real history entries, then ONE traversal of two entries
  (browser Back-button history list or `history.go(-2)`, which fires one popstate):
  ENTRIES ["/knowledge/graph","/knowledge/graph?search=1111...","/knowledge/graph?search=1111...&select=e%3Aa7b2..."]
  BEFORE kind graph_entity hasLabel true
  AFTER_GO_-2 /knowledge/graph search null canvasHidden true kind graph_entity unchanged true hasLabel true
  AFTER_WITHDRAW_FOCUS_15MIN unchanged true hasLabel true newCalls 0
  => label, identity and support of entity A stay in the inspector after the search closed, after a support withdrawal,
     a focus and 15 minutes (past display_valid_until 00:10), with no read: governed values outlive F11 and the lease.
- The hunter's probe reaches the state with `replaceState` + a synthetic popstate; my probe reaches it from real pushed
  history entries, so the input is real, not synthetic.
- Severity MINOR, not MAJOR: the common one-step Back always passes through `?search=X` (no select) and shows the
  source-free placeholder; only a multi-entry history jump (history menu / go(-n)) from a `select` URL straight to a
  no-search URL reaches the leak. Wrong result on a rare reachable input (REVIEW.md MINOR).
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## vote-C7-claude-1

# Vote C7 (voter claude-1)

Vote: NOT REAL
Severity: MINOR (only if a reader overrules E111; as filed, there is no defect)

Evidence:
- Own probe (OUT/probe-C7-claude-1/probe.mjs, via tests/client/graph-session.mjs Session at pinned HEAD), literal output:
  not_found same-read {"failed":"reload","retry":false,"reload":true}
  unavailable same-read {"failed":"retry","retry":true,"reload":false}
  invalid_request new-human-request {"failed":"reload","retry":false,"reload":true}
  So the observed behaviour is as the hunter describes: 404 not_found (same-read) offers Reload, not Retry.
- The server does emit 404 not_found with RETRY_SAME_READ (graph_routes.py:100 PR, :203 GR1), so the path is reachable.
- But the contract settles this exact case against the candidate. S18-contract.md E111 (bound to AC5 R8):
  "PR answers 400 `invalid_request` (retry kind `new-human-request`) for a branch; 404 `not_found`; 503 (`same-read`);
   a lost read ... | 400 and 404: `reload` offered, no `retry`; 503 and lost: `retry` offered; for the first seed read
   before F11: the error state F4 with the same control (S18-GF4)".
- The source of S18-G16, contract-gaps.md gap 16, names 404 `not_found` as one of the "non-retryable ones" that must
  stop offering retry. The G16 rule was written to remove Retry from 404, not to add it.
- The code comment at graph-state.mjs:324 cites E111 as the reason for the not_found exception, and
  tests/client/graph-state.test.mjs:120 checks E111 as written. The implementation follows the contract's
  acceptance row for this exact input.
- The R8 prose ("retry when the retry kind is same-read") and E111 do not agree word for word, because the server tags
  404 as same-read. The contract's specific acceptance row and the intent of gap 16 both choose Reload, so the cited
  requirement does not support the claim. If the lead thinks the R8/E111 wording needs a fix, that is a contract
  wording note, not an implementation defect.
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## vote-C7-claude-2

# Vote C7 (claude-2)

Vote: NOT REAL
Severity: MINOR

Evidence:
- Behaviour reproduced at pinned HEAD 9b654802: `graph-state.mjs:325` `errorRetry` maps `not_found` to `reload` even when the
  retry kind is `same-read`, and the server emits exactly that envelope (`graph_routes.py:100` PR and `:203` GR1:
  `ApiFault(NOT_FOUND, 404, RETRY_SAME_READ)`; baseline 6ae04fc `graph_routes.py:93` also emits it). Own run:
  `node --test --test-name-pattern=E111 tests/client/graph-state.test.mjs` (cwd OUT/probe-C7-claude-2, no source writes):
  "✔ E111 400 and 404 offer reload; 503 and a lost read offer retry" and
  "✔ S18-GF4 E111 E37 the first seed read: 404 offers reload ...". The test feeds errorEnvelope('not_found','same-read') -> 'reload'.
- But the claim that this is an "undocumented exception" is wrong. The contract itself requires it:
  S18-contract.md E111 (AC5 R8): "PR answers 400 `invalid_request` (retry kind `new-human-request`) for a branch; 404 `not_found`;
  503 (`same-read`); a lost read; the same answers for the first seed read | 400 and 404: `reload` offered, no `retry`;
  503 and lost: `retry` offered; for the first seed read before F11: the error state F4 with the same control (S18-GF4)".
- The intent behind S18-G16 says the same: contract-gaps gap 16 names "non-retryable ones (`invalid_request` with
  `new-human-request`, 404 `not_found`)" as the cases that must NOT get Retry; G16 was the fix for that gap.
- So the implementation follows the acceptance edge case E111 and the G16 intent. The only defect is a wording tension in
  the contract: R8's general sentence ("`retry` when the retry kind is `same-read`") does not name the 404 exception that
  E111 states, because the server labels 404 `same-read`. That is a contract/doc wording nit, not a behaviour that differs
  from the contract; the code comment at :324 even cites E111. If the lead treats it as anything, it is a MINOR doc
  clarification of R8, not a code change (changing the code to Retry would break E111).
- Practical effect: either control re-reads; Reload on an unknown/foreign search is the more honest recovery offer.

{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## vote-C8-claude-1

# Vote C8 (voter claude-1)

Vote: REAL
Severity: MINOR (it reproduces only on a damaged/synthetic PR page; the owner always writes these keys)

Evidence:
- Requirement: contract AC13 says the screen renders "a missing key ... as its unreadable catalog text". The graph-display.mjs header (line 5) says a
  `required` coded field with "null or a missing value gives `graph.code.unreadable`" (S18-GF3).
- Cause: catalogs.mjs `case 'record'` filters out absent keys with `.filter(([key]) => Object.hasOwn(value, key))` before it calls `display`,
  so the `kind.required` branch (`value === undefined -> WRONG`) never runs for a missing key inside a record. The inspector reads
  `at(ENTITY, value, 'attributes')` (graph.mjs:148/293 -> graphDisplayAt), which renders the attribute list through this record path.
- Own probe (probe-C8-claude-1/probe.mjs, real graph-display.mjs and i18n.mjs at 9b654802). Attribute with no `state` key, then `state: null`:
  en entity-missing-state: (Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
  en entity-state-null: (Assertion ID: a; Subject ID: s; Field: Caption; State: This value cannot be read.; Value: example caption; ...)
  en rel-missing-basis: Relationship ID: r; Predicate: Unknown value
  en rel-basis-at-path: This value cannot be read.
  ko entity-missing-state: (단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
  ko entity-state-null: (... 상태: 이 값을 읽을 수 없습니다.; ...)
- So null gives the unreadable text, and a direct path read of a missing key also does. But a missing required key inside a record
  is dropped without any text. This is the composed path that AC13 names ("a missing key"). It is not the decided null-basis case of GF3.
  The GF3 test control (tests/client/graph-display.test.mjs:141) asserts that a record with no `basis` does NOT show the unreadable text.
  `basis` is a required code, so the test fixes the divergent behaviour in place.
- Reachability: the real owner always writes these keys, so only a damaged or tampered page shows the problem. No exception and no raw code
  appear; the leaf is silently left out. This follows the REVIEW rule that a finding on synthetic input only is MINOR at most.
- Baseline: the record filter is inherited, but the required semantics and the graph schema are new in S18, so the failure is new.
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## vote-C8-claude-2

# Vote C8 (voter claude-2)

Vote: REAL
Severity: MINOR (owner code always writes these keys; a missing key only comes from damaged or synthetic data, so the cap applies)

Evidence:
- Requirement: contract AC13 "a PR page whose items carry ... a missing key renders each such leaf as its unreadable catalog text".
  graph-display.mjs:5-6 header: a `required` coded field "null or a missing value gives `graph.code.unreadable` (S18-GF3)".
- Cause: catalogs.mjs `case 'record'` filters `Object.hasOwn(value, key)` before `display(field, ...)`, so the `required`
  branch in `display()` (value === undefined -> WRONG) never runs for an absent key inside a record. graph.mjs inspector
  renders `at(ENTITY, value, 'attributes')`, which goes through this record path.
- Own probe at pinned HEAD 9b654802 (OUT/probe-C8-claude-2/probe.mjs, real graph-display.mjs + catalogs + i18n), literal output:
    entity.fields.attributes.item.fields.state.required = true
    en attributes (state key missing): (Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
    ko attributes (state key missing): (단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
    en attributes (state null)       : (Assertion ID: a; Subject ID: s; Field: Caption; State: This value cannot be read.; Value: example caption; Source location: $.caption; Reason: None)
    en relationship without basis    : Relationship ID: r
    en relationship basis direct path: This value cannot be read.
  So null state shows the unreadable text but a missing `state` key drops the leaf silently; the same holds for the
  required relationship `basis` in a record, while the direct path read gives the unreadable text (inconsistent).
- tests/client/graph-display.test.mjs:140-141 asserts the opposite for `relationship` without `basis` (labelled "absent
  optional record field", but `basis` is a required code), so the test suite locks in the gap instead of AC13.
- Not a duplicate of decided GF3 (null value / direct leaf); the missing-key-in-record path is distinct and still wrong.
- No exception occurs, the screen stays usable; only a damaged item loses one leaf's unreadable notice -> MINOR.
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
