# S17 round 1, L3

Reviewed pinned HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a` against `d952b3da4ddb3351559a86db174db381552596ea..50e506211a6d17320387d0776664de8407bc5a26`. Source tree was read only; probes are in `L3/test_composition.py`. The source-verified runs printed and asserted these module paths before testing:

```text
loaded_source=/Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/pages.py
loaded_source=/Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/store.py
loaded_source=/Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/queries/store.py
```

## S17-R1-L3-1

- Class: `composition-order` (C2.4: item byte budget does not bound the response).
- Severity: BLOCKER — AC9's explicit response-size acceptance rule fails.
- Location: `src/smi_knowledge/graph/pages.py:390`, `:422` (unbudgeted repeated-ID list); `src/smi_review/graph_routes.py:100` (passes it into the real API envelope).
- Expected: contract AC9 says every page response with the accepted byte limit stays at or below 1,048,576 bytes. AC2 requires repeated entities to be listed, while AC9 requires normal page statuses to return HTTP 200. `docs/local-review.md`, Knowledge graph section, repeats the response-size guarantee.
- Actual: a seed continuation returns 16,000 repeated entity IDs, making the owner JSON alone 1,074,850 bytes although no node/relationship item is returned. The real route and API serializer reject it with HTTP 500 `response_too_large`. The item-only byte calculation never accounts for `repeated_entity_ids`.
- Real input: 32 observations, written through the existing `tests/test_graph_pages.py:Builder.post`, `CanonicalWriter.apply`, `IngestedEvidence.select_run`, and `KnowledgePublications.publish`. Each observation has 500 content captions and 500 author assertions, exactly the supported 1,000 selected fields. Sixteen groups of 500 content/author pairs repeat once. `GraphScope(member_limit=16)` divides these into two seed ordinals, with 16,000 distinct projected entity IDs in each. No source/query/member/page row is fabricated or tampered. The probe dispatches the installed `graph_page_routes` through the actual `ApiRouter.handle` and serializer.
- Reproduction: `L3/test_composition.py::test_seed_repeated_ids_fit_the_api_response_cap`. Source-verified managed run `review-20261203130413-56277`; literal log at `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130413-56277/stdout.log`:

```text
published_repeat=0
published_repeat=1
first_seed_cut=15950
repeated_entity_ids=16000
owner_response_bytes=1074850
http_status=500
http_error=response_too_large
E       assert 500 == 200
1 failed, 2 passed, 1 warning in 43.26s
```

  Run it again, under the lead's database slot, with:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L3/test_composition.py::test_seed_repeated_ids_fit_the_api_response_cap --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L3/pytest-tmp
```

- All proved instances: seed `repeated_entity_ids` and its installed API response path. No claim about other metadata lists is needed for this reproduction. Not on the decided list. Not pre-existing: the page method and route do not exist at the ticket baseline.

## S17-R1-L3-2

- Class: `composition-order` (validation precedence).
- Severity: MINOR — rare combined invalid-request/unreadable-state case.
- Location: `src/smi_knowledge/graph/pages.py:286` (full ordinal-0 read before cursor/branch checks at `:301` and `:309`).
- Expected: AC1's ordered checks stop at the first failure: cursor lookup/decode/binding is step 5; branch ID validation is step 6; query-result/member JSON decode is step 7. An unknown canonical cursor must give `invalid_graph_cursor`, and an incorrect derived branch ID must give `invalid_graph_branch`, before unreadable query/member JSON is considered. The validation-order paragraph in `docs/knowledge.md` states the same order.
- Actual: `_display` calls the full `KnowledgeQueries.read` at line 286. A decoder refusal in any ordinal-0 query/member JSON field returns normal `stored_state_unreadable` before either request refusal is evaluated.
- Real input: real F1 producer fixture and the exact tracked `tests/test_graph_pages.py:tamper_field` SQL path used by contract rows E54–E57; a 5,000-digit integer is inserted in each specified stored field, then `KnowledgeGraph.page` is called with an unknown canonical UUID or incorrect 64-hex branch ID. These are actual PostgreSQL/public-page calls, not stubbed owners or constructed internal state.
- Reproduction: `L3/test_composition.py::test_query_json_does_not_precede_invalid_cursor` and `::test_query_json_does_not_precede_invalid_branch`. Source-verified managed run `review-20261203130609-58576`; literal log at `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130609-58576/stdout.log`:

```text
knowledge_query_results.query_scope:invalid_cursor_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_results.coverage:invalid_cursor_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_results.unknowns:invalid_cursor_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_members.versions:invalid_cursor_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_results.query_scope:invalid_branch_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_results.coverage:invalid_branch_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_results.unknowns:invalid_branch_plus_unreadable_query=stored_state_unreadable
Fknowledge_query_members.versions:invalid_branch_plus_unreadable_query=stored_state_unreadable
E       AssertionError: assert 'stored_state_unreadable' == 'invalid_graph_cursor'
E       AssertionError: assert 'stored_state_unreadable' == 'invalid_graph_branch'
8 failed, 1 deselected, 1 warning in 4.98s
```

  Exact probe command:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L3/test_composition.py -k query_json --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L3/order-tmp
```

- All proved instances: `knowledge_query_results.query_scope`, `.coverage`, `.unknowns`, and `knowledge_query_members.versions`, each preceding both invalid cursor and invalid branch. Not on the decided list. Not pre-existing: the ordered page operation does not exist at the ticket baseline.

## Other probes and checks

- Read the baseline and new `KnowledgeGraph.read/search`, shared-support extraction, `_matches`, `graph_views.navigation_from_query`, HTML callers, graph migration/schema, route parser, bounded BFS, and staged suite/check records. No independent legacy-result regression found.
- Ran tracked-path `git grep` for `S17`, old graph limits and persistence/continuation statements. The remaining roadmap/traceability language is planning material covered by E21/KL4; no separate stale-prose candidate.
- The initial external pytest launch failed before collection because the managed runner did not preserve `PYTHONPATH`. A later run without source-path assertions is not used as finding evidence. All cited reproductions explicitly prepend pinned `src`/`tests` and verify the three loaded modules above.
- Depth-only variants of the validation-order probe did not reproduce; the proved variants use the contract's 5,000-digit integer.
