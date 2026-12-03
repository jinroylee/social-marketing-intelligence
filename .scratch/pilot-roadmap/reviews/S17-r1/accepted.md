# S17 round 1 accepted findings (reviews/S17-r1/)

Tally: `python3 tools/tally.py reviews/S17-r1` (12 Claude votes, 1 Validator vote). Answerer decisions of this round: answers/S17-r1-ans-decisions.md (cards in reviews/S17-r1-cards.md). Binding lines: reviews/S17-constraints.md (S17-R1-C1, S17-R1-C2, S17-R1-C5, S17-R1-C6). Round 1: every accepted finding goes to the Implementor. Validator extras that go beyond the contract and the constraints are marked non-binding.

| ID | Tally | Tally severity | Validator severity | Result |
|---|---|---|---|---|
| C1 | ANSWERER (PRODUCT DECISION) | BLOCKER | n/a (MINOR if ruled REAL) | decided (a): keep the code; amend the text and the docs; add a test |
| C2 | ACCEPT | BLOCKER | MAJOR (SPREAD of 1 level) | fix; decided (a) |
| C3 | ACCEPT | BLOCKER | MAJOR | fix |
| C4 | ACCEPT | MINOR | MINOR | fix |
| C5 | ACCEPT | MINOR | MAJOR | fix; decided (a) |
| C6 | ACCEPT | MINOR | MINOR | fix; decided (a) |

## C1 — order of the checks (reviews/S17-r1/candidates.md C1)
Answerer decision S17-R1-C1 (binding). RULE: Keep the code; the contract order text and the docs state that the read of the first seed page comes first and its refusals can come before the scan-bound, cursor and branch-ID checks, and a test fixes this order.
Reproduction: a search over synthetic evidence, then `page(..., include_synthetic=False)` with `bounds=GraphPageBounds(scan_bound=1)`, with an unknown cursor UUID, and with a wrong `branch_id`: each gives `synthetic_evidence_excluded`. A damaged ordinal-0 `coverage`, `unknowns` or `query_scope` gives `stored_state_unreadable` for the same three requests.
**CORRECTION INSTRUCTION C1 (Validator, reading A)**
- Keep `pages.py` as it is; this is consistent with the Answerer rule S17-R1-C1.
- Amend the AC1 order text in contracts/S17-contract.md and the sentence at `docs/knowledge.md:466` so that the read of seed ordinal 0 (its synthetic check and the decode of its query-result and member JSON) comes before the scan-bound rule, the cursor and the branch ID; this is consistent with the rule.
- Test first, `test_c1_ordinal_zero_read_precedes_the_scan_bound_rule` in `tests/test_graph_pages.py`: (i) a synthetic search with the three requests gives `synthetic_evidence_excluded` for each; (ii) F1 with `tamper_field(f1,'knowledge_query_results','coverage','9'*5000)` and the same three requests gives the exact 4-key `stored_state_unreadable` result for each; `page_rows` unchanged; plus a doc assertion; consistent with the rule.
- Reading B of the Validator (a new queries reader) is superseded by the Answerer decision. Do not change `smi_knowledge.queries`.

## C2 — restart pages report zero limits (candidates.md C2)
Answerer decision S17-R1-C2 (binding). RULE: A restart page reports the same limits as a normal page of the same kind, with all counts 0 and all "reached" flags false.
Reproduction: F1, `GraphTraversal(max_hops=3, relationship_limit=1)`, `GraphPageBounds(projection_member_limit=321, byte_limit=8192)`, first page, `evidence.revoke(<observation of the first returned relationship>)`, page with the cursor: `bounds.scan.limit`, `members.limit`, `projection_members.limit`, `nodes.limit`, `relationships.limit` and `work.limit` are all 0. The seed restart (search with `member_limit=1`, revoke the displayed observation, seed cursor) does the same.
**CORRECTION INSTRUCTION C2 (Validator)**
- A `restart_required` page reports the same limits as a normal page of the same kind; this is consistent with the Answerer rule.
- Branch restart limits: `scan` = saved scan bound, `members` = the saved member limit, `projection_members` = `projection_member_limit`, `nodes`, `relationships` and `work` = the `GraphTraversal` limits, `bytes` = `byte_limit`; all counts 0 and all "reached" false (superseded: the Validator's non-zero `members` and `projection_members` counts are replaced by the Answerer rule, all counts 0).
- Seed restart limits: `scan` = saved scan bound, `members` = saved `member_limit`, `projection_members` = saved `member_limit`, `nodes` = saved `entity_limit`, `bytes` = `byte_limit`; counts 0, "reached" false (superseded: the Validator's non-zero seed counts are replaced by the Answerer rule).
- Implement it by passing the limits into `_restarted` (callers `_seed` and `_branch`); consistent with the rule.
- Test first, `test_c2_restart_pages_report_their_limits`: the branch input above gives `scan {limit:5000, actual:0, reached:false}`, `projection_members {limit:321, actual:0, reached:false}`, `relationships {limit:1, actual:0, reached:false}`, `work {limit:5000, actual:0, reached:false}`, `bytes {limit:8192, actual:0, reached:false}`; the seed input gives `scan.limit == 5000`, `members.limit == 1`; the expired-cursor path gives the same limits; consistent with the rule.
- Keep no items, `cursor: null`, no new row, `unavailable_ids`, `current_coverage`, statuses and codes unchanged; this is consistent with the Answerer rule.

## C3 — exact observation filter counts the unfiltered cut (candidates.md C3)
No Answerer decision. Reproduction: F1, `root_id=A1`, `GraphTraversal(max_hops=3, observation_ids=(O1,))`: `bounds.projection_members == {limit:500, actual:3, reached:false}` and `current_coverage.permitted_members == 1`.
**CORRECTION INSTRUCTION C3 (Validator)**
- On a branch page, `bounds.projection_members.actual` is the number of members after the cut and after the exact `observation_ids` filter (the list that `_project` and `_frontier` receive). `limit` stays `projection_member_limit`. `reached` stays as it is.
- Test first, `test_c3_exact_observation_filter_counts_only_projected_members`: F1, `page(root_id=A1, traversal=GraphTraversal(max_hops=3, observation_ids=(O1,)))` gives `projection_members == {limit:500, actual:1, reached:false}` and `current_coverage.permitted_members == 1`; near-miss control: the same page without `observation_ids` gives `actual == 3`.
- Scope: `pages.py` around line 440 only. Seed pages, `members.actual` and the frontier stay as they are.

## C4 — wrong-shape stored query JSON escapes the page boundary (candidates.md C4; input is synthetic, partly pre-existing)
No Answerer decision. Reproduction (SQL tamper on ordinal 0, seed and branch pages): `coverage` null gives AttributeError; `unknowns` null gives TypeError; `unknowns` as a string is accepted and its characters are shown; `query_scope` `{}` gives KeyError; member `versions` `[]` gives TypeError.
**CORRECTION INSTRUCTION C4 (Validator)**
- For a stored `query_scope`, `coverage`, `unknowns` or member `versions` of a used ordinal that decodes but has the wrong shape, `page` returns exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, writes no row and shows no stored value; the route gives HTTP 200 with `content_state` `source_free` (contract AC6, S17-G08, S17-G08b).
- In `pages.py` only: (1) `_owner` also maps the `TypeError`, `KeyError` and `AttributeError` of the stored-JSON loaders to the unreadable result (non-binding: limit it to the read calls); (2) after each `_display`, check that `coverage` is a dict and `unknowns` is a list of strings; else unreadable.
- Test first, `test_c4_wrong_shaped_stored_query_json_fails_closed`, parametrized over `coverage` in {null, []}, `unknowns` in {null, true, "TAMPER-SENTINEL"}, `query_scope` in {null, [], {}}, member `versions` in {null, [], {}} on ordinal 0 of F1, for a seed page and a branch page: result keys equal the four keys; status `stored_state_unreadable`; the sentinel and `alpha-handle` are not in the result; `page_rows` unchanged; one HTTP case with `coverage` null gives 200 and the four keys.
- Do not change `smi_knowledge.queries`, `KnowledgeGraph.read`, `search` or any API code.

## C5 — repeated entity IDs break the response cap (candidates.md C5)
Answerer decision S17-R1-C5 (binding). RULE: Cap the repeated-entity-ID list and the unavailable-entity-ID list at a fixed, documented number so that every page response stays at most 1,048,576 bytes, and give each capped list a count field and a "truncated" flag.
Reproduction: 32 observations with 500 subjects each; the subjects of observations 16 to 31 repeat those of 0 to 15; `search(GraphScope(member_limit=16), SERVER)`, then the seed cursor through the real route: 16,000 `repeated_entity_ids`, 1,074,850 bytes, HTTP 500 `response_too_large`. The seed-restart list `unavailable_ids.entity_ids` has the same problem.
**CORRECTION INSTRUCTION C5 (Validator)**
- Every seed page response, a seed restart included, fits in 1,048,576 bytes at any `byte_limit` up to 786,432 and answers HTTP 200; this is consistent with the Answerer rule.
- Cap `repeated_entity_ids` and the seed-restart `unavailable_ids.entity_ids` at a fixed number; give each a count field and a "truncated" flag; document the cap in `docs/knowledge.md` and amend AC2 in the contract; this is consistent with the Answerer rule. The Validator's example of 2,500 IDs and its field names `repeated_entity_count` and `repeated_truncated` are non-binding; choose the number so the worst case stays below the limit with the envelope.
- Test first, `test_c5_seed_repeated_ids_fit_the_api_response_cap`: the input above gives HTTP 200, `len(raw) <= 1_048_576`, `data.status == 'ok'`, `data.nodes == []`; seed-restart variant: after the first page revoke one observation of ordinal 0, then GET the cursor: HTTP 200, `len(raw) <= 1_048_576`, status `restart_required`; consistent with the rule.
- Keep `api/codes.py`, the client registry, the API `MAX_BYTES`, the item byte rule (KL3) and the oversize rule (G07) unchanged; this is consistent with the Answerer rule.

## C6 — installed table count in docs/data-model.md (candidates.md C6; pre-existing gap)
Answerer decision S17-R1-C6 (binding). RULE: Change the count in docs/data-model.md to the real number of installed tables (92), add the four missing dictionary rows, and amend the contract row and the test to match.
Reproduction: `git grep` of `CREATE TABLE` in tracked `src/**/*.sql` gives 92 distinct tables; `docs/data-model.md:26` says 88; the dictionary has no row for `knowledge_query_pages`, `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs`.
**CORRECTION INSTRUCTION C6 (Validator)**
- `docs/data-model.md:26` states 92 installed tables and the dictionary has one row for each table; this is consistent with the Answerer rule.
- Amend contract row E21 (literal "88" becomes 92) in its own `chore(scratch)` commit and update the S17 assertion at `tests/test_graph_pages.py:1261` (a new S17 test); consistent with the rule.
- Test first, `test_c6_data_model_count_and_dictionary_match_installed_tables`: the distinct `CREATE TABLE` names of tracked `src/**/*.sql` equal the dictionary rows, and the document states `all {n} installed tables` with n that count; consistent with the rule.
- Scope: `docs/data-model.md`, contract row E21 and that one test. No schema change; this is consistent with the Answerer rule.
