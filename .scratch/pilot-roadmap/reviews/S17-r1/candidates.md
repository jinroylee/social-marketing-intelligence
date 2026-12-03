# S17 round 1 candidates

Pinned source HEAD: 39e2f5d92e856da2e6296dc18b9eeb144c15f91a.
Scope: git diff d952b3da4ddb3351559a86db174db381552596ea 50e506211a6d17320387d0776664de8407bc5a26 -- src tests tools docs pyproject.toml implementation-roadmap.

L1/L2/L3 started together; L4 started as the first child slot freed, per coordinator authorization. Six candidates after merging L1-1, L3-2 and L4-1 into C1. No decided findings re-reported without new evidence. Baseline command evidence is in baseline-evidence.txt. This file contains no votes.

## C1 — The ordered validation is bypassed by the full ordinal-0 read

Lenses: L1, L3, L4
Tag: composition-order / spec-intent / doc-drift
Proposed severity: MAJOR
PRE-EXISTING: NO

Baseline check: graph/pages.py is absent at d952b3d (`git show` exits 128); the page operation and its ordered refusals are new. Decided-list check: no decided finding covers eager query reads. KL1 concerns pinning a new seed ordinal under another actor/mode and does not cover these refusals. Evidence includes a real supported synthetic-evidence flag; separate SQL corruption variants are synthetic and do not raise the candidate above the real variant severity.

- Class: `spec-intent` / C2 composition-order.
- Location: `src/smi_knowledge/graph/pages.py:286` (before the checks at 292, 301 and 309).
- Expected: contract AC1 fixes the lookup-dependent order: scan-bound rule (step 4), cursor lookup/state/binding (step 5), branch ID (step 6), then used query-result/member JSON (step 7). AC5 says an unknown cursor UUID gives `invalid_graph_cursor`. AC1 says a mismatched scan bound gives `invalid_graph_page` and a wrong derived branch gives `invalid_graph_branch`. E10 requires `synthetic_evidence_excluded` for a synthetic search read without synthetic visibility; it does not exempt that read from the earlier checks.
- Actual: `run()` first calls the full public query display read. On a search that contains synthetic evidence, this raises `synthetic_evidence_excluded` before any of those three checks, even when their inputs are invalid. This also changes the route's outcome from the required 400 `invalid_request` to the fallback 503 `unavailable` (the mapping is in `graph_routes.py:85–89`).
- Input is **real**: `Builder.post(..., synthetic=True)` uses the real evidence/canonical/publication owners, then public `KnowledgeGraph.search(..., include_synthetic=True)` creates the saved search. The page calls use the documented public arguments, with default `include_synthetic=False`; no database tamper, mocked owner or fabricated stored row is used. The term synthetic here describes the application's supported evidence flag, not an unreachable review fixture.
- All reproduced instances: (1) `bounds=GraphPageBounds(scan_bound=1)` beside saved 5000; (2) an unknown canonical UUID cursor; (3) a structurally valid wrong `branch_id` with a valid-shaped root. All three return the synthetic exclusion rather than their earlier required error. They share the same unconditional ordinal-0 read.
- Reproduction: `OUT/L1/test_l1.py::test_precedence_synthetic_search`, managed command below; literal output:

```text
PRECEDENCE_ACTUAL {"scan-mismatch":"synthetic_evidence_excluded","unknown-cursor":"synthetic_evidence_excluded","wrong-branch":"synthetic_evidence_excluded"}
PRECEDENCE_ROWS_UNCHANGED True
E       AssertionError: assert {'scan-mismat...nce_excluded'} == {'scan-mismat...graph_branch'}
E         {'scan-mismatch': 'synthetic_evidence_excluded'} != {'scan-mismatch': 'invalid_graph_page'}
E         {'wrong-branch': 'synthetic_evidence_excluded'} != {'wrong-branch': 'invalid_graph_branch'}
E         {'unknown-cursor': 'synthetic_evidence_excluded'} != {'unknown-cursor': 'invalid_graph_cursor'}
```

This is not KL1: no seed continuation is attempted and no different actor or synthetic mode is attempting to pin a new ordinal. The earlier validation failure is masked before cursor lookup.

`OUT` is `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review`.

Run only while holding the review lead's exclusive database slot (permission granted before this run):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/test_l1.py -s -q
```

Managed run: `review-20261203130201-53107`. Full literal output: `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130201-53107/stdout.log`. Result: `2 failed, 1 warning in 1.86s`. The warning is the disabled cache provider's unknown `cache_dir` config option, not a product finding. Both test schemas were dropped by fixture cleanup. The DB slot was released immediately after completion.

Additional reproduction (L3):
- Class: `composition-order` (validation precedence).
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

Additional reproduction (L4):
- Class: `doc-drift` / `composition-order`.
- Locations: `src/smi_knowledge/graph/pages.py:286`; contrary documentation `docs/knowledge.md:466`. The skipped refusal checks are `pages.py:292`, `pages.py:301` and `pages.py:309`.
- Expected: contract AC1, Order steps 4–7, and `docs/knowledge.md:466` require the scan-bound refusal, cursor lookup/binding and branch-ID refusal before decoding the stored query-result/member JSON. Stop at the first failure. Thus, unreadable ordinal-0 `unknowns` must not replace an earlier `invalid_graph_page`, `invalid_graph_cursor` or `invalid_graph_branch` refusal.
- Actual: `run()` calls `_display()` for ordinal 0 before any of those checks. `KnowledgeQueries.read` loads the whole result row (including `unknowns`); `_owner` converts its decoder failure into `_Unreadable`, and `run_page` returns `stored_state_unreadable`. All three documented earlier refusals are masked. This is a public owner result mismatch and makes the new validation-order sentence inaccurate.
- Input classification: F1 is produced by the real public owners through `tests/test_graph_pages.py:F1`; the request parameters use the public `KnowledgeGraph.page` method. The unreadable stored JSON is installed by SQL as in contract E56, rather than generated by an ordinary application producer. Treat the corrupt persisted value as synthetic for the severity cap. No owner or projection is stubbed.
- Reproduction artifact: `L4/test_order_probe.py`. It builds F1, changes only ordinal-0 `knowledge_query_results.unknowns` to `{"bad": <5000-digit integer>}`, and then submits an unknown canonical-UUID cursor, a differing scan bound, and an incorrect 64-hex branch ID in turn. It also checks that neither page table gains a row.
- Command (after the lead granted the exclusive DB slot):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L4/test_order_probe.py
```

Literal probe output (managed run `review-20261203130713-59448`, exit 0):

```text
unknown_cursor: expected=error:invalid_graph_cursor, actual=status:stored_state_unreadable
wrong_scan_bound: expected=error:invalid_graph_page, actual=status:stored_state_unreadable
wrong_branch_id: expected=error:invalid_graph_branch, actual=status:stored_state_unreadable
rows_unchanged=True
.
1 passed, 1 warning in 1.68s
```

The passing probe asserts the observed wrong outcomes, not compliance. The warning was an unknown pytest `cache_dir` config option because cacheprovider was disabled. All instances reproduced: scan-bound, cursor and branch-ID precedence. The same eager read also decodes ordinal-0 `query_scope`, `coverage` and member `versions`; those additional fields were not separately tampered in this probe. This point is not on the decided list. PRE-EXISTING: no (`page` and this documented order are new in S17).

## C2 — Restart pages replace requested and saved bounds with zero

Lenses: L1
Tag: spec-intent / composition-order
Proposed severity: MAJOR
PRE-EXISTING: NO

Baseline check: graph/pages.py and _restarted do not exist at d952b3d. No decided point permits zero restart bounds; KL5 concerns issued IDs, not limits.

- Class: `spec-intent` / C2 composition-order.
- Location: `src/smi_knowledge/graph/pages.py:496`.
- Expected: AC7 says **every page** returns independent bounds. `scan.limit` is the saved scan bound; branch `projection_members.limit` is the explicit projection member limit; branch `nodes`, `relationships` and `work` limits are the `GraphTraversal` values; seed limits use the saved member/entity limits. AC6 makes `restart_required` a normal page result and does not waive AC7. `docs/knowledge.md` repeats that `bounds` reports each limit, actual and reached.
- Actual: `_restarted()` replaces all six non-byte limits with zero, drops the already computed member/projection counts and reports all reached flags false. A real support withdrawal makes an explicitly requested `projection_member_limit=321`, `relationship_limit=1`, `work_limit=5000` and saved scan limit 5000 all appear as zero. Seed restart does the same to its saved limits.
- Input is **real**: fixture F1 uses real producers; `EvidenceStore.revoke()` withdraws the observation actually supporting the first returned relationship, then the public page method consumes its cursor. A second public search with `member_limit=1` issues a seed cursor; revoking its displayed observation reproduces the seed instance. No SQL tamper or mocked data is used.
- All instances: both callers of `_restarted()` (`_seed` and `_branch`), whether caused by policy-frontier change or expiry. The same constructor unconditionally zeros their bounds. The probe reproduces both policy-change instances.
- Reproduction: `OUT/L1/test_l1.py::test_restart_bounds`, managed command below; literal output:

```text
RESTART_STATUS restart_required
RESTART_BOUNDS {"bytes":{"actual":0,"limit":8192,"reached":false},"members":{"actual":0,"limit":0,"reached":false},"nodes":{"actual":0,"limit":0,"reached":false},"projection_members":{"actual":0,"limit":0,"reached":false},"relationships":{"actual":0,"limit":0,"reached":false},"scan":{"actual":0,"limit":0,"reached":false},"work":{"actual":0,"limit":0,"reached":false}}
RESTART_ROWS_UNCHANGED True
SEED_RESTART_STATUS restart_required
SEED_RESTART_BOUNDS {"bytes":{"actual":0,"limit":262144,"reached":false},"members":{"actual":0,"limit":0,"reached":false},"nodes":{"actual":0,"limit":0,"reached":false},"projection_members":{"actual":0,"limit":0,"reached":false},"relationships":{"actual":0,"limit":0,"reached":false},"scan":{"actual":0,"limit":0,"reached":false},"work":{"actual":0,"limit":0,"reached":false}}
>       assert restarted['bounds']['scan']['limit'] == 5000
E       assert 0 == 5000
```

No decided point permits zero restart bounds. KL5 concerns which issued IDs a seed restart compares, not bounds.

`OUT` is `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review`.

Run only while holding the review lead's exclusive database slot (permission granted before this run):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/test_l1.py -s -q
```

Managed run: `review-20261203130201-53107`. Full literal output: `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130201-53107/stdout.log`. Result: `2 failed, 1 warning in 1.86s`. The warning is the disabled cache provider's unknown `cache_dir` config option, not a product finding. Both test schemas were dropped by fixture cleanup. The DB slot was released immediately after completion.

## C3 — Exact observation filtering leaves projection actual at its unfiltered count

Lenses: L1
Tag: spec-intent / composition-order
Proposed severity: MAJOR
PRE-EXISTING: NO

Baseline check: graph/pages.py and the per-page bounds result do not exist at d952b3d. No decided point covers this projection count. This candidate asks whether AC3 narrowing and AC7 actual require the filtered count; voters should assess the contract definitions as well as the claimed mismatch.

- Class: `spec-intent` / C2 composition-order.
- Location: `src/smi_knowledge/graph/pages.py:440`.
- Expected: AC3 says exact `observation_ids` **narrow the branch projection**. AC7 says `bounds.projection_members.actual` is the members in that branch projection. With F1 and `observation_ids=(O1,)`, only O1 is projected, so the actual projection member count is 1. This is the same real source-filter path as E01, with its independent bound inspected too.
- Actual: the page passes the filtered `members` list into `_project` and `_frontier`, and correctly reports `current_coverage.permitted_members=1`, but reports `projection_members.actual=3` from `len(kept)` before the exact observation filter. Thus the explicit filter changes projection and support while its projection work report still counts O2 and O3 as projected members.
- Input is **real**: unmodified fixture F1, created by the contract's real producers, public `page(root_id=A1, traversal=GraphTraversal(max_hops=3, observation_ids=(O1,)))`; no tampering or mocks.
- All instances: the branch path with an exact observation filter that removes at least one member of `kept`, including a filter that removes all of them; seed pages have no traversal observation filter and do not use this count.
- Reproduction: the first public call in `OUT/L1/test_l1.py::test_restart_bounds`, managed command below; literal output:

```text
EXACT_FILTER_PROJECTION_BOUND {"actual":3,"limit":500,"reached":false}
EXACT_FILTER_CURRENT_COVERAGE {"permitted_members":1,"unavailable_or_review_interpretations":0,"unavailable_or_superseded_members":0}
```

`OUT` is `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review`.

Run only while holding the review lead's exclusive database slot (permission granted before this run):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/test_l1.py -s -q
```

Managed run: `review-20261203130201-53107`. Full literal output: `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130201-53107/stdout.log`. Result: `2 failed, 1 warning in 1.86s`. The warning is the disabled cache provider's unknown `cache_dir` config option, not a product finding. Both test schemas were dropped by fixture cleanup. The DB slot was released immediately after completion.

## C4 — Wrong stored JSON shapes escape the page fail-closed boundary

Lenses: L2
Tag: hostile-input / PRE-EXISTING (partial underlying loaders)
Proposed severity: MINOR
PRE-EXISTING: YES (partial; see instance classification)

Baseline check via git show: KnowledgeQueries.read already spread selected.versions and indexed row.query_scope.max_age_seconds; baseline KnowledgeGraph.read already indexed publication context keys. Thus query_scope/versions owner-loader exceptions are PRE-EXISTING underlying instances. The new page consumers of coverage.get and unknowns iteration, and the requirement that page sanitizes all these exceptions, are new. Retain this mixed candidate with inherited instances explicitly tagged; do not claim a legacy regression. Decided GF1/KL7 cover manifest bounds, not these result/member shapes. SQL-only corrupt values are synthetic, MINOR at most.

- Class: `hostile-input` (C3.5, C3.7).
- Location: `src/smi_knowledge/graph/pages.py:225`; other new consumer sites: `pages.py:302`, `pages.py:531`, `src/smi_knowledge/graph/store.py:328`.
- Expected: Review request scope (g) explicitly requires wrong stored types, including lists and objects, to return the row's outcome, `stored_state_unreadable` or `invalid_graph_cursor`, never an exception. S17-G08/G08b and AC6 define the fail-closed page outcome as exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, HTTP 200. Existing SQL tamper rows E53–E57 cover these stored columns, but currently exercise decoder failures only.
- Actual: JSON decoding succeeds for null, arrays and objects, but owner loaders and the new consumers assume the expected shape. `_owner` catches only `ValueError` and `RecursionError`; `TypeError`, `KeyError` and `AttributeError` leave `KnowledgeGraph.page`. The HTTP boundary turns the error into HTTP 503 `unavailable`, rather than the fixed page status. `unknowns` as a string is also accepted as individual character reason codes.
- Real/synthetic: The graph and observations are produced through the actual F1 public owners. The malformed values themselves require direct SQL tampering, so they are **synthetic**, capped at MINOR. No provider calls or fabricated observation rows.
- Decided-list check: New evidence. The decided GF1 bounds fix is manifest state validation; this failure affects query-result/member JSON shape validation, not the already-fixed branch/seed state bounds or KL7.

## Reproduction

External probe files (repository stays unchanged):

- `L2/run_probe.py`: adds the explicit source/tests import paths and runs pytest without its cache provider.
- `L2/test_hostile.py`: creates the real F1 fixture, changes each column using `UPDATE ... SET column=%s::jsonb`, calls the real seed and branch reads, then restores that column. The HTTP probe uses the real loopback ReviewApp.

Run from the pinned source root:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/run_probe.py /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/test_hostile.py::test_tampered_shapes
```

Literal output from the shape probe (managed run `review-20261203130020-50974`; it was run before the HTTP test was appended):

```text
TAMPER knowledge_graph_searches.scope=null seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=null branch => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=[] seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=[] branch => stored_state_unreadable
TAMPER knowledge_graph_searches.scope={} seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope={} branch => stored_state_unreadable
TAMPER knowledge_query_results.query_scope=null seed => TypeError: 'NoneType' object is not subscriptable
TAMPER knowledge_query_results.query_scope=null branch => TypeError: 'NoneType' object is not subscriptable
TAMPER knowledge_query_results.query_scope=[] seed => TypeError: list indices must be integers or slices, not str
TAMPER knowledge_query_results.query_scope=[] branch => TypeError: list indices must be integers or slices, not str
TAMPER knowledge_query_results.query_scope={} seed => KeyError: 'max_age_seconds'
TAMPER knowledge_query_results.query_scope={} branch => KeyError: 'max_age_seconds'
TAMPER knowledge_query_results.coverage=null seed => AttributeError: 'NoneType' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=null branch => AttributeError: 'NoneType' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=[] seed => AttributeError: 'list' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=[] branch => AttributeError: 'list' object has no attribute 'get'
TAMPER knowledge_query_results.coverage={} seed => ok uncertainty=['not_complete_market_coverage', 'ranking_within_inspected_window']
TAMPER knowledge_query_results.coverage={} branch => ok uncertainty=['not_complete_market_coverage', 'ranking_within_inspected_window']
TAMPER knowledge_query_results.unknowns=null seed => TypeError: 'NoneType' object is not iterable
TAMPER knowledge_query_results.unknowns=null branch => TypeError: 'NoneType' object is not iterable
TAMPER knowledge_query_results.unknowns=true seed => TypeError: 'bool' object is not iterable
TAMPER knowledge_query_results.unknowns=true branch => TypeError: 'bool' object is not iterable
TAMPER knowledge_query_results.unknowns="TAMPER-SENTINEL" seed => ok uncertainty=['-', 'A', 'E', 'I', 'L', 'M', 'N', 'P', 'R', 'S', 'T']
TAMPER knowledge_query_results.unknowns="TAMPER-SENTINEL" branch => ok uncertainty=['-', 'A', 'E', 'I', 'L', 'M', 'N', 'P', 'R', 'S', 'T']
TAMPER knowledge_query_members.versions=null seed => TypeError: 'NoneType' object is not a mapping
TAMPER knowledge_query_members.versions=null branch => TypeError: 'NoneType' object is not a mapping
TAMPER knowledge_query_members.versions=[] seed => TypeError: 'list' object is not a mapping
TAMPER knowledge_query_members.versions=[] branch => TypeError: 'list' object is not a mapping
TAMPER knowledge_query_members.versions={} seed => KeyError: 'publication_method'
TAMPER knowledge_query_members.versions={} branch => KeyError: 'publication_method'
```

HTTP reproduction:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/run_probe.py /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/test_hostile.py::test_wrong_shape_http
```

Literal output (managed run `review-20261203130117-52189`):

```text
HTTP coverage=null => 503 {"allowed_actions": [], "api_version": 1, "checked_at": "2026-12-03T04:01:22.275855+00:00", "content_state": "source_free", "correlation_id": "5ee94de4-0ae2-47a1-aea4-d711153b690f", "data": {}, "display_valid_until": null, "error": {"code": "unavailable", "next_action": "retry-read", "phase": "request", "retry_kind": "same-read"}, "frontier": null, "kind": "error"}
```

## All observed instances

| Stored column | Failing shape | Failing consumer |
|---|---|---|
| `knowledge_query_results.query_scope` | JSON null, array, missing required key | `KnowledgeQueries.read`, `queries/store.py:162`, via `_display`/`_owner` |
| `knowledge_query_results.coverage` | JSON null, array | new `pages.py:302` (and later coverage `.get` consumers) |
| `knowledge_query_results.unknowns` | JSON null, boolean | new `pages.py:531`; string wrongly becomes character codes |
| `knowledge_query_members.versions` | JSON null, array, missing required key | mapping spread in `queries/store.py:160`; new `graph/store.py:328` for missing publication keys |

All reproduce for both seed and branch pages. The same helpers process every used ordinal. `knowledge_graph_searches.scope` is a passing control: null/list/missing-key shapes already yield the required sanitized status. Manifest shape validation is separately implemented and is not alleged to fail here.

## Other probes / limits

`L2/probe_parser.py` ran the actual `parse_page_query` with empty/whitespace, full-width numbers, Turkish case-fold character, scientific notation, 5,000 digits, signed numbers, leading zeros, unknown/abbreviated keys, a 100,000-character root, traversal-looking paths, mixed CJK/Latin, NFC/NFD accents, full-width Latin, sharp-s, fragments and exclusion strings. Malformed values were refused; generation 2147483648 parses and is subsequently refused by the owner's documented range check (already covered by staged E14 tests). No candidate from those probes. C1 human text matching itself is unchanged: `_matches` extracts the baseline expression verbatim, and the contract explicitly excludes new text matching.

No changed file/state persistence operation uses filesystem paths: page persistence is PostgreSQL only. No filesystem-save probe is applicable to this range. Database probes ran serially through the managed review wrapper. The exclusive database slot was released after the HTTP probe. `git status --short` remained empty. No full suite rerun.

## C5 — Repeated entity IDs can exceed the public response-size limit

Lenses: L3
Tag: composition-order
Proposed severity: BLOCKER
PRE-EXISTING: NO

Baseline check: graph/pages.py and graph_routes.py do not exist at d952b3d. No seed continuation page or repeated-ID response existed. Not covered by decided KL3 (per-item byte order) or S17-G07 (oversize item omission): this is metadata from real producer output.

- Class: `composition-order` (C2.4: item byte budget does not bound the response).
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

## C6 — Installed-table count and exhaustive dictionary remain four tables short

Lenses: L4
Tag: doc-drift / PRE-EXISTING
Proposed severity: MINOR
PRE-EXISTING: YES

Baseline check: git show d952b3d:docs/data-model.md:26 says 86 while the baseline schemas already install knowledge_query_pages and the three runtime tables. Current 92/88 preserves baseline 90/86 deficit. E21 explicitly prescribes the literal 88, so this is inherited documentation inconsistency rather than a new S17 failure; retain that binding-literal caveat for voters. No item on S17-decided.md separately decides this discrepancy.

- Class: `doc-drift`.
- Location: `docs/data-model.md:26`.
- Expected: that line says the diagrams cover “all 88 installed tables” and the dictionary explains every table. AC11 requires the physical ERD/table count/dictionary to describe installed storage; the same paragraph declares SQL authoritative.
- Actual: the tracked owner schemas define 92 distinct installed tables, and the Mermaid diagrams already contain all 92. The count is the dictionary's 88 rows rather than the schema/diagram count. The four missing dictionary entries are `knowledge_query_pages` (`src/smi_knowledge/schema.sql:164`), `runtime_instances` (`src/smi_runtime/schema.sql:1`), `runtime_component_states` (`src/smi_runtime/schema.sql:17`) and `runtime_maintenance_runs` (`src/smi_runtime/schema.sql:28`). All four are installed schemas, including runtime migration in `src/smi_ingestion/cli.py:219`.
- Input classification: real tracked schemas and current documentation; no synthetic values or stubs.
- Reproduction:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L4/probe_table_count.py
```

Literal output:

```text
d952b3da4ddb3351559a86db174db381552596ea: SQL=90, stated=86, diagram=90, dictionary=86
missing_dictionary=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
50e506211a6d17320387d0776664de8407bc5a26: SQL=92, stated=88, diagram=92, dictionary=88
missing_dictionary=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
HEAD: SQL=92, stated=88, diagram=92, dictionary=88
missing_dictionary=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
```

- All instances: the incorrect installed-table count and exhaustive-dictionary claim at line 26, with the four absent dictionary rows listed above. PRE-EXISTING: **yes**. The baseline has precisely the same four-table deficit (86 stated versus 90 actual); S17 adds two tables to each side. Not a new S17 regression. Not on the decided list. Contract E21 itself mandates the literal “88 installed tables”; that literal retains the baseline's incorrect count.

