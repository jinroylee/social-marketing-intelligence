## S17-R2-L2-1 — Nested stored coverage still escapes the sanitized page boundary

- Class: `hostile-input` (C3.5, C3.7).
- Severity: MINOR. Synthetic input: valid F1 created by real producers, followed by SQL corruption; no documented producer creates these inspection values.
- Location: `src/smi_knowledge/graph/pages.py:440` (addition of stored inspection values); the incomplete validation is at `:249`.
- Expected: contract AC6 / S17-G08 says the whole page fails closed when stored data cannot be read and “No driver, loader or projection exception leaves page”; S17-G08b / AC9 requires the four-key `stored_state_unreadable` result and HTTP 200. The module docstring and graph AGENTS invariant also promise fail-closed handling for wrong-shaped stored query values.
- Actual: an object-shaped `knowledge_query_results.coverage` passes `_display`, but a null, string, array or object at either inspection-count key raises an uncaught `TypeError` in `_seed`. The real HTTP read returns 503 `unavailable`, losing the documented sanitized status. No new page or seed row is written.
- New evidence relative to decided R1-C4: the corrected top-level `coverage = null/[]` cases pass. These are nested fields of an otherwise intact producer-generated coverage object; the correction's object-only validation does not cover their later use.
- All reproduced instances: ordinal-0 `coverage.metadata_inspections` and `.candidate_inspections`, each replaced with JSON `null`, `"TAMPER-SENTINEL"`, `[]` or `{}`. Both keys fail on a cursor-less seed read. A branch read does not use these counts and returns normally. The same `_seed` arithmetic handles continued ordinals, though those ordinals were not separately tampered in this probe.

Reproduction from SOURCE (artifacts are in OUT):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPATH=src:tests python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-repro-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-hostile-probe.py -k 'nested_stored_values or nested_coverage_http'
```

The probe updates real PostgreSQL with `UPDATE knowledge_query_results SET coverage=...::jsonb`, then calls `KnowledgeGraph.page`; the HTTP case uses `ReviewApp` and real loopback GET. Literal output (full owner results: `L2-hostile-results.log`; HTTP: `L2-http.log`):

```text
coverage.metadata_inspections None TypeError:unsupported operand type(s) for +: 'NoneType' and 'int':rows=(0, 0) ok:31:rows=(0, 0)
coverage.metadata_inspections 'TAMPER-SENTINEL' TypeError:can only concatenate str (not "int") to str:rows=(0, 0) ok:31:rows=(0, 0)
coverage.metadata_inspections [] TypeError:can only concatenate list (not "int") to list:rows=(0, 0) ok:31:rows=(0, 0)
coverage.metadata_inspections {} TypeError:unsupported operand type(s) for +: 'dict' and 'int':rows=(0, 0) ok:31:rows=(0, 0)
coverage.candidate_inspections None TypeError:unsupported operand type(s) for +: 'int' and 'NoneType':rows=(0, 0) ok:31:rows=(0, 0)
coverage.candidate_inspections 'TAMPER-SENTINEL' TypeError:unsupported operand type(s) for +: 'int' and 'str':rows=(0, 0) ok:31:rows=(0, 0)
coverage.candidate_inspections [] TypeError:unsupported operand type(s) for +: 'int' and 'list':rows=(0, 0) ok:31:rows=(0, 0)
coverage.candidate_inspections {} TypeError:unsupported operand type(s) for +: 'int' and 'dict':rows=(0, 0) ok:31:rows=(0, 0)
nested-coverage HTTP 503 content_state=source_free status=None error=unavailable
```

## S17-R2-L2-2 — Invalid typed saved continuation fields become a cursor error

- Class: `hostile-input` (C3.5, C3.7).
- Severity: MINOR. Synthetic input: real F1/F2Lite selection and genuine seed cursor, followed by SQL corruption of the saved scope.
- Location: `src/smi_knowledge/graph/pages.py:370` (`_continuation` catches raw shape errors but not the `EvidenceError` raised by `QueryScope` validation); `:393` translates that error to `invalid_graph_cursor`.
- Expected: contract AC6 / S17-G08 and the graph AGENTS wrong-shape invariant require `stored_state_unreadable` for unusable stored query JSON. `_continuation` documents explicitly that a saved “key or value of the wrong type fails the page closed.” S17-G08b requires exactly the four sanitized keys, as a normal result.
- Actual: the ordinal-0 owner read can use the intact `max_age_seconds`, so it admits these wrong-typed fields. Reconstructing the saved `QueryScope` then raises `invalid_knowledge_query_scope`. `_continuation` lets it through and `_pin` relabels it `invalid_graph_cursor`. The public page raises instead of returning the sanitized status. No row is written.
- New evidence relative to decided R1-C4 / E61: an unknown saved scope key is corrected and tested. A known key with the wrong value type follows another exception path and remains uncorrected.
- All reproduced wrong-type instances: `query_scope.limit = true`, `limit = "1"`, `text = []`, `platforms = true`, and `logical_terms = [1]`, each tested on the first seed continuation. The typed date mutation in the probe is not included in this finding.

Reproduction from SOURCE:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPATH=src:tests python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-continuation-repro-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-hostile-probe.py -k continuation_wrong_scope_value
```

Literal output (`L2-hostile-results.log`):

```text
.continuation.query_scope.limit True EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.limit '1' EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.text [] EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.platforms True EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.logical_terms [1] EvidenceError:invalid_graph_cursor:rows=(0, 0)
```

## Other probe coverage

- All five query JSON columns (`knowledge_graph_searches.scope`; result `query_scope`, `coverage`, `unknowns`; member `versions`) were SQL-replaced with `null`, boolean, a 5,000-digit integer and nesting depth 10,000, then read through both seed and branch `KnowledgeGraph.page`. All returned the four-key sanitized status with no new rows.
- Real cursor `knowledge_graph_pages.state`: null/boolean gave `invalid_graph_cursor`, a 5,000-digit integer gave the sanitized status, and a top-level nested array of depth 10,000 decoded and gave `invalid_graph_cursor`; no exception or write. No finding asserted for the latter decoder-bound distinction.
- Boolean, negative and very large numeric inspection controls were also exercised; no uncaught exception, and no separate candidate asserted without a more specific acceptance oracle.
- C1 text matching is explicitly not applicable in the approved contract: pages add no matching semantics, and the helper extraction preserves the old matching expression. The new surface has no CLI/path parser or filesystem save; the lens's abbreviated-flag, long-path and first-file-save-failure probes are not applicable. Page state is PostgreSQL-only.
- Probe scripts use real producer setup and SQL tampering, no mocked readers. Probe tests print outcomes rather than assert the incorrect behavior. Two owner probe tests and one HTTP probe test completed. Source `git status --short` remained empty. Database lease released to lead after the HTTP probe; no further database work performed.
