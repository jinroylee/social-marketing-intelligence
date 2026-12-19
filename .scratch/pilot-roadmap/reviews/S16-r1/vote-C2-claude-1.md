Vote: REAL
Severity: BLOCKER
Own reproduction: true

Evidence:
- Contract AC14 explicitly requires DC1, DC2 live and DC3 on unreadable current state to return 409 `schedule_state_unreadable` and write no row; its document definition includes documents above 262,144 bytes. E12 explicitly permits this state through retained `configure`.
- Independent probe creates a 358,097-byte owner-valid document using four keywords with 30 distinct 499-code-point subjects each. It saves through `configure`, with no SQL tampering. This is real input through the documented owner interface, not synthetic-only input.
- At `src/smi_tasks/schedules/__init__.py:143`, `document_readable` calls only `_validate`; unlike `document_view`, it omits the document-byte bound. Both `_command` (:313) and `tick` (:473) therefore admit the unreadable document.
- Ran `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/V-C2-1-probe.py` after the lead's exclusive DB grant. Exit 0; run `review-20261219214637-50140`. Literal output is retained in `V-C2-1-output.log`.
```json
{"encoded_bytes": 358097, "command_readable": true}
{"action": "save", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "save", "status": 200, "result": {"status": "saved", "version": 2, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null, "configuration_count": 2, "occurrence_count": 0}
{"action": "activation", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "activation", "status": 200, "result": {"status": "activated", "version": 2, "mode": "live", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null, "configuration_count": 2, "occurrence_count": 0}
{"action": "dc3", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "dc3", "status": 200, "result": {"status": "acknowledged", "version": 1, "mode": "offline", "created_occurrence_ids": ["85e07e41-ca6c-4a36-8b3f-165548d411af", "f911edcf-a4ec-4c49-aa52-1b7434ac38e9", "1ccb742f-fa03-4c23-b478-5bdd52e3d7be", "93e8ea93-b9de-4403-83fa-46f2316fc0fd"], "missed_days_not_replayed": 0, "no_occurrence_reason": null}, "error": null, "configuration_count": 1, "occurrence_count": 4}
{"action": "runtime", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "runtime", "created": 4}
```
- AC14 demonstrably fails on admitted owner input, meeting REVIEW.md's BLOCKER definition. My probe independently covers DC1, DC2 live, DC3 and runtime tick; DC2 offline shares the omitted current-document check. This is new byte-bound evidence beyond the decided malformed-field/deep-nesting corrections.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
