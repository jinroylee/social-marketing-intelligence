# Vote C3 — claude-1

Vote: REAL. Severity: MAJOR. Input: real (Tab to a row button, press Enter; the buttons come from the normal list render).
Overlap: r1 accepted C3 is about arrows with focus on the row; this is Enter with focus on a nested button. Not decided or excluded in S18-decided.md.

Requirement text
- S18-contract.md:132 (AC10): "Keys act only when the focus is on the canvas or on a list row"; "Enter selects." S18-constraints.md:35 (S18-G35) states the same focus rule (not the Enter rule).
- S18-contract.md:134 (AC10): "Each row has every control that `offers` gives for its target (... Expand, Collapse ..., Pin or Unpin; ... Load more, Retry or Reload ...)" (S18-G34, raised for list-only and keyboard-only users).
- S18-contract.md:194: keyboard-only and list-only "traversal, evidence, pin, collapse, Load more, retry".

Code: graph.mjs:1007 climbs from the focused button to its `data-graph-row` ancestor; :1020-1022 dispatches `select`; :1033 calls preventDefault, which cancels the button's native Enter click.

Probe: `node OUT/voters/C3-1/probe.mjs` (own; real mounted screen; click follows keydown only if not cancelled). JSON trimmed to b=branches p=pinned r=pageReads:
  expand   Enter prevented=true  b0 p0 r1 -> b0 p0 r1, sel null->663a   | Space prevented=false b0->b1 r1->r2
  pin      Enter prevented=true  p0 -> p0, sel null->663a               | Space prevented=false p0->p1
  unpin    Enter prevented=true  p1 -> p1, sel null->663a               | Space prevented=false p1->p0
  collapse Enter prevented=true  b1 -> b1, sel null->663a               | Space prevented=false b1->b0
  retry    Enter prevented=true  r2 -> r2, sel null->663a
  loadMore Enter prevented=true  r2 -> r2, sel null->a7b2               | Space prevented=false r2->r3
  camera button (no row ancestor) Enter prevented=false (control)
Not run by me: branch Reload (same handler and row) and a real browser (the DOM shim models Enter's click from defaultPrevented).

Reasoning: focus on a button is not focus on the row, and "Enter selects" does not cover a button labelled Expand or Pin, so the offered control does the wrong thing with a standard activation key. Space and the e/p/c keys still work, so AC10 is not wholly blocked (not BLOCKER), but the wrong result is on an ordinary covered keyboard path, not a rare one (not MINOR).

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
