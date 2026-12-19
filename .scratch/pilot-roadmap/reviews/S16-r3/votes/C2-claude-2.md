# Vote C2 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Code (tree 0b1e4925): freshness `show` (discovery.mjs:652) calls `adopt(seq, read)`, which is true for every newer read whose version is >= the shown one (:124), also for an unchanged body; `renderSchedule` then calls `renderForm` unconditionally (:182-184), and `renderForm` makes new input/select/textarea elements and `p.fill(...)` -> `node.replaceChildren` (:323, :95). Only the `dispatch` edit path keeps the elements (`formChanged` guard, :153-156, whose own docstring states the intent "the typed text and the caret stay").
- Own probe: node OUT/scratch-vote-C2-claude-2/probe.mjs (real mountDiscovery, createFreshness, createApi; tests/client/dom.mjs stub; EN; unchanged DR1 body; 15 s interval):
  clean form, revalidation 1: DR1 reads = 2 | daily_allowance same element = false | query same element = false
  after edit (control): same element = true | dirty edited = 7
  after 2nd keystroke: same element = true | edited = 75
  dirty form, revalidation 2: DR1 reads = 3 | same element = false | old element attached = false | new value = "75" | edited kept = 75
- The hunter probe scratch-L2/p3-revalidation-rebuilds-input.mjs also reproduces verbatim (same element = false, value kept).
- Reachable on the real path: the default timer revalidation (every 15 s) while the operator types; no synthetic input.
- Consequence in a browser: removing the focused element runs the DOM focus fixup (focus goes to the body), so the next keystrokes until the operator clicks again go nowhere, and an open IME composition (KO) is ended. This is inferred from the replaced node; the test DOM stub has no focus model, so I did not observe it.

Why MINOR, not MAJOR: the binding sentences (spec §Failure "preserve input"; AC11 R1/R7 "edits stay") cover the form values, and the values stay (edited kept = 75, new value "75"). Caret, focus and IME continuity are stated only in the module's own docstring (:153) and the S15 composer precedent, not in the S16 contract; the loss is inferred, not observed. It is still a real difference from the documented intent of the module on a frequent real path, so REAL.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
