Vote: REAL
Severity: MINOR
own_repro: true

Evidence (probes in voter-probes/C5-claude-1/; own tamper variants, not the hunter's 'payload' string):
$ PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=$D --basetemp=$D/tmp $D/test_c5_voter.py   (run review-20261220010029-97094)
VARIANT A authority-array: 200 mode= live current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
VARIANT B operator_id: 200 mode= offline current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
CONTROL: 200 current keys= ['digest', 'document', 'operator_id', 'recorded_at', 'route_authority', 'version']
3 passed, 3 warnings in 1.80s
(A: route_authority = {route:'r', items: 12,000 x 100-char strings}; B: operator_id = repeat('o',1100000). reply._fit replaces the largest
 top-level DR1 slot, here `current`, with the marker; `current` is not a capped-list parent in DR1_SHAPE.)
$ node voter-probes/C5-claude-1/client-probe.mjs   (real reducer exports + real mountDiscovery, test DOM)
== dr1-control.json ...  fieldText(daily_at) ok: "09:00"  edit daily_at ok  screen errors: 0
== dr1-operator-id.json current= {"state":"unreadable",...} allowed= ["configure_schedule","change_activation","tick_schedule"]
  edited: undefined
  fieldText(daily_at) THROWS TypeError: Cannot read properties of undefined (reading 'daily_at')
  fieldErrors THROWS TypeError: Cannot read properties of undefined (reading 'lookback_days')
  edit daily_at THROWS TypeError: Cannot set properties of undefined (setting 'daily_at')
  screen errors: 1 Cannot read properties of undefined (reading 'timezone') @ schedule-form.mjs:71:66)
== dr1-authority-array.json: same four throws, screen errors: 1 (schedule-form.mjs:71:66)
Cause: schedule-form.mjs:61 storedOf takes read.current.document for any non-null current, so the marker gives document undefined.
Requirement: contract AC10 "one total display function. Null, unreadable, wrong type and unknown code each have a catalog text";
AC14 DR1 answers 200 with the damaged value read as the D1 unreadable value. The server output is in contract shape, the D1 client is not total over it.
Synthetic: real producers cannot reach it. DOCUMENT_BYTES=262,144 makes a larger document unreadable at the read layer (well below
the ~1 MiB read_data_budget), and discovery_authority()/the operator ID are bounded. Only SQL tampering puts `current` over budget -> MINOR cap.
Not pre-existing: schedule-form.mjs and schedule_reads.py are new files in b1220cd7..c67f52ec (git diff --stat: +371, +314).
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Two own SQL tamper variants (oversized live route_authority array, oversized operator_id) make DR1 return 200 with current = the D1 unreadable marker via reply._fit, and the real schedule-form reducer and mountDiscovery then throw TypeError at schedule-form.mjs:71 (fieldText), fieldErrors and edit; this breaks the total-display requirement of AC10, but only on synthetic input."}
