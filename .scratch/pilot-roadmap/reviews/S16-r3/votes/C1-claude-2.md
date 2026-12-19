# Vote C1 — claude-2

Vote: REAL
Severity: MAJOR (PARTIAL of accepted MAJOR S16-R2-C3; real input; REVIEW.md "Severity of a partial correction")
own_repro: true

Evidence (own probe: scratch-vote-C1-claude-2/probe.mjs, output in probe.out; real reducer at product head 4fc773fc):
- Binding: S16-r2-accepted.md C3: scope includes an edit made "between its `accepted` or `duplicate` receipt and the first DR1 read
  applied after that receipt"; "A DR1 read never replaces such an edit, whether it is the read after the receipt or ..."; "R7 sets
  `base_version` to the receipt version". Contract AC11 R7: "an edit made during the command stays".
- Instance A (edit after receipt, then tick before the receipt read; same for activate/deactivate/save):
  accepted v2                      {"cap":55,"dirty":true,"base":2,"stored_v":1,"in_flight":null,"ess":false} ["read:1"]
  edit back to 50 (after receipt)  {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"ess":true} []
  tick r2                          {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":"r2","ess":false} ["command:r2"]
  receipt read seq1 v2 cap55       {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":"r2","ess":false} []
  -> the 50 is replaced by 55 and the form is clean. Cause: send() sets edited_since_send=false (schedule-form.mjs:128), then apply()
  takes the `unchanged` branch (edited 50 == old stored 50). Reachable from the UI: discovery.mjs:331 `busy` excludes the receipt read
  (startRead purpose null leaves `waiting` null), so the command buttons are enabled.
- Instance B (stale timer read served before commit, delivered after the receipt; accepted and duplicate alike):
  accepted v2                      {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"ess":true} ["read:2"]
  timer read seq1 v1 cap50         {"cap":50,"dirty":false,"base":1,"stored_v":1,"in_flight":null,"ess":null} []
  receipt read seq2 v2 cap55       {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":null,"ess":null} []
  -> base_version regresses 2 -> 1 (against "R7 sets base_version to the receipt version"), the fact ends, and the receipt read
  replaces the in-flight edit. apply() (:139) never compares the read version with the receipt version. Timing-dependent but real
  (ThreadingHTTPServer; reads numbered at start, delivered on arrival).
- Control (same as B, reads in order): final {"cap":50,"dirty":true,"base":2,"stored_v":2} — the fix works only on the narrow path.
Note: instance A is user-driven (no server race), so it alone carries MAJOR on real input.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
