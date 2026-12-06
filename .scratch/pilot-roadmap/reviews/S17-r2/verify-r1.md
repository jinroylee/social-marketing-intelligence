# S17 round 2 — independent verification of accepted C1–C6

Source pinned at `59021c06974bb875fb17d1f7fe91db234e071044`. Code correction head: `29c0fa3b9fbfe7893b4c9de22811cbc3c72ce660`. No product differences between those heads. Inspected correction range `50e506211a6d17320387d0776664de8407bc5a26..29c0fa3b9fbf` before full product range `d952b3da4ddb3351559a86db174db381552596ea..29c0fa3b9fbf`. Product-only scope; no prohibited scratch, credential or private role artifacts read. Plan gate: `plan-gate.md`.

## Per-accepted-finding result

| Accepted | Status | Original severity (tally; Validator) | Evidence |
|---|---|---|---|
| C1 order | FIXED | BLOCKER product decision; MINOR if REAL | AC1 step 3 and docs/knowledge.md:468 now name ordinal-0 read before scan/cursor/branch checks. pages.py:303–318 follows it. Focused runtime test exercises all three refusal requests for synthetic exclusion and undecodable coverage, with unchanged page rows. |
| C2 restart bounds | FIXED | BLOCKER; MAJOR | One `_limits` function at pages.py:523 feeds ordinary seed/branch, root-unavailable and both `_restarted` callers. `_restarted` zeros every actual/reached, preserving all seven limits. Runtime: branch withdrawal/expiry, seed withdrawal/expiry, plus a two-ordinal branch expiry (members.limit=2). Contract AC7/E60 and docs:443 agree. |
| C3 filtered projection count | FIXED | BLOCKER; MAJOR | pages.py:463 filters the cut members before `_project`, `_frontier`, and line 471 reports len(members). Runtime exact observation =1, unfiltered =3, zero matches =0 on root_unavailable. Other six bound counts statically traced below. Contract AC7 and docs:433 agree. |
| C4 wrong-shaped stored JSON | PARTIAL | MINOR; MINOR | All twelve accepted top-level cases pass on both ordinal 0 (installed tests) and a used ordinal 1 (external probe). Nested wrong-shaped `coverage.metadata_inspections` / `candidate_inspections` still escape as TypeError at pages.py:440. Reproduced candidate below, synthetic input, MINOR. |
| C5 response cap | PARTIAL | MINOR; MAJOR | Three requested ID lists are capped at 2,000 with full count/truncated and original stress tests pass. `omitted_oversize` is still uncapped; real producer APIs return a 1,075,042-byte page with 16,000 omitted IDs and zero items. Real loopback HTTP returns 500 response_too_large instead of 200; final literal evidence below. |
| C6 table dictionary | FIXED | MINOR; MINOR | Focused runtime test independently enumerates tracked SQL CREATE TABLE names, requires exactly 92, and compares every dictionary row with no duplicates and per-section counts. Contract E21, docs/data-model.md:26 and new four rows agree. |

## Bounds and stored-column coverage

Static trace of every bound: seed scan=metadata+candidate inspections, members=pinned display list length, projection_members=usable list length, nodes=returned list length, relationships/work=0, bytes=sum returned item sizes (pages.py:439–446). Branch scan=0; members=sum pinned lists across bound ordinals; projection_members=post-cut/exact-filter list; nodes/relationships=returned list lengths; work=walk inspected relationships; bytes=walk actual (pages.py:467–496). Root-unavailable keeps those input/projection counts and zeros item/work/byte counts; restart zeros all seven. No residual C3 miscount found on valid inputs. Malformed stored count inputs are the C4 residual, not a second C3 finding.

Stored JSON inventory: graph searches.scope decodes as text and reconstructs GraphScope at pages.py:303–306; query_results.query_scope/coverage/unknowns and query_members.versions pass through the driver/queries.read under `_stored` and display checks (235–259), and process owner read under the same boundary; every used later ordinal goes through `_ordinal`; seed continuation reconstructs saved scope under `_continuation`; graph_pages.state decodes as text then follows AC5 structural validation. Decode failures map via `_owner`/`_decode`; invalid decodable cursor state intentionally gives invalid_graph_cursor. All these loaders were inspected. Runtime in this verification covers top-level query-result/member shapes at ordinal 0 and 1; hostile graph-scope/state decode matrices remain static/test-source review plus supplied full-suite evidence, not independently rerun here. KL6 catalog association values and KL7 static-only restart state bounds remain accepted limitations.

## Complete growing-list inventory for C5

| Location/list | Bound or outcome | Verification |
|---|---|---|
| nodes, relationships and all nested item lists (attributes, metrics, support, unknowns, aliases, lineage/producer lists) | Item sum budget with first-item exception bounded by 786,432; oversize items become IDs | Static walk/seed trace; original C5 near-cap runtime test |
| repeated_entity_ids | first 2,000 IDs + full count/truncated | Runtime original 16,000-ID seed case |
| unavailable_ids.entity_ids and relationship_ids | first 2,000 each + count/truncated; mutually item-free on restart | Runtime seed restart and both branch lists |
| omitted_oversize | Seed loops through all matches before caps and returns all IDs; no list cap. Branch list bounded by per-call walk node/relationship limits | Runtime seed failure below; branch static |
| memberships.entity_ids/relationship_ids | Returned/omitted branch page IDs, bounded by walk limits | Static; existing test-source assertions |
| seed_query_results | seed one pair; branch one pair per pinned ordinal; projection member bound does not cap ordinal-list length | Static only; no independent failure claimed for this list |
| traversal kinds/platforms/namespaces/predicates/bases/observation_ids | max 10 each, max 100 chars/value; closed values/UUIDs where specified | Static GraphTraversal + HTTP parser |
| expiries | unique displayed-member expiries, seed <=100 members / branch <=1,000 projected members | Static `_result` + `_frontier`; original route tests |
| result_statement.uncertainty | distinct query-result unknown strings; real query producer emits a finite small vocabulary. Arbitrary stored valid-string tamper not size-bounded | Static only; no additional candidate claimed |
| result_statement.source_coverage.scope and nested lists | pinned QueryScope controls, validated/limited by owner on production writes | Static owner types |
| limitations and result_statement.limits | fixed five strings | Static |
| HTTP envelope allowed_actions | empty for this read | Static ApiRead/compose_governed/envelope |
| HTTP envelope frontier | fixed `knowledge` key with one digest; no further data-growing envelope list | Static route/contracts |

## Candidate S17-R2-review-1 — C5 residual: omitted IDs exceed the response cap

Class: C2 composition-order / C3 hostile-input size. C5 PARTIAL on real producer input; MAJOR by the instructed partial-correction rule for the original Validator MAJOR (original tally severity remains recorded as MINOR above).

Locations: src/smi_knowledge/graph/pages.py:423–425, :555–560 and :587; docs/knowledge.md:437 repeats the false universal guarantee. Binding: S17-R1-C5, contract AC9 (“every page response, oversize items included” <=1,048,576; seed response HTTP 200), G07 (oversize items omitted and other items returned).

Input is written using public real producers, with no SQL fabrication: EvidenceStore.save an ObservationDraft with free-form coverage, CanonicalWriter.apply 500 content/author pairs per observation, IngestedEvidence.select_run, KnowledgePublications.publish, 16 observations, graph.search(GraphScope(member_limit=16)), then page(byte_limit=786432). Public EvidenceStore.save is documented at docs/architecture.md:106; ObservationDraft.coverage is a free-form dict, src/smi_ingestion/contracts.py:52. The large coverage makes each projected entity oversize; this uses the same multi-subject producer shape as accepted C5/E62.

Literal owner output from residual run:

```text
C5 public page {"bounds": {"bytes": {"actual": 0, "limit": 786432, "reached": false}, "members": {"actual": 16, "limit": 16, "reached": false}, "nodes": {"actual": 0, "limit": 50, "reached": false}, "projection_members": {"actual": 16, "limit": 16, "reached": false}, "relationships": {"actual": 0, "limit": 0, "reached": false}, "scan": {"actual": 32, "limit": 5000, "reached": false}, "work": {"actual": 0, "limit": 0, "reached": false}}, "list_truncation": {"repeated_entity_ids": {"count": 0, "truncated": false}, "unavailable_entity_ids": {"count": 0, "truncated": false}, "unavailable_relationship_ids": {"count": 0, "truncated": false}}, "nodes": 0, "omitted_oversize": 16000, "page_bytes": 1075042, "status": "ok"}
```

All instances: the uncapped seed `_seed` path is shared by ordinal 0 and every continued/retried ordinal; first/continued seed pages can both have an arbitrary number of oversized matches. Branch omitted lists have finite walk caps; restarts return no omitted IDs. The three corrected repeated/unavailable lists are fixed. `seed_query_results` and arbitrary stored uncertainty strings are recorded as static unproven cap concerns only.

## Candidate S17-R2-review-2 — C4 residual: nested coverage counts escape fail-closed boundary

Class: C3 hostile-input (stored JSON shape). C4 PARTIAL, MINOR; SQL-tampered input is synthetic. Location src/smi_knowledge/graph/pages.py:440, validation at :250 checks only that coverage is an object. Binding contract AC6/S17-G08 says no driver, loader or projection exception leaves page and unreadable stored page data yields the fixed four-key status. A coverage object with an unreadable count reaches unchecked arithmetic after `_stored` returns.

Literal initial probe output:

```text
C4 nested coverage metadata_inspections [] RAISED TypeError can only concatenate list (not "int") to list
C4 nested coverage metadata_inspections "bad-count" RAISED TypeError can only concatenate str (not "int") to str
C4 nested coverage metadata_inspections null RAISED TypeError unsupported operand type(s) for +: 'NoneType' and 'int'
```

The exact tamper is `UPDATE knowledge_query_results SET coverage=jsonb_set(coverage,'{metadata_inspections}',%s::jsonb) WHERE id=(SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s)` with `[]`, `"bad-count"`, `null`. Page rows remain unchanged. Expected the four-key `stored_state_unreadable` result. All instances: both operands `metadata_inspections` and `candidate_inspections` in every seed ordinal use line 440; branch pages do not perform that arithmetic. Final focused matrix covers both operands and ordinals 0 and 1. The accepted top-level invalid coverage/unknowns/query_scope/versions instances are fixed, including used later ordinals.

## Execution evidence and limits

- Managed correction tests: `review-20261206220325-53377`, 23 passed / 154 deselected / exit 0, 60.41s. Command: `python -B -m pytest tests/test_graph_pages.py -k 'test_c1_ or test_c2_ or test_c3_ or test_c4_ or test_c5_ or test_c6_' -q -p no:cacheprovider --basetemp=OUT/pytest-base`. Exact outer command/log: focused-tests-command.log.
- First external probe collection needed explicit `-c pyproject.toml` because the artifact path otherwise changed pytest's root/import path. This was a setup failure with no tests executed.
- Residual managed run `review-20261206220617-55071`: 16 passed, 1 failed in 124.04s. Passing probes: 12 later-ordinal shape cases, 3 logged nested-count exceptions, one multi-ordinal restart. C5 owner cap violation reproduced; HTTP helper failed at its client timeout, so no HTTP status claimed from this run. Exact invocation: residual-probes-command.log; source: residual-probes.py. Final rerun increases only the probe client timeout, leaving product timeouts unchanged.
- Final run `review-20261206220914-56352`: 13 passed / 16 deselected / exit 0 in 120.08s. Twelve expected-TypeError matrix cases and one real producer C5 stress case completed; final-probes.log retains literal output. The tests intentionally record the defective outcomes; their pass count does not mean product conformance.
- Supplied full-suite log: 5679 passed in 3558.45s, not rerun. Supplied check record for 29c0fa3: valid/source_unchanged, exit 1 guard-only, python/node not_run; the two expected PROTECTED_CHANGE diagnostics are authorized known-close requirements, not findings. No full suite, live provider or protected-source mutation performed here.
- `git status --short` remains empty. No product files changed.


## Final evidence and handoff

Final C5 HTTP literal output (correlation/time are actual run values):

```text
C5 HTTP {"body": {"allowed_actions": [], "api_version": 1, "checked_at": "2026-12-06T13:11:18.176927+00:00", "content_state": "source_free", "correlation_id": "f987cd81-f8a3-4019-aeda-4a4e4221806e", "data": {}, "display_valid_until": null, "error": {"code": "response_too_large", "next_action": "configure", "phase": "request", "retry_kind": "configuration-required"}, "frontier": null, "kind": "error"}, "bytes": 360, "status": 500}
```

Final C4 matrix literal outputs are in `final-probes.log`: both count operands × `[]`, `null`, `"bad-count"` × ordinal 0/1 each raise TypeError, and each verifies page-row counts unchanged. C4 original top-level accepted shape matrix remains fixed for both page kinds and ordinals.

Exact successful final reproduction command (all caches/temp files outside source; no `uv --active`):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/c4-count-probes.py /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/residual-probes.py -k 'test_c4_count_shape or test_c5_omitted_ids_response_cap' -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/final-probe-base
```

All run stdout copied into this dispatch (`focused-tests.log`, `residual-probes.log`, `final-probes.log`) beside exact outer command logs and replayable external probe sources. Initial collection failure and initial client-timeout failure are preserved separately in command logs; neither is presented as a product failure. No further hunting performed.

Final status counts: **4 FIXED, 0 NOT FIXED, 2 PARTIAL**. Two reproduced residual candidates: **C5 real producer response-cap violation**, **C4 synthetic stored nested-count TypeError**. Runtime: 23 installed correction cases passed; residual run 16 passed / 1 client-timeout failure; final run 13 passed. Original 5679-pass full suite is supplied evidence only.

Managed review database lease released on completion of `review-20261206220914-56352`; parent notified. Final source `git status --short` empty. No further DB work planned.
