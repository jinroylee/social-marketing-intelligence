Vote: REAL
Severity: MINOR
own_repro: true

Contract AC11 Field round trip requires a stored subject containing U+000A to show the row note; E97 explicitly includes changing only its query while retaining that subject and note.
This is a rare reachable input: the owner keyword validator accepts nonblank subject strings containing U+000A (src/smi_tasks/schedules/__init__.py:92), and E97 specifies that owner-stored case.
At src/smi_review/static/client/discovery.mjs:307, the note is suppressed whenever any keyword field or row operation adds the global `keywords` touched marker.
Independent probe uses the real mountDiscovery, reducer, freshness controller, and repository DOM/read fixtures. No DB was needed.
Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-2/probe.mjs`
Literal output:
```jsonl
{"stage":"initial","note":true,"subject_ids":["a\nb"],"query":"sunscreen review"}
{"stage":"after addKeyword","note":false,"subject_ids":["a\nb"],"query":"sunscreen review"}
{"stage":"after query edit and revalidation","note":false,"subject_ids":["a\nb"],"query":"changed query"}
```
The untouched original subject survives both actions; its required explanatory warning disappears.
Scope: edits of key/query/subject in any row and add/remove row share this touched marker, suppressing every row's note on form rebuild.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
