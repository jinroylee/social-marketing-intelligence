# Vote C4 (voter claude-1)

Vote: REAL
Severity: MINOR (it reproduces only with an SQL tamper: `keyword_schedules.current_version` has no foreign key to `keyword_schedule_configurations` in `src/smi_tasks/schedules/schema.sql:5`, and no documented caller writes a dangling pointer)

Evidence: I wrote my own probe at pinned HEAD b3e11fbc. It is `V2-C4-claude-1-probe.py`, and I ran it through `dbtest_lock.sh --managed review -- uv run --locked python -B ... pytest -p no:cacheprovider`. The probe saves v1 through the public `owner.configure`, then runs `UPDATE keyword_schedules SET current_version=7`. Literal output from `V2-C4-claude-1-probe.log`:
```
DR1 200 {"version": 7, "mode": "offline"} current.version= 1
DC3 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
DC1 409 {"code": "conflict", "phase": "command", "retry_kind": "operator-reconciliation", "next_action": "reconcile", "reason": "schedule_state_unreadable"}
RUNTIME_TICK TypeError 'NoneType' object is not subscriptable
```
Requirement:
- Contract AC4: "DC3: mode `unreadable` or an unreadable current state is 409 `schedule_state_unreadable`".
- AC14: "DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409 `schedule_state_unreadable` and write no row".
- The AC4 command order counts a "current version ... unreadable" as `schedule_state_unreadable`.

What the code does:
- `_command` (DC1/DC2) treats `current is None` as damaged (line ~313), so DC1 correctly gives 409.
- `tick()` reads `configuration['document']` at line 468 right after `fetchone()` with no None guard. So DC3 gives 503 `unavailable`, which tells the caller to retry an uncertain result, not 409 with the named reason.
- The runtime caller gets a raw `TypeError` and not the owner refusal code that AC4 adds to `OWNER_REFUSAL_CODES`.

The two paths that share this state are inconsistent, and DR1 reports `version` 7 while `current.version` is 1.

Pre-existing: partly. The baseline `tick` also dereferenced without a guard (baseline line 200). But the DC3 route and its 409 contract are new in S16, so the 503 on DC3 is a new contract deviation.

The decided list has no matching point.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
