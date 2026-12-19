## S16-R2-L2-1 — An unreadable `current` from the real DR1 size guard breaks the settings form

- Class: `hostile-input` (C3.6/C3.7; stored JSON and response-size interaction).
- Severity: **MINOR**. The reproduction requires a SQL-tampered oversized authority. This is **synthetic input**: ordinary `discovery_authority()` producers write a bounded route snapshot rather than the 1,100,000-character added member used here. The actual DR1 response and downstream client execution are real.
- Location: `src/smi_review/static/client/schedule-form.mjs:61`; consumers at `:71`, `:77`, `:210` / `:212`, and `src/smi_review/static/client/discovery.mjs:282` / `:286`.
- Expected: contract AC10 requires a total screen display for unreadable values, and a settings form plus the other D1 panels. AC14 requires tolerant stored-value reads. The shared reply boundary (`src/smi_review/decisions/reply.py`, `_fit`) explicitly replaces an oversized value with the unreadable marker. A marker produced by that boundary must remain renderable by the D1 consumer.
- Actual: SQL adds an oversized member to a nonempty-route authority. DR1 returns HTTP 200 with `data.current = {"state":"unreadable","code":"schedule_value_unreadable"}`. `storedOf` treats every non-null current as a record and takes its nonexistent `.document`; the form's stored document and edited document become `undefined`. The real `mountDiscovery` renderer then throws from `fieldText`. Later field-error and edit operations also throw.
- New evidence relative to the decided list: this is not the already-corrected malformed-authority projection C3 or oversized-document command guard C2. It uses an intact live-mode authority and the **response budget's parent marker**, then exercises the actual client. Neither decided correction covers this consumer case.

Reproduction files are in `l2-probes/` beside this report. The DB setup/tamper/read probe is `test_l2.py::test_oversized_authority_client_body`; it first saves a normal document through `save_settings`, executes:

```sql
UPDATE keyword_schedule_configurations
SET route_authority=jsonb_build_object('route','x','payload',repeat('a',1100000));
```

and calls real `GET /api/v1/schedules` through `ReviewApp.api`. It saves that exact envelope to `l2-probes/oversized-authority-dr1.json` for the Node consumers.

Exact managed invocation (run `review-20261220003736-76658`):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/tmp /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/test_l2.py -k 'not first_state'
```

Literal relevant output:

```text
unicode: 16 literal round trips and 4 blanks passed
SQL damage: 5 fields DR1/DR2 200, tick 409, no changes
.oversized authority: 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
.
2 passed, 1 deselected, 3 warnings in 2.59s
```

Run the actual screen with the saved DR1 envelope:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/screen-marker.mjs
```

Literal output:

```text
mountDiscovery error count: 1
TypeError: Cannot read properties of undefined (reading 'timezone')
    at fieldText (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/schedule-form.mjs:71:66)
    at renderForm (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/discovery.mjs:282:21)
    at dispatch (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/discovery.mjs:150:43)
form edited: undefined
timezone form input count: 1
```

All instances demonstrated: initial form adoption, a clean form's ordinary revalidation, and save-conflict `loadCurrent` recovery all consume `storedOf` and produce the same undefined document. The shared downstream failures are text rendering, integer-error rendering and editing. `current-marker.mjs` runs each through the real reducer exports:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/current-marker.mjs
```

```text
public DR1 current: {"state":"unreadable","code":"schedule_value_unreadable"}
form edited: undefined
fieldText: TypeError: Cannot read properties of undefined (reading 'timezone')
fieldErrors: TypeError: Cannot read properties of undefined (reading 'lookback_days')
edit: TypeError: Cannot set properties of undefined (setting 'daily_at')
clean revalidation: TypeError: Cannot read properties of undefined (reading 'timezone')
loadCurrent recovery: TypeError: Cannot read properties of undefined (reading 'timezone')
```

## Other probes and execution record

- `test_unicode_and_stored_damage`: real DC1/DR2 round trips for mixed CJK/Latin in both orders, `aster` versus `asterisk`, NFC/NFD accents, full-width forms, one-character CJK and Korean particles, literal exclusion/negation (`-aster`, `not aster`, `without aster`), punctuation and emoji. ASCII, ideographic and control whitespace were refused. SQL-tampered each document field with a hostile form (5000-digit cap, string lookback, invalid time, nontext timezone, 10000-depth keywords), then real DR1 and DR2 returned 200 with the unreadable field/whole document, and DC3 returned 409 without changed tables.
- `parser.py`: actual router/adapter parsing with owners that fail if invoked. German sharp-S and Turkish dotted-I casefold collisions refused; NUL and lone surrogate refused with reason null; a 5000-digit head and long/noncanonical/traversal DR2 versions were bounded. Run with the review environment's Python, no DB connection:

```sh
/Users/makinarocks/smi-h2/environments/review/d61a7a7daef64a1d9e0e619f2f67a450/bin/python -B /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/parser.py
```

```text
casefold: German sharp S and Turkish dotted I duplicates refused
unstorable text: NUL and surrogate refused before owner
hostile path/head: huge integers, 0, leading zero, sign, traversal bounded
```

- `test_first_state_write_with_manifest_directory`: changed code saves schedule state with PostgreSQL transactions, with no new filesystem save operation. The probe made the first task-admission manifest read fail with a real filesystem error by replacing the manifest file with a directory; DC3 preserved the occurrence as a named refusal. Managed run `review-20261220003810-77203`, same invocation as above with `--basetemp=.../l2-probes/tmpfs` and `-k first_state`:

```text
real manifest directory error: 200 acknowledged occurrences= 1
recorded refusal: invalid_offline_route
.
1 passed, 2 deselected, 3 warnings in 1.33s
```

- Run logs are under `/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/runs/<run-id>/stdout.log`. Initial run `review-20261220003719-76151` stopped during collection with `ModuleNotFoundError: No module named 'conftest'`; it executed no test/DB fixture. The probe added the explicit authorized tests path, then the successful runs above used the managed wrapper. No full suite was rerun. DB lease was released to the lead after these runs. Source `git status --short` remained empty.
