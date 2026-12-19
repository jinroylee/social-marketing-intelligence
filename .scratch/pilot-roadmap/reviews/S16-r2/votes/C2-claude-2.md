Vote: REAL
Severity: BLOCKER
own_repro: true
Evidence:
- Review HEAD verified: a98f08d3d0256daf459d4b1b8ad897703528531b. The reducer is new in the specified product range.
- AC11 R3 requires the screen to offer “the resend of the same command (same `request_id` and body)”; S16-G4 permits that resend. AC11 R7 preserves edits made during a command.
- `src/smi_review/static/client/schedule-form.mjs:165` compares the current edited document with the retained payload even for explicit `resend` (`:305–306`), so a valid edit prevents emission.
- Reachable operator path: save cap 50, get an unknown response, edit cap to 55, click resend. `discovery.mjs:220` offers that button and `:266` leaves fields editable for operators. `configure_schedule` remains allowed throughout the probe.
- Independently reproduced both edit timings; unchanged form resends successfully. This is real user input, not database corruption or a synthetic-only state.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C2-claude-2/resend.mjs` (exit 0; prints observed results).
Literal output:
```text
{"timing":"no-edit","allowed":true,"expectedResendCount":1,"actualResendCount":1,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":50,"uncertainRemains":false}
{"timing":"after-uncertain","allowed":true,"expectedResendCount":1,"actualResendCount":0,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":55,"uncertainRemains":true}
{"timing":"during-flight","allowed":true,"expectedResendCount":1,"actualResendCount":0,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":55,"uncertainRemains":true}
```
- Expected: one retained cap-50 command with the original request ID/body, preserving cap-55 edits. Actual: zero effects; uncertainty remains. AC11 R3 therefore fails (BLOCKER under REVIEW.md).
- The equality gate affects every canonical DC1 document change; DC2/DC3 bypass that condition. E108's prohibition on a different save does not prohibit this retained resend. R9's action-loss exception is not involved.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
