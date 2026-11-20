# S19 round 3 — Validator vote (blind third vote)

Head `e1935e9437bc362dbfbf5a1ac4462387772e6b54` (detached; code head f36f192). Baseline b1f744d. Scope: `git diff bf8894b HEAD` (store.py, docs/monitoring.md:233, tests/test_s19_r2_fixes.py) and the accepted classes over `git diff b1f744d HEAD`.
Inputs read: request, candidates.md, S19-contract.md (92 rows), S19-constraints.md (32), r1/r2 accepted, r3 summary, check record, full-suite log (3337 passed), REVIEW.md, edge-case-catalog.md, voter.md. No vote, hunt or probe file of the review was opened.
Probes (mine): `OUT/probe/test_v_probe.py` and `OUT/probe/mutant_plugin.py`, run only through `dbtest_lock.sh --managed validator` as `env PYTHONPATH=tests uv run --locked pytest -p no:cacheprovider -p conftest -q -s <probe>`. I did not rerun the full suite. The check record and the log agree with what I saw.

---

## C1 — deep nesting in stored JSON makes `read_window` raise `RecursionError`
**Vote: REAL — MINOR** (own_repro=true). PRE-EXISTING: yes. This vote covers the `acquisition.elapsed_seconds` instance only.

Evidence (real PostgreSQL, `jsonb_set(<col>, '{<path>}', (repeat('[',N)||'1'||repeat(']',N))::text::jsonb)`, then `recent.read_window(id, READER)`):
```
C1 acquisition.elapsed_seconds DEPTH 5000 read ok bound=None class=incomplete
C1 acquisition.elapsed_seconds DEPTH 10000 READ RAISES RecursionError (limit 1000)
C1 acquisition.elapsed_seconds DEPTH 15000 READ RAISES RecursionError (limit 1000)
C1 acquisition.elapsed_seconds DEPTH 19000 db rejects StatementTooComplex
C1 coverage.withdrawn_records DEPTH 5000 read ok bound=0.25 class=incomplete
C1 coverage.withdrawn_records DEPTH 10000 READ RAISES RecursionError (limit 1000)
C1 coverage.withdrawn_records DEPTH 15000 READ RAISES RecursionError (limit 1000)
C1 coverage.withdrawn_records DEPTH 19000 db rejects StatementTooComplex
```
PostgreSQL stores the value, so the stored value can be reached. It can be reached the same way as the accepted S19-R2-C1 oversized integer: only by a direct database write, because no write path produces it.

**What makes it binding (requested statement):**
- The `elapsed_seconds` instance falls under the binding correction instruction of **S19-R1-C1**: "`read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds`". That instruction was extended to the decode boundary by **S19-R2-C1**. It also matches **constraint 4** ("`null` means unrecorded") and **row R16** (out-of-range stored `elapsed_seconds` gives `retrieval_bound_seconds: null` and class `incomplete`). It is in catalog class 1 (deep nesting) and in the REVIEW.md item "Parsers … crash … (nesting …)".
- No contract row names a nested *stored* value. R14 covers a nested `method_version` argument only.
- The instances in `coverage`, in other `acquisition` keys and in revision `configuration` are **only hardening beyond the contract**. No row or constraint requires them, and S19-R2-C1 put other stored values out of scope for this correction. They are NON-BINDING.

CORRECTION INSTRUCTION (if accepted):
- Behaviour: `read_window` and `read_window_in_transaction` return without an exception when the stored `acquisition.elapsed_seconds` is a JSON value nested deeper than the decoder accepts. That value gives `retrieval_bound_seconds: null`. `metrics_retrieved_at` and `collection_saturated` keep their normal projection from the other stored keys. `live_page_sample(window) == 'incomplete'`. Every value that decodes today gives exactly the same read result as before, including the raw `acquisition` value.
- The raw representation of the too-deep value in `window['acquisition']['elapsed_seconds']` is not fixed by any row or constraint. NON-BINDING suggestion: `None`, or the stored JSON text, as with the oversized digits. Do not let it change the projection.
- Regression test first, in a NEW file, for example `tests/test_s19_r3_fixes.py`. Do not edit an existing test file (constraints 14, 31).
  - Main test: `test_r3_c1_deeply_nested_elapsed_seconds_reads_as_unrecorded`. Build the window with `live_store` + `save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))`. Tamper it with SQL `jsonb_set(acquisition,'{elapsed_seconds}',(repeat('[',10000)||'1'||repeat(']',10000))::text::jsonb)`. Expected:
    - `read_window` returns.
    - `retrieval_bound_seconds is None`.
    - `metrics_retrieved_at is not None`.
    - `collection_saturated is False`.
    - The class is `incomplete`.
    - The same results come through `read_window_in_transaction`.
    - The caller's connection still decodes `'{"n": 12}'::jsonb` as `{'n': 12}`.
  - Control: depth 5000 reads exactly as before (a nested `list`, `retrieval_bound_seconds is None`, class `incomplete`).
  - The main test must fail at e1935e9 with `RecursionError`.
- Scope: the JSON decode boundary of the recent owner's one window query only. Do not change `sample.py` beyond what is necessary. Make no schema or DDL change, no write-path change and no `route.instant` or route parsing change (constraint 30). Do not change the shared `Database`. Change no adapter of the caller-supplied connection beyond the one cursor. Do not edit an existing test file.
- NON-BINDING: the same failure in `coverage` or `configuration` and in the readers of constraint 30 is out of scope. Report it and do not fix it.

## C2 — no test control for a negative integer of exactly 4300 digits
**Vote: NOT REAL** (proof gap beyond the contract; hardening idea only). Severity: none (it would be MINOR if accepted). own_repro=true.

Evidence:
```
C2 mutant=False TYPE int exact=True bound=None class=incomplete
C2 mutant=True TYPE str exact=False bound=None class=incomplete
tests/test_s19_r2_fixes.py under the sign-counting mutant (autouse plugin): 10 passed
```
- The behaviour at the head is correct: `-` + 4300 nines decodes as an exact `int`.
- The test gap is real as a fact: a loader that counts the sign passes all 10 tests.
- **What makes it binding (requested statement):** no row and no constraint requires this proof. The S19-R2-C1 instruction names the required controls: `repeat('9',4300)` gives `None` and class `incomplete`, and `20` gives `20`. Both are in the file at lines 41-50. Its sentence "every integer of 4300 digits or fewer gives exactly the same read result" is a behaviour requirement, and the code meets it. Constraints 14, 27 and 31 rule on how tests are added, not on this case.
- The REVIEW.md class "tests that pass because they assert the implementation's own reading" does not apply: the existing assertions follow the spec. They are incomplete, not wrong.

CORRECTION INSTRUCTION (if accepted anyway, NON-BINDING hardening):
- Add NEW test `test_r3_c2_signed_integer_of_4300_digits_reads_exactly_as_before` in a new file. Input: tamper `('-'||repeat('9',4300))`. Expected:
  - `type(window['acquisition']['elapsed_seconds']) is int`.
  - The value equals `-int('9'*4300)`.
  - `retrieval_bound_seconds is None`.
  - `live_page_sample(window) == 'incomplete'`.
- Tests only. Make no `src/` change. The test must pass at the head. If it fails, return QUESTION.

## C3 — docs/monitoring.md:237 "A complete empty detection window can be a scoped zero …"
**Vote: NOT REAL.** own_repro=false (I read the text; I rely on the hunter's probe output for the live-page `no_change`).

The sentence gives the conditions a *complete* empty detection window needs to become a scoped zero: complete, currently permitted support and an adequate baseline. It does not say that a non-complete window can never be a scoped zero.
- Under the live-page version, the hunter's probe shows an empty `complete_sample` window with an adequate baseline that gives `no_change`. That result agrees with the sentence.
- Line 231, corrected in round 1, already tells the reader that partial live collection can be assessable.
- Neither version gets a false rule from this sentence.

CORRECTION INSTRUCTION (if accepted): in `docs/monitoring.md` line 237 only, scope the "complete empty detection window" sentence to `distinct-post-volume-v1`, or add one ASD-STE100 sentence: under the live-page version an empty `complete_sample` live window can be a scoped zero with the same support and baseline conditions. Keep the headings. Make no freshness or earliest-time claim (constraint 26). No test is needed (constraint 28).

## C4 — docs/monitoring.md:288 "A valid result below the threshold is `no_signal`."
**Vote: NOT REAL.** own_repro=true (by reading).

Lines 259-288 describe the method that line 259 names, `bounded-quality-controversy-v1`. The live-page version is introduced only after that, at line 290, as a delta. Line 297 states the exception for that delta: "The method never records `no_signal` for a saturated window." The volume sentence corrected in round 1 was different: it was at line 237, after the live-page text, in a list shared by both versions. That is the reason round-1 C2 named line 288 as scoped by its surrounding text.

One small wording issue is out of scope: line 292 says the live-page version "replaces only the complete-collection check", while line 297 also changes the non-crossing outcome. This is a non-binding note and not a finding of this candidate.

CORRECTION INSTRUCTION (if accepted): line 288 only. Add "Under `bounded-quality-controversy-live-page-v1`, a saturated window never gives `no_signal` (see below)", or scope the sentence to v1. ASD-STE100 style. No test is needed (constraint 28).

## C5 — docs/monitoring.md:269 "If a window is larger, empty, incomplete … no-call limitation."
**Vote: NOT REAL.** own_repro=true (by reading; `semantic/method.py` `eligible`).

This sentence is also in the v1 description (lines 259-288). Lines 292-295 state the live-page replacement explicitly: "It replaces only the complete-collection check …". A `complete_sample` live window is eligible, and an `incomplete` live window is a no-call `collection_incomplete` assessment. The word "incomplete" at line 269 also matches the live-page rule (class `incomplete` gives no call). The structure scopes the sentence, as round-1 C2 found.

CORRECTION INSTRUCTION (if accepted): line 269 only. Scope "incomplete" to `bounded-quality-controversy-v1` collection, or add one sentence that points to the `live_page_sample` rule below. ASD-STE100 style. No test is needed.

## C6 — docs/monitoring.md:195, 200, 342 describe v1-only values
**Vote: NOT REAL.** own_repro=true (by reading; `alerts/store.py:18`, `semantic/store.py:24,220-221`).

- Lines 195 and 200 are in the record list that line 193 introduces: "the method `distinct_native_post_volume` / `distinct-post-volume-v1`". The text before line 214 scopes them, as round-1 C2 found.
- Line 342 says that the fixed messages "state a provisional possible controversy or an unavailable derived finding". The live-page saturated message is the same fixed provisional text plus a fixed suffix, so the sentence stays true for both versions. The sentence states no "synthetic" claim.

CORRECTION INSTRUCTION (if accepted): lines 195 and 200 only. Name `distinct-post-volume-v1` for "synthetic" or point to the live-page uncertainty text at line 224. Make no change to line 342. ASD-STE100 style. No test is needed.

---

Counts: REAL 1 (C1, MINOR), NOT REAL 5 (C2-C6), PRODUCT DECISION 0.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":false}
{"candidate":"C4","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
```
