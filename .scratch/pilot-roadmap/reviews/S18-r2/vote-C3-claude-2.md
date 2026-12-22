# Vote C3 — claude-2
Vote: REAL. Severity: MAJOR. Input: REAL (Tab to a list-row button that the screen offers, press Enter; a documented keyboard user path). own_repro: true.
Requirement:
- S18-contract.md:132 (AC10): "Keys act only when the focus is on the canvas or on a list row"; line 133: "Each pointer action has a labelled button."; line 134: "Each row has every control that `offers` gives for its target (... Expand, Collapse ..., Pin or Unpin; ... Load more, Retry or Reload ...)" (S18-G34, S18-G35).
- S18-contract.md:194 (AC16): "keyboard-only and list-only search, selection, traversal, evidence, pin, collapse, Load more, retry and fit". docs/local-review.md:638: "Each pointer action has a labelled button and a keyboard action."
Code: graph.mjs keydown handler (1003-1034): the `row` lookup walks from the focused BUTTON up to its `data-graph-row` ancestor; the Enter branch dispatches `select` and falls to `event.preventDefault()` (1033). FIELD_TAGS does not have BUTTON. A cancelled Enter keydown stops the native button click.
Command: node OUT/voters/C3-2/probe.mjs (own probe; real mounted screen; click follows only if keydown was not cancelled). Output, shortened to the changed fields:
  row Expand    Enter cancelled:true  branches 0 -> 0, reads 1 -> 1, sel null -> a7b2
  row Pin       Enter cancelled:true  pinned false -> false, sel null -> a7b2
  row Unpin     Enter cancelled:true  pinned true -> true, sel null -> a7b2
  row Collapse  Enter cancelled:true  branches 1 -> 1, sel null -> a7b2
  row Load more Enter cancelled:true  reads 2 -> 2, sel null -> a7b2
  row Retry     Enter cancelled:true  reads 2 -> 2, sel null -> a7b2
  the same six with Space: cancelled:false, each action runs (Expand 0 -> 1, Pin false -> true, Load more reads 2 -> 3), sel stays null
  CONTROL Load more in the targets panel (no row): Enter cancelled:false, reads 2 -> 3
Not tested by me: Reload (same `controlButton` and handler). No real browser was run; the cancel effect is the standard button activation rule.
Baseline: `git show 6ae04fc7:src/smi_review/static/client/graph.mjs` fails (file absent), so not PRE-EXISTING. S18-decided.md: C3 of round 1 was arrows on a focused row; not this case.
Reasoning: Enter on a labelled Pin, Collapse, Load more or Retry button silently does another action (select). Space, the row keys `e`/`p` and the targets panel are workarounds, so no control is fully unreachable and it is not a BLOCKER; but it is a wrong result on a common input that AC10 covers, so MAJOR and not MINOR.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
