# C2 — REAL, MAJOR

Independent reproduction at `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`; own_repro=true.
Expected: contract AC5 R1 / S18-G10 says an open branch root stays visible while that branch is open, including after its supplying branch collapses. E105 explicitly covers this exploration; R9 clears values during withholding, while R10 ends F9 after successful replay.
Actual: after E105, `withhold(expired)` then successful replay loses m and its m–q edge, although m's branch stays open and q returns. A second successful replay cannot recover m. The seed-supplied root control recovers.
Command: `node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/c2-v1-recovery.mjs`
Literal output:
```text
detached-before {"rootVisible":true,"neighborVisible":true,"edgeVisible":true,"branchOpen":true,"rootValuePresent":true,"withheld":null,"replayOK":true}
detached-after {"rootVisible":false,"neighborVisible":true,"edgeVisible":false,"branchOpen":true,"rootValuePresent":false,"withheld":null,"replayOK":true}
detached-second-replay {"rootVisible":false,"neighborVisible":true,"edgeVisible":false,"branchOpen":true,"rootValuePresent":false,"withheld":null,"replayOK":true}
seed-root-control {"rootVisible":true,"branchOpen":true,"replayOK":true}
```
Cause: `src/smi_review/static/client/graph-state.mjs:662` clears every root value; `:497–501` restores it only from remaining page values. The owner initializes `seen` with the root (`src/smi_knowledge/graph/pages.py:494`) and returns only newly reached nodes (`:629` onward), so replaying the root's own branch cannot supply that value.
Reachability: real documented user path E105 plus AC7 recovery, exercised with the committed Session/model world and no state injection; the owner's root omission matches the model. No SQL or live calls used.
Class coverage: every open root supplied solely by `rootValue` after ancestor collapse or membership replacement; all four withholding reasons share the unconditional clear. Roots supplied by replayed seed/sibling pages are the passing control.
This is distinct from the decided replay-nontermination and barred-ID defects: replay finishes successfully here and loses a permitted root. MAJOR: wrong result on a covered reachable path.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
