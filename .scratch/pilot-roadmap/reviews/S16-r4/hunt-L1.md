# S16 round 4 — L1 spec intent

## S16-R4-L1-1 — The query control hides accepted line breaks

- **Class:** spec-intent; text-unicode (C1); test-gap.
- **Severity:** MINOR. Rare **real** input, produced by DC1 on real PostgreSQL; no SQL tampering.
- **Location:** `src/smi_review/static/client/discovery.mjs:299` (assignment at lines 301–302; editing at line 303).
- **Expected:** Contract AC11, “Field round trip”: “each keyword row shows `key`, `query` and `subject_ids`” and “A field keeps its stored value until the user edits that field.” The schedule-document definition accepts any nonblank query of 1–500 code points. AC7/E08 require the literal query to remain the occurrence scope. A query containing a line separator is therefore accepted text that this form must show faithfully.
- **Actual:** Every query uses a native single-line `<input>`. Its value sanitization removes U+000A and U+000D when the stored query is assigned. Thus three distinct stored queries, `aster\nreview`, `aster\rreview`, and `aster\r\nreview`, all visibly become `asterreview`. The reducer still retains the exact stored query until an edit; this is initially a visible-control mismatch, not an immediate database rewrite. Appending `!` in the displayed control then sends the edit as `asterreview!`, because the field has already lost the separator. The existing E97 client test uses a DOM stub and an edge-space query, so it does not exercise native input sanitization.
- **All instances found:** every keyword row’s `query` control, for LF, CR, and CRLF. The `key` control shares the element construction, but the owner key grammar excludes these characters, so it is not an additional reachable instance.
- **Reproduction:** `L1-artifacts/test_native_producer.py::test_native_fields_have_real_producers` submits all three queries through DC1, then writes the real DR1 body to `L1-artifacts/native-real-read.json`. The native Chrome probe imports the real `discovery.mjs` and `i18n.mjs` and renders that saved body. Run:

  ```sh
  bash /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/run-native-fields.sh
  ```

  Literal first output line (also in `L1-artifacts/native-results.txt`):

  ```json
  {"case":"native","storedTimezone":"UTC","shownTimezone":"UTC","timezoneSelectedIndex":592,"timezoneDisabled":true,"storedQueries":["aster\nreview","aster\rreview","aster\r\nreview"],"shownQueries":["asterreview","asterreview","asterreview"],"retainedQueries":["aster\nreview","aster\rreview","aster\r\nreview"],"firstQueryAfterAppending":"asterreview!"}
  ```

## S16-R4-L1-2 — A valid legacy timezone is blank in the settings form

- **Class:** spec-intent; behaviour-change (C6.5); test-gap.
- **Severity:** MINOR. Rare **real** legacy input, produced through the trusted public `ScheduledDiscovery.configure` recovery interface; no SQL tampering.
- **Location:** `src/smi_review/static/client/discovery.mjs:277` (options at line 278, value assignment at line 283).
- **Expected:** The contract schedule-document/timezone definition and E103 explicitly retain schedules whose stored timezone is outside `ACCOUNTING_TIMEZONES`, using `Factory` as the concrete example. AC11’s field-round-trip rule keeps a stored field’s value until its edit. AC13 P13 puts the accounting timezone in the settings form. E109/AC10 define the separate UTC fallback for displayed timestamps; they do not discard the stored settings value.
- **Actual:** The timezone select creates options only from `accounting_timezones`, which deliberately excludes `Factory`, then sets `.value = 'Factory'`. Native Chrome gives `selectedIndex === -1` and `.value === ''`. Since version ≥ 1 also disables the select, the operator sees a blank, disabled accounting-timezone field even though the real DR1 document and reducer retain `Factory`. The native behavior is not modeled by the current DOM-stub test for E109.
- **All instances found:** the single settings timezone select, for every valid retained timezone absent from the closed list. `Factory` is verified end to end. The installed owner validator also accepts `utc` and `asia/seoul` on this case-insensitive platform while both are absent from the list; the same select construction blanks them. These are the already documented legacy spelling class, not a new acceptance request for DC1 version 0.
- **Reproduction:** `L1-artifacts/test_native_producer.py::test_legacy_factory_has_real_producer` configures `Factory` through the owner and writes the real DR1 body to `L1-artifacts/factory-real-read.json`. Run the same browser command above. Literal second output line:

  ```json
  {"case":"factory","storedTimezone":"Factory","shownTimezone":"","timezoneSelectedIndex":-1,"timezoneDisabled":true,"storedQueries":["sunscreen review"],"shownQueries":["sunscreen review"],"retainedQueries":["sunscreen review"],"firstQueryAfterAppending":"sunscreen review!"}
  ```

## Probe evidence

The database slot was granted by the lead and released immediately after this single focused managed run:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked python -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/pytest-temp -q -s /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/test_native_producer.py
```

Sanitized literal result (`L1-artifacts/producer-summary.txt`):

```text
DC1 native-text save: saved DR1 document unchanged: True
.Owner configure Factory; DR1 stored timezone: Factory offered: False
2 passed, 3 warnings in 1.57s
```

Additional focused check: `node --test tests/client/discovery.test.mjs` — 26 tests, 26 passed, 0 failed (`L1-artifacts/discovery-node.log`). Browser DOM captures are `L1-artifacts/native-real-dom.html` and `L1-artifacts/factory-real-dom.html`; reusable extraction is `L1-artifacts/extract-native-results.py`. `git status --short` stayed empty. The full suite and credential-bearing staged full-suite log were not opened or rerun.
