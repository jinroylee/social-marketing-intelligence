# S17 round 2 — Validator vote (blind third voter)

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/8bb39df08b6e4332bf6ed59d267e9943/tree; `git rev-parse HEAD` = 59021c06974bb875fb17d1f7fe91db234e071044 (equals the pinned SHA); `git branch --show-current` = (empty, detached HEAD). Product files equal 29c0fa3.
Own probes: OUT/validator-probes/v_probe.py, all run with
`PATH="$PATH:/opt/miniconda3/bin" PYTHONPATH=src:tests PYTHONDONTWRITEBYTECODE=1 <repo>/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed validator -- python -B -m pytest -c pyproject.toml -p no:cacheprovider -p conftest -q -s --basetemp=OUT/validator-probes/tmp OUT/validator-probes/v_probe.py -k <c1|c2>`
(managed runs validator-20261206231237-90601, -20261206231325-91478, -20261206231405-91950). I did not use the hunters' probe files. No full-suite rerun (record and log exist).

## C1 — seed `omitted_oversize` is uncapped; the page response exceeds the API cap

**Vote: REAL — MAJOR** (own_repro=true). Same class as accepted R1-C5: R1-C5 is PARTIAL against its instruction "Every seed page response … fits in 1,048,576 bytes at any `byte_limit` up to 786,432 and answers HTTP 200".

Severity: AC9 fails: "every page response, oversize items included, stays at or below the installed 1,048,576-byte response limit"; S17-R1-C5 (binding): "every page response stays at most 1,048,576 bytes". The input is reachable in this repository through public producers only (`EvidenceStore.save` stores any `ObservationDraft.coverage` dict and `_support` copies it into the support of every subject of the observation, so 4,000 oversize entities need 8 observations, not gigabytes). It is not synthetic. The result is a lasting HTTP 500 for that seed ordinal, not a degraded answer. MINOR is arguable only if you count "thousands of entities over 786 KB in one ordinal" as rare. I rate MAJOR because the contract names this input class ("oversize items included").

Own reproduction: 8 observations × 500 content/author pairs, each with coverage `{'note': 'c'*800_000}`, plus one older observation `('near','near-author','n'*784_000)` with coverage `{}`. All writes go through `EvidenceStore.save`, `CanonicalWriter.apply`, `IngestedEvidence.select_run` and `KnowledgePublications.publish`, with no SQL. `search(GraphScope(member_limit=9, entity_limit=1, kinds=('content',)), SERVER)`, then the owner page and the GET route:
```text
owner ok nodes 1 omitted 4000 item_bytes 785712 owner_json_bytes 1056783 list_truncation_keys ['repeated_entity_ids', 'unavailable_entity_ids', 'unavailable_relationship_ids']
HTTP 500 360 response_too_large
HTTP default byte_limit 500 360
```
With the default `byte_limit` (262,144) the first non-oversize item is held alone (AC7), so the response also fails. The control is the earlier run with 4 such observations (2,000 omitted IDs): HTTP 200 at 272,479 bytes. So the list length is the cause.
Code: `pages.py:423-425` appends every oversize ID. `_result` (`pages.py:555-560`) caps only `repeated_entity_ids` and the two `unavailable_ids` lists, and `omitted_oversize` goes out at full length (`pages.py:587`). Doc drift: `docs/knowledge.md:437` ("A seed page has items of at most 786,432 bytes and one capped list … So every page response … stays below") and `docs/local-review.md:497` are false for this input.
The budget is a second problem. A seed page of ordinal ≥ 1 can hold 2,000 repeated IDs (134,000 B), a near-cap item (≤ 786,432 B) and the omitted list together. So capping `omitted_oversize` at 2,000 as well (another 134,000 B) gives 1,054,432 B before the envelope, which is still over the cap. The cap must be set on the sum of the lists.
Branch pages are not affected: `_walk` adds at most `node_limit − 1` (≤ 99) new nodes and `relationship_limit` (≤ 50) edges per page, so ≤ 149 omitted IDs.

**CORRECTION INSTRUCTION C1**
- Behaviour (binding: AC9, S17-R1-C5): every seed page response, at every `byte_limit` from 4,096 to 786,432, answers HTTP 200 with `len(raw) <= 1_048_576`. Oversize items are still not returned and the other items are still returned (G07, S17-G07).
- Cap `omitted_oversize` (the first N of the sorted list) and add `list_truncation.omitted_oversize = {"count": <full number>, "truncated": <count > N>}`. This follows the S17-R1-C5 rule by analogy. The rule names only the repeated and unavailable lists, so the Answerer must confirm this way of capping; the response-cap outcome is binding. Choose N so that the worst seed page fits: 786,432 (items) + 67 × (2,000 repeated + N omitted) + the envelope ≤ 1,048,576. A non-binding example is N = 1,000 (201,000 B of IDs, about 61 KB left for the envelope). Another option is to lower both caps; it is also non-binding. Keep `result_statement.evidence.omitted_oversize` as the full count (non-binding).
- Put the cap in `_result` (`src/smi_knowledge/graph/pages.py`, with `_capped` and `ID_LIST_CAP` or a sibling constant; both symbols exist). Branch pages share the serializer and are under the cap in every case.
- Docs and contract: fix the arithmetic sentence of the "ID-list cap" paragraph in `docs/knowledge.md` (it must name every capped list that can share one seed page); the byte-rule sentence there and `docs/local-review.md:497` name the `omitted_oversize` cap. In a `chore(scratch)` commit, amend contract AC2 (selection), AC7 (byte rule, "its ID goes to `omitted_oversize`"), AC8 (`list_truncation` keys) and AC9. The G07 wording "lists its ID" then holds for the first N IDs. The Answerer must confirm this.
- Test first, `test_r2_c1_seed_omitted_oversize_ids_fit_the_api_response_cap` in `tests/test_graph_pages.py`, on the `stack` fixture with the route through `ReviewApp`/`running`. Input: the reproduction above. Expected for `GET …/pages?byte_limit=786432` and for `GET …/pages` (default): status 200, `len(raw) <= 1_048_576`, `data.status == 'ok'`, `data.nodes` = the single `near` content node, `data.omitted_oversize == sorted(all 4,000 oversize content IDs)[:N]`, `data.list_truncation.omitted_oversize == {'count': 4000, 'truncated': True}`, and `b'cccc' not in raw`. Add a second case, or an assertion on the documented constants, that shows the worst seed page (a full repeated list, a full omitted list and a near-cap item) fits. Its fixture is non-binding.
- Scope: `pages.py` (`_seed`/`_result` and the constants), the two doc paragraphs, the contract rows and the new test. Do not change `api/codes.py`, `api/contracts.py` `MAX_BYTES`, `ITEM_CAP`, the byte rule order (KL3), the client registry or branch traversal.

## C2 — stored query values still get past the fail-closed page contract (residual R1-C4)

**Vote: REAL — MINOR** (own_repro=true). R1-C4 is PARTIAL. All three subclaims are confirmed and none is refuted. They have one root cause: the page validates the stored ordinal-0 `query_scope` and the nested `coverage` values only in part, and too late.

Severity: AC6/S17-G08 fails: "a saved scope key that `QueryScope` does not accept … the whole page request fails closed … No driver, loader or projection exception leaves `page`". The input is SYNTHETIC ONLY (SQL tamper; no producer writes these shapes), so the ceiling is MINOR.

Own reproduction (F1 or F2Lite, SQL tamper of the ordinal-0 `knowledge_query_results` row):
```text
C2a metadata_inspections null seed: TypeError:unsupported operand type(s) for +: 'NoneType' and 'int' | branch: status=ok keys=31 | rows_unchanged True
C2a candidate_inspections "TAMPER-SENTINEL" seed: TypeError:unsupported operand type(s) for +: 'int' and 'str' | branch: status=ok keys=31 | rows_unchanged True
  (all 8 cases {null, str, [], {}} × both fields: TypeError escapes the seed page; branch ok)
C2a HTTP 503 source_free {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
C2b limit true ordinal0: status=ok keys=31 | continuation: EvidenceError:invalid_graph_cursor | continuation_rows_unchanged True
  (same for limit "1", text [], platforms true, logical_terms [1])
C2c seed_ordinal0 status=ok keys=31 | rows_unchanged False     <- normal page; issues a cursor row
C2c branch status=ok keys=31 | rows_unchanged True
C2c pinned_replay status=ok keys=31 | rows_unchanged False     <- ordinal 1 already pinned; writes a new manifest
C2c control unpinned_continuation status=stored_state_unreadable keys=4   <- the E61 path is fixed
```
Code: (1) `pages.py:443` adds `coverage.get('metadata_inspections', 0) + coverage.get('candidate_inspections', 0)` outside `_stored`. `_display` checks only that `coverage` is a dict. (2) `_continuation` (`pages.py:366-371`) catches only `_WRONG_SHAPE`, but `QueryScope.__post_init__` turns a bad value into `EvidenceError('invalid_knowledge_query_scope')`, and `_pin` maps that error to `invalid_graph_cursor`. This contradicts the `_continuation` docstring ("a saved key or value of the wrong type fails the page closed"). (3) The `QueryScope` key check runs only in `_pin` when a new ordinal is pinned. `run()` reads `origin['scope']` on every page and checks only `scan_bound`. Also, with a wrong-typed known key, the ordinal-0 seed read answers `ok`. `docs/knowledge.md:444` lists the unknown-key case as unreadable on the page path.

**CORRECTION INSTRUCTION C2 (one class instruction; covers C2.1, C2.2, C2.3)**
- Behaviour (binding: AC6, S17-G08, S17-G08b, row E61): for each listed tamper, every page (seed ordinal 0, seed continuation with the next ordinal pinned or not yet pinned, and branch) returns exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, writes no row and lets no exception out. The route gives HTTP 200 with `content_state` `source_free`.
- Layer 1, the ordinal-0 query scope: in `_Page.run`, right after `origin = self._display(...)` and before the scan-bound rule (step 3 of AC1, so the order of S17-R1-C1 is kept), rebuild the saved scope once, for example `_continuation_scope(origin['scope'], None)` (the symbol exists). Map `TypeError`, `KeyError`, `AttributeError` and `EvidenceError` with code `invalid_knowledge_query_scope` to `_Unreadable`. `_continuation` must map the same `EvidenceError` to `_Unreadable` and not let `_pin` turn it into `invalid_graph_cursor` (it must still map `_CONTINUATION_REFUSALS`, KL1). Non-binding: keep the rebuilt `QueryScope` and reuse it in `_continuation`.
- Layer 2, nested coverage values: in `_display`, also require that `metadata_inspections` and `candidate_inspections`, when present, are `int` and not `bool`; otherwise raise `_Unreadable`. Non-binding extension: `continuation` is `None` or `str`.
- Docs: the `stored_state_unreadable` bullet in `docs/knowledge.md` (line 444) adds "a saved scope value that `QueryScope` does not accept" and "a non-integer inspection count of `coverage`". Amend contract AC6 and row E61 the same way in a `chore(scratch)` commit.
- Test first, `test_r2_c2_stored_query_scope_and_coverage_values_fail_closed_on_every_page` in `tests/test_graph_pages.py`, parametrized. (a) F1: `coverage.metadata_inspections` and `coverage.candidate_inspections` each set to `null`, `"TAMPER-SENTINEL"`, `[]` and `{}`, on a seed page and a branch page. (b) F2Lite: first page, then `query_scope.limit` set to `true` or `"1"`, `text` set to `[]`, `platforms` set to `true` and `logical_terms` set to `[1]`, for the ordinal-0 seed page and the unpinned continuation. (c) F2Lite: first page, then the cursor page (which pins ordinal 1), then `query_scope || {"sentinel": "TAMPER-SENTINEL"}`, for the ordinal-0 seed page, the branch page of A1 and the replay of the first cursor. Expected for each: `assert_unreadable(result, search)`, `page_rows` unchanged around the call, and one HTTP case (`metadata_inspections` = `null`) that gives 200 with the 4 keys.
- Scope: `pages.py` (`run`, `_display`, `_continuation`, `_pin` error mapping only), the docs bullet, contract AC6/E61 and the new test. Do not change `smi_knowledge.queries`, `KnowledgeGraph.read`/`search`, the API codes or the AC1 order. Per harness v2.1 4.2, an accepted MINOR in round 2 becomes a known issue. This instruction is for the record or a later ticket.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
