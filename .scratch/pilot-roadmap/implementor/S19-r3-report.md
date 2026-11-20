# S19 round-3 correction report (S19-R2-C1, S19-R2-C2)

Input: `.scratch/pilot-roadmap/reviews/S19-r2/accepted.md` (control checkout). No other file under `reviews/S19-r2/` was opened.

| Ref | Value |
|---|---|
| Base | `b1f744d27dc1ad14905acaeede913fd83a0e022c` |
| Previous round head | `9e978c5` |
| Final code head | `f36f1923520f60842af14b837571980e9a76bc1e` |

W02 is open. No product path selects a live-page version. No live provider call was made; I used only simulated HTTPS and simulated model I/O. No live alert, live readiness or product enablement is claimed.

## Commits

| SHA | Subject |
|---|---|
| c2dcf96 | test(S19): failing regression for R2-C1 |
| 4246d40 | fix(S19): R2-C1 decode oversized stored integers in the window read without raising |
| f36f192 | docs(S19): R2-C2 scope the unknown-capture-time condition to distinct-post-volume-v1 |

The commit after `f36f192` adds this report and the neutral summary. The R2-C2 commit was amended once before any run, to keep it to one added sentence.

## S19-R2-C1

### Regression test

New file `tests/test_s19_r2_fixes.py`. Each case uses SQL tamper `jsonb_set(acquisition, '{elapsed_seconds}', (<expr>)::text::jsonb)` on a window from the live-window builder.

- **Failing cases.** The expressions are:
  - `repeat('9',5000)` and `('-'||repeat('9',5000))`, as the finding requires
  - variants `repeat('9',4301)` and `('1'||repeat('0',100000))`

  Expected for each:
  - `read_window` returns
  - `retrieval_bound_seconds is None`
  - `metrics_retrieved_at is not None`
  - `collection_saturated is False`
  - `live_page_sample == 'incomplete'`
  - the same result through `read_window_in_transaction`
  - the caller's connection still decodes JSON with its installed loader after the read: a normal value decodes, and a 5000-digit value still raises on that connection
- **Controls.** Expressions `repeat('9',4300)` → `None`, `'20'` → `20`, `'0'` → `0`, `'-1'` → `None`, `'21'` → `None`. The raw `acquisition.elapsed_seconds` stays an `int`; the 4300-digit value equals `int('9'*4300)`. The class is `complete_sample` for a recorded bound and `incomplete` otherwise.
- **Assessment path.** A live-page volume assessment over the 5000-digit window returns `not_assessable` with `['collection_incomplete']`, with no exception.

### Results

- **Failing** at `c2dcf96`, run `implementor-20261120121701-27038`: 5 failed, 5 passed. Each failure is `ValueError: Exceeds the limit (4300 digits) for integer string conversion` in `json/decoder.py`. Log: `.scratch/pilot-roadmap/implementor/S19-r3-fix-C1-failing.log`.
- **Passing** at `4246d40`, run `implementor-20261120121721-27343`: 219 passed. The run covered `tests/test_s19_r2_fixes.py`, `test_s19_r1_fixes.py`, `test_s19_live_windows.py`, `test_s19_live_volume.py`, `test_s19_live_semantic.py` and `test_recent_monitoring.py`. Log: `.scratch/pilot-roadmap/implementor/S19-r3-fix-C1-passing.log`.

### Fix

In `src/smi_monitoring/recent/store.py`, `read_window_in_transaction` now runs its one window query on a new cursor of the caller's connection. The fix registers `psycopg.types.json.set_json_loads(_window_json_loads, cursor)` on that cursor only.

- `_window_json_loads` is `json.loads(data, parse_int=_int_or_digits)`.
- `_int_or_digits` returns `int(digits)`, or the digit text when the interpreter refuses the conversion.
- `receipt_projection` accepts only `int` or `float`, so it reports such a value as unrecorded.
- Integers of 4300 digits or fewer decode exactly as before.

Unchanged:
- the caller's connection adapters (a cursor-level registration)
- the shared `smi_ingestion.db.Database`
- `sample.py`, `route.instant`, route parsing and write paths
- the schema
- existing test files

### Other integer-decode failures found and not fixed

These are found by code reading only; I did not run them. They are out of scope per the finding (non-binding note). These reads decode JSONB with the connection's default `json.loads`. An oversized integer stored in them would raise the same `ValueError`:

- `recent_x_observations` rows (`acquisition`, `missing_fields`, `body`): read in `read_window_in_transaction` by the separate observation query, and in `timeline` and `read_observation`.
- `monitoring_topic_revisions.document` in `read_topic` (the window query is covered).
- `monitoring_poll_occurrences.acquisition` and `monitoring_poll_activations.configuration` in `RecentPolling.read`.
- The assessment `method`, `limitations`, `judgments` and `usage` columns in the alerts and semantic owners.

The window row's own `coverage` integers (for example `scanned_records`) and other acquisition integers (for example `returned_records`) are in the fixed window query, so they no longer raise. An oversized value there gives class `incomplete`, because `live_page_sample` requires `int` values.

## S19-R2-C2

`docs/monitoring.md` §Configured quantitative volume assessments, line 233 only. The bullet now reads:

> The eligibility or the capture times are unknown. Under `distinct-post-volume-live-page-v1`, an unknown capture time does not by itself make a live window not assessable, because the sample class decides.

- The eligibility clause is kept for both versions.
- Line 232 is not edited; no other line, heading, AGENTS.md, CLAUDE.md, ADR or code file was edited.
- The text makes no capture-time, earliest-time or freshness claim.
- No test is required (constraint 28). `tools/check_docs.py` passed.

## Verification

- **Product recorder.** Run through the managed wrapper from the worktree root, label `S19-r3`, base `b1f744d`, run `implementor-20261120121850-28362`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/f36f1923520f-1795144731916256000-6f81be06105148f3b30bbd5d22498020.json`
  - `valid: true`, `source_unchanged: true`, `exit_code: 1` (`CHECK_FAILED`)
  - The only diagnostics are three `PROTECTED_CHANGE` lines, for `src/smi_monitoring/{alerts,recent,semantic}/AGENTS.md`.
  - Stages: python `not_run`, node `not_run`.
- **Full managed pytest** at `f36f192`, run `implementor-20261120121859-28724`: **3337 passed in 2162.49 s**, child exit 0.
- **Static checks:** `ruff check src tests tools` passed; `tools/check_docs.py` passed.

## Files modified in this round

- `src/smi_monitoring/recent/store.py`
- `docs/monitoring.md`
- `tests/test_s19_r2_fixes.py` (new)
- logs `.scratch/pilot-roadmap/implementor/S19-r3-fix-C1-failing.log` and `S19-r3-fix-C1-passing.log`

No existing test file, helper or fixture was edited. `tools/`, `conftest.py`, CI, AGENTS.md and CLAUDE.md are unchanged in this round.
