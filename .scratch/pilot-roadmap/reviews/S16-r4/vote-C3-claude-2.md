# C3 — REAL, MINOR

own_repro: true

Evidence:
- Requirement: contract AC14 "DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged: the damaged field reads as the D1 unreadable value and every other field reads normally"; S16-Q7 (field-level unreadable); catalog C3.7 "Cover every loader on the read path, including existing owner loaders ... Cover the stored values of the producers that the read reaches through an owner, not only the task row". The AC14 enumeration does not list linked-task fields, but the general clause and C3.7 cover them; DR1 (new in this range: src/smi_review/schedule_reads.py absent at b1220cd7) shows only task_id/status/outcome yet `_occurrence` (schedules/__init__.py:440) calls the full `self.tasks.read`.
- Own probe: voter-C3-claude-2/probe.py (real fixture, save_settings + tick, real /schedules router via Api(app_for(...)), one SQL change at a time, restore), managed run review-20261220104514-35443, exit 0:
    baseline 200 read None occ_task={"task_id": "2cba3ae5-...", "status": "queued", "outcome": null}
      owner.read ok
    submitted_at=infinity 503 error None occ_task=null
      owner.read raises DataError timestamp too large (after year 10K): 'infinity'
    restored 200 read None occ_task={... "status": "queued", "outcome": null}
    scope.schedule.accounting_day=9999-12-31 503 error None occ_task=null
      owner.read raises OverflowError date value out of range
    restored2 200 read None occ_task={... "status": "queued", "outcome": null}
- So one damaged, undisplayed linked-task field turns the whole DR1 into 503, and settings, allowance and history are lost. This is the opposite of field-level handling. I did not rerun the attempt/history cases; I accept them as the same class (same full-row owner loaders).
- Severity: the input exists only after SQL tampering. `submitted_at` comes from the database clock and `accounting_day` from the tick clock, so no real command path makes infinity or year 9999. This is synthetic input, so MINOR at most (REVIEW.md). PRE-EXISTING applies only in part: the owner loaders are at baseline, but DR1 is a new read that reaches them.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
