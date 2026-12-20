# C1 — REAL, MINOR

own_repro: true

Requirement (S16-contract.md:112, AC11 "Field round trip"): "each keyword row shows `key`, `query` and `subject_ids` ... A field keeps its stored value until the user edits that field." The contract handles a stored U+000A in a subject (row note `discovery.form.subjectLineBreak`), but gives no such handling for `query`. It does not settle `query` line breaks as a product decision. Not in S16-decided.md or S16-known-issues.md (S16-R2-C4 covers only the subject line-break note).

Reachability: the owner rule `keyword_valid` (src/smi_tasks/schedules/__init__.py:88) accepts any `query` where `query.strip()` is nonblank and the length is at most 500. CR and LF are allowed, so DC1, the owner `configure` and any non-form client can store them. I did not rerun the DB producer myself. The read body I rendered is the hunter's real DC1→DR1 output (`native-real-read.json`), which I copied as data only.

Code: discovery.mjs:299-302 builds every `query` control as `<input type=text>` and assigns `input.value = value`. The HTML value sanitization of a text input removes CR and LF.

My own probe is voter-C1-claude-1/probe.html. It is a headless Chrome page that imports the real discovery.mjs and i18n.mjs, renders the read, and then types into row 3:
```
chrome --headless ... --dump-dom file://.../voter-C1-claude-1/probe.html | grep -o '<pre id="out">[^<]*'
{"tags":["INPUT:text","INPUT:text","INPUT:text"],"stored":["aster\nreview","aster\rreview","aster\r\nreview"],
 "shown":["asterreview","asterreview","asterreview"],"reducer":["aster\nreview","aster\rreview","aster\r\nreview"],
 "afterEditRow3":"asterreviewX","row1Untouched":"aster\nreview"}
```

Results:
- The control shows a value that differs from the stored query.
- An untouched row keeps the stored value in the reducer, so the pristine round trip holds.
- Any edit to that field silently drops the separator, and the occurrence scope changes with no notice.

Severity is MINOR because the input is rare, though a real producer can create it. Only a display mismatch and an edit that drops a character occur. A pristine form does not rewrite the document.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
