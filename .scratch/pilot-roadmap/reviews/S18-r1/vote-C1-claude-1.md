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
