# S17 round 2 merged candidates

Pinned head: 59021c06974bb875fb17d1f7fe91db234e071044.
Product correction head: 29c0fa3b9fbfe7893b4c9de22811cbc3c72ce660.
Baseline: d952b3da4ddb3351559a86db174db381552596ea.

Verification: 4 FIXED (C1/C2/C3/C6), 0 NOT FIXED, 2 PARTIAL (C4/C5). Both partial classes are included. L1/L2 and verifier C4 consolidate into C2; L3 and verifier C5 consolidate into C1. L4 has NO CANDIDATES. No decided item repeats without stated new evidence. Unproven static concerns are not promoted.

## C1 — Seed omitted-ID lists still violate the response cap

Lens(es): L3 plus independent accepted-finding verifier.
Tag: composition-order; behaviour-change; PARTIAL-R1-C5.
Proposed severity: MAJOR. Original R1-C5 accepted-table severity was MINOR (Validator column MAJOR); this candidate records new real public-producer evidence.
PRE-EXISTING: no.
Locations: src/smi_knowledge/graph/pages.py:423, :449, :555, :587; docs/knowledge.md:437; docs/local-review.md:497.

Expected: binding S17-R1-C5 and contract AC9 require every seed page response to stay at most 1,048,576 bytes and answer HTTP 200 at all allowed byte limits. AC7/G07 requires oversize items to be omitted while other items are returned.

Actual: repeated/unavailable lists are capped, but omitted_oversize is uncapped. A valid seed page with one returned node, 4,000 omitted IDs and 785,362 item bytes is already 1,056,433 bytes before its HTTP envelope. GET returns 500 response_too_large. The verifier independently produced 16,000 omitted IDs, zero items and a 1,075,042-byte page, also HTTP 500.

Real-or-synthetic: REAL public-producer input. All rows are written by EvidenceStore.save, CanonicalWriter.apply, IngestedEvidence.select_run and KnowledgePublications.publish, with no SQL tampering, mocked owners or live providers. L3 uses four observations each with 1,000 account subjects and admitted 800,000-character observation coverage; a fifth observation has one 784,000-character caption. GraphScope(member_limit=5, entity_limit=1) and GraphPageBounds(byte_limit=786432) are valid. Coverage copied into each subject makes it oversize without a multi-gigabyte fixture.

Decided-list check/new evidence: corrected repeated/unavailable cases remain fixed. This is another growing list combined with a permitted near-cap item. KL1-KL7 do not authorize response-cap violations; accepted C5/E62 did not exercise this combination.

All instances: shared seed path at ordinal 0 and every continued/retried ordinal accumulates all omitted IDs before _result. The serializer is shared by branch pages, but walk limits bound their omission lists; no branch failure claimed. Restarts have no omitted items. Both cited doc guarantees drift with this failure. Unreproduced concerns about seed_query_results/uncertainty are not findings.

Reproduction verbatim (from SOURCE; artifacts under OUT):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L3-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L3-cap-probe.py
```

Literal output:
```text
published group=0 subjects=1000
published group=1 subjects=1000
published group=2 subjects=1000
published group=3 subjects=1000
published group=4 subjects=1
owner status=ok nodes=1 omitted=4000 item_bytes=785362 page_bytes=1056433
HTTP status=500 bytes=360 error=response_too_large
E       AssertionError: AC9 every page response must stay within cap and answer HTTP 200
E       assert 500 == 200
1 failed, 1 warning in 17.55s
```

Baseline check: git show d952b3da4ddb3351559a86db174db381552596ea:src/smi_knowledge/graph/pages.py returned exit 128:
fatal: path 'src/smi_knowledge/graph/pages.py' exists on disk, but not in 'd952b3da4ddb3351559a86db174db381552596ea'.
The defective page path/arithmetic are introduced by this ticket. Existing owner JSON loaders are not claimed to be new defects. Full output: baseline-check.txt.


## C2 — Stored query values still bypass the fail-closed page contract

Lens(es): L1, L2 plus independent accepted-finding verifier.
Tag: hostile-input; spec-intent; test-gap; PARTIAL-R1-C4.
Proposed severity: MINOR (original accepted R1-C4 MINOR).
PRE-EXISTING: no.
Locations: src/smi_knowledge/graph/pages.py:249, :250, :367, :370, :393, :440.

Expected: contract AC6/S17-G08 requires the whole page to fail closed for unreadable stored query JSON, with no driver/loader/projection exception escaping. G08b/AC9 requires HTTP 200 and exactly {search_id, workspace_id, status:"stored_state_unreadable", checked_at}, no stored values and no row. AC6/docs/knowledge.md:444 expressly include a saved scope key that QueryScope does not accept. _continuation also documents wrong-type saved keys/values as fail-closed.

Actual/all reproduced instances:
1. Object-shaped coverage with metadata_inspections or candidate_inspections set to null/string/list/object passes _display, then raises TypeError in _seed arithmetic outside _stored. L1/L2 reproduce both operands at ordinal 0; verifier reproduces null/string/list at ordinals 0 and 1. Real HTTP gives 503 unavailable; rows remain unchanged. Branch reads do not use this arithmetic.
2. Known saved continuation scope keys with wrong-typed values (limit=true, limit="1", text=[], platforms=true, logical_terms=[1]) raise invalid_knowledge_query_scope during reconstruction, then become invalid_graph_cursor at _pin instead of the sanitized result. No row is written. This applies when the next seed ordinal must be pinned.
3. Unknown saved scope keys are rejected only during new-continuation reconstruction. Ordinary seed reads, branch reads and replay when the next ordinal is already pinned return source-bearing ok. Already-pinned replay writes another manifest. L1 reproduces every path on real PostgreSQL.

Real-or-synthetic: SYNTHETIC ONLY. Real producer fixtures are SQL-tampered; no normal producer is claimed to create these malformed fields. MINOR maximum. These are residual instances of accepted C4's incomplete stored-query validation/boundary, grouped for class-wide correction. Evaluate each instance and identify any subclaim not confirmed.

Decided-list check/new evidence: whole-container coverage/unknowns/query_scope/versions cases remain fixed. New evidence: nested arithmetic operands, known-key wrong-type reconstruction, and unsupported-key acceptance outside E61's one unpinned-continuation path. KL6 covers catalog association values, not these fields; KL7 covers static cursor-state bounds.

Reproduction 1 verbatim (nested fields and HTTP):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPATH=src:tests python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-repro-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-hostile-probe.py -k 'nested_stored_values or nested_coverage_http'
```

Literal output:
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

Reproduction 2 verbatim (wrong typed saved continuation):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPATH=src:tests python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-continuation-repro-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L2-hostile-probe.py -k continuation_wrong_scope_value
```

Literal output:
```text
.continuation.query_scope.limit True EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.limit '1' EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.text [] EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.platforms True EvidenceError:invalid_graph_cursor:rows=(0, 0)
continuation.query_scope.logical_terms [1] EvidenceError:invalid_graph_cursor:rows=(0, 0)
```

Reproduction 3 verbatim (unknown scope keys across readers, also nested values and two doc checks):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONPATH=src:tests PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -p no:cacheprovider -p conftest --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-managed-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-probe-stored.py tests/test_graph_pages.py::test_c6_data_model_count_and_dictionary_match_installed_tables tests/test_graph_pages.py::test_e21_absence_phrases_are_replaced > /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L1-managed.log 2>&1
```

Literal output:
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

Later-ordinal matrix: c4-count-probes.py and final-probes.log reproduce both count operands at ordinals 0 and 1 (12 cases, rows unchanged). Successful probe pytest exits that catch/log defective outcomes do not mean product conformance.

Baseline check: git show d952b3da4ddb3351559a86db174db381552596ea:src/smi_knowledge/graph/pages.py returned exit 128:
fatal: path 'src/smi_knowledge/graph/pages.py' exists on disk, but not in 'd952b3da4ddb3351559a86db174db381552596ea'.
The defective page path/arithmetic are introduced by this ticket. Existing owner JSON loaders are not claimed to be new defects. Full output: baseline-check.txt.

## Coverage and scheduling

Probe records: verify-r1.md, hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md. Plan gate: plan-gate.md. L3's 9,216 cyclic/self-loop traversal comparisons found no regression; L4 verified 92 dictionary/ERD entries, both relative CLAUDE symlinks and route error mappings. These checks do not prove universal absence of defects.

Every agent was fresh with no inherited context. Runtime allowed three active children and rejected the fourth hunter spawn; L4 started in the first freed slot after L2. All four lenses completed. Database commands were serialized through the managed review wrapper. Source unchanged. L1's non-managed doc-check execution deviation is recorded in hunt-L1.md; both checks were repeated successfully via the managed wrapper.
