# S17 round 1 Claude votes

Assembled by the coordinator from the vote files in votes/. The review lead reached its usage limit before it wrote this file; C5 claude-2 was voted by a fresh voter that the coordinator started with the lead's own task file.

## C1 / claude-1

Vote: REAL
Severity: BLOCKER
Own reproduction: true

Evidence:
- AC1 explicitly requires scan-bound validation, cursor lookup/binding, then branch-ID validation, stopping at the first failure; AC5 requires `invalid_graph_cursor` for an unknown UUID. `docs/knowledge.md:466` repeats this order. E10 supplies no override for synthetic visibility.
- `src/smi_knowledge/graph/pages.py:286` calls the full `KnowledgeQueries.read` before the refusal checks at lines 292, 301 and 309. `_display` passes the request's synthetic mode, allowing its exclusion error to preempt all three checks.
- Independent probe: `voter-probes/C1-claude-1/test_independent_order.py::test_real_producer_validation_order`; managed run `review-20261203131122-62795`, pinned source `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`.
- Command: allowed `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=<probe-directory> --basetemp=<probe-directory>/tmp -s -q <probe-directory>/test_independent_order.py`.
- Literal output:
```text
MODULE /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/pages.py
MODULE /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/queries/store.py
CONTROL ok node_count 2
scan-bound: expected=invalid_graph_page actual=synthetic_evidence_excluded
unknown-cursor: expected=invalid_graph_cursor actual=synthetic_evidence_excluded
wrong-branch: expected=invalid_graph_branch actual=synthetic_evidence_excluded
NO_ROWS_WRITTEN True
1 failed, 1 warning in 1.18s
```
- Input is real under REVIEW.md: tracked `Builder.post(synthetic=True)` writes through the actual owners, followed by public `KnowledgeGraph.search(..., include_synthetic=True)` and `page` calls. No SQL tampering or mocked owner; the application's supported synthetic flag is not synthetic-only review input. SQL-corruption variants are not needed for this vote.
- BLOCKER follows REVIEW.md's explicit “an acceptance criterion fails” rule: AC1's ordered refusal contract fails. The same owner error maps to route fallback 503 instead of the specified 400 (`src/smi_review/graph_routes.py:89–94`); this HTTP effect was inspected, not separately runtime-probed. This is new in the scoped diff and is distinct from KL1's seed-continuation limit.

## C1 / claude-2

Vote: REAL
Severity: BLOCKER

AC1 explicitly requires first-failure ordering: scan-bound, cursor, branch-ID, then used query/member reads; AC5 explicitly rejects an unknown cursor UUID. `docs/knowledge.md:466` repeats that order. E10 requires synthetic exclusion for an otherwise valid read; it gives no precedence exception. This reproduces an AC1/AC5 failure, meeting REVIEW.md's BLOCKER criterion.
`src/smi_knowledge/graph/pages.py:286` calls the full query display owner before checks at lines 292, 301 and 309. The supported application synthetic-evidence flag is real input under REVIEW.md: tracked `Builder.post(synthetic=True)` invokes real evidence/canonical/publication owners, then public graph search pins it with `include_synthetic=True`. No SQL tamper, owner mock or fabricated database row was used. This is not KL1: no seed continuation occurs.
Own probe: `voter-probes/C1-claude-2/test_vote.py::test_supported_synthetic_search_validation_order`; its imports log/assert the pinned tree paths. HEAD and the managed runner both report `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`.
Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C1-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C1-claude-2/tmp -s -q /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C1-claude-2/test_vote.py`
Managed run: `review-20261203131327-65705`; literal relevant output:
```text
CONTROL include_synthetic=True status=ok nonempty=True
scan_mismatch: expected=invalid_graph_page actual=synthetic_evidence_excluded
unknown_cursor: expected=invalid_graph_cursor actual=synthetic_evidence_excluded
wrong_branch: expected=invalid_graph_branch actual=synthetic_evidence_excluded
NO_NEW_PAGE_ROWS=True
VISIBLE_scan_mismatch: actual=invalid_graph_page
VISIBLE_unknown_cursor: actual=invalid_graph_cursor
VISIBLE_wrong_branch: actual=invalid_graph_branch
1 passed, 1 warning in 1.18s
```
The probe passes by asserting the observed violation; each visible control independently confirms its expected refusal. SQL-corruption variants were not independently rerun. Static route mapping confirms these wrong owner errors map to 503 instead of the required refusal's 400; HTTP was not separately exercised. The only warning concerns disabled pytest cache configuration. Schema cleanup completed; source git status remains clean; exclusive DB slot released.

## C2 / claude-1

Vote: REAL
Severity: BLOCKER (REVIEW.md: an acceptance criterion fails; explicit AC7 fails on real reachable input).
Evidence:
- AC7 says “Every page returns `bounds`” and fixes saved/requested limits independently; AC6 makes `restart_required` a normal page result without a bounds exception. S17-G01 also requires the saved scan bound. No decided point waives these rules.
- `src/smi_knowledge/graph/pages.py:496` unconditionally zeros six bounds. Both `_seed` and `_branch` use this for policy changes and expiry; the branch has already computed member/projection bounds before discarding them.
- Independent probe: `voter-probes/C2-claude-1/test_bounds.py::test_restart_retains_requested_limits`; exact command in sibling `command.sh`, full literal output in sibling `stdout.log`.
- Real input: tracked F1 fixture uses public producers; `EvidenceStore.revoke()` withdraws support of the displayed relationship, then of a displayed seed node. No SQL tamper or mocks. Both public cursor reads return `restart_required`.
- Managed run `review-20261203131409-66959` at pinned HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`; source paths asserted and printed before runtime evidence. Literal output:
```text
SOURCE /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/pages.py
BRANCH_RESTART {"bytes": {"actual": 0, "limit": 8192, "reached": false}, "members": {"actual": 0, "limit": 0, "reached": false}, "nodes": {"actual": 0, "limit": 0, "reached": false}, "projection_members": {"actual": 0, "limit": 0, "reached": false}, "relationships": {"actual": 0, "limit": 0, "reached": false}, "scan": {"actual": 0, "limit": 0, "reached": false}, "work": {"actual": 0, "limit": 0, "reached": false}}
SEED_RESTART {"bytes": {"actual": 0, "limit": 262144, "reached": false}, "members": {"actual": 0, "limit": 0, "reached": false}, "nodes": {"actual": 0, "limit": 0, "reached": false}, "projection_members": {"actual": 0, "limit": 0, "reached": false}, "relationships": {"actual": 0, "limit": 0, "reached": false}, "scan": {"actual": 0, "limit": 0, "reached": false}, "work": {"actual": 0, "limit": 0, "reached": false}}
EXPECTED_BRANCH {"bytes": 8192, "members": 100, "nodes": 37, "projection_members": 23, "relationships": 1, "scan": 5000, "work": 413}
EXPECTED_SEED {"bytes": 262144, "members": 1, "nodes": 13, "projection_members": 1, "relationships": 0, "scan": 5000, "work": 0}
1 failed, 1 warning in 1.56s
```
- Before withdrawal the branch reports member/projection actuals 3/3, and the seed reports scan actual 6, member actual 1 and `members.reached=true`; restart erases them. Wrong limits alone establish the finding regardless of treatment of returned-item actuals.
- The first attempt stopped at collection because the external probe lacked the tracked test path; the recorded rerun corrected only its imports. Warning concerns disabled pytest cache configuration. Fixture schema cleanup completed and DB slot was released; source `git status --short` stayed empty.

## C2 / claude-2

# C2 — REAL — BLOCKER
AC7 says “Every page returns” independent bounds: saved scan/member/entity limits and explicit branch projection/traversal limits. AC6 makes `restart_required` a normal page result and supplies no exception; G08b's different four-key exception does not apply. No decided point permits zero restart limits.
At `src/smi_knowledge/graph/pages.py:496`, `_restarted` sets six limits to zero. Both seed (`:378`) and branch (`:446`) restart callers use it; the same constructor handles expiry and changed-frontier restarts.
Own reproduction uses tracked F1's real producers, public `search/page` and public `EvidenceStore.revoke`; no fabricated SQL data or mock policy. Both initial pages satisfy the literal expected limits; both continuation pages reach `restart_required` and write no page/seed rows.
Pinned HEAD: `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`. Runtime logs/asserts all graph, evidence and fixture module `__file__` paths under the pinned source tree; source status remains clean.
Probe: `voter-probes/C2-claude-2/test_restart_limits.py`; managed run `review-20261203131441-67917`.
Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C2-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C2-claude-2/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C2-claude-2/test_restart_limits.py -s -q`
Literal output:
```text
BRANCH_EXPECTED {"bytes": 8192, "members": 100, "nodes": 13, "projection_members": 321, "relationships": 1, "scan": 5000, "work": 37}
BRANCH_ACTUAL {"bytes": 8192, "members": 0, "nodes": 0, "projection_members": 0, "relationships": 0, "scan": 0, "work": 0}
BRANCH_NO_NEW_ROWS True
FSEED_EXPECTED {"bytes": 262144, "members": 1, "nodes": 7, "projection_members": 1, "relationships": 0, "scan": 5000, "work": 0}
SEED_ACTUAL {"bytes": 262144, "members": 0, "nodes": 0, "projection_members": 0, "relationships": 0, "scan": 0, "work": 0}
SEED_NO_NEW_ROWS True
2 failed, 1 warning in 2.19s
```
Full literal run output copied to `voter-probes/C2-claude-2/stdout.log`. The warning concerns disabled pytest cache configuration.
Severity BLOCKER follows REVIEW.md's “an acceptance criterion fails” rule: AC7 fails on ordinary reachable public withdrawal input, not synthetic-only input. The DB slot was released after the completed run.

## C3 / claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC3 says exact observation IDs narrow the branch projection; AC7 defines `projection_members.actual` as members in that branch projection. `docs/knowledge.md` likewise says exact observations narrow it. These clauses settle the meaning after filtering.
- At pinned HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`, `src/smi_knowledge/graph/pages.py:433` filters `members`, which `_project` consumes, but line 440 reports `len(kept)` from before that filter.
- Independent probe: `voter-probes/C3-claude-1/test_c3_independent.py::test_exact_filter_projection_count`; uses tracked F1 real public producers, without tampering or mocks. Runtime assertions and printed `__file__` paths bind graph pages/store and the fixture module to the pinned managed source tree.
- Ran with explicit lead permission through the required `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider`, explicit isolated `--confcutdir`/`--basetemp`, probe path, and `-s -q`.
- Managed run `review-20261203131547-69921`; literal output retained at `voter-probes/C3-claude-1/stdout.log`:
```text
UNFILTERED_BOUND {"actual": 3, "limit": 500, "reached": false}
SELECTED_BOUND {"actual": 3, "limit": 500, "reached": false}
SELECTED_COVERAGE {"permitted_members": 1, "unavailable_or_review_interpretations": 0, "unavailable_or_superseded_members": 0}
SELECTED_NODE_NAMES ["B", "C1", "P"]
E       assert 3 == 1
1 failed, 1 warning in 1.41s
```
- Public call: root A1, `GraphTraversal(max_hops=3, observation_ids=(O1,))`. All returned relationship supports are O1; the single projected source member is O1. The count includes unselected O2/O3.
- Scope: every fresh or continuing branch result whose exact observation filter removes members from `kept`, including root-unavailable results; seed pages have no such filter. Restart answers use their separate zero bounds.
- BLOCKER follows REVIEW.md's acceptance-criterion-failure scale: AC7's explicit actual-count requirement fails on real input. Fixture schema cleanup completed; DB slot released. The warning concerns the disabled pytest cache provider.

## C3 / claude-2

Vote: REAL
Severity: BLOCKER (explicit AC7 acceptance criterion fails).
Own reproduction: true; real public operations over unmodified producer-built F1, no SQL tampering or mocks.
Requirement: AC7 defines projection_members.actual as "members in the branch projection"; AC3 says exact observation_ids narrow that projection.
Corroboration: docs/knowledge.md:425 states that exact observation_ids narrow the branch projection.
Cause: src/smi_knowledge/graph/pages.py:433 filters members before _project/_frontier; line 440 reports len(kept), which includes excluded observations.
Scope: branch pages whose exact observation filter removes one or more retained usable members, including root_unavailable results; seed counting is separate.
Probe: voter-probes/C3-claude-2/test_count.py::test_projection_count_after_observation_selection.
Command: PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C3-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C3-claude-2/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C3-claude-2/test_count.py -s -q
Managed run: review-20261203131630-71249, pinned HEAD 39e2f5d92e856da2e6296dc18b9eeb144c15f91a; source module paths asserted and logged before execution.
Literal output:
```text
UNFILTERED {"permitted_members": 3, "projection_members": {"actual": 3, "limit": 500, "reached": false}}
SELECTED_O1 {"nodes": ["B", "C1", "P"], "permitted_members": 1, "projection_members": {"actual": 3, "limit": 500, "reached": false}, "relationships": 4}
E       assert 3 == 1
1 failed, 1 warning in 1.46s
```
The warning is pytest's disabled cache-provider config warning; the failing assertion is the independent AC7 count oracle.
Artifacts: voter-probes/C3-claude-2/{test_count.py,stdout.log}. Schema teardown completed; exclusive DB slot released.

## C4 / claude-1

Vote: REAL. Severity: MINOR. own_repro=true.
The malformed values require direct SQL updates; these are synthetic inputs, despite the underlying F1 facts coming from real public producers. The synthetic-input severity ceiling applies.
Requirement: S17-G08/G08b require a fixed four-key fail-closed page; contract AC6 says “No driver, loader or projection exception leaves `page`.” Stored columns are explicitly enumerated in the contract definitions. GF1/KL7 concern manifest state and do not settle these other column shapes.
Cause: `src/smi_knowledge/graph/pages.py:225` catches only ValueError/RecursionError; line 302 assumes coverage is a mapping and line 531 assumes unknowns is a reason list. TypeError/KeyError/AttributeError escape.
Baseline check confirms the query_scope/versions loader assumptions and publication-context key indexing predate S17. The new page boundary and coverage/unknowns consumers still violate the stated page contract; this is not a claimed legacy regression.
Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C4-claude-1/run.py`
Independent artifacts: `voter-probes/C4-claude-1/{run.py,test_shapes.py,repro.log}`. Managed run: `review-20261203131717-72567`; HEAD was `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`.
The runner logged/asserted graph pages, query store and F1 fixture module paths beneath the pinned managed source before executing. Literal output excerpts:
```text
CONTROL valid producer rows: seed=ok branch=ok
knowledge_graph_searches.scope=null seed: stored_state_unreadable
knowledge_query_results.query_scope=null seed: TypeError: 'NoneType' object is not subscriptable
knowledge_query_results.query_scope={} seed: KeyError: 'max_age_seconds'
knowledge_query_results.coverage=null seed: AttributeError: 'NoneType' object has no attribute 'get'
knowledge_query_results.coverage=[] seed: AttributeError: 'list' object has no attribute 'get'
knowledge_query_results.unknowns=null seed: TypeError: 'NoneType' object is not iterable
knowledge_query_results.unknowns="INVALID" seed: ok uncertainty=['A', 'D', 'I', 'L', 'N', 'V']
knowledge_query_members.versions=null seed: TypeError: 'NoneType' object is not a mapping
knowledge_query_members.versions={} seed: KeyError: 'publication_method'
1 failed, 1 warning in 1.77s
```
Every failing shape above also reproduced on branch pages; the log additionally covers array query_scope/versions and boolean unknowns. The regression assertion failed as expected. I did not independently repeat HTTP; the page contract violation alone reproduces. Updates were restored, fixture schema dropped, source git status clean, DB slot released.

## C4 / claude-2

Vote: REAL
Severity: MINOR
Evidence:
- S17-G08/G08b require unreadable stored search data to return the sanitized four-key status; AC6 explicitly says: “No driver, loader or projection exception leaves `page`.” The stored-JSON definition includes query_scope, coverage, unknowns and versions.
- Independent probe builds tracked F1 through its actual public producers, verifies nonempty seed/branch controls, SQL-tampers the columns, calls real `KnowledgeGraph.page`, and restores each column. Malformed shapes are SQL-only synthetic input, so MINOR at most.
- Pinned HEAD: 39e2f5d92e856da2e6296dc18b9eeb144c15f91a. Launcher logs/asserts graph pages, query store and fixture module `__file__` paths under the pinned source tree. Source `git status --short` remained empty.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C4-claude-2/run_probe.py`
- Managed run review-20261203131752-73609 exited 0. Literal output excerpts (full output in own probe directory/output.log):
```text
CONTROL seed: ok, nonempty
CONTROL branch: ok, nonempty
knowledge_query_results.query_scope=null seed: TypeError: 'NoneType' object is not subscriptable; row_delta=(0, 0)
knowledge_query_results.coverage=null seed: AttributeError: 'NoneType' object has no attribute 'get'; row_delta=(0, 0)
knowledge_query_results.coverage=[] branch: AttributeError: 'list' object has no attribute 'get'; row_delta=(0, 0)
knowledge_query_results.unknowns=null branch: TypeError: 'NoneType' object is not iterable; row_delta=(0, 0)
knowledge_query_results.unknowns="VOTER" seed: status=ok uncertainty=['E', 'O', 'R', 'T', 'V']; row_delta=(0, 0)
knowledge_query_members.versions=null seed: TypeError: 'NoneType' object is not a mapping; row_delta=(0, 0)
knowledge_query_members.versions={} branch: KeyError: 'publication_method'; row_delta=(0, 0)
1 passed, 3 warnings in 2.33s
```
- Every tested malformed column reproduced on both page kinds. `_owner` (pages.py:225) only catches ValueError/RecursionError; new coverage `.get` (302) and unknowns iteration (531) also escape that guard. Query-scope/versions owner assumptions existed at baseline, but the new page's promised boundary still fails. GF1/KL7 concern manifest state bounds, not these columns.
- Own reproduction proves the page exceptions and string corruption; HTTP 503 was not independently rerun. No live provider or full-suite run.

## C5 / claude-1

Vote: REAL
Severity: BLOCKER — AC9's explicit response-size and HTTP-200 acceptance criteria fail on real producer output.
Evidence:
- Contract AC2 requires `repeated_entity_ids` to include matching issued IDs, including prior cap omissions; AC9 guarantees every accepted-byte-limit page stays ≤1,048,576 bytes and normal statuses use HTTP 200. `docs/local-review.md:497` repeats both guarantees.
- `src/smi_knowledge/graph/pages.py:390,422` builds and emits every repeated ID outside the item-byte calculation at lines 393–405; `src/smi_review/graph_routes.py:100` forwards the entire result into the public envelope.
- Independent probe: `voter-probes/C5-claude-1/test_repeated_metadata.py::test_seed_repeat_metadata_obeys_public_response_limit` (beside this review's votes directory).
- Real input: 32 observations through tracked `Builder.post`, `CanonicalWriter.apply`, `IngestedEvidence.select_run`, and `KnowledgePublications.publish`; each has 500 captions plus 500 authorship assertions. Sixteen distinct groups repeat once. No SQL data fabrication or tampering. `GraphScope(member_limit=16)` produces two ordinals; default accepted `byte_limit=262144`.
- Asserted/logged `__file__` paths for producer, query, graph-page, route, router and fixture modules all resolve beneath the pinned managed source tree. Managed run `review-20261203131853-75192` identifies source SHA `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`.
- Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C5-claude-1/test_repeated_metadata.py --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C5-claude-1/pytest-tmp`.
- Literal independent output (full log retained at `voter-probes/C5-claude-1/stdout.log`):
```text
published repetition=0: 16 observations x 500 content/author pairs
published repetition=1: 16 observations x 500 content/author pairs
first omitted_matching_entities=15950
second repeated_entity_ids=16000
second owner_response_bytes=1074850
second item_bytes_actual=0
http_status=500
http_error=response_too_large
E       assert 500 == 200
1 failed, 1 warning in 40.84s
```
- The continuation has no nodes or relationships: repeated-ID metadata alone breaches the cap. This confirms C5 independently; it is neither the decided per-item ordering rule nor oversize-item omission, and both page/route modules are new in the scoped range.

## C5 / claude-2

# C5 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro=true.

Evidence
- Contract AC9 (S17-contract.md): "With byte_limit <= 786,432 and the item cap, every page response ... stays at or below the installed 1,048,576-byte response limit" and "Every status ... is HTTP 200". AC2 requires `repeated_entity_ids` (sorted, all matching issued IDs of the chain, no cap).
- Code at pinned HEAD 39e2f5d: src/smi_knowledge/graph/pages.py:390 builds `repeated` with no bound; only returned items are byte-counted (`actual`, lines 395-405). src/smi_review/graph_routes.py:100 passes it to `compose_governed`; the serializer limit (api/contracts.py MAX_BYTES = 1_048_576) turns it into 500 `response_too_large`.
- Own probe (my code, not the hunter's): voter-probes/C5-claude-2/test_repeated_ids.py. 32 observations through tests/test_graph_pages.py Builder.post (CanonicalWriter.apply, select_run, publish); 16 groups x (500 content + 500 author) published twice; GraphScope(member_limit=16); seed page 0, then seed page 1 by cursor; then ApiRouter.handle on graph_page_routes. Module __file__ values asserted under the pinned tree (logged).
- Literal output (managed run review-20261203132304-79651, copy: voter-probes/C5-claude-2/managed-stdout.log):
  first_cut=15950
  repeated_entity_ids=16000
  item_bytes=0
  owner_bytes=1074850
  http_status=500
  http_error=response_too_large
  assert 500 == 200 ; 1 failed
- Arithmetic: each ID is 64 hex + quotes + comma = 67 bytes; about 15,650 repeated IDs already exceed 1,048,576. No node or relationship is returned (item_bytes=0), so byte_limit cannot help. Bounds are not applied to this list anywhere.
- Real or synthetic: no SQL fabrication; input goes through public owners within the documented 100 members x 1,000 fields per member bound (docs/knowledge.md). Shipped adapters (bright_data.py:488, json_fixture, tiktok_web) emit many content entities per observation, so the shape is producible, but it needs >15.6k entities repeated across two seed ordinals (large, re-observed corpora). Not on the decided list (KL3 is item order, G07 is oversize items; neither covers this list).
- Severity: the contract sentence fails, but only on a rare, very large reachable input, so MINOR on the REVIEW.md scale (rare reachable wrong result). Not claimed higher because ordinary pilot data cannot reach it.

## C6 / claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `docs/data-model.md:26` states “all 88 installed tables” and says the dictionary explains every table; SQL is authoritative in the same paragraph.
- Independent static probe at asserted HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a` reads only tracked schema/docs through `git show`; no source imports or database commands.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C6-claude-1/count_tables.py`.
- Literal relevant output:
```text
d952b3d: schemas=21, SQL=90, ERD=90, stated=86, dictionary_rows=86
missing_dictionary_rows=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
not_named_anywhere_in_dictionary=runtime_component_states,runtime_instances,runtime_maintenance_runs
HEAD: schemas=21, SQL=92, ERD=92, stated=88, dictionary_rows=88
missing_dictionary_rows=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
not_named_anywhere_in_dictionary=runtime_component_states,runtime_instances,runtime_maintenance_runs
```
- Real tracked storage: knowledge migration executes `src/smi_knowledge/schema.sql` (`store.py:46`); runtime migration executes its schema (`store.py:46`) and is invoked by the installed CLI (`src/smi_ingestion/cli.py:219–220`).
- Qualification: `knowledge_query_pages` has dictionary prose at `docs/data-model.md:1996`; it lacks a table row, but is not wholly unexplained. The three runtime tables are explained earlier at lines 893–897, outside the dictionary.
- This is inherited documentation inconsistency, not a new S17 regression or a BLOCKER. E21 explicitly requires “88 installed tables”, so that literal is contract-compliant; it nevertheless miscounts the authoritative schemas. Nothing in E21 authorizes the dictionary's omission of the runtime tables. REVIEW.md expressly includes doc drift; MINOR applies.

## C6 / claude-2

Vote: REAL
Severity: MINOR
Evidence:
- `docs/data-model.md:26` promises that the dictionary “explains every table”; the tracked installed schemas contain four tables absent from that dictionary.
- Own static probe reads tracked source through `git show`, asserts pinned HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`, and imports no product modules. No DB commands or synthetic input.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/voter-probes/C6-claude-2/check_tables.py`
- Literal substantive output (full output retained beside the probe):
```text
d952b3da4ddb3351559a86db174db381552596ea: DDL=90 stated=86 ERD=90 dictionary=86
DDL-minus-dictionary=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
DDL-minus-ERD=[]
HEAD: DDL=92 stated=88 ERD=92 dictionary=88
DDL-minus-dictionary=knowledge_query_pages,runtime_component_states,runtime_instances,runtime_maintenance_runs
DDL-minus-ERD=[]
```
- Installation is reachable: `KnowledgeStore.migrate` executes `src/smi_knowledge/schema.sql`, which defines `knowledge_query_pages:164`; `src/smi_ingestion/cli.py:219` calls runtime migration, whose store executes `src/smi_runtime/schema.sql` (the other three tables at lines 1, 17, 28).
- This is inherited doc drift, not a new S17 regression: the baseline has exactly the same four missing dictionary rows; S17 adds its two tables correctly.
- Binding caveat: contract E21 explicitly requires the literal “88 installed tables”, and the implementation complies. That literal is not an S17 implementation failure. The independent exhaustive-dictionary promise is still false; neither E21 nor the constraints exempts these four installed tables from it.
- MINOR follows REVIEW.md's explicit doc-drift severity. This does not establish an AC11 blocker: AC11 specifically requires the installed S17 page behavior, which this finding does not contradict.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
