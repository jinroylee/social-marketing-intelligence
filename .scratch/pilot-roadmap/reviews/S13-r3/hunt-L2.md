# L2 hostile-input hunt

Pinned source: `20847f63881dccdb8575552030d4996398c860db`; product head `ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb`. Correction range reviewed first, then the new task read/progress/lineage/worker paths in the full range. Source remained unchanged (`git status --short`: no output). No full-suite rerun. Staged evidence reports 6307 passed; the staged check record stops at the expected guard diagnostics.

## S13-R3-L2-1 — Source JSON owner loaders still turn the new source-free task status and lineage reads into HTTP 503

- Class: `hostile-input` (C3.7).
- Severity: **MINOR**. **Synthetic tamper input**, not a producer-reachable malformed value. The baseline task/observation/publication is produced through F13 (`campaign_task`, `OfflineTaskWorker.run_one`); only the hostile column contents are installed with SQL. No claim of MAJOR or partial correction of an accepted MAJOR.
- Changed call sites: `src/smi_tasks/status.py:293` (TR2 calls `CompletionInbox.read_task`); `src/smi_tasks/lineage/current.py:97` (TR4 calls the complete historical lineage reader).
- Existing loaders reached by these new reads: `src/smi_tasks/notifications/store.py:68`, `src/smi_tasks/lineage/__init__.py:79` and `:84`, `src/smi_ingestion/support/reader.py:106`, `:113`, and its `IngestedEvidence.read` raw observation/assertion queries. These loaders predate S13; the new TR2/TR4 exposure is the review-range instance.

Expected: binding constraint **S13-G20**, “The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty”. The required C3.7 loader rule also expressly includes existing owner loaders and driver decoding. An unreadable source policy cannot authorize display; task/status metadata and unaffected progress should remain readable. AC6's explicit E71 task/attempt-column cases are narrower; this candidate relies on the unqualified binding G20 and whole-read loader rule, not on claiming that E71 names source columns.

Actual: both TR2 and TR4 return HTTP **503**. TR3 remains 200. TR2 needs only completion identity and offer visibility, but the inbox composition loads the full publication source members. TR4 similarly loads source run/publication members before its safe validity-port composition. The default JSON driver or recursive/source-policy projection fails before the task projection can supply an empty/unreadable value.

All reproduced stored-column instances in this class:

| Column | SQL value | TR2 | TR4 | Real owner exception from TR4 |
|---|---|---:|---:|---|
| `source_observations.policy` | `[]` | 503 | 503 | `TypeError: list indices must be integers or slices, not str` |
| `source_observations.policy` | `5` | 503 | 503 | `TypeError: 'int' object is not subscriptable` |
| `source_observations.policy` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `source_observations.policy` | depth-5000 array | 503 | 503 | `TypeError: list indices must be integers or slices, not str` |
| `source_observations.coverage` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `source_observations.coverage` | depth-10000 array | 503 | 503 | `RecursionError` |
| `field_assertions.value` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `field_assertions.value` | depth-10000 array | 503 | 503 | `RecursionError` |

New evidence relative to the known issues: these are **source policy, source observation coverage and source assertion value** columns, on a completed, normally published F13 task. They do not use the known R2-C1 prepared-publication task-coverage recovery, R2-C2 supplementation support entries, R2-C6 ingestion-run waiting, R2-C11 discovery task scope, or R2-C14 depth-10000 task/attempt JSON instances. The 5000-digit cases fail at default driver decoding; the depth cases shown above fail inside owner handling even when Python 3.14 decodes them.

Reproduction artifact: `probe-L2.py::test_stored_loader_matrix` (under this OUT directory). Each case saves the original column, executes SQL `UPDATE <table> SET <column>=%s::jsonb WHERE id=%s`, reads the actual loopback TR2/TR3/TR4 routes, calls the real TR4 owner to capture the exception, and restores the column in `finally`.

Exact executed command (managed runtime, one database command at a time):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -c "import sys; sys.path.insert(0,'/Users/makinarocks/smi-h2/sources/review/86fca6c487b64a17bf3e0570ad398b75/tree/tests'); import pytest; sys.exit(pytest.main(['-p','no:cacheprovider','-p','conftest','--confcutdir=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review','--basetemp=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/tmp-L2','-s','-q','/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probe-L2.py']))" > /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probe-L2.log 2>&1
```

Literal output (managed run `review-20261210123818-21939`; diagnostic tests intentionally print outcomes rather than assert the suspected fix):

```text
BASELINE {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
policy-list {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: list indices must be integers or slices, not str
policy-scalar {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: 'int' object is not subscriptable
policy-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
policy-deep5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: list indices must be integers or slices, not str
coverage-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
coverage-deep10000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} RecursionError: maximum recursion depth exceeded
assertion-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
assertion-deep10000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} RecursionError: maximum recursion depth exceeded
```

## Successful focused probes and limitations

The same exact managed invocation ran two further diagnostic tests:

1. `test_first_payload_save_real_error`: instantiate the real worker, replace its existing empty payload directory with a regular file, and call `run_one`. The first payload save raises a real filesystem error. The worker records the documented terminal failure; committed progress survives and there is no invented evidence/publication event. Literal output:

   ```text
   FIRST_SAVE failed {'phase': 'collection', 'code': 'offline_input_unavailable'} ['accepted', 'collecting', 'completed']
   FIRST_SAVE_READS {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
   ```

2. `test_stored_task_closed_values`: stored `limits` of `[]`, `true`, `"x"` and a 5000-digit integer read through TR2/TR3/TR4 at 200. Twelve purpose strings (`Aster는`, `新作Aster`, NFC `Café`, NFD `Café`, full-width `Ａｓｔｅｒ`, `Straße`, `İ`, `-term`, `not term`, `without term`, empty and whitespace-only) roundtrip unchanged through the real TR2 owner. Literal output:

   ```text
   LIMITS [] {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
   LIMITS true {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
   LIMITS "x" {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
   LIMITS 999999999999 {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
   UNICODE_AND_NEGATION 12 purpose roundtrips
   3 passed, 1 warning in 13.05s
   ```

The Unicode/negation probe verifies read preservation, not an unrelated matcher: the changed task filters use closed codes and canonical IDs, and no changed human-text matching algorithm was identified. No new CLI parser was added, so abbreviation testing was not relevant to the changed surface. No exhaustive metric-column or all-owner-table hostile matrix was run. No live provider calls, full suite, browser human checklist, or filesystem permission-mode variants were run. Known R2 MINOR issues were not repeated as candidates. The first two attempted harness invocations failed because of probe import/client setup; both were corrected before the successful run above and were not product failures.
