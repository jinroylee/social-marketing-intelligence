# C3 — REAL, MINOR
own_repro: true

Requirement: contract AC14 "DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged: the damaged field reads as the D1 unreadable value and every other field reads normally."; constraint S16-Q7 "field-level unreadable value ... show all other fields normally"; catalog C3.7 "Cover every loader on the read path, including existing owner loaders that decode in the database driver ... Cover the stored values of the producers that the read reaches through an owner, not only the task row". DR1 (`src/smi_review/schedule_reads.py:214`) calls `ScheduledDiscovery.read`, whose `_occurrence` (`src/smi_tasks/schedules/__init__.py:440`) does a full `self.tasks.read(task_id, actor)` but DR1 projects only `task_id`, `status`, `outcome`. Not in S16-decided.md or S16-known-issues.md.

Own probe (voter-C3-claude-1/probe_c3.py: real fixture, save_settings + tick, real `/api/v1/schedules` route via `Api(app_for(...))`; one SQL change at a time, then restore), managed run review-20261220104522-35951, exit 0:
```
control {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
submitted_at=infinity {"status": 503, "kind": "error", "reason": null, "occ0_task": null}
restored {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
scope.schedule.accounting_day=9999-12-31 {"status": 503, "kind": "error", "reason": null, "occ0_task": null}
restored2 {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
```
A damaged, undisplayed linked-task field makes the whole DR1 a 503: settings, allowance and configuration history are lost too. That is not field-level handling.

Severity: the input is synthetic. `submitted_at` is written by the owner at submit time, and `scope.schedule.accounting_day` comes from the tick's current day. No documented producer writes `infinity` or year 9999, so only SQL tampering reaches it. REVIEW.md: synthetic only, so MINOR at most. PRE-EXISTING in part: at the baseline, `_occurrence` already called `tasks.read`. The DR1 route and its AC14 200 guarantee are new in this range.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
