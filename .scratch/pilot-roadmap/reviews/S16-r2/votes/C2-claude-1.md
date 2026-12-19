Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD independently confirmed: `a98f08d3d0256daf459d4b1b8ad897703528531b`.
- AC11 R3 explicitly offers resend of the retained command with the same request ID and body; S16-G4 permits that resend. E108 only blocks a different save, so it does not authorize ignoring this separate resend action.
- `src/smi_review/static/client/schedule-form.mjs:165` tests the current edited document against the retained payload; explicit `resend` reaches this gate at line 306. The offered control dispatches that event at `discovery.mjs:220`; valid allowance edits remain enabled at line 266.
- The real path is save → unknown transport result → edit → offered resend. `discovery.mjs:42` maps unknown-external-response to `uncertain`. Editing during flight is also explicitly covered by R7/E75.
- Own probe uses a canonical UUID, valid schedule values and retained `configure_schedule` permission; no database or provider was used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C2-claude-1/resend.mjs`
- Literal output (exit 0):
```text
{"timing":"no-edit","originalCap":50,"allowed":true,"effects":[{"kind":"command","command":"save","requestId":"83f6213f-826f-4e59-a0b8-49330eb966ca","body":{"request_id":"83f6213f-826f-4e59-a0b8-49330eb966ca","expected_head":1,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":50,"keywords":[]}}}],"uncertain":null,"editedCap":50}
{"timing":"after-uncertain","originalCap":50,"allowed":true,"effects":[],"uncertain":"83f6213f-826f-4e59-a0b8-49330eb966ca","editedCap":55}
{"timing":"during-flight","originalCap":50,"allowed":true,"effects":[],"uncertain":"83f6213f-826f-4e59-a0b8-49330eb966ca","editedCap":55}
```
- Expected for both edited cases: emit the original cap-50 command, retain cap-55 edits. Actual: no effect and uncertainty stays. This fails acceptance criterion AC11 on a documented user path, hence BLOCKER under REVIEW.md.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
