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
