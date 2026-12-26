# S23 round 1 corrections: Validator check

Step 0: `pwd` = /Users/makinarocks/smi-h2/sources/validator/0e7aaa1f6f27416983ee0ff81c72e4d8/tree; HEAD = 85040188973e17faaf6591f65c656cf8f9005260 (equals the pin); branch = none (detached HEAD).

Counts: BLOCKER 0, MAJOR 0, MINOR 2 (both on synthetic input).

## Findings

### S23-R1C-V-1 (MINOR, synthetic, NEW in the C2 fix): an unreadable method field hides `assessment_input_changed`
- Class: composition-order. One fault hides a limitation of a separate fault.
- Location: `src/smi_monitoring/engagement/store.py:248`. `_fixed_fields_readable(...)` is a condition of the whole evaluation branch, so the digest comparison at lines 252-253 does not run.
- Expected: AC6 (G20): "When support is available and the computed input digest differs from the stored digest, the read adds `assessment_input_changed`". `name`, `significance` and `uncertainty` are not inputs of the evaluation, so the digest can still be computed. AC6 asks only for the marker in its own key and a null comparison for the unreadable field. The C2 check of this ticket says that the limitations stay readable.
- Actual: the read is `available`, comparison null, limitations `[]`. Before the C2 fix the same input gave `["assessment_input_changed"]`.
- Reproduction (MR8; fixture F, MC7, then SQL sets the like count of post 104 to 21 and one method field to `false`): `scratch/tests/test_v_probe.py::test_p1_method_damage_and_changed_input`, output in `drive2.txt`. Order of the lists: control before the method damage, then after it.
  - HEAD: `p1.name [["assessment_input_changed"], [], "available", true]`; the same for `significance` and `uncertainty` (3 failed).
  - Copy with only the C2 src fix reverted: `p1.name [["assessment_input_changed"], ["assessment_input_changed"], "available", true]`; the same for the other two (3 passed).
- Instances: the one `_read` branch, for the three fields; it supplies MR8, MR7, `newest_for_windows`, `read_alert` and the duplicate answers.
- Limit: the input needs a damaged stored method field, which no producer writes.
- Correction instruction: evaluate whenever the definition is readable, keep the computed limitations, and set only `comparison` to null when a fixed method field is unreadable; first commit a failing test with both faults (each of the three fields, expected limitations `["assessment_input_changed"]`, comparison null).

### S23-R1C-V-2 (MINOR, synthetic, NEW doc text): the C2 docs sentence says more than the code does
- Class: doc drift. Location: `docs/monitoring.md:437`: "When the stored method document, its definition, or its `name`, `significance` or `uncertainty` is not the value that the owner writes, the comparison is also null."
- Actual: this is true for the three fixed fields. It is not true for the document as a whole: the owner withholds the comparison only when the document or the definition cannot be read or is refused. A stored document with an additional key (`method || '{"extra":1}'`) is not the value that the owner writes, and the comparison stays.
- Reproduction: `test_p3_extra_key_in_method`, output `PROBE p3 true` (`comparison is not None`). The code agrees with AC6 ("cannot be read, or ... refuses"); only the sentence is wrong.
- Correction instruction: write "When the stored method document or its definition cannot be read, or its `name`, `significance` or `uncertainty` is not the value that the owner writes, the comparison is also null."; change no code.

## Result for each correction

- C1: reached. Both triggers, both windows and both versions list `metric_value_missing`. MR8, MR7 and the history point agree (`p6`); no alert or notification exists for the withheld pair. The sample-minimum guard holds. A short sample with a missing value lists both codes, sorted.
- C2: reached for the comparison on every read: read, saved request, saved pair, newest, `read_alert` and notification (`p2`); outcome and support stay. The history point keeps its own value and `available` state, as AC10 says. Side effect: V-1.
- C3: reached. `-infinity` as the alert time together with `infinity` as `recorded_at` gives `/inbox` 200; a simulated `OperationalError` gives 503 (`p4`). By reading, no other query of the owner decodes a stored time without the marked cursor.
- C4: reached with one window on each page and three pairs: deadline during `assess` gives attempted 1, waiting 2; deadline during the page reads gives attempted 0, waiting 3; a failed item at the boundary gives failed 1, waiting 2; later ticks advance (`p5`). When a failed item and waiting pairs are together and nothing was attempted, the state is `waiting`: this is the installed S09 precedence, not a change. `_volume` is unchanged in the diff.
- D11: reached. The ratio reader takes 0 to 2×10^15 and null; `value` and `median_age_seconds` keep 10^15; the real-producer case passes. The contract edits (AC9, AC10, AC11, E125 b/c, E127) agree with the code and with the client young-age rule (`monitoring-history-view.mjs:22`).
- Existing tests: the correction diff changes only two import lines in existing tests; all other test lines are additions.

## The new tests can fail

Each fix was reverted alone in a copy under `scratch/mut/` (`drive2.txt`, `drive3.txt`):

| Reverted | Result of its test |
|---|---|
| C1 | 8 failed of 8 |
| C2 | 18 failed of 18 |
| C3 | 4 failed of 4 |
| C4 | page-boundary case failed; the one-page control passed, as intended |
| D11 | 1 failed of 1 |

Six smaller mutants also fail a test: C1 for the unknown time only, C1 for the lost body only, C2 without `uncertainty`, C4 that assesses after the deadline, the `value` bound at 2×10^15, and no sample-minimum guard (caught by the installed `test_e149_g30`, `drive4.txt`).

## Checks run

- The four changed S23 test files at HEAD in the tree: 233 passed.
- S23 method, storage, limits and configuration files with `test_runtime_tick.py` and `test_runtime_monitoring.py`, on the scratch copy of HEAD: 332 passed.
- ruff and mypy on the changed source, and `tools/check_docs.py`: passed.
- Not run: the full suite (ticket rule), the client Node tests, and the other runtime test files. No check record for this head is in my tree. No provider call was made.
- One first run of the scratch driver failed at collection because the copy had no `examples/` files. I added them and ran all of it again; that run is not evidence (`drive1.txt`).
