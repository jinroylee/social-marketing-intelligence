# C1 — REAL, MINOR
own_repro: true

Requirement: contract AC11 "Field round trip" (gap 14): "each keyword row shows `key`, `query` and `subject_ids` ... A field keeps its stored value until the user edits that field." The contract gives stored line breaks in subjects explicit handling (row note `discovery.form.subjectLineBreak`), so stored line breaks are meant to be shown faithfully. The owner rule `keyword_valid` (src/smi_tasks/schedules/__init__.py:89) accepts any query with `query.strip()` nonblank and len <= 500, so LF/CR are valid. Real producers: DC1, the Python owner `configure`, and documents saved at baseline through the JSON textarea. The new client form cannot produce such a query itself, so the input is rare but real.
Code: discovery.mjs:299-302 builds every `query` as `<input>` (type text) and assigns `input.value = value`. HTML value sanitization for text inputs removes LF and CR. No line-break note exists for `query`.

Own probe: my own page imports the real discovery.mjs and i18n.mjs and renders a DR1 body whose first query I changed to "voter\nprobe two" (the body shape is from the hunter's real DR1 read). It runs in headless Chrome, then appends "!" to the first query and dispatches `input`.
Command: Chrome --headless --allow-file-access-from-files --virtual-time-budget=1500 --dump-dom file://.../voter-C1-claude-2/probe.html
Literal output (voter-C1-claude-2/result.txt):
{"tag":"INPUT","type":"text","stored":["voter\nprobe two","aster\rreview","aster\r\nreview"],"shown":["voterprobe two","asterreview","asterreview"],"retainedBeforeEdit":["voter\nprobe two","aster\rreview","aster\r\nreview"],"lineBreakNotes":0,"afterAppend":"voterprobe two!"}

Assessment: an untouched form keeps the stored query, because the reducer retains it, so a save with no edit is not damaged. But the control shows a different query than the stored one: three distinct stored queries all appear as "asterreview", and no note marks this. Any edit of that field silently removes the line break, which the operator did not see and did not change. This differs from the AC11 "shows ... query" requirement. I found no decided or known-issue entry for query line breaks; S16-R2-C4 covers only the subject note. Severity is MINOR (REVIEW.md: wrong result on a rare reachable input). No SQL tampering is needed, but only API, owner or legacy producers create the input.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
