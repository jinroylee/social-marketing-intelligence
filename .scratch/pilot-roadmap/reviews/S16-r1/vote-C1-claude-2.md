# C1 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC11 R1 requires a `loaded` event below `last_read_seq` to change nothing; R6 forbids an older DR1 response replacing a newer one. R9 forbids save/keep-mine commands after the applied allowed actions lose `configure_schedule`.
- Independently reproduced at pinned HEAD `b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d`; the affected reducer/caller files are identical to review code head `7b91a8525e000b1b5d15b267eb20f26ebcfd82fa`.
- `schedule-form.mjs:239` and `:251` ignore the false result of `apply`. The load-current branch overwrites editor/base from the rejected read; keep-mine uses its old permissions/head and sends DC1.
- Real user event order: edit/save/conflict, request recovery DR1 sequence 1, independently start freshness DR1 sequence 2, receive newer live version 4 first, then receive the recovery's offline version 2. `discovery.mjs:158–166` starts recovery directly; `:635–654` independently starts and dispatches freshness reads. No fabricated damaged state is needed.
- This is new evidence beyond decided E90: its fix covers applied blocking/permissive reads, whereas this response is rejected as stale by `apply`.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/V-C1-2-recovery.mjs` (exit 0). Literal output for the two decisive branches:
```json
{"purpose":"loadCurrent","recoverySeq":1,"timerSeq":2,"before":{"stored":4,"base":1,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":"save","uncertain":null},"after":{"stored":4,"base":2,"allowance":60,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"purpose":"keepMine","recoverySeq":1,"timerSeq":2,"before":{"stored":4,"base":1,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":"save","uncertain":null},"after":{"stored":4,"base":2,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":55,"keywords":[]}}}]}
```
- The same probe also confirms stale reload clears its conflict and stale check-saved clears uncertainty; full literal output is in `V-C1-2-recovery.log`. The load-current/keep-mine failures independently establish this vote.
- Severity follows REVIEW.md: the real-input behavior violates acceptance criterion AC11. The server may refuse the obsolete DC1, but the client has already replaced the editor/base or issued a forbidden command.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
