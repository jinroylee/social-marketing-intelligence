# hunt-L2 (hostile input), S19 round 1, review head 357833f

Lens: which reachable inputs break the changed code. One finding.

## S19-R1-L2-1  [hostile-input / huge integers / out-of-range timestamps]  MINOR

**Location:** `src/smi_monitoring/recent/sample.py:35-41` (`receipt_projection`), called unguarded at `src/smi_monitoring/recent/store.py:343` (`read_window_in_transaction`).

**Expected:**
- `sample.py` module docstring: both functions "never raise for legacy or malformed values".
- `src/smi_monitoring/recent/AGENTS.md` (added paragraph): the projections "never raise for legacy or malformed JSON".
- Contract AC2/R16/R22/R79 (C3.3 "very large / out-of-range numbers"): a stored `elapsed_seconds` that is out of range gives `retrieval_bound_seconds: null`, and a stored `retrieved_at` that is not a usable aware timestamp gives `metrics_retrieved_at: null`. No exception.

**Actual:** two classes of stored value raise `OverflowError` instead of returning `None`.
1. `elapsed_seconds` as a JSON integer too large for a float (for example `10**400`). `math.isfinite(int)` raises. The R16 test uses only `1e30`, which is a float and passes.
2. `retrieved_at` that is a well-formed aware ISO string but whose UTC conversion leaves the `datetime` range, for example `9999-12-31T23:59:59-05:00` or `0001-01-01T00:00:00+05:00`. `instant()` calls `astimezone(timezone.utc)`, which raises `OverflowError`. `instant()` converts only ValueError, AttributeError and TypeError to `EvidenceError`, and `receipt_projection` catches only `EvidenceError`.

Because `read_window_in_transaction` calls `receipt_projection(row['acquisition'])` with no guard, one such stored window makes every window read raise. Callers include `QuantitativeAlerts._windows` (`detect`, `_read`, `history`, `notifications`, including v1), `SemanticAlerts._inputs`, `promotion`, the review pages `/monitoring/...` window view (`app.py:251`, `app.py:362`) and `read_window`. A single bad window therefore breaks `history()` and `notifications()` for every owner that includes it, v1 included. Before S19 these stored fields were never parsed at read time (the poller parses `retrieved_at` only at save), so this is a change for existing callers on legacy or edited rows (class C: existing views/v1). `live_page_sample` also calls `receipt_projection`, so it raises too.

Reachability: the product writer always stores `now.isoformat()` of a UTC clock and a measured float, so this needs a legacy, restored or edited row. The brief and the docs make exactly that case ("legacy or malformed") the stated contract, so the code does not meet its own stated invariant.

**Reproduction** (`probes-L2/repro1.py`, run with `-I`, pure function on the real code):
```
$ .venv/bin/python -I probes-L2/repro1.py
elapsed_seconds 1000000000000000000000000000000000000000 -> RAISES OverflowError int too large to convert to float
retrieved_at '9999-12-31T23:59:59-05:00' -> RAISES OverflowError date value out of range
retrieved_at '0001-01-01T00:00:00+05:00' -> RAISES OverflowError date value out of range
elapsed_seconds 1e+30 -> {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': None}
elapsed_seconds nan -> {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': None}
```
The call at `store.py:343` has no `try`, so the exception reaches the caller (read by code; the DB-level run of the same tamper was not possible, see "Probes not run").

**All instances of the class:**
- `sample.py:40` `math.isfinite(bound)` with a huge int (any int with more than about 308 digits; `1e400` as a float literal is stored by JSON as `inf` and is handled).
- `sample.py:36` `instant(retrieved)` with an offset that pushes the UTC value past year 1 or year 9999.
- Same `instant()` call pattern elsewhere in the diff is not exposed to stored receipt values: `alerts/store.py` `instant()` calls take stored `window_start`/`window_end` (pre-existing).

**Test gap:** `tests/test_s19_live_windows.py:148` parametrizes `elapsed_seconds` with `1e30` but no huge int; the `retrieved_at` cases have no near-boundary offset.

## Checked and clean (no finding)

Pure probes against the real code, `probes-L2/p1.py` and `probes-L2/p2b.py`, run with `-I`:
- `receipt_projection` and `live_page_sample` over: naive, date-only, full-width-digit, lowercase-`z`, leading-space, 100000-char, bytes, `+09:00` and NUL-suffixed `retrieved_at`; `elapsed_seconds` NaN, inf, -0.0, 20, 20.0000001, True, str, negative; `pagination_remaining` 1, "true", None; `synthetic` 0; `returned_records` True or 3.0; case-varied route or declared coverage; non-dict acquisition and coverage; 100000-deep nested list as a value. All give `None` or `incomplete`/`not_live` as the contract requires, except the two overflow classes above.
- `_evaluate_live_page` on R10, R52, R53, R54, R74, R87, R88 (i)(ii), saturated zero-member detection: all match the contract rows. Hostile `elapsed_seconds: True` and `pagination_remaining: "true"` on the detection window give `not_assessable` / `collection_incomplete`.
- `_message`: sample kind follows stored `synthetic`; a non-boolean `synthetic` is unreachable for live windows (the sample rule needs `is False`).
- `semantic.method.eligible` / `saturation`: saturated window with 3 members has no no-call limit and `collection_saturated`; with 0 members `no_recent_text`; with 21 members `model_input_capture_limit_exceeded`; v1 gets `collection_incomplete` and never `collection_saturated`.
- Constructors: `method_version` uses `type(x) is str and x in tuple`, so deep nesting, `None`, `1`, `''`, str subclasses and case or whitespace variants raise the contract code (read, not DB-run).
- W02 (class b): `git grep` of `src` shows `QuantitativeAlerts(`/`SemanticAlerts(` constructions only at `smi_review/app.py:121-122`, `context/store.py:34-35`, `monitoring/store.py:47-48`, `review/quality/store.py:48`; none passes `method_version`. No env var, config key, CLI flag or HTTP parameter reads it.
- v1 method document and message strings agree with `git show b1f744d` text.
- Docs: `docs/monitoring.md` and `docs/costs.md` statements about version handling, unknown stored versions and the notification wording match the code. Only the AGENTS.md "never raise" sentence is wrong (finding 1).
- No text matching or exclusion logic is added by the diff, so no C1 tokenization findings (full-width/NFC/CJK) apply.

## Probes not run

Database-backed probes (tampering a stored receipt and calling `read_window`, `history`, `notifications`) could not be run. `dbtest_lock.sh --managed review` needs `uv`, which is not on PATH in this session. Sourcing the DB env file by hand was refused by the permission classifier, and I did not work around it. Probe sources `probes-L2/test_probe_l2.py` (a three-case `read_window` tamper test) is ready for the lead to run through the wrapper if wanted; it is not needed to confirm finding 1 at function level.
