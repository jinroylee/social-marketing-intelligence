# S19 round 2 — merged candidates (no votes)

Head 3cee82bd5a1a4b7d7635c769d43f355496c8faa9 (code head bf8894b). Baseline b1f744d. Hunt files: hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md (all in this directory).
Count: 2 candidates (MINOR: 2). PRE-EXISTING: 2 (both tagged yes; see each entry for what is new in the round-2 correction scope).

## C1 — stored JSONB integer of more than 4300 digits makes `read_window` raise (hostile-input / huge integers)
- Lens(es): L1 (S19-R2-L1-1), L2 (S19-R2-L2-1), L3 (S19-R2-L3-1). Proposed severity: MINOR.
- Tag: PRE-EXISTING = yes (decode layer). At b1f744d, `src/smi_monitoring/recent/store.py` `read_window_in_transaction` has the same `SELECT w.*, ...` fetch and returns `row['acquisition']` (verified with `git show b1f744d:src/smi_monitoring/recent/store.py`); psycopg's JSON load raises the same `ValueError` for any JSONB row. What is new relative to the round-1 acceptance: S19-R1-C1's instruction says `read_window` and `read_window_in_transaction` "never raise for any stored `elapsed_seconds`", and the correction (sample.py only) handles `10**400` but not integers above CPython's 4300-digit limit, because the raise happens before `receipt_projection` runs.
- File:line: src/smi_monitoring/recent/store.py:334 (fetch; reached from `read_window` at :317; row used at :342-343); sample.py:36-47 cannot reach it.
- Expected: S19-R1-C1 correction instruction (huge integer, either sign, gives `retrieval_bound_seconds: null`, class `incomplete`; never raise); contract rows R16, R22; recent/AGENTS.md "never raise for legacy or malformed JSON".
- Actual: `ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits` from `read_window`. The new tests use only `10**400` (401 digits).
- Reproduction (managed review database; scratch tests outside the repo; tamper by SQL):
  `UPDATE monitoring_windows SET acquisition = jsonb_set(acquisition, '{elapsed_seconds}', (repeat('9',5000))::numeric::text::jsonb) WHERE id=%s` (L3 form: `('1'||repeat('0',5000))::jsonb`), then `recent.read_window(wid, READER)`.
  Command: `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider --rootdir=. /private/tmp/claude-501/s19r2l1/test_probe_l1.py -q -s`
  Literal output (L1, run review-20261120120452-9071):
  ```
  src/smi_monitoring/recent/store.py:317: in read_window
  src/smi_monitoring/recent/store.py:334: in read_window_in_transaction
  psycopg/cursor.py:250: in fetchone
  E   ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
  FAILED ::test_probe[elapsed_seconds-repeat('9',5000)]
  FAILED ::test_probe[elapsed_seconds-('-'||repeat('9',5000))]
  ```
  Controls passing in the same runs: `1e400` and `-1e400` give `retrieval_bound_seconds None`, class `incomplete`; `1e-400` gives `0.0`. L3 run review-20261120120608-12378: `elapsed_seconds` and `returned_records` with 5001 digits both fail; 2 failed, 4 passed. `receipt_projection` itself never raises for 10**5000 (pure probe).
- Instances: `acquisition.elapsed_seconds` (either sign) and `acquisition.returned_records` of 4301+ digits; any `acquisition`/`coverage` JSONB integer decodes through the same fetch, so `read_window`, `read_window_in_transaction`, `read_observation`/`timeline` over `recent_x_observations.acquisition`, and callers (alert and semantic `detect`, history, context) inherit it. Reachable only by direct SQL (write path `json.dumps` has the same limit; `route.collect` bounds `elapsed_seconds` to 20).
- Hunter note on fix location (not a vote): a guard must sit at the decode boundary, not in sample.py. Whether the class is in scope of "never raise" or out of scope is for the voters.

## C2 — docs/monitoring.md lines 232-233 are still unscoped v1 `not_assessable` conditions next to live-page text (doc-drift)
- Lens(es): L1 (S19-R2-L1-2, line 233), L3 (S19-R2-L3-2, lines 232-233), L4 (S19-R2-L4-1, lines 232-233). Proposed severity: MINOR.
- Tag: PRE-EXISTING = yes for the text: at b1f744d the same two bullets are at docs/monitoring.md:201-202 ("The sample is truncated." / "The eligibility or the capture times are unknown."), in the list opened at :197 ("The assessment saves `not_assessable` ... in these conditions"). What is new: the correction (round-1 C2) edited bullet 3 of the same list (now line 231) to add the live-page exception, and the live-page text at lines 214-224 already existed at the head; the adjacent bullets stay unscoped. Round-1 C2 named lines 231 and 237 and an exclusion list (195, 200, 269, 288, AGENTS.md) that did not include 232-233.
- File:line: docs/monitoring.md:232, :233; code src/smi_monitoring/alerts/store.py:104-129 (`_evaluate_live_page`), src/smi_monitoring/recent/sample.py:51-79 (`live_page_sample`), src/smi_monitoring/polling/route.py:150 (`captured_at: None`).
- Expected: the `not_assessable` condition list must not give the v1 rule as the rule for `distinct-post-volume-live-page-v1` (the doc, lines 214-224, says the live-page version replaces only the complete-collection rule and assesses `complete_sample` and `saturated_sample`); round-1 C2 correction instruction and ASD-STE100 rule.
- Actual: line 232 "The sample is truncated." and line 233 "The eligibility or the capture times are unknown." carry no version. Under the live-page version every live window has `captured_at` unknown and is still assessable, and a saturated (truncated one-page) detection that crosses both thresholds gives `significant_change`.
- Reproduction: `sed -n 228,235p docs/monitoring.md` shows the unscoped bullets after the scoped bullet 2. L4 DB probe (`dbtest_lock.sh --managed review -- python -m pytest -p no:cacheprovider -s -q /private/tmp/claude-501/l4r2/test_probe_vol.py -k probe`), literal output:
  ```
  CAPTURED [None, None, None] cov {... 'collection_status': 'partial', ... 'record_limit_reached': False, ...} proj False 2026-10-28T10:01:00+00:00
  RESULT significant_change []
  RESULT2 significant_change ['collection_saturated']
  1 passed, 1 warning in 2.98s
  ```
  `RESULT`: a live pair with unknown capture times is assessed. `RESULT2`: a saturated detection that crosses is assessed.
- Instances: docs/monitoring.md:232 and :233 only. L4 found no other unscoped v1-only rule in docs/monitoring.md, docs/user-guide.md, docs/architecture.md or the three owner AGENTS.md files.

## Probe lists (all four lenses, no further candidate)
- (a) receipt totality: `receipt_projection` and `live_page_sample` fuzzed with 30-60+ values per field (10**400, ±10**4301/10**5000, inf/nan, 1e308, out-of-range offsets, naive, week dates, full-width digits, lone surrogate, non-dict acquisition/coverage); no raise. Only reader of stored fields is `recent/store.py:343` via `receipt_projection`; `live_page_sample` used by alerts/store.py:110 and semantic/method.py:67,83; real PostgreSQL window probes (18 of 19 pass; the 19th is C1); volume and semantic `detect` over tampered receipts: no raise.
- (c) roadmap sentence: one changed line in each of source/plan_source.json, plan.json, specs/19; no other copy; matches R92 and constraint 32.
- (d) tests: test_s19_r1_fixes.py fails on old code and has in-range controls; R69 query-parameter POST re-run: 303, one v1 row, not vacuous; R33 packet refusal and semantic packet covered.
- (e) regressions R1-R92 and constraints 1-32: none from the correction (sample.py only widens caught exceptions; docs change two sentences).
