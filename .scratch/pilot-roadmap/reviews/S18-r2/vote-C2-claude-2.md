# Vote C2 — claude-2

Vote: REAL. Severity: MAJOR. Input: real (expand A, expand m, collapse A is E105; the lease then expires and recovers; no state injection).
Requirement: S18-G10 (constraints line 20) "An open branch keeps its root entity visible while it is open, also when the branch that brought that root collapses"; contract line 85 (AC5 R1) "The root of an open branch X stays visible while X is open"; R10 "A replay with no failed page ends F9".
Code: `graph-state.mjs:662` (`withhold` sets every `rootValue` null); `:497-502` (restored only if another target's page carries the root). Owner `pages.py:494` starts with `seen: [root]`, and `:515` builds the membership from returned nodes only, so the branch never returns its root. `pages.py:496` gives `root_unavailable` for a root that is not permitted, so `ok` means m is still permitted.
Probe (mine): `node OUT/voters/C2-2/probe.mjs`: reducer, then the mounted screen with the real freshness controller (reads lost for more than 30 s, then good). Full output in `out.txt`. Literal lines:
  CLAIM    before    {"entities":["A","B","m","q"],"mq":true,"branches":["m:ok:m@A"],"withheld":null,"ok":true}
  CLAIM    recovered {"entities":["A","B","q"],"mq":false,"branches":["m:ok:null"],"withheld":null,"ok":true}
  CLAIM x3 recovered {"entities":["A","B","q"],"mq":false,"branches":["m:ok:null"],"withheld":null,"ok":true}
  CTRL no withhold recovered {"entities":["A","B","m","q"],"mq":true,"branches":["m:ok:m@A"],"withheld":null,"ok":true}
  CTRL no collapse recovered {"entities":["A","B","m","n","q"],"mq":true,"branches":["A:ok:A@seed","m:ok:m@A"],"withheld":null,"ok":true}
  SCREEN before {"nodes":["A","B","m","q"],"mqEdge":true,"withheld":null,"order":["m"]}
  SCREEN network down past the lease {"nodes":[],"mqEdge":false,"withheld":"expired","order":["m"]}
  SCREEN recovered {"nodes":["A","B","q"],"mqEdge":false,"withheld":null,"order":["m"]}
  heading: 'Branch from Not shown now: collapsed, not loaded or not permitted.'
Counter-reading checked: R9 requires the clear, a visible item needs a "present governed value", and R10 removes "an ID that no replayed membership holds". These do not permit the result: R1 and G10 cover exactly a root that no membership holds, and the same replay without a withhold keeps m. The clear is correct; the missing recovery is the defect.
Reasoning: after a successful recovery a permitted root and its edge stay lost while the branch is open, and more replays do not restore them. Not BLOCKER: no data is lost, nothing is exposed, and the user can collapse the branch and expand A and m again. No overlap with S18-decided.md (round 1 C1 and C2 are different paths).
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
