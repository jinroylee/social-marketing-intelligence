# S16 round 2 — L1 spec intent

## S16-R2-L1-1 — A reverted edit made during a save is overwritten by the saved-state read

- Class: `spec-intent`, `test-gap` (explicit input dropped; catalog C6/C8).
- Severity: **BLOCKER** — AC11 R7 fails on an ordinary operator input.
- Location: `src/smi_review/static/client/schedule-form.mjs:133` (replacement at line 138); checker gap at `tests/client/schedule-form-check.mjs:145`.
- Expected: contract AC11 R7 says “The form is clean only when `edited` equals the stored document of the next DR1 read; an edit made during the command stays.” E75 requires the later edit to remain dirty after DR1. Starting at cap 50, saving 55, then changing the field back to 50 while that command is pending must leave 50 in the form after the saved version reads as 55.
- Actual: `apply()` treats equality with the **previous** stored document as clean. It replaces the post-submission edit with 55 and clears the touched fields. The real screen allows the edit during the command. The read can arrive after an `accepted` or `duplicate` receipt, or through shared revalidation before the receipt.
- Real input: every value is a valid document value; the screen's enabled inputs and save button produce the sequence. No stored-value tampering is involved.
- Decided-list relationship: this is new evidence, not the decided C1 recovery-read finding. Here DR1 is the newest legitimate read and passes the older-read guard. The remaining defect is R7 input preservation, not a value leaking from a rejected recovery read.

Reproduction command (source remains read only):

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/revert-during-save.mjs
```

Literal output:

```jsonl
{"field":"daily_allowance","response":"accepted","beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"field":"daily_allowance","response":"duplicate","beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"field":"lookback_days","response":"accepted","beforeRead":7,"afterRead":8,"stored":8,"dirty":false}
{"field":"lookback_days","response":"duplicate","beforeRead":7,"afterRead":8,"stored":8,"dirty":false}
{"field":"daily_at","response":"accepted","beforeRead":"09:00","afterRead":"10:00","stored":"10:00","dirty":false}
{"field":"daily_at","response":"duplicate","beforeRead":"09:00","afterRead":"10:00","stored":"10:00","dirty":false}
{"field":"keywords[0].key","response":"accepted","beforeRead":"a","afterRead":"b","dirty":false}
{"field":"keywords[0].query","response":"accepted","beforeRead":"aster","afterRead":"changed","dirty":false}
{"field":"keywords[0].subject_ids","response":"accepted","beforeRead":["brand:a"],"afterRead":["brand:b"],"dirty":false}
{"case":"timer before receipt","edited":55,"inFlight":"save","dirty":false}
{"case":"focused committed checker","states":21,"violations":{},"seen":["accepted","editDifferent","editEqual","loaded","localeChanged","navigated","save","withheld"]}
```

Real client confirmation uses `mountDiscovery`, the real shared `createFreshness`, the repository DOM fixture and a delayed command response:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/screen-probes.mjs
```

Relevant literal output:

```jsonl
{"case":"in-flight real form","kind":"save","fieldEnabled":true}
{"case":"reverted while saving","value":"50"}
{"case":"after receipt and DR1","value":"55","edited":55,"stored":55}
```

All instances found: the common `apply()` replacement affects numeric settings, `daily_at`, keyword key/query/subject values and whole keyword-list changes whenever the resulting edited document equals the pre-command document. Both receipt statuses share this path; a newer timer/focus DR1 can also trigger it while the command remains in flight. The committed checker verifies R7 only during the receipt event (lines 145–147), when no value is replaced, and has no post-command-edit oracle for the following `loaded` event. Its focused six-event budget includes both edits, save, accepted and loaded, yet reports no violation. Existing E75 tests use a third value (50 → 9 → 10), so they miss reversion to 50.

## S16-R2-L1-2 — Editing another keyword field hides the warning for an untouched multiline subject

- Class: `spec-intent` (catalog C1/C6).
- Severity: **MINOR** — a required warning disappears on a rare admitted subject value.
- Location: `src/smi_review/static/client/discovery.mjs:307`; coarse touch tracking at `src/smi_review/static/client/schedule-form.mjs:216` and the add/remove keyword handlers.
- Expected: contract AC11 Field round trip and E97 require a stored subject containing U+000A to show `discovery.form.subjectLineBreak`; that subject changes only when its own field is edited. Changing only its query must preserve the subject and its explanatory warning.
- Actual: every keyword edit records the single touched name `keywords`. The renderer suppresses **all rows'** subject-line-break warnings as soon as that name is present. Adding another row hides the existing warning immediately; changing only the query hides it on the next successful shared revalidation, although the original subject still contains its embedded newline.
- Real input: `subject_ids: ["a\nb"]` is admitted by the documented owner `configure` and DC1 rules, and E97 explicitly requires this case. The probe changes only the query or adds a separate row through the real screen.
- Decided-list relationship: no decided finding covers this warning/touch-tracking defect.

Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/screen-probes.mjs
```

Relevant literal output:

```jsonl
{"case":"initial stored newline","note":true}
{"case":"add another row","note":false,"originalSubject":["a\nb"]}
{"case":"edit only query then shared revalidation","note":false,"originalSubject":["a\nb"],"query":"changed query"}
```

All instances found: editing any row's key, query or subject field, adding a keyword, and removing a keyword set the global `keywords` touch value. On the next form rebuild, the condition at line 307 suppresses warnings for every remaining row, including untouched subject fields of other rows. A scalar-settings edit alone does not trigger this condition.

## Other focused verification

Read the objective, all ACs, E01–E114/P01–P31, constraints, decided points, accepted C1–C7, neutral summaries, staged check record/full-run log and contract-gap input. Traced the current-document read/refusal predicate through DC1, both DC2 directions, DC3, runtime tick, authority views and allowance fallback; traced owner/adapter read shapes and the display/activation/freshness wiring. No DB command or full suite/check rerun was performed.

Ran the existing focused reducer regressions:

```sh
node --test --test-name-pattern='R1, R6, R9|S16-R1-C1: (keepMine|loadCurrent|reload|checkSaved),|E75|E74|R8:|R9:' tests/client/schedule-form.test.mjs
```

Literal result summary:

```text
ℹ tests 21
ℹ suites 0
ℹ pass 21
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```
