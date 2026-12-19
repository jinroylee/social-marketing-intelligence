Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Contract AC1: “The owner `configure` does not change.” E43 preserves existing configure behavior and stored rows; the fixed error order is expressly DC1 in the contract definitions.
- `docs/tasks.md:323` documents the public Python configure caller. Two invalid document fields are reachable there; this is a rare refusal-result regression, with neither result writing rows.
- At review HEAD a98f08d3, `src/smi_tasks/schedules/__init__.py:212` validates keyword contents before the timezone; baseline b1220cd7 validates timezone before keyword contents.
- Independent command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C6-claude-1/repro.py`
- Probe executes the unchanged ASTs for configure, _validate, and their validation helpers from baseline/head, with only actor/authority and an unreachable database boundary substituted.
Literal output:
```text
invalid timezone + invalid key, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid key, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid query, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid query, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid subject_ids, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid subject_ids, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
DB connect calls: 0
```
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
