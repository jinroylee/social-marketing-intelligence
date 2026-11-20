# S19 review round 3 — merged candidates (no votes in this file)

Head e1935e9437bc362dbfbf5a1ac4462387772e6b54. Baseline b1f744d. Hunt files: hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md (same directory). Six candidates, all proposed MINOR. No duplicates across lenses (each lens raised different items; L2, L3 and L4 explicitly did not raise the L1 lines 195/200/269/288 because they read round-1 C2 as "scoped by surrounding text"; L1 raised them under the round-3 scope paragraph (b), "the whole of" the two sections).

Context the voters must weigh: the accepted round-1 C2 text says "The other listed instances (lines 195, 200, 269, 288 and the AGENTS.md sentence) are scoped by their surrounding text and are NOT part of this finding." That was a narrowing of that finding, not a decision on the class. Round 3 scope (b) widens the hunt to the whole of both sections. C1-C6 of round 1 and the round-2 C2 line 232 decision are the decided items; none of the candidates below is on the decided list.

PRE-EXISTING note for the docs candidates (C3-C5, C6): the sentence wording is present at b1f744d (shifted line numbers listed), but the live-page text that makes the unscoped sentence wrong was added by S19, so the contradiction itself is not present at b1f744d. They are tagged PRE-EXISTING: no (wording only at baseline).

---

## C1 — deep-nesting stored value makes `read_window` raise `RecursionError`
- Lens: L2 (S19-R3-L2-1)
- Proposed severity: MINOR
- Location: `src/smi_monitoring/recent/store.py:28-35` (`_window_json_loads`, used by the window query at store.py:354-358); at baseline the same decode is `connection.execute(...)` at store.py:334 (`git show b1f744d:src/smi_monitoring/recent/store.py`).
- Expected: S19-R1-C1 instruction ("`read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds` or `retrieved_at`"); contract R16 and constraint 4 (a stored value that is not a valid receipt value reads as `null`, class `incomplete`); edge-case catalog class "deep nesting". The round-2 loader only tolerates oversized integers.
- Actual: a stored `acquisition.elapsed_seconds` (or another value in `coverage`, `acquisition` or revision `configuration`) that is a JSONB array nested about 10000 deep makes `json.loads` raise `RecursionError`; depth 5000 reads fine; PostgreSQL itself rejects 20000 and above (`StatementTooComplex`).
- Reproduction (verbatim from hunt-L2): real PostgreSQL via the managed wrapper; probe file `/Users/makinarocks/smi-h2/outputs/review/efd374ce5f42412594a7e934e728bc5e/dispatches/S19-r3-review/hunt-L2-probe.py`, test `test_deep`. SQL: `UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{elapsed_seconds}',(repeat('[',N)||'1'||repeat(']',N))::jsonb) WHERE id=...`, then `recent.read_window(id, READER)`. Output:
  ```
  DEPTH 200 read ok None
  DEPTH 900 read ok None
  DEPTH 1100 read ok None
  DEPTH 5000 read ok None
  DEPTH 10000 READ RAISES RecursionError
  DEPTH 20000 db rejects StatementTooComplex
  ```
- PRE-EXISTING: yes (the same decode raises at baseline; at baseline every oversized value also raised).
- Instances: the decode of the one window row (`coverage`, `acquisition`, `configuration` share the loader). The same failure in the other readers of constraint 30 is KNOWN and not part of this candidate.

## C2 — test proof gap: no control for a negative integer of exactly 4300 digits
- Lens: L4 (S19-R3-L4-1)
- Proposed severity: MINOR
- Location: `tests/test_s19_r2_fixes.py:41-50` (`test_r2_c1_integers_within_the_digit_limit_read_exactly_as_before`).
- Expected: S19-R2-C1 instruction "Every integer of 4300 digits or fewer gives exactly the same read result as before, including the raw `acquisition` value"; the interpreter accepts `int('-' + '9'*4300)` (the limit counts digits, not the sign), so it is in the in-limit class.
- Actual: the raw `acquisition['elapsed_seconds']` type and value is checked only for `repeat('9',4300)`; the negative control is `'-1'`; the oversized negative case checks only the projection. A loader that counts the sign in the length passes all 10 tests.
- Reproduction: mutant `store._int_or_digits = lambda s: s if len(s) > 4300 else int(s)` applied by an autouse monkeypatch in a scratch file; probe reads `saved(stack, tmp_path, "('-'||repeat('9',4300))")` then `read_window(...)['acquisition']['elapsed_seconds']` type. Without the mutant `TYPE int`, `21 passed`; with the mutant `TYPE str`, `21 passed` (all 10 tests in the file pass on the wrong loader). Scratch files in the hunter's scratchpad: `mut.py`, `neg_probe.py`.
- PRE-EXISTING: no (new test file; the loader is new).
- Instances: the missing signed 4300-digit control only. L3 also noted, not as a finding, that only `elapsed_seconds` is exercised.

## C3 — docs/monitoring.md:237 "A complete empty detection window can be a scoped zero ..." is unscoped v1 wording
- Lens: L3 (S19-R3-L3-1)
- Proposed severity: MINOR
- Location: `docs/monitoring.md:237` (baseline line 206), §Configured quantitative volume assessments; same paragraph as the `no_change` sentence scoped in round 1.
- Expected: round-1 C2 principle, constraint 15, R27: a rule that holds only for `distinct-post-volume-v1` names the version or carries the live-page exception.
- Actual: "complete" is the v1 collection condition. A live window is always stored `partial`. Under `distinct-post-volume-live-page-v1` an empty, unsaturated live detection window (class `complete_sample`) gives `no_change`.
- Reproduction (hunt-L3 probe `.../scratchpad/probe/test_probe_l3b.py`, real PostgreSQL; baseline live window with 3 posts, detection live window with `data: []`, not saturated):
  ```
  PROBE detection complete_sample partial 0
  PROBE distinct-post-volume-live-page-v1 no_change [] {'baseline_posts': 3, 'detection_posts': 0, 'increase_posts': -3, 'ratio': 0.0, 'detection_count_bound': 'exact'}
  PROBE distinct-post-volume-v1 not_assessable ['collection_incomplete'] None
  ```
- PRE-EXISTING: no (wording at baseline line 206; contradiction created by S19).
- Instances: line 237 first sentence only.

## C4 — docs/monitoring.md:288 "A valid result below the threshold is `no_signal`." is unscoped
- Lens: L1 (S19-R3-L1-1)
- Proposed severity: MINOR
- Location: `docs/monitoring.md:288` (baseline line 257), §Bounded provisional quality-controversy assessments.
- Expected: same principle as C3 (the semantic twin of the volume sentence scoped at line 237 in round 1).
- Actual: under `bounded-quality-controversy-live-page-v1`, a valid non-crossing result on a `saturated_sample` window is outcome `not_assessable`, reason `collection_saturated`; the method never records `no_signal` for it. The exception appears only about 15 lines later (live-page bullet "never records `no_signal` for a saturated window").
- Reproduction: code `src/smi_monitoring/semantic/store.py` (`if finding == 'no_signal' and saturated: finding, outcome = 'not_assessable', ...`); tests `tests/test_s19_live_semantic.py:123` and `:237`. Doc literal: `grep -n "valid result below the threshold is" docs/monitoring.md` -> 288.
- Note: line 288 was named in round-1 C2 as "scoped by its surrounding text, NOT part of this finding".
- PRE-EXISTING: no (wording at baseline; contradiction created by S19).
- Instances: line 288 only.

## C5 — docs/monitoring.md:269 "If a window is larger, empty, incomplete ... the method saves an explicit no-call limitation." is unscoped
- Lens: L1 (S19-R3-L1-2)
- Proposed severity: MINOR
- Location: `docs/monitoring.md:269` (baseline line 238), §Bounded provisional quality-controversy assessments.
- Expected: same principle as C3.
- Actual: the sentence is the v1 rule (`collection_status != 'complete'`). Every live window is stored `partial`, so a reader applying it to the live-page version concludes no live window is eligible; under the live-page version a `complete_sample` or `saturated_sample` live window is eligible, and only class `incomplete` is no-call.
- Reproduction: code `src/smi_monitoring/semantic/method.py` `eligible(window, version)` (live-page: `sample == 'incomplete'` only; v1: `collection_status != 'complete'`). Doc literal: `sed -n 269p docs/monitoring.md`.
- Note: line 269 was named in round-1 C2 as "scoped by its surrounding text, NOT part of this finding".
- PRE-EXISTING: no (wording at baseline; contradiction created by S19).
- Instances: line 269 only.

## C6 — docs/monitoring.md:195, 200, 342 describe v1-only values without the version
- Lens: L1 (S19-R3-L1-3), lowest weight
- Proposed severity: MINOR (low)
- Locations: line 195 "the synthetic uncertainty" (baseline 178); line 200 "an increase signal in the supplied synthetic sample" (baseline 183); line 342 "Their fixed messages state a provisional possible controversy or an unavailable derived finding." (baseline 300).
- Expected: same principle as C3.
- Actual: under the live-page version a live window is a recent-search page, not synthetic (notification says `X recent-search sample`, documented at line 224); the stored uncertainty is `Sample only: one recent-search page or a synthetic fixture; ...` (line 224); a saturated crossing adds the suffix `Counts are lower bounds; more provider results were not collected.` (line 297).
- Reproduction: code `src/smi_monitoring/alerts/store.py:18-19` (`_UNCERTAINTY` per version) and `:150`; `src/smi_monitoring/semantic/store.py` (`SATURATED_MESSAGE_SUFFIX`). Doc literals: `sed -n '195p;200p;342p' docs/monitoring.md`.
- Note: lines 195 and 200 were named in round-1 C2 as "scoped by their surrounding text, NOT part of this finding".
- PRE-EXISTING: no (wording at baseline; contradiction created by S19).
- Instances: 195, 200, 342.

---

## Counts
Six candidates: 6 MINOR proposed. PRE-EXISTING yes: 1 (C1). PRE-EXISTING no: 5 (C2-C6; for C3-C6 the wording is at baseline but the defect is created by S19 live-page text).

## Probes that found nothing (all four lenses)
- Loader exactness: integers of 4300 digits or fewer, either sign, 0, -0, floats, exponents, nested objects and arrays decode with identical type and value to the default decoder (L1, L2, L3). `json.loads(parse_int=...)` differs from the default only when `int()` raises.
- Loader scope: `set_json_loads(loads, cursor)` is registered on the cursor only; the caller connection keeps the default loader (still raises for a 5000-digit jsonb), later queries use connection adapters, shared `Database` untouched (L1-L4).
- Cursor: `fetchone()` before `close()`; on an `execute` error the cursor is not explicitly closed; client-side, no server resource, no observable effect (all four lenses; not raised).
- Oversized integers (5000 digits, `-`+4301 digits) in `coverage.*`, `acquisition.*` and revision `configuration.max_records`: `read_window` returns the digit string; `live_page_sample` and `detect` give sensible results (`incomplete` / `collection_incomplete` / `*_incomparable`); no consumer does arithmetic on these fields.
- Docs line 233 sentence matches the code and keeps constraint 26 (no capture-time, earliest-time or freshness claim); line 232 untouched (decided).
- Roadmap: R92 sentence appears once and identically in `plan_source.json`, `plan.json` and `specs/19-monitoring-depth-and-timing.md`; no "registered only when W02" copy under `implementation-roadmap/`; "enabled only under an accepted W02" unchanged; the old sentence survives only under `.scratch/` history.
- Regressions: diff touches three expected files; no existing test edited (constraints 14, 31); full suite 3337 passed; check record exit 1 with only three expected PROTECTED_CHANGE; no route, `route.instant`, write-path, schema or shared `Database` change (constraint 30); no selector enables a live-page version (constraint 1).
- Known and not raised: observations JSONB, policy document (`_policy`/`_reconcile`), `read_topic` still raise `ValueError` for oversized stored integers (constraint 30).
- Weak spots noted, not raised: the last `pytest.raises(ValueError)` in the test file depends on the interpreter's default 4300-digit limit; only `elapsed_seconds` is exercised in the test file (L3).
