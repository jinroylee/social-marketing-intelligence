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
