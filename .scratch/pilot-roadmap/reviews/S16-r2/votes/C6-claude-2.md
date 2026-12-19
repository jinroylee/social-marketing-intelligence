Vote: REAL
Severity: MINOR
own_repro: true

Requirement: contract AC1 "The owner `configure` does not change"; E43 "Existing callers of `configure` ... behaviour and stored rows as at `5967f3cb`" (5967f3cb is an ancestor of baseline b1220cd7; schedules/__init__.py identical between them). The DC1 keyword-before-timezone order (S16-G2, contract D1 request errors 6-8) is specified for the D1 save command, not for the retained Python `configure` (docs/tasks.md:323 documents it as a public owner call).
Code: baseline `_validate` checks `ZoneInfo(timezone)` before the per-keyword loop; head `_validate` (src/smi_tasks/schedules/__init__.py:209-215) runs `all(field_valid(name, ...) for name in DOCUMENT_KEYS[1:])` (keywords included) before `readable_zone(timezone)`.
Probe (own; real baseline file from `git show b1220cd7:...` and head module, psycopg stubbed, actor/authority stubbed; refusal is before any DB access):
$ PYTHONDONTWRITEBYTECODE=1 python3 -B voter-probes/C6-claude-2/probe.py voter-probes/C6-claude-2/base_schedules_init.py
configure live=False bad tz + bad key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=True bad tz + bad key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + blank query: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + empty subject_ids: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + non-dict item: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + dup key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + good keywords (control): base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule_timezone
configure live=False good tz + bad key (control): base=invalid_keyword_schedule head=invalid_keyword_schedule
configure live=False bad tz + bad daily_at (control): base=invalid_keyword_schedule head=invalid_keyword_schedule
(live=True rows identical; full log in voter-probes/C6-claude-2/probe.log)
Assessment: reachable through the documented Python `configure` with a real operator mistake (unknown zone plus a bad keyword), so input is real. Only the refusal code changes; neither version writes a row, accepted documents are unaffected. Wrong result on a rare reachable input -> MINOR. No DB command was run (not needed).
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own probe running baseline (b1220cd7) and head configure shows unknown timezone plus any per-keyword failure now raises invalid_keyword_schedule instead of invalid_keyword_schedule_timezone for live False and True, contrary to AC1/E43 'configure does not change'; refusal only, no rows."}
