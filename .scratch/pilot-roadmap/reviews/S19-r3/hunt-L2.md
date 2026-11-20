# S19 round 3, lens L2 (hostile input): findings

One candidate. Everything else in the scope held (probes listed at the end).

## S19-R3-L2-1 | hostile-input (deep nesting; same family as R1-C1 and R2-C1) | MINOR

**Location:** `src/smi_monitoring/recent/store.py:354-356` (cursor-scoped loader `_window_json_loads`, store.py:28-35). The same failing decode exists at baseline `b1f744d` (`connection.execute(...)` at store.py:334), so the failure is PRE-EXISTING. The round-2 correction narrowed it to integers and left it for nesting.

**Expected:** accepted S19-R1-C1 correction instruction: "`read_window` and `read_window_in_transaction` never raise for any stored `acquisition.elapsed_seconds` or `acquisition.retrieved_at`". Contract row R16 / constraint 4: a stored value that is not a valid receipt value reads as `null` (unrecorded) and the class is `incomplete`. Edge-case catalog C3 lists "deep nesting".

**Actual:** a stored `elapsed_seconds` (or any other value in `coverage`, `acquisition` or the topic-revision `configuration` that the window query returns) that is a JSONB array nested about 10000 deep makes `json.loads` raise `RecursionError`. The new loader only catches `ValueError` through `int()`. `read_window` raises instead of projecting `retrieval_bound_seconds: null`. Depth 5000 reads fine; depth 10000 raises; PostgreSQL itself rejects 20000 and above (`StatementTooComplex`), so a window with a decode-raising value is storable by direct SQL up to about 10^4 levels. The write path is not involved (same tamper-by-SQL premise as R2-C1).

**Reproduction** (real PostgreSQL through the managed wrapper; probe file `/Users/makinarocks/smi-h2/outputs/review/efd374ce5f42412594a7e934e728bc5e/dispatches/S19-r3-review/hunt-L2-probe.py`, test `test_deep`, parametrized with depths 200, 900, 1100, 5000, 100000 and then 10000, 20000, 40000, 60000; the SQL is
`UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{elapsed_seconds}',(repeat('[',N)||'1'||repeat(']',N))::jsonb) WHERE id=...`, then `recent.read_window(id, READER)`):

```
DEPTH 200 read ok None
DEPTH 900 read ok None
DEPTH 1100 read ok None
DEPTH 5000 read ok None
DEPTH 10000 READ RAISES RecursionError
DEPTH 20000 db rejects StatementTooComplex
```
(runs `review-20261120130226-49644` and `review-20261120130303-51473`, stdout logs under `outputs/review/.../runs/`).

**Instances of the class found:** only the decode of the window row (`coverage`, `acquisition`, `configuration` all go through the same loader). The nesting can sit in any key; `elapsed_seconds` is the one that the accepted instruction names. Not part of this finding: the same failure in the other readers named in constraint 30.

**Suggested handling (not binding):** the loader or its caller treats a decode that cannot complete as unrecorded for the receipt projection; the narrow form is catching `RecursionError` beside `ValueError` in the loader so the value is kept as raw text (or `None`).

## Checked and not raised (no candidate)

- Loader exactness: `{"n":9*4300}`, `-9*4300`, `[1,2.5,1e400,-0,0.0,1E2,"x"]`, `1`, `"s"`, `null`, `true` decode to the same type and value as `json.loads` (pure probe `hunt-L2-pure-probe.py`); 4301 digits, positive and negative, and nested inside objects/lists stay digit text; bytes input works; `memoryview` is converted by psycopg before the call (tests pass).
- DB: 5000-digit values in `coverage.scanned_records`, `withdrawn_records`, `unassessable_records`, `collection_status`, `acquisition.returned_records`, `max_records`, `sampling` and in the topic-revision `configuration.max_records`: `read_window` returns, class is `incomplete` or `complete_sample` as the stored values allow, and `QuantitativeAlerts(live).detect` returns `not_assessable` with `collection_incomplete` or `*_incomparable`, no exception (`test_big_other_fields`, `test_big_config`). `read_topic` still raises `ValueError` for the configuration case (known, constraint 30).
- Cursor: a missing window ID raises `EvidenceError monitoring_window_not_found`; a non-UUID ID raises `InvalidTextRepresentation` and leaves the transaction failed exactly as the baseline `connection.execute` would; two reads on one connection, then `SELECT '{"a":1}'::jsonb` returns a normal dict; `connection.cursor().adapters is connection.adapters` is `False` (own copy), the connection map is untouched. The cursor is not closed on an exception path (no `with`/`finally`), but a client-side cursor holds no server resource and the caller's connection owns the transaction; not raised.
- Receipt projection pure probes (full-width digits, NUL, 1 MB string, lone surrogate, `+99:00` offset, ISO week form, 0001/9999 bounds, leading/trailing whitespace, NaN/inf/1e400, bool, 10**400, 5000-digit digit text, list, dict): never raises; unchanged behaviour.
- Docs: read the whole of §Configured quantitative volume assessments and §Bounded provisional quality-controversy assessments. After line 233, no further unscoped v1-only rule next to live-page text; the remaining v1 wording (lines 195, 200, 269, 288) is the round-1 listed-and-scoped set, and line 232 is decided. The line-233 sentence does not call `metrics_retrieved_at` a capture time and makes no freshness or earliest-time claim.
- Roadmap: the replacement sentence is identical in `source/plan_source.json:1675`, `plan.json:1057` and `specs/19-monitoring-depth-and-timing.md:35`, equals contract row R92, and "registered only when W02" has no match anywhere (`git grep`).
- Tests: `tests/test_s19_r2_fixes.py` 10 passed. Mutations considered: loader removed (oversized cases fail), loader set on the connection or globally (the "caller keeps decoding" assertion fails), boundary at 4300 vs 4301 (control `repeat('9',4300)` fails), whole acquisition replaced on error (`metrics_retrieved_at is not None` fails). Not covered by the tests but not wrong on any wrong code found: oversized integers outside `elapsed_seconds` (my probes above pass).
