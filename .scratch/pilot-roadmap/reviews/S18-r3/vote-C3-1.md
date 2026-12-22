Vote: REAL
Severity: MINOR
Own reproduction: true (synthetic reducer events and PR-shaped envelopes; no database or producer reachability claim).
Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty (detached).
Evidence:
- Contract AC5 R14 replaces the whole target membership on Reload; E108 explicitly says “Load more offered when page 1 has a cursor.” R7 permits continuation with a cursor, no pending read and capacity.
- Independently exercised `open`, header, initial replay, 20 two-page branch expansions, collapse, failed victim replay, and offered Reload. No state injection or mutation.
- The replacement page is uncut: 50 neighbors fit with only 1,874 entity IDs held, one applied page, and no pending read or failure.
- `graph-state.mjs:414` preserves the former `item.bound` during replacement; `pageBound` at :159 then removes Load more and retains the client-bound notice.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C3-1/probe.mjs`
- Literal output (exit 0):
```text
capped held=2000 bound=true
after_failed_replay held=1900 reload=true
after_reload held=1874 pages=1 cursor=second-page bound=true loadMore=false notice=true
```
- Baseline `git show 6ae04fc7:src/smi_review/static/client/graph-state.mjs` fails because the path is absent; this reducer is added in the reviewed range.
- This differs from known S18-R2-C6: the entity cap is reached normally; the fault is retention of an obsolete bound after replacement.
```jsonl
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```
