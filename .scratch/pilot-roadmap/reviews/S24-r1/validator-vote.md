# S24 round 1: validator vote (blind third vote)

- Tree: `/Users/makinarocks/smi-h2/sources/validator/5b024d8097164a0cb542a0b0c8d26ca3/tree`, HEAD `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a` (detached; equal to the pinned SHA).
- Own database probes, through the managed validator wrapper: `validator-probe.py` (run `validator-20261228054406-29198`, 34 passed; the probe prints values and asserts nothing about them) and `validator-probe-fix.py` (run `validator-20261228054618-31110`, 6 passed). An earlier run of the second probe, `validator-20261228054601-30632`, had one failure: a quoting error in my probe, not a product result.
- `validator-probe-fix.py` runs patched copies of two methods in memory. It shows that the corrections named for C1 and C3 are feasible. No product file changed.
- The full suite was not rerun, as the ticket says.

| Candidate | Vote | Severity | Input |
| --- | --- | --- | --- |
| C1 | REAL | MINOR | synthetic |
| C2 | NOT REAL | none | synthetic |
| C3 | REAL | MINOR | synthetic |
| C4 | REAL | MINOR | real (tracked document) |
| C5 | REAL | MINOR | real (tracked document) |

Root causes: C1 and C3 are separate. C4 and C5 are one class (a present-tense sentence from before S24 that S24 made false). See "Class instruction for C4 and C5".

---

## C1 — REAL, MINOR

**Severity.** AC8 fails: "a missing input, an ID that occurs two times or a group with two codes or languages gives the marker for the list, `coding` null and `comparison.state` `withheld` for a pair". The input is only synthetic (SQL damage of a stored list), so MINOR is the maximum.

**Evidence.** Three real pairs assessed through MC8, each `succeeded` and `not_assessable`, one for each result limitation. I then changed `judgments` with SQL and read MR8 and MR10:

```text
language   intact   usable true   state not_assessable
language   missing | twice | badcode | object   usable false  coding null  state not_assessable  point_comparison not_assessable
minimum    missing | twice | badcode | object   usable false  coding null  state not_assessable  point_comparison not_assessable
unresolved missing | twice | badcode | object   usable false  coding null  state not_assessable  point_comparison not_assessable
```

All 12 damaged cases differ from AC8. `_comparison` (`src/smi_monitoring/semantic/shift/store.py:492`) returns on the stored outcome before it looks at the damage.

**The other reading.** AC7 says `not_assessable` (outcome `not_assessable`) and `withheld` (every other pair). That is the general rule. AC8 is the specific rule for damage and has no exception for an outcome. S24-G30 binds with the same words: "a failing list gives the marker with `coding` null and `withheld`". `docs/monitoring.md:560` also says it with no exception: "A stored judgment list that does not fit its inputs gives the unreadable marker, no coding and a withheld comparison."

**CORRECTION INSTRUCTION**
- Behaviour: for a pair (a baseline ID exists), when the read gives the unreadable marker for the judgment list or for one item, `comparison.state` is `withheld`, with `change_points` and `direction` null, for every stored outcome. The stored `outcome` stays in its key. Nothing is purged. The MR10 point comparison follows through `_point_comparison` (`withheld`, outcome null).
- Failing test first: `tests/test_s24_reads.py::test_e143_damaged_judgments_of_a_not_assessable_pair_are_withheld`. Input: fixture G with `w_languages=['ko'] * 8 + ['en'] * 2` (`language_mix_incomparable`), a `coded_sample_below_minimum` pair and a `coding_unresolved_limit_exceeded` pair. For each, store 19 of the 20 items (or all items but one for a shorter list), one ID two times, one item with code `angry`, and `{}`. Expected: `usable` false, both `coding` null, `comparison.state` `withheld`, `support_purged` false, `outcome` `not_assessable`; `points(...)[w]['comparison']['state']` is `withheld`.
- Controls in the same test: the intact pair stays `not_assessable`; a pair with no baseline stays `not_assessed`.
- Scope limits: only `src/smi_monitoring/semantic/shift/store.py`. Do not change a `not_assessable` pair that has no judgment damage: intact, stopped by AC4 before the call, or purged after a loss. AC7 governs those, and AC8 asks for `withheld` only for judgment damage. Do not change the validator, the stored rows or the outcome.
- Non-binding: `_read` already has the local value `intact`. Passing `row['outcome'] if intact else None` to `_comparison` gives the expected result in my probe (intact `not_assessable`; missing and bad code `withheld`; withdrawn stays `not_assessable`).

---

## C2 — NOT REAL

**The behaviour reproduces, but the contract asks for it.** Fixture G saved under V1 and definition D, then one method field damaged with SQL (`name` removed, `prompt_digest` 7, one extra key, `input_limit` "20"):

```text
owner same version and definition:  usable false  point assessment_not_usable   (4 of 4 damages)
owner LIVE_PAGE (other version):    usable false  point not_assessed            (4 of 4)
owner minimum_change_points 38:     usable false  point not_assessed            (4 of 4)
no damage, other version or definition:           point not_assessed            (2 of 2)
```

**Requirement text that refutes the claim.**
- AC12: "An intact but different version or definition is no candidate." In each reported case the version value and the pinned definition are intact, and one of them is different. The sentence speaks of the version or definition being intact, not of the whole document.
- S24-G28 makes an exception only for "a damaged pinned definition", and adds: "an intact but different definition still gives `not_assessed`". S24-G27: "The history filter matches both the definition and the method version." Both bind.
- The argument that a direct read says unusable while the point says `not_assessed` is not a contradiction in this contract. E65 requires exactly that for version `v9`: `usable` false in MR8 and `not_assessed` in MR10.
- The damage hides nothing: the same row with no damage also gives `not_assessed`, because it belongs to another method version or definition. When the row does belong to the owner, the damage shows as `assessment_not_usable`.

**The best argument for the candidate.** AC12 also lists "a method document ... that cannot be read" as a candidate, and `_read` treats a document with a damaged field as unreadable for `usable`. I read that clause as a document whose identity cannot be decided (E64 and E141 use `true`, `{}` and a text number). The explicit exclusion sentence and G27/G28 decide the case where the identity is readable.

**CORRECTION INSTRUCTION (only if the tally accepts C2)**
- Behaviour: a finished assessment whose `method.version` is in `METHOD_VERSIONS`, whose definition is readable, and whose document differs from `method_document(definition, version)` is a candidate and gives `assessment_not_usable`.
- Failing test first: `tests/test_s24_reads.py::test_e141_a_damaged_method_field_of_another_version_or_definition`. Input: fixture G saved under V1/D, `method` without `name`; read `points` with a LIVE_PAGE owner and with `SemanticShiftDefinition(5, 25, 38, 10)`. Expected: value null, reason `assessment_not_usable`.
- Scope limits: only `_candidate` in `shift/store.py`. Keep `not_assessed` for an intact different version or definition (E84, E140, E141 case 4) and for `v9` (E65). An older usable candidate must still win over the damaged one.
- The coordinator should first record this as a clarification of S24-G27/G28, because it narrows their text.

---

## C3 — REAL, MINOR

**Severity.** AC8 fails: "A typed column (UUID list, text, time) with a value that cannot be read gives the marker or null in its key. No such value gives a 503." The input is only synthetic, because the column is `NOT NULL` and the producer always writes it. MINOR is the maximum.

**Evidence.** Two assessments (a pair and a snapshot); NULL in `recorded_at` of one of them after `DROP NOT NULL`, which is the E142 method:

```text
now        mr7 200  mr7+topic 200  mr8 200  ir1 200  mr10 62.5  walk with limit 1: 2 rows, 2 distinct
NULL       mr7 503 unavailable  mr7+topic 503 unavailable  mr8 200  ir1 200  mr10 62.5  inbox 1 entry
infinity   mr7 200  mr7+topic 200  walk 2 rows, 2 distinct
-infinity  mr7 200  mr7+topic 200  walk 2 rows, 2 distinct
```

One damaged row removes the whole list, including the undamaged row. MR8 of that row gives the unreadable marker in `recorded_at`. E142 lists NULL only for three other columns, but AC8 states the rule for every typed column, and E142 treats a NULL in a `NOT NULL` column as such damage.

**Pre-existing class.** The same position expression is in `alerts/store.py:390`, `engagement/store.py:357`, `semantic/store.py:301`, `context/store.py:232` and `promotion/store.py:139` (read, not reproduced by me). My vote covers only the new shift instance, `shift/store.py:609`.

**CORRECTION INSTRUCTION**
- Behaviour: MR7 with `method=semantic_shift`, with and without `topic`, gives 200 when `recorded_at` of one or more rows is NULL. The damaged row has the unreadable marker in `recorded_at` and keeps its other fields. Following the cursors gives each row exactly once, then a null cursor. `assessment_count` still counts each row.
- Failing test first: `tests/test_s24_app.py::test_e142_mr7_lists_a_row_with_a_null_recorded_at`. Input: three assessments (`mc8(app, w, b)`, `mc8(app, w, None)`, `mc8(app, b, None)`), `DROP NOT NULL` on `recorded_at`, then NULL in one, two and three rows; read MR7 whole, with `topic=cushion`, and with `limit=1` through each cursor. Expected: only 200; 3 rows and 3 distinct IDs in each walk; the marker in each damaged row.
- Scope limits: `page()` of `src/smi_monitoring/semantic/shift/store.py` only. The selected position, the cursor comparison and the `ORDER BY` must use the same non-null key; a fallback in the selected column alone stops the 503 but loses rows, because a NULL row sorts first and never matches the cursor comparison. The fallback must match `_POSITION` of `src/smi_review/monitoring_reads.py` (`-?[0-9]{1,20}|-?Infinity`). Do not change the schema constraint, the shared MR7 code or the older owners in this ticket.
- Non-binding: `COALESCE(trunc(extract(epoch FROM a.recorded_at)*1000000),'-Infinity'::numeric)` in all three places works in my probe: 200 on each page, and 3 distinct rows for one, two and three NULL rows. The coordinator can log the older owners as a separate known issue.

---

## C4 — REAL, MINOR

**Severity.** Document drift that misstates behaviour. AC16 requires of the AGENTS.md of `smi_monitoring/history` "The interface and the invariants of this contract", and AC12 says that `ReviewApp` registers `coded_negative_share` when a definition is configured. The input is real: a tracked guidance file.

**Evidence.**

```text
src/smi_monitoring/history/AGENTS.md:15  "`coded_negative_share` has no method."      base count 1, head count 1
src/smi_monitoring/history/AGENTS.md:17  "S24 adds the registered series `coded_negative_share`: ..."
src/smi_review/app.py:122                self.history.register('coded_negative_share', shift.PRODUCT_METHOD_VERSION, ...)
```

The sentence was true at the base. At the head it has no condition, and the next paragraph contradicts it. The sentence in `implementation-roadmap/traceability.md:11` ("stays declared with no method") is not an instance: it is in a dated S23 note marked "planning snapshot", and AC16 names an S24 note beside the older notes.

**CORRECTION INSTRUCTION**: see the class instruction below.

---

## C5 — REAL, MINOR (the correction meets a binding decision)

**Severity.** Document drift that misstates behaviour. AC11 says "IR1, IR2 and IC1 accept the wire method `semantic_shift`", and the repository rule in `CLAUDE.md` says to update "the corresponding architecture description, ERD or durable ADR in the same change". The input is real: a tracked, accepted ADR.

**Evidence.**

```text
base  src/smi_review/investigation_reads.py:56  METHODS = {'volume': 'quantitative', 'controversy': 'semantic'}
head  src/smi_review/investigation_reads.py:56  METHODS = {'volume': ..., 'controversy': ..., 'semantic_shift': 'semantic_shift'}
docs/adr/0021-pinned-local-alert-context.md:5   "composes one of the two retained alert methods"   base 1, head 1
```

The context guidance and `docs/monitoring.md:606` send readers to this ADR.

**Instances that the candidate does not list.** Same false count, true at the base, unchanged at the head:
- `src/smi_review/AGENTS.md:64`: "M2 keeps two methods."
- `src/smi_review/static/client/AGENTS.md:35`: "It has no investigation link, because M2 keeps two methods."
- `src/smi_review/static/client/monitoring.mjs:401`, a comment: "there is no investigation link (M2 has two methods)".

`docs/architecture.md:185` is correct: it says "at S23", and line 187 says that M2 has three methods.

**Binding decision that limits the correction.** S24-D6 says "the other four pinned files stay in the strict pin". ADR 0021 is one of them: `tests/test_s22_docs.py:274-276` requires no difference from the S22 base. AC16 also does not list ADR 0021. D6 decides which files may change; it does not say that the sentence is still true, so the drift is real. But an edit of ADR 0021 needs a new decision.

---

## Class instruction for C4 and C5

Covers C4, C5 and the three extra instances. Layers: package guidance, client guidance, client comment, ADR.

- Behaviour: no current document or comment says, without a date or a condition, that `coded_negative_share` has no method or that M2 has two alert methods.
  1. `src/smi_monitoring/history/AGENTS.md:15`: remove the sentence "`coded_negative_share` has no method.". Keep the phrase "The installed registered series is `matched_age_likes` (S23)", because `tests/test_s23_engagement_docs.py` requires it. Line 17 already states the installed and unconfigured cases.
  2. `src/smi_review/AGENTS.md:64`, `src/smi_review/static/client/AGENTS.md:35` and `src/smi_review/static/client/monitoring.mjs:401`: state the lasting reason, that M2 has no engagement method, in place of the count.
  3. ADR 0021, inside the present decisions: leave the file unchanged and state the extension in `docs/adr/0029-jointly-coded-semantic-shift.md` (new in S24, not pinned): it extends ADR 0021, and an alert investigation now composes one of three retained methods (volume, controversy, semantic shift).
  4. ADR 0021, alternative: correct its line 5 directly. This needs a coordinator decision that changes S24-D6 for this file, and a new existing-test entry in the form of T21 (the file equals the S22 base after the one named change). It is the more complete correction, because a reader who opens only ADR 0021 then sees the true count. The implementor must not do it without that decision.
- Failing test first: `tests/test_s24_docs.py::test_e106_no_current_text_counts_two_m2_methods_or_denies_the_shift_series`. Input: the four files of items 1 and 2, and ADR 0029. Expected: no match for "`coded_negative_share` has no method", "M2 keeps two methods" or "M2 has two methods" in the four files; ADR 0029 links `0021-pinned-local-alert-context.md` and names the three methods. With item 4, also: ADR 0021 has no "two retained alert methods".
- Scope limits: text only, no behaviour change. Keep each phrase that the S20 to S23 document tests require. Do not edit the dated S23 notes in `docs/architecture.md:185` and `implementation-roadmap/traceability.md:11`. The three AGENTS.md files are in the seven pairs that S24-Q0 allows.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"NOT REAL","severity":null,"own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
