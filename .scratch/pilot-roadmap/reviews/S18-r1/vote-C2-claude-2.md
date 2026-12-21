Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, independently reproduced both C2 interleavings using tracked `Session`/`serve`; no envelope changes, injected reducer state, database, or browser execution.
- This is a documented user path: expand overlapping branches, delay a response computed before withdrawal, and deliver a policy response first. The replay variant uses the existing multi-page replay and an expanded hop-2 root.
- S18 §Failure and recovery requires: “Out-of-order, cancelled and expired-cursor results cannot repopulate them.” AC5 R9 requires removal from every membership and every governed value; AC7 requires removal of withdrawn inspector values. These acceptance requirements fail, hence BLOCKER under REVIEW.md.
- `graph-state.mjs:257` removes applied pages/root values only; `:375` admits an older sibling page whose pending token still matches; `:422` commits buffered replay pages without applying another target's removal to that buffer. `:542` matches only the target's own request/generation.
- G9 preserves sibling generations; GF1 specifies own-target replacement and GF11 superseded-read behavior. None permits cross-target restoration of removed values. The probe preserves all these decisions.
- Actual owner `pages.py:488`–`:502` emits the same restart/root-unavailable cases; screen `graph.mjs:486` dispatches read responses directly and `:542` renders `visible(state)`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C2-claude-2.mjs`

Literal output:
```text
sibling after withdrawal response {"n":false,"m":false}
sibling after delayed B response {"n":true,"m":true}
replay after root-unavailable response {"n":true,"m":false}
replay after delayed A commit {"n":true,"m":true,"finished":true}
```

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
