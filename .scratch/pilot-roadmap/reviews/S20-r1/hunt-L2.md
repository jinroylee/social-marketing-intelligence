# S20 review round 1, lens L2 (hostile input): findings

Hunter: fresh L2 hunter. Range: `cda051a8..da3067a4` (src, tests, tools, docs). Probes are in `OUT/probes-L2/`.
Database probes ran one at a time through `dbtest_lock.sh --managed review`.

## S20-RK-L2-1

- Class tag: hostile-input (C3.7, damaged stored value; "stored values are untrusted input", theme C).
- Severity: MINOR. The input is SYNTHETIC: a capture time that Python cannot hold (`infinity`/`-infinity`) written with SQL. No file in the tree and no documented caller can store it, because `save_collection_in_transaction` keeps a selected record's `published_at` inside the window and `captured_at` at or after it.
- Location:
  - `src/smi_monitoring/semantic/store.py:222-223`. `_read` calls `fingerprint(context(recorded))`, and `context` (`src/smi_monitoring/semantic/method.py:48-53`) copies each member's `captured_at`, `published_at` and `imported_at` into JSON.
  - `src/smi_monitoring/recent/documents.py:45-54`. `window_readable` is the guard in front of that call. It checks the window's own `window_start`/`window_end`/`imported_at` and each member body, but not the member times. The marked cursor turns these times into `DAMAGED`, and `json.dumps` then raises `TypeError`.
  - The M1 adapter calls `_read` per row through `SemanticAlerts.page` (MR7) and `SemanticAlerts.assessment` (MR8): `src/smi_review/monitoring_reads.py` `assessments` / `assessment`.
- Expected:
  - The contract definition "M1 unreadable value: … a time that the reader cannot convert" gives `{state: "unreadable", code: "monitoring_value_unreadable"}` in that field.
  - Row E38 / AC7 says each M1 read of the row is HTTP 200, with "no 503 and no exception".
  - The ticket class (d) says a damaged value shows unreadable, never a 503 or an exception.
- Actual:
  - MR8 `GET /api/v1/monitoring/assessments/controversy/{id}` answers 503 `unavailable`, retry `same-read`, reason null.
  - MR7 `GET /api/v1/monitoring/assessments?method=controversy` answers the same 503 for the whole history page, because one damaged member of one assessment's window fails every page that holds that assessment.
  - MR5 and MR6 for the same window and capture answer 200, so only the controversy path fails. The volume reads of the same rows answer 200.
- Reproduction:
  - Probe: `OUT/probes-L2/test_l2_db_probe.py::test_l2_infinite_times` and `::test_l2_trace_infinite_capture_time`. The real owners make the rows: `save_live_window`, MC5, MC6, MC2, `run_due`. The probe then runs `UPDATE recent_x_observations SET <column>='infinity'`.
  - Command: `dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c OUT/probes-L2/pytest.ini --rootdir OUT/probes-L2 OUT/probes-L2/test_l2_db_probe.py::test_l2_trace_infinite_capture_time`
  - Literal output (runs review-20261224123621-63282 and review-20261224123700-64157):
    ```
    PROBE-FAIL recent_x_observations captured_at infinity [('/assessments?method=controversy', 503, {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}), ('/assessments/controversy/f41dd2c8-…', 503, {… 'reason': None}
    PROBE-FAIL recent_x_observations published_at infinity [same two 503s]
    PROBE-FAIL recent_x_observations imported_at infinity [same two 503s]
    (the same three with -infinity)
    PROBE-HTTP captured_at 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
    PROBE-WINDOW captured_at 200 200
    PROBE-TRACE captured_at … TypeError: Object of type _Damaged is not JSON serializable
    when serializing dict item 'captured_at'
    when serializing list item 0
    when serializing dict item 'observations'
    ```
- Every instance found: member `captured_at`, `published_at` and `imported_at` (each with `infinity` and `-infinity`), on MR7 controversy and MR8 controversy. These are not instances:
  - `metric_measured_at` and `retain_until`: `context` does not read them; probe OK.
  - The window's own times: `window_readable` checks them; probe OK.
  - Every other typed time column (activations, attempts, both assessment tables, revisions): probe OK.
- Pre-existing? Not for M1, because MR7 and MR8 are new in the range. The same owner read path (`SemanticAlerts._read`) also serves the kept `/monitoring/semantic-alerts/{id}` page and `/inbox`. At the base that read used a plain cursor, so the same value failed there at the driver. This review did not probe those pages.

## Probes that found nothing (for the record)

- **Parsers, pure** (`OUT/probes-L2/pure_parsers.py`). The checked inputs:
  - MR3/MR4/MR7 cursors `Infinity`, `-Infinity`, `-0`, 20 nines, leading zeros, full-width `５`, leading space, trailing `%0A`, a bare `cursor` key.
  - Limits: full-width, trailing newline, blank, a bare key.
  - MR7 `topic` with `%0A`, uppercase, Hangul, empty.
  - Path keys with a trailing `\n`, 80/81 characters, full-width, `%0A`, `İ`/`ı`.
  - UUID spellings `{…}`, `urn:uuid:`, 32 hex, uppercase, trailing `\n`.
  - MC2 `confirmed` as `1` and `"true"`, `expected_head` `true`, a non-string `first_window_end`.
  - MC3 uppercase/null/int IDs; MC5 empty baseline and a `urn:uuid:` ID.

  Every result matches the contract order and reasons. The server can read the accepted well-formed cursors (`-0`, `Infinity`), and the result is a valid page.
- **Single-field damage, database** (`::test_l2_single_field_damage`, 470 s, 1 passed, "single-field cases with a failure: 0").
  - Fields: each top-level key, and each second-level key, of these columns:
    - window `coverage` and `acquisition`
    - capture `body` and `acquisition`
    - volume `method`
    - semantic `method`, `configuration`, `usage` and `judgments[0]`
    - attempt `acquisition`
    - activation `configuration`
    - revision `document`
  - Values: `[]`, `{}`, null, `"x"`, true, -1, `1e400`, 5,000 digits, depth 40, `"9999-12-31T23:59:59-05:00"` and a full-width time.
  - Reads after each change: MR1, MR2, MR3 (with the next cursor), MR4, MR5 (both windows), MR6, MR7 (both methods and the topic filter), MR8 (both methods). All answered 200.
- **Infinite typed times** (`::test_l2_infinite_times`). Windows (`window_start`, `imported_at`), activations (3 columns), attempts (2), assessments (`recorded_at`, `finished_at`) and revisions (`recorded_at`): all reads answered 200. A unique key blocked the change of `monitoring_windows.window_end` to infinity for both windows; that column was not probed.
- **Client** (code reading):
  - `readAddress` and `readMonitoringSelection` validate before use, and an invalid `topic` filter opens no read.
  - The display engine uses `Object.hasOwn`, so stored codes `constructor` or `__proto__` cannot select an entry.
  - Stored text is only text nodes, and there is no `innerHTML` in the M1 modules.
  - The form sends the typed query unchanged; the server rules decide.
- **First save fails with a filesystem error**: not applicable. The changed product code writes no file and no browser storage (`git diff … -- src` has no `write_text`, `open(` for write, `mkdir`, `localStorage` or `sessionStorage`). Commands write only through PostgreSQL transactions.
- **Text matching**: S20 does not change the membership rule (E02 keeps the owner rule at `f42c03f8`). This lens did not probe it again.
