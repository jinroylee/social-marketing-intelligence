# S19 round 2, lens L3 (composition and regression), findings

Scope hunted: `git diff f1b2749 HEAD -- src tests docs implementation-roadmap` and the round-1 accepted classes (a) to (e) over `b1f744d..HEAD`.
Code head `bf8894b`, repo HEAD `3cee82b`. Probe scripts are in `/private/tmp/claude-501/l3r2/` (outside the repo).

## S19-R2-L3-1 — behaviour-change — MINOR — a stored integer of more than 4300 digits still makes `read_window` raise

- File:line: `src/smi_monitoring/recent/store.py:334` (`read_window_in_transaction`, the `SELECT w.*, ...` row fetch; the same fetch exists at `b1f744d`, so the cause is PRE-EXISTING). The round-1 fix in `src/smi_monitoring/recent/sample.py:36-47` cannot reach it, because the error is raised while psycopg decodes the JSONB column, before `receipt_projection` runs.
- Expected: accepted correction S19-R1-C1: "`receipt_projection`, `live_page_sample`, `read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds` or `retrieved_at`. A huge integer (positive or negative) gives `retrieval_bound_seconds: null`." Contract rows R16 and R22 and the catalog class for very large or out-of-range numbers: unrecorded, not an exception.
- Actual: the correction handles `10**400` (401 digits). An integer above CPython's 4300-digit string-conversion limit (`json.loads` limit) is stored by Postgres JSONB without error, and `read_window` then raises `ValueError: Exceeds the limit (4300 digits)`. `receipt_projection` itself is total (probed with 60+ values, no raise); the unfixed layer is the row decode.
- Reproduction (real PostgreSQL through the managed wrapper; test file `/private/tmp/claude-501/l3r2/t/test_probe_db.py`, run id `review-20261120120608-12378`, `stdout.log` in `/Users/makinarocks/smi-h2/outputs/review/f5467c83288e4200a3be41c2ef1d9d33/runs/review-20261120120608-12378/`). The test saves a live window with `save_live_window`, then runs raw SQL `UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{elapsed_seconds}', ('1'||repeat('0',5000))::jsonb)` and calls `recent.read_window(wid, READER)`:

```
FAILED test_probe_db.py::test_huge[elapsed_seconds-('1'||repeat('0',5000))::jsonb]
FAILED test_probe_db.py::test_huge[returned_records-('1'||repeat('0',5000))::jsonb]
2 failed, 4 passed
src/smi_monitoring/recent/store.py:317: in read_window
src/smi_monitoring/recent/store.py:334: in read_window_in_transaction
E   ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5001 digits
```

  Passing controls from the same file: `elapsed_seconds` = `1e400` gives `retrieval_bound_seconds: None`; `-0` gives `0`; `1e-400` gives `0.0`; a 5000-digit `retrieved_at` string gives `metrics_retrieved_at: None`.
- Instances: (1) `acquisition.elapsed_seconds` as an integer of 4301 or more digits; (2) `acquisition.returned_records` as an integer of 4301 or more digits (any `acquisition` or `coverage` JSONB field decodes through the same path, so `read_window`, `read_window_in_transaction`, `read_observation` and `timeline` over `recent_x_observations.acquisition` and every consumer that calls `read_window` (alerts, semantic, context) inherit it).
- Note: only a direct SQL write can store such a value (the write path uses `json.dumps`, which has the same limit, and `route.collect` bounds `elapsed_seconds` to 20), so severity stays MINOR. The correction text says "never raise"; a fix needs a SQL-side or decode-side guard, not a change in `sample.py`.

## S19-R2-L3-2 — behaviour-change (documentation states a v1-only rule without the version) — MINOR — two bullets in the same `not_assessable` list stay unscoped

- File:line: `docs/monitoring.md:232-233` (list at lines 228-235 of §Configured quantitative volume assessments, directly under the live-page text at lines 214-224).
- Expected: accepted correction S19-R1-C2 covers "docs/monitoring.md lines 228-237": the conditions that make the assessment `not_assessable` must not state a v1-only rule for the live-page version without naming the version. The correction scoped bullet 2 (line 231, "The collection is partial or missing.") and the `no_change` sentence (line 237) only.
- Actual: the next two bullets of the same list are unchanged and unscoped:
  - line 232: "The sample is truncated."
  - line 233: "The eligibility or the capture times are unknown."
  These are the causes that line 125 gives for an otherwise complete sample becoming `partial` ("Unknown eligibility, an unknown capture time, withdrawn input or truncation makes an otherwise complete sample partial."). Under `distinct-post-volume-live-page-v1` the capture time of a live window is always unknown (`docs/monitoring.md:150-156`: `metrics_retrieved_at` is only an upper bound; the shared builder gives `declared_coverage: partial` and an unknown capture time), and a saturated window (`pagination_remaining: true`, more provider results than the collected page) is assessable as `saturated_sample`. A reader of line 232-233 next to the new exception on line 231 concludes that an unknown capture time or a truncated page makes a live window `not_assessable`; the code does not do that (`alerts/store.py:_evaluate_live_page` emits `collection_incomplete` only for `incomplete` live samples, and no code path emits a limitation for an unknown capture time).
- Reproduction (reading): `sed -n 228,235p docs/monitoring.md` gives
  ```
  - The baseline is absent.
  - The collection is partial or missing. This applies to `distinct-post-volume-v1`. Under `distinct-post-volume-live-page-v1`, a live window with partial collection can be assessable if its sample class is `complete_sample` or `saturated_sample`.
  - The sample is truncated.
  - The eligibility or the capture times are unknown.
  ```
  and `grep -n "captured_at\|truncat\|unknown" src/smi_monitoring/alerts/store.py` shows no limitation for either condition (only the message text "Market coverage is unknown").
- Instances: `docs/monitoring.md:232` and `docs/monitoring.md:233`. The line-237 sentence "A complete empty detection window can be a scoped zero only with complete support..." refers to complete support, not the sample class, and is not raised. The semantic section (line 269, 295) is scoped by its own text (round 1 decision), not raised.

## Classes checked with no candidate

- (a) `receipt_projection` totality: probed 60+ values on each of `elapsed_seconds` (10**400, -10**400, 10**5000, inf, nan, 1e400, 1e308, 2**1024, bool, str, None, list, dict, -0.0, 20, 20.0000000001), `retrieved_at` (range edges at +/-UTC offsets, naive, empty, `Z`, week dates, basic format, unicode digits, 5000-character tail, non-str types) and `pagination_remaining` (1, 0, 'true', None, list, dict) and for `acquisition` of type None, list, str, int and a dict with unhashable `route`. No raise. `live_page_sample` over `{}`, a non-dict `coverage` and a 10**400 `returned_records`: `incomplete`, no raise. Only L3-1 above (decode layer) remains.
- (c) roadmap sentence: `git diff f1b2749 HEAD` shows exactly one changed line per file (plan_source.json, plan.json, spec 19), the same new sentence in each; `grep` for "registered only when W02" and for the old sentence over `implementation-roadmap` (not `.scratch`) finds no other copy; `implementation-sequence.md`, `architecture-target.md`, `traceability.*` and specs 20, 21, 23, 24, 32 do not repeat the interface sentence. The `config` sentence "Live-page method versions are enabled only under an accepted W02" is unchanged and still consistent (product enablement).
- (d) tests: `tests/test_s19_r1_fixes.py` fails on the old code (8 `OverflowError` cases per the summary) and its 6 in-range controls pin the unchanged projection. `test_r69_semantic_form_and_query_method_version_are_rejected`: I ran the query-parameter POST against the real app (`/private/tmp/claude-501/l3r2/t/test_probe_r69.py`, run `review-20261120120602-12013`): both the `?method_version=<live>` POST and a plain POST give 303 and save a `bounded-quality-controversy-v1` assessment (`HISTORY [('bounded-quality-controversy-v1', 'not_assessable')]`), so the test is not vacuous; an implementation that honored the query parameter would store the live-page version and fail the history assertion.
- (e) regressions R1-R92 and constraints 1-32: the `sample.py` change adds `OverflowError` to one `except` and one `try`; in-range outputs are identical (probe values above and the 6 control cases). `instant` and the write paths are unchanged. No other caller of `receipt_projection` exists besides `recent/store.py:343` and `live_page_sample`. The docs change touches two sentences only; both statements match `alerts/store.py:_evaluate_live_page` (saturated non-crossing detection returns `not_assessable` with the `collection_saturated` mark and no comparison; an unsaturated live pair below threshold returns `no_change`). No guard diagnostic other than the expected PROTECTED_CHANGE lines.
