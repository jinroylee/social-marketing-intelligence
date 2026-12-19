# C4 — REAL, MINOR

- Voter: claude-1; own_repro=true; input=real.
- Review head: a98f08d3d0256daf459d4b1b8ad897703528531b.
- Contract AC11 Field round trip (line 112) requires a stored subject containing U+000A to show `discovery.form.subjectLineBreak`; E97 (line 299) explicitly includes `"a\nb"` and editing only the query.
- Independently reproduced with the real mounted discovery client, shared freshness controller, repository DOM/clock fixtures and a stub DR1 response. No database used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-1/probe.mjs` (exit 0).
- Literal output:
```jsonl
{"action":"initial","note":true,"subject":["a\nb"],"touched":[]}
{"action":"query edit then shared revalidation","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"add unrelated row","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"remove unrelated row","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"scalar edit control","note":true,"subject":["a\nb"],"touched":["daily_at"]}
```
- The subject remains byte-for-byte equal while its required explanatory note disappears after a query edit/revalidation, adding a row, or removing another row. Scalar edit control retains the note.
- Cause: `src/smi_review/static/client/discovery.mjs:307` suppresses every row's note when global `keywords` is touched; `schedule-form.mjs:216,290,296` set that value for keyword field edits and row additions/removals.
- Instances: every row's key/query/subject edit, addKeyword, and removeKeyword suppress the notes of untouched subject fields on the next rebuild.
- Severity MINOR: rare, documented and reachable stored subject value; this loses the explanation, not the stored subject.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"input":"real","probe":"/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-1/probe.mjs"}
