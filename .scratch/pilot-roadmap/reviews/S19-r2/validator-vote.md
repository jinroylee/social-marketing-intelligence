# S19 round 2 — Validator votes (blind third vote) and correction instructions

Activation: cwd `/Users/makinarocks/smi-h2/sources/validator/28eeaf0601c844fabe3129cab2e3fe7b/tree`; HEAD `3cee82bd5a1a4b7d7635c769d43f355496c8faa9` (= pinned SHA; code head bf8894b); `git branch --show-current` = empty (detached HEAD).
Inputs read: candidates.md, inputs/S19-contract.md (rows R16, R22, R92), inputs/S19-constraints.md (1-32), S19-r2-summary.md, S19-r1-accepted.md, check record (valid, exit 1, three expected PROTECTED_CHANGE), full-suite log (3327 passed), harness/REVIEW.md, harness/edge-case-catalog.md (C3.3), harness/templates/voter.md. Not opened: claude-votes.md, hunt-*.md, probes-*, isolation-list paths. Full suite not rerun (record and log agree with my probes).
Probes: own scratch tests outside the repo, run one at a time through `dbtest_lock.sh --managed validator --`.

## C1 — stored JSONB integer of more than 4300 digits makes `read_window` raise
**Vote: REAL — MINOR** (own_repro=true). PRE-EXISTING at the decode layer (same fetch at b1f744d), but inside the binding S19-R1-C1 instruction ("`read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds`") and the catalog row C3.3 ("Very large integers (more than 4,300 digits)"), which the correction did not satisfy.
Evidence — run `validator-20261120121254-23431` (live window from `save_live_window`, then `UPDATE monitoring_windows SET acquisition = jsonb_set(acquisition, '{<field>}', (<expr>)::text::jsonb)`, then `recent.read_window(wid, READER)`):
```
VPROBE elapsed_seconds repeat('9',5000) RAISE ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use
VPROBE elapsed_seconds ('-'||repeat('9',5000)) RAISE ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use
VPROBE returned_records repeat('9',4301) RAISE ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 4301 digits; use
VPROBE elapsed_seconds repeat('9',4300) OK bound None class incomplete
VPROBE elapsed_seconds ('1e400') OK bound None class incomplete
src/smi_monitoring/recent/store.py:317: in read_window
src/smi_monitoring/recent/store.py:334: in read_window_in_transaction
psycopg/cursor.py:250: in fetchone
3 failed, 2 passed
```
The raise happens in psycopg's JSONB load at the fetch (store.py:334), before `receipt_projection` (store.py:343), so a sample.py-only fix cannot reach it. Reachable only by direct SQL (write path uses `json.dumps`, same limit; route bounds `elapsed_seconds`) — the same reachability that S19-R1-C1 was accepted on. Rare input → MINOR.

**CORRECTION INSTRUCTION (C1)**
- Behaviour to reach (S19-R1-C1 instruction; R16; catalog C3.3; constraint 4 "`null` means unrecorded"): `read_window` and `read_window_in_transaction` return, and never raise, for a stored `acquisition.elapsed_seconds` integer of any digit count, either sign. Such a value gives `retrieval_bound_seconds: null`; `metrics_retrieved_at` and `collection_saturated` keep their normal projection; `live_page_sample(window) == 'incomplete'`. Every integer of 4300 digits or fewer gives exactly the same read result as before (including the raw `acquisition` value).
- Regression test first, in a NEW test file (constraint 14/31; e.g. `tests/test_s19_r2_fixes.py`): `test_r2_c1_over_digit_limit_elapsed_seconds_reads_as_unrecorded`, parametrized over SQL tamper expressions `repeat('9',5000)` and `('-'||repeat('9',5000))` applied with `jsonb_set(acquisition, '{elapsed_seconds}', (<expr>)::text::jsonb)` (SQL is required: `Jsonb(dict)` cannot serialize such an int). Build the window with `save_live_window`. Expected: `read_window` returns; `retrieval_bound_seconds is None`; `metrics_retrieved_at is not None`; `collection_saturated is False`; `live_page_sample(window) == 'incomplete'`; the same projection through `read_window_in_transaction`. Controls in the same file: `repeat('9',4300)` → `None`, class `incomplete`; `20` → `20`. The test must fail at bf8894b with the `ValueError` above (verified by this probe).
- Scope limits: the fix sits at the JSON decode boundary of the recent owner's window read (store.py:334), not in `sample.py`. No schema/DDL change, no write path change, no `route.instant` or route parsing change (constraint 30), no change to `smi_ingestion.db.Database` behaviour for other owners, no edit of existing test files. Do not mutate the adapters of a caller-supplied connection in `read_window_in_transaction` beyond the one query (the caller owns that connection).
- Non-binding (beyond the binding contract): `acquisition.returned_records`, `coverage` integers and `recent_x_observations.acquisition` (read by `read_observation`/`timeline`) fail the same way; a decode-boundary guard that also covers them (for example a cursor-scoped JSONB loader whose `parse_int` turns an over-limit digit string into a non-`int` value that fails the existing range/type checks) is suggested but not required by R16/R22 or the R1-C1 instruction.

## C2 — docs/monitoring.md lines 232-233: unscoped v1 `not_assessable` conditions
**Vote: REAL — MINOR (doc drift), narrowed to line 233** (own_repro=true).
- Line 233 "The eligibility or the capture times are unknown." is wrong for `distinct-post-volume-live-page-v1` in its capture-time clause. Every live record has `captured_at: None` (polling/route.py:150), and a live `complete_sample` pair is assessed. Run `validator-20261120121405-24803` (fixtures of tests/test_s19_live_volume.py, `live_pair(…, 2, 5)`, owner `alerts(recent, LIVE)`):
```
VPROBE captured [None] class complete_sample status partial
VPROBE outcome significant_change [] {'baseline_posts': 2, 'detection_posts': 5, 'increase_posts': 3, 'ratio': 2.5, 'detection_count_bound': 'exact'}
1 passed
```
  The eligibility clause is consistent: an unassessable record gives `incomplete` → `not_assessable` under both versions (constraint 6).
- Line 232 "The sample is truncated." is NOT an instance. In this doc "truncation" is the record limit (docs/monitoring.md:122, :125), and under the live-page version a reached record limit gives `incomplete` → `not_assessable` (`tests/test_s19_live_volume.py::test_r3_truncated_live_window_is_collection_incomplete`; sample.py `record_limit_reached is False` condition). A saturated page is called "saturated", not "truncated", in the doc. The hunter's RESULT2 (saturated crossing assessed) is correct behaviour (constraint 7) and does not contradict line 232 as the doc defines truncation.
- New relative to round 1: the line sits in the list that round-1 C2 corrected (scope "lines 228-237"); the correction left this v1-only clause unscoped next to the scoped bullet.

**CORRECTION INSTRUCTION (C2)**
- Behaviour to reach (constraints 7, 15, 26, 28; round-1 C2 instruction): in `docs/monitoring.md` §Configured quantitative volume assessments, the `not_assessable` condition list does not give the v1 capture-time condition as a rule for `distinct-post-volume-live-page-v1`. Scope the capture-time clause of line 233 to `distinct-post-volume-v1`, or add the live-page exception next to it: under `distinct-post-volume-live-page-v1`, an unknown capture time does not by itself make a live window not assessable; the `live_page_sample` class decides. Keep the eligibility clause for both versions. ASD-STE100 style (short sentences); headings unchanged; no claim that `metrics_retrieved_at` is a capture time, no earliest time, freshness only to deny it (constraint 26).
- Test: none required (constraint 28: review-reading check; `tools/check.py` docs stage must pass).
- Scope limits: `docs/monitoring.md` line 233 only (the bullet and at most one added sentence in it). Do not edit line 232, any AGENTS.md/CLAUDE.md, ADRs or code.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
