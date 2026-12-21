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
