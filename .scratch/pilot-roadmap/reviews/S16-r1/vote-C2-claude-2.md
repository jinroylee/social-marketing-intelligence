# Vote C2 — claude-2

Vote: REAL
Severity: BLOCKER (AC14 fails on real input; REVIEW.md: "an acceptance criterion fails")

Evidence (own probe at b3e11fbc, owner calls only, no HTTP, no provider):
`PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- python -B OUT/V2-C2-claude-2-probe.py`
(managed run review-20261219215310-61526, exit 0; log OUT/V2-C2-claude-2-output.log). Each case: fresh stack, owner `configure` (unchanged, E12 producer) of 10 keywords x 30 subjects of 500 code points with U+0001, then one command:
```
dc1 bytes 928846 view {'state': 'unreadable', 'code': 'schedule_value_unreadable'} document_readable True
DC1 save_settings OK {'status': 'saved', 'version': 2}
dc2off ... DC2 offline ERR schedule_activation_unchanged
dc3 ...    DC3 tick(readable_mode) OK {'created_occurrences': 10}
runtime ...runtime tick OK {'created_occurrences': 10}
```
Requirement: contract AC14 lists "the whole document above the document bound" as a damaged value that reads unreadable, and
"DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409 `schedule_state_unreadable` and write no row."
AC4 order (contract line 74): `schedule_state_unreadable` (current ... document ... unreadable) comes before the command rules, so
DC2 offline should also give `schedule_state_unreadable`, not `schedule_activation_unchanged`. Constraint S16-Q4: "a larger stored
document reads as 'unreadable'". E12 makes this input real (owner `configure`, pre-S16 stored rows).
Cause: `document_view` (src/smi_tasks/schedules/__init__.py:135) applies DOCUMENT_BYTES, but `document_readable` (:143), used by
`_command` (:314) and `tick` (:473), only calls `_validate`, which has no byte bound. Not in the decided list.
Note: contract line 78 words the runtime `tick` refusal as "fails `_validate`", so the runtime-tick instance alone is arguable;
DC1 (row written) and DC3 (10 occurrences written) violate AC14 directly.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
