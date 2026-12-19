# Vote C4 — claude-2

Vote: REAL
Severity: MINOR (reachable only by SQL tamper of `keyword_schedules.current_version`; synthetic input caps it at MINOR)

Evidence (own reproduction at pinned HEAD b3e11fbc, managed run review-20261219215416-63906, exit 0;
probe `V2-C4-claude-2-probe.py`, log `V2-C4-claude-2-output.log`): public `configure` v1, then SQL
`UPDATE keyword_schedules SET current_version=77`, then DR1, DC3, runtime `owner.tick(WORKER)`, DC1 head 77:
```
{"probe": "DR1", "http_status": 200, "version": 77, "current_version": 1}
{"probe": "DC3", "http_status": 503, "error": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
{"probe": "runtime_tick", "error": "TypeError", "message": "'NoneType' object is not subscriptable"}
{"probe": "DC1_head77", "http_status": 409, "error": {"code": "conflict", ..., "reason": "schedule_state_unreadable"}}
```
Cause: `src/smi_tasks/schedules/__init__.py:468` `document = marked_loads(configuration['document'])` with no
`configuration is None` guard; `_command` (DC1/DC2) does treat `current is None` as damaged (line ~312), so the
owner's own paths disagree.
Requirement: contract AC4 order lists `schedule_state_unreadable` for "current version, document, accounting
timezone or `last_tick_at` unreadable"; DC3 "an unreadable current state is 409 `schedule_state_unreadable`";
E98 says the owner tick refuses with `schedule_state_unreadable` "(never `ValueError` or 503)". DC3 here gives
503 with an uncertain-result retry, and the runtime tick raises a non-owner exception (not in OWNER_REFUSAL_CODES).
PRE-EXISTING: baseline b1220cd7 line 195-200 also dereferences `configuration['document']` unguarded; the
D1 DC3 503 surface is new in S16. No decided point covers a dangling current_version.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
