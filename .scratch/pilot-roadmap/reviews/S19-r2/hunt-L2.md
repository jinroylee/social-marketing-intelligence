# S19 round 2, lens L2 (hostile input): findings

Scope hunted: correction diff f1b2749..HEAD, plus round-1 class (a) across b1f744d..HEAD. Probe scripts are in /private/tmp/claude-501/s19r2l2/ (p2.py pure, pt/test_probe.py and pt/test_probe2.py against managed PostgreSQL, run only through `dbtest_lock.sh --managed review`). Nothing was written inside the repository.

## S19-R2-L2-1 (text-unicode / hostile-input, huge integers): a stored `elapsed_seconds` integer of more than 4300 digits still makes `read_window` raise

- Severity: MINOR (reachable only by direct SQL on `monitoring_windows.acquisition`; no product write path can store it, because `Jsonb` dumping of such an integer also fails). The same decode failure exists at b1f744d for any JSONB read; PRE-EXISTING at the driver layer. It is raised here because it is the same "huge integer" class as accepted finding S19-R1-C1 and its correction instruction ("`read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds`").
- Location: src/smi_monitoring/recent/store.py:342-343 (`row['acquisition']` is decoded by psycopg before `receipt_projection` at src/smi_monitoring/recent/sample.py:20 can run). The OverflowError fix at sample.py:44-48 covers 10**400 only, not integers above the Python integer-to-string limit.
- Expected: S19-R1-C1 correction instruction: a huge integer (positive or negative) gives `retrieval_bound_seconds: null`; contract rows R16 and R22: unrecorded, not an exception.
- Actual: `read_window` raises `ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5001 digits` from `psycopg/types/json.py load -> json.loads`. 10**400 (401 digits) now projects as unrecorded; 10**4301 or larger does not.
- Reproduction (managed PostgreSQL, tamper by SQL `jsonb_set(acquisition,'{elapsed_seconds}','1000...0'::jsonb)` with 5001 digits, probe file /private/tmp/claude-501/s19r2l2/pt/test_probe.py):
  ```
  dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c $R/pyproject.toml --rootdir $R -p no:cacheprovider -s -q /private/tmp/claude-501/s19r2l2/pt/test_probe.py
  PROBE RAISE elapsed_seconds 100000000000000000000000000000 ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5001 di
  ```
  Same run, adjacent values behave correctly: `PROBE elapsed_seconds 1e400 {... 'retrieval_bound_seconds': 'None'} incomplete`; `-1e400` the same.
- Instances: `read_window` (store.py:340) and, through the same row decode, `read_window_in_transaction`, volume `detect` and semantic `detect` for that window (all fetch the window through `read_window_in_transaction`). The pure function `receipt_projection` itself never raises for a 10**5000 integer (probe p2.py: `int big -> None`). Any other JSONB field with such an integer fails the same way, so a fix belongs at the read boundary or is accepted as out of scope; reported for the decision only.

## Probes that found nothing (for the record)

Pure `receipt_projection` / `live_page_sample` (p2.py, Python 3.12 env): no raise for 10**309, 10**4301, 10**5000, -10**5000, inf, -inf, nan, 1e308, True/False, None, strings, lists, dicts, tuples, complex, bytes, 2**63, 20.00000000000001 (-> None), non-dict and non-string `route`, non-bool `pagination_remaining`, `coverage` None/list/empty, huge `returned_records`/`scanned_records`.
`retrieved_at` text: full-width digits, Arabic-Indic digits, lower-case `z`, trailing newline, leading space, date only, empty, `Z` only, 1 MB string, `+24:00`, hour 24, lone surrogate, week-date and basic-format ISO, 9999-12-31T23:59:59-05:00, 0001-01-01T00:00:00+05:00, 9999-12-31T23:59:59.999999-23:59, 0001-01-01T00:00:00+00:01: all give None or a valid UTC value, never a raise. Boundary values 0001-01-01T00:00:00Z and 9999-12-31T23:59:59Z keep their value.
Real PostgreSQL (test_probe.py, 19 cases: 18 pass, 1 is finding 1): `elapsed_seconds` 1e400, -1e400, 1e-400, -0, 0.0, 20.000000000000000000001 (float rounds to 20.0, accepted), nested list, full-width string; `retrieved_at` full-width, accented 100 000-character string, number 1e400, offset -23:59:59; `pagination_remaining` 1, "true", null, 1e400: all return, with `incomplete` where expected.
Downstream readers (test_probe2.py, 16 cases pass): volume v1 and live-page `detect` and semantic live-page `detect` over windows tampered with 10**400, -10**400, out-of-range offsets, full-width time, dict time, huge or float `returned_records`: no raise; result `not_assessable` with `collection_incomplete`.
Roadmap sentence: `git grep` for the old sentence shows no copy in source, plan.json, the spec or docs; `git diff f1b2749 HEAD -- implementation-roadmap` shows one changed line in each of the three files (the sentence only). docs/monitoring.md diff: two edited lines, both scoped to the named versions.
Not reported by decision: C3, C5, C6, R69 volume query parameter, R62 split, optional R41 test.
