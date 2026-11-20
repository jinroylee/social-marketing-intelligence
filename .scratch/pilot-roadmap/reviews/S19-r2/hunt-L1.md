# S19 round 2, lens L1 (spec intent): findings

Head 3cee82b (code head bf8894b). Two candidates. Everything else in the scope came back clean (see "Probes with no finding").

## S19-R2-L1-1

- Class tag: spec-intent / edge-case (huge integers; class (a) of the round-2 task, same family as S19-R1-C1)
- Severity: MINOR
- Location: src/smi_monitoring/recent/store.py:334 (`read_window_in_transaction` row fetch; reached from store.py:317 `read_window`). The raise is in the psycopg JSON load of the `acquisition` column, before `receipt_projection` (sample.py:43, store.py:343) runs. The correction in sample.py:36-47 cannot reach it.
- Expected: S19-R1-C1 correction instruction: "`receipt_projection`, `live_page_sample`, `read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds` or `retrieved_at`. A huge integer (positive or negative) gives `retrieval_bound_seconds: null`." Contract R16 (very large / out-of-range numbers: `retrieval_bound_seconds: null`, sample rule `incomplete`), the catalog class for huge integers, and the docstring added in this round ("the function never raises") and recent/AGENTS.md ("never raise for legacy or malformed JSON").
- Actual: a stored `acquisition.elapsed_seconds` integer of more than 4300 digits (positive or negative) makes `read_window` raise `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. The new tests use only `10**400` (401 digits), so they stay under the interpreter limit and do not cover this. Every reader that goes through `read_window` or `read_window_in_transaction` (alert and semantic detection, history reads, investigations) fails with the same error for that window.
- Note on PRE-EXISTING: the row-load failure exists at b1f744d for any column. The input class (huge stored integer in the live receipt, reachable only by direct SQL, exactly like the round-1 tamper) is the one the round-1 correction claims to have closed.
- Reproduction (managed review database; scratch test outside the repo, file /private/tmp/claude-501/s19r2l1/test_probe_l1.py; it builds the standard live window with `save_live_window` and rewrites the stored value with SQL `UPDATE monitoring_windows SET acquisition = jsonb_set(acquisition, '{elapsed_seconds}', (repeat('9',5000))::numeric::text::jsonb) WHERE id=%s`, then calls `recent.read_window(wid, READER)`).
  Command: `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider --rootdir=. /private/tmp/claude-501/s19r2l1/test_probe_l1.py -q -s`
  Literal output (run review-20261120120452-9071, stdout.log):
  ```
  src/smi_monitoring/recent/store.py:317: in read_window
  src/smi_monitoring/recent/store.py:334: in read_window_in_transaction
  ../../../../environments/review/f5467c83288e4200a3be41c2ef1d9d33/lib/python3.12/site-packages/psycopg/cursor.py:250: in fetchone
  E           ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
  FAILED ::test_probe[elapsed_seconds-repeat('9',5000)] - ValueError: Exceeds t...
  FAILED ::test_probe[elapsed_seconds-('-'||repeat('9',5000))] - ValueError: Ex...
  ```
  Controls in the same run that passed: `'1e400'` gives `RESULT elapsed_seconds '1e400' None incomplete`, `'-1e400'` gives `None incomplete`, `'1e-400'` gives `0.0 complete_sample`. (The `'1e999999'` case failed only in the probe SQL: PostgreSQL itself rejects it, not a finding.)
- Instances: `read_window` and `read_window_in_transaction` for a huge-integer `elapsed_seconds` of both signs. The same fetch fails for a >4300-digit integer in any other `acquisition` or `coverage` key (for example `retrieved_at`, `pagination_remaining`, `returned_records`), because the load is of the whole JSON column; I tested only `elapsed_seconds`. Not instances: huge floats (`1e400` loads as inf, handled), 10**400 (handled by the correction).

## S19-R2-L1-2

- Class tag: spec-intent / doc drift (class (b) of the round-2 task: v1-only rule without the version next to live-page text)
- Severity: MINOR
- Location: docs/monitoring.md:233 ("- The eligibility or the capture times are unknown."), in the list at lines 228-235 that the correction edited at line 231.
- Expected: contract AC for docs / S19-R1-C2 correction: the `not_assessable` condition list must not give the v1 rule as the rule for the live-page version. Under `distinct-post-volume-live-page-v1` a live window always has unknown capture times and is still `complete_sample` or `saturated_sample`, so it can be assessable (docs/monitoring.md:159-224, alerts/store.py:104-120). Only one bullet (line 231) was scoped in round 2.
- Actual: line 233 still says, with no version named, that unknown capture times make the assessment `not_assessable`. Live records always have `captured_at: None` (src/smi_monitoring/polling/route.py:150), so for the live-page version the sentence is false. A reader gets the wrong rule right below the live-page text that the correction added. (The v1 code also emits no limitation for it: `_evaluate` at alerts/store.py:75-93 never checks capture times; the sentence is pre-existing, line 202 at b1f744d.)
- Reproduction: `sed -n 228,235p docs/monitoring.md` shows the two bullets next to each other:
  ```
  - The collection is partial or missing. This applies to `distinct-post-volume-v1`. Under `distinct-post-volume-live-page-v1`, a live window with partial collection can be assessable if its sample class is `complete_sample` or `saturated_sample`.
  - The sample is truncated.
  - The eligibility or the capture times are unknown.
  ```
  and `grep -n "'captured_at'" src/smi_monitoring/polling/route.py` gives line 150: `'published_at': record.get('created_at'), 'captured_at': None, 'metric_measured_at': None,`. Live-page assessable outcome with such windows is shown by the S19 volume tests (tests/test_s19_live_volume.py, `live_pair` windows).
- Instances: docs/monitoring.md:233 only. Checked and scoped or accurate: line 232 ("The sample is truncated" matches `record_limit_reached` giving `incomplete`), lines 234-235, line 237 (corrected), the semantic section lines 262-300 (live-page text there is a bulleted exception list).

## Probes with no finding

- `receipt_projection` and `live_page_sample` fuzz (pure function, psycopg stubbed, Python 3.14 plus the 3.12 DB run): `retrieved_at` in out-of-range UTC forms (`9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+05:00`, `9999-12-31T23:59:59.999999-23:59`, `0001-01-01T00:00:00+23:59`), naive, empty, `Z`, lone surrogate, `+24:00`, None, int, float, list, dict, bool, 100000-char string, week date, full-width digits; `elapsed_seconds` of 10**400, -10**400, nan, inf, -inf, bool, None, str, Decimal, Fraction, list, dict, 20, 20.0, 20.0000001, 10**18, 1e308, 2**1024, 2**1023; non-dict acquisitions (None, list, str, int, missing route, list route, list `pagination_remaining`). No exception in any case; every out-of-range value gave `None` and class `incomplete`. In-range boundaries (0001-01-01Z, 9999-12-31Z, 20, 20.0) keep their value.
- Other readers of the stored acquisition fields (`git grep` over src): only `store.py:343` uses `receipt_projection`; `live_page_sample` is used by alerts/store.py:110 and semantic/method.py:67,83; alerts/store.py:62-64 compares fields by equality (no parsing); promotion/store.py:87-90 reads `route` and `synthetic` only. No second parser of `retrieved_at` or `elapsed_seconds` on a read path. The polling write path (`instant(acquisition['retrieved_at'])`) is unchanged.
- Roadmap sentence (class c): `git grep -n "registered only when W02" -- . ':!.scratch'` has no match outside tests/test_s19_r1_proofs.py (the OLD_SENTENCE constant); the new sentence is in source/plan_source.json, plan.json and specs/19 only; `git diff f1b2749 HEAD --stat` shows 2 lines each in those three files; the sibling sentence "Live-page method versions are enabled only under an accepted W02." is unchanged; traceability.json, traceability.md and the other specs do not carry the interface text. Decided in round 1, not raised again.
- Docs text of the two corrected sentences against alerts/store.py `_evaluate_live_page` (lines 95-132): partial live collection assessable when the class is `complete_sample` or `saturated_sample`; saturated non-crossing gives `not_assessable` with `collection_saturated` and no comparison. Both match.
- Test strength (class d): tests/test_s19_r1_fixes.py asserts the unaffected projections stay non-null and `collection_saturated is False`, plus in-range controls; a wrong fix that nulled everything would fail. tests/test_s19_r1_proofs.py R69: I added a probe (test_probe_l1b.py, run review-20261120120531-10405) showing the query-parameter POST returns 303 and creates exactly one row with version `bounded-quality-controversy-v1`, so the history assertion is not vacuous. R33 volume packet: the export has no quantitative kind (src/smi_review/quality/store.py:120 accepts only answer, recommendation and semantic_alert), the test asserts the refusal and the semantic packet case is covered at tests/test_s19_live_semantic.py:376. No finding.
- Regression (class e): the sample.py diff only widens the caught exceptions and edits the docstring; no other src file changed in the correction.
