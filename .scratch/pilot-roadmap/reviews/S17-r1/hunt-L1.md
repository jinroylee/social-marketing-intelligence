# S17 round 1 — L1 spec intent

Activation: source cwd `/Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree`; HEAD `39e2f5d92e856da2e6296dc18b9eeb144c15f91a`; detached branch (empty `git branch --show-current`). Product scope reviewed: `d952b3da4ddb3351559a86db174db381552596ea..50e506211a6d17320387d0776664de8407bc5a26`, actual code at pinned HEAD. No repository writes. No full-suite rerun.

## S17-R1-L1-1

- Class: `spec-intent` / C2 composition-order.
- Severity: MAJOR.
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

## S17-R1-L1-2

- Class: `spec-intent` / C2 composition-order.
- Severity: MAJOR.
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

## S17-R1-L1-3

- Class: `spec-intent` / C2 composition-order.
- Severity: MAJOR.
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

## Probe command and record

`OUT` is `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review`.

Run only while holding the review lead's exclusive database slot (permission granted before this run):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/tmp /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L1/test_l1.py -s -q
```

Managed run: `review-20261203130201-53107`. Full literal output: `/Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/runs/review-20261203130201-53107/stdout.log`. Result: `2 failed, 1 warning in 1.86s`. The warning is the disabled cache provider's unknown `cache_dir` config option, not a product finding. Both test schemas were dropped by fixture cleanup. The DB slot was released immediately after completion.

## Source-identity follow-up

The probe explicitly inserts the pinned tree's `tests/` at the front of `sys.path` before importing `conftest` or `test_graph_pages` (probe lines 5–8). Product imports use the role environment selected by the managed runner. `tools/role_worktrees/execution.py` launches with `cwd=state['paths']['source']`; its `managed_environment` strips inherited `PYTHONPATH`, `PYTHONHOME`, `VIRTUAL_ENV`, `UV_PROJECT` and related selectors, and supplies the role's `UV_PROJECT_ENVIRONMENT`. `Runtime.prepare` in `tools/role_worktrees/runtime.py` installed that environment with `uv sync --locked --no-config --project <managed source>` and checks an actual package import is under `<managed source>/src`. The run's `result.json` records `source_sha=39e2f5d92e856da2e6296dc18b9eeb144c15f91a`.

The original DB probe did not print module `__file__` values. A subsequent **non-DB**, `-B` import check using the exact role interpreter confirmed all affected product imports currently resolve to the pinned tree. No DB command or DB-slot use was performed for this check:

```sh
/Users/makinarocks/smi-h2/environments/review/e74b6646dba4468b89b8571c456ecb27/bin/python -B - <<'PY'
from pathlib import Path
import smi_ingestion
import smi_knowledge.graph.pages as pages
import smi_knowledge.graph.store as store
import smi_review.graph_routes as routes
expected = Path('/Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src')
for module in (smi_ingestion, pages, store, routes):
    path = Path(module.__file__).resolve()
    print(module.__name__, path, 'PINNED_SOURCE', path.is_relative_to(expected))
PY
```

Literal output:

```text
smi_ingestion /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_ingestion/__init__.py PINNED_SOURCE True
smi_knowledge.graph.pages /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/pages.py PINNED_SOURCE True
smi_knowledge.graph.store /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_knowledge/graph/store.py PINNED_SOURCE True
smi_review.graph_routes /Users/makinarocks/smi-h2/sources/review/e74b6646dba4468b89b8571c456ecb27/tree/src/smi_review/graph_routes.py PINNED_SOURCE True
```

The runner/probe binding and this direct role-interpreter check support the pinned-source identity; an explicit source-path **DB rerun is not needed** to distinguish these findings from control-checkout behavior.
