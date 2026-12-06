# S17-R2-L1-1 — Stored query validation is still limited to selected readers

- Class: `spec-intent`, `test-gap`, C3.5/C3.7; partial correction of R1-C4.
- Severity: **MINOR**. Input is **synthetic only**: real F1/public producers followed by explicit PostgreSQL tampering. No normal producer is claimed to write these malformed records.
- Locations: `src/smi_knowledge/graph/pages.py:250` (checks only coverage/unknowns container shapes), `:367` (saved QueryScope keys checked only when constructing a new continuation), `:440` (uses malformed stored coverage outside the sanitized boundary).
- Expected: contract AC6 and `docs/knowledge.md:444` require the exact four-key `stored_state_unreadable` result for a saved scope key that `QueryScope` does not accept, with no row written. AC6/S17-G08 require the whole page to fail closed for wrong-shaped stored values without a loader/projection exception escaping. The stored-JSON definition explicitly includes every used ordinal's `query_scope` and `coverage`.
- Actual: adding an unknown key to ordinal 0's `query_scope` returns normal source-bearing `ok` pages for ordinary seed/branch reads. A replay whose next seed ordinal is already pinned also bypasses `_continuation` and returns `ok`, issuing another manifest. Separately, replacing either `coverage.metadata_inspections` or `coverage.candidate_inspections` with null, string, array or object lets an uncaught `TypeError` leave `page` at the arithmetic on line 440. `_display` accepts these objects and `_stored` wraps only the owner reads.
- New evidence relative to the decided R1-C4: E61 tests the unknown saved key only when the continuation has not been pinned; it does not test ordinary seed, branch, or already-pinned replay. Its coverage controls replace the whole object with null/array; they do not exercise malformed inner values consumed by page code after the owner boundary. This finding does not repeat the fixed whole-container cases.
- Instances found: unknown scope keys bypass validation in ordinary seed reads, branch reads and already-pinned seed replay; both stored inspection-count fields fail on each of null/string/array/object. The mechanism applies to the respective fields of any used ordinal; the probe below reproduces ordinal 0 and the already-pinned replay path.

Reproduction artifact: `L1-probe-stored.py` (public graph operations on the real PostgreSQL fixture; no owner stubs). Command from SOURCE:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONPATH=src:tests PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -p no:cacheprovider -p conftest --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-managed-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-probe-stored.py tests/test_graph_pages.py::test_c6_data_model_count_and_dictionary_match_installed_tables tests/test_graph_pages.py::test_e21_absence_phrases_are_replaced > /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-managed.log 2>&1
```

Literal probe output (managed run `review-20261206221606-62140`, exit 0):

```text
{"case": "coverage.metadata_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'NoneType' and 'int'"}, "rows_unchanged": true, "type": "NoneType"}
{"case": "coverage.metadata_inspections", "result": {"code": null, "exception": "TypeError", "message": "can only concatenate str (not \"int\") to str"}, "rows_unchanged": true, "type": "str"}
{"case": "coverage.metadata_inspections", "result": {"code": null, "exception": "TypeError", "message": "can only concatenate list (not \"int\") to list"}, "rows_unchanged": true, "type": "list"}
{"case": "coverage.metadata_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'dict' and 'int'"}, "rows_unchanged": true, "type": "dict"}
{"case": "coverage.candidate_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'int' and 'NoneType'"}, "rows_unchanged": true, "type": "NoneType"}
{"case": "coverage.candidate_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'int' and 'str'"}, "rows_unchanged": true, "type": "str"}
{"case": "coverage.candidate_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'int' and 'list'"}, "rows_unchanged": true, "type": "list"}
{"case": "coverage.candidate_inspections", "result": {"code": null, "exception": "TypeError", "message": "unsupported operand type(s) for +: 'int' and 'dict'"}, "rows_unchanged": true, "type": "dict"}
{"case": "query_scope.extra_key.seed", "result": {"sanitized": false, "status": "ok"}, "rows_unchanged": true}
{"case": "query_scope.extra_key.branch", "result": {"sanitized": false, "status": "ok"}, "rows_unchanged": true}
{"case": "query_scope.extra_key.pinned_seed_continuation", "result": {"sanitized": false, "status": "ok"}, "rows_unchanged": false}
3 passed, 1 warning in 2.49s
```

The probe catches exceptions to enumerate all instances, so its successful pytest exit is not a claim that the required outcomes passed. The two repository documentation assertions passed in the managed role environment. The warning is pytest's existing `Unknown config option: cache_dir` with the cache provider disabled.

# Probe/inspection record and execution deviation

Read the exact L1 lens, staged spec/contract/constraints/neutral summaries/accepted and decided lists/check records, REVIEW.md/catalog and relevant owner instructions. Inspected correction range first, then the product range and current pinned implementation, routes, persistence, owner reads and the acceptance/edge-case tests. C1/C2/C3/C6 specific correction paths and documentation oracles matched on inspection; C5's fixed three ID lists are capped. No additional reproduced candidate is reported.

Before the lead clarified the role-interpreter requirement, this non-DB command failed:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-nondb-tmp -q tests/test_graph_pages.py::test_c6_data_model_count_and_dictionary_match_installed_tables tests/test_graph_pages.py::test_e21_absence_phrases_are_replaced
```

Literal output:

```text
Using CPython 3.13.9 interpreter at: /opt/miniconda3/bin/python
Creating virtual environment at: .venv
error: failed to create directory `/Users/makinarocks/smi-h2/sources/review/6596588886a44f418fc28caa3d6d3599/tree/.venv`: Permission denied (os error 13)
```

I then used a canonical-checkout interpreter for the same two non-DB assertions before receiving the lead's explicit restriction. This is an execution deviation, not managed verification:

```sh
PYTHONPATH=src:tests PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -B -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-nondb-tmp -q tests/test_graph_pages.py::test_c6_data_model_count_and_dictionary_match_installed_tables tests/test_graph_pages.py::test_e21_absence_phrases_are_replaced
```

Literal output: `2 passed in 0.45s`. Both assertions were subsequently rerun in the authorized managed command above. No DB operation ran before the exclusive lease was granted. Final source checks:

```sh
git status --short
test ! -e .venv && echo no-source-venv-created
```

Literal output (status was empty):

```text
no-source-venv-created
```
