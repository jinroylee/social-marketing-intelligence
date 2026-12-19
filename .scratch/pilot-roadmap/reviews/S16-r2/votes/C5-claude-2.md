Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own variant: a live authority with an oversized `limits` member instead of the hunter's `payload`; my own Node probe; HEAD a98f08d3):
$ dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=$P --basetemp=$P/tmp $P/test_c5_v2.py
  (SQL: UPDATE keyword_schedule_configurations SET route_authority=jsonb_build_object('route','r1','limits',repeat('z',1200000)); then GET /schedules)
  1 passed, 3 warnings in 1.30s
$ python3 -c '...dr1-v2.json...'  ->  mode live current {'state': 'unreadable', 'code': 'schedule_value_unreadable'} bytes 12685
$ node $P/node_c5_v2.mjs
  DR1 current: {"state":"unreadable","code":"schedule_value_unreadable"}
  initialForm stored.document: undefined edited: undefined
  fieldText THROWS TypeError: Cannot read properties of undefined (reading 'daily_at')
  fieldErrors THROWS TypeError: Cannot read properties of undefined (reading 'lookback_days')
  isDirty -> false
  formDocument -> null
  screen errors: 1 TypeError: Cannot read properties of undefined (reading 'timezone')
  daily_at inputs: 1 lookback inputs: 1
  control fieldText -> undefined      (control: current is a record whose document is the marker: no throw)
Cause: schedule-form.mjs:61 `storedOf` reads `read.current.document` for any non-null current. The reply budget
(decisions/reply.py `_fit`) replaces the largest value, here the whole `current`, with the D1 unreadable marker.
The form then holds an undefined document, and `fieldText` (:71) throws inside discovery.mjs:282 renderForm, so the render stops.
Requirement: AC10 "one total display function ... Null, unreadable, wrong type and unknown code each have a catalog
text"; AC14 DR1 answers 200 and the damaged field reads as the D1 unreadable value. The server does this, but the screen crashes on it.
Severity: needs a SQL-tampered authority over the DR1 byte budget. No documented producer writes that (route snapshot is
bounded; the document over its bound becomes `current.document` unreadable, not `current`, see E12), so input is synthetic -> MINOR at most.
Not pre-existing: `git show b1220cd7:src/smi_review/static/client/schedule-form.mjs` -> "exists on disk, but not in 'b1220cd7'".
Probe files: $P = .../S16-r2-cont/voter-probes/C5-claude-2/ (test_c5_v2.py, node_c5_v2.mjs, dr1-v2.json, node-out.txt).
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"With my own SQL variant (live authority with a 1.2 MB limits member), DR1 returns 200 and current is the unreadable marker; storedOf then gives an undefined document, and fieldText/fieldErrors and mountDiscovery throw TypeError; the input is synthetic, so the severity is MINOR."}
