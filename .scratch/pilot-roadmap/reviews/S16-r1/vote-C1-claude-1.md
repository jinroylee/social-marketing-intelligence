Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC11 R1 requires a loaded response below last_read_seq to change nothing; R6 forbids older DR1 replacement; R9 forbids keepMine sending after allowed loses configure_schedule. These are explicit acceptance requirements (REVIEW.md BLOCKER).
- At schedule-form.mjs:239 and :251, resolveRead ignores apply's rejection. loadCurrent overwrites edited/base from the rejected response; keepMine uses that response's permissions/head and sends DC1 despite current allowed lacking configure_schedule.
- Real path: discovery.mjs:158-163 dispatches recovery DR1 responses even when adopt rejects them; the independent freshness DR1 at :642-657 can start later and finish first. Two other-tab settings saves/activation can produce the valid v2 offline and v4 live snapshots used below. No damaged state or invented caller is needed.
- Own probe builds every state through exported initialForm/reduceForm events: dirty v1, command conflict (or uncertainty), recovery seq1, freshness seq2 applied as v4 live, then older v2 offline response. It also confirms reload clears its conflict (:265-266) and checkSaved clears uncertainty (:223-227) before the stale apply rejection.
- This is new evidence beyond decided E90: an unapplied older recovery response follows the newer blocking read; the decided sequence concerns applied blocking/permissive reads.
- Pinned HEAD b3e11fbc has no diff from review code head 7b91a852 for either relevant client module; both modules are added in the review range.
- Command: node OUT/V-C1-1-response-order.mjs (exit 0; OUT/V-C1-1-response-order.log). Literal output:
```json
{"choice":"loadCurrent","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"save","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":2,"edited":61,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"choice":"keepMine","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"save","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":2,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":57,"keywords":[]}}}]}
{"choice":"reload","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"activate","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"choice":"checkSaved","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":"save"},"after":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
```

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
