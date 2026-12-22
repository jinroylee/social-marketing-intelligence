# S18 round 2 — fresh verification of round 1 corrections

Activation, recorded before verification:

```text
pwd: /Users/makinarocks/smi-h2/sources/review/a0ad4755c73242d4896e64165c8148be/tree
HEAD: ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781
branch: (empty; detached)
```

This is the verify-step report only. Source was read-only and unchanged. No other agents' outputs, private reviews, answers, implementor reports, holdouts, secrets or live providers were read. Artifacts are under this OUT directory. The ten neutral S18 inputs, selected H2 operational material, harness review rules and edge-case catalog informed the checks. The staged full-suite record was used; no full suite was rerun.

## Result

| Accepted finding | Original severity | Class verification |
| --- | --- | --- |
| C1 Replay entries removed/replaced during replay | BLOCKER | FIXED |
| C2 Older sibling/buffered pages restore removed IDs | BLOCKER | FIXED |
| C3 Arrow navigation on entity list rows | BLOCKER | FIXED |
| C4 Unknown URL keys take the inspector | MINOR | FIXED |
| C5 Stored values that fail datetime decoding | MINOR | PARTIAL across the expressly requested full stored-read class; the prescribed GR1/header correction itself is FIXED |
| C6 No-search state leaves graph inspector values | MINOR | FIXED |
| C7 `not_found` with `same-read` offers Reload | MINOR | FIXED |
| C8 Missing required coded record fields disappear | MINOR | FIXED |

One reproducible residual candidate, retaining C5's MINOR severity, is detailed below. It is PRE-EXISTING, reaches the real screen's GR1→PR path, and is a different instance from the expressly decided `KnowledgeGraph.read.created_at` limit. The original C5 correction instructions prohibited changing `page`; this report distinguishes that scope limitation from the round-2 request to audit the whole decode class. The lead should retain that distinction when merging.

## Verification evidence

- `verify-node-focused.log`: 21/21 selected Node tests passed. Command:

  ```sh
  TMPDIR="$OUT/verify-tmp" node --test --test-name-pattern='^(C[1-8] |S18 round 1:|E111 C7)' tests/client/graph-state.test.mjs tests/client/graph.test.mjs tests/client/graph-display.test.mjs
  ```

  This includes the C1/R10 and C2/R9 checker mutations, both independently observed failing with their intended rule inside the passing mutation tests. An initial broader name pattern also matched AC-prefixed tests; that run was interrupted and is not claimed as passing (`verify-node.log`).

- `verify-db.log`, managed run `review-20261222101414-70392`, and its `runs/.../stdout.log`: **55 passed, 129 deselected**. Selection was `tests/test_graph_owner_s18.py tests/test_graph_screen.py -k 'c5 or e137 or damaged_scope or damaged_stored_scope'`, with `-p no:cacheprovider`, external `--basetemp`, and the required managed DB wrapper. This covers the four undecodable created times, both session-zone edges with one-microsecond outside controls, ordinary literal header output, unreadable scope and HTTP behavior.
- `verify-pairs.mjs` / `verify-pairs.log`: **4,732 ordered event pairs**, **14,196 state checks**, **127,764 missing-target control refusals**, no violation. Seven initial replay outcomes: `ok`, `empty`, `restart_required`, `root_unavailable`, `stored_state_unreadable`, error and loss. Both orders arise from the full Cartesian product of 26 actions: expand/collapse, filters, Load more, retry/reload, revalidation and its focus/timer/pageshow/navigation triggers, same-search/no-search popstate, open, close, new search, pin/unpin, selection/clear, relayout/reset positions, language, withhold, current answer and late superseded policy answer. The probe checks replay progress, the independently committed `offerRule` against every control/target candidate and missing-target no-ops. It supplements, rather than replaces, the committed rule-specific positive tests.
- Every DB run was serial and used the prescribed wrapper. All DB commands have finished and the DB slot is released.

### C1 — FIXED

`graph-state.mjs:463–480` (`leaveReplay`) removes each departing target, its page metadata and its recorded failures, adjusts the replay's pre-event visible set, and calls `finishReplay`. Both `collapse` (`:575`) and `filters` (`:613`) use it after changing their targets. `abortTarget` retains replay aborts while ordinary superseded page reads finish. The remaining seed pending read survives filters; the new branch reads are mode `first`, outside the running replay. Removing an already failed entry also removes its replay failure, so that entry has no later F4 effect.

The committed C1 table (`tests/client/graph-state.test.mjs:1075–1126`) covers pending first/later pages and entries already ended successfully, failed, or by policy, against collapse, filters, close, no-search history and another-search open. The focused run passes those cases, the mounted collapse→focus regression and the R10 mutation. The custom ordered-pair probe covers the additional interacting control/lifecycle classes and late policy answer. Contract F10/R10 and AC15 carry S18-R1-C1. Current client AGENTS and `docs/local-review.md:642` describe departing entries and ordinary replacement reads consistently.

### C2 — FIXED

`graph-state.mjs:256–291` removes current memberships/values and records barriers at `draft.next`. `withoutBarred` filters entity and relationship IDs, including relationships with barred endpoints, by the original read token. `applyPage:391` applies it before ordinary admission for every mode; `replaceWithReplay:434` applies it to every buffered page with that page's token. The applied policy and late superseded `restart_required` paths both remove and bar IDs. Open, close and no-search history reset barriers. Only the policy target's generation changes.

The passing committed matrix (`graph-state.test.mjs:1207–1259`) crosses applied restart, root-unavailable and late superseded restart with first/more/retry/reload, and reads sent before versus after the removal. Replay tests cover buffered pages and sibling policy statuses, including `root_unavailable` after another target's page has buffered. The passing R9 mutation disables the barrier and is detected. Contract R9/AC15, ADR 0025:25 and client AGENTS document the counter/barrier and replay-commit rule. The implementation's direct relationship-ID barrier is present as well as endpoint filtering; see checker limitations below for the modeled world.

### C3 — FIXED

`graph.mjs:1002–1020` obtains the entity from an `e:` list row and calls `arrowTarget(positions(state), entity, key)`. `focusRow:1039` targets the destination row when on the current page and otherwise its node. `r:` rows return without an arrow target. Field and Ctrl/Meta/Alt guards remain. The passing C3 test checks movement, no-candidate silence and relationship no-op; the checklist's S18 keyboard/list step names row focus and destination behavior. No reducer change was introduced.

### C4 — FIXED

`entry.mjs:37` mounts the graph shell workspace with `urlSelection: false`. `workspace.mjs:684` selects no workspace URL kind in that mode; `readSelection` is unchanged and workspace imports no graph module. Passing tests use each of `candidate`, `lineage`, `scope`, `turn`, valid-looking and malformed values, plus `utm`, and prove only graph calls and the retained graph inspector. Non-graph shells retain all four workspace selection kinds. Client AGENTS and local-review:634 state the option and behavior.

### C5 — PARTIAL class / FIXED prescribed header instance

`store.py:402–406` guards `created_at` before driver decoding with finite/session-zone year bounds. `header:412` returns exactly the unreadable header for NULL. A normal decoded value still uses the driver's `isoformat()` literal (`:425`); this is not a narrowed approximation that rejects the first/last decodable session instants. The serial 55-test run proves the requested four values, normal literal output and session-zone edges over the real owner and route. `KnowledgeQueries.support_references` (`queries/store.py:207–231`) used by GR1 selects only the typed synthetic flag and UUID references, with an empty nominated set; it does not decode query timestamps/JSON. The header's other selected fields have text/UUID/closed producer-kind handling, and stored scope is read as text, bounded before JSON decode and validated through its owner.

The class audit also followed PR's existing `_display`/`_stored`/`_owner` chain and found the residual below. The decided `KnowledgeGraph.read.created_at` instance was not re-reported and no newly reachable call to that method was asserted. Current graph AGENTS/knowledge/local-review documentation describes header unreadability correctly, but the broader page-owner fail-closed promise remains false for this residual driver exception.

### C6 — FIXED

`graph.mjs:843–851` tracks whether this screen successfully showed a graph kind and clears it with `inspect(null, null)` when there is no search. `close:1069` dispatches close before setting the closed flag, so the same render path clears the inspector. Workspace URL ownership can refuse graph inspect and therefore remains intact. Passing C6 tests cover entity and relationship two-entry history jumps, subsequent focus/expiry, a single Back that preserves the open search with the none inspector, and close. Client AGENTS and local-review:634 state no-search inspector cleanup.

### C7 — FIXED

`graph-state.mjs:346` chooses solely `retry_kind === same-read`. The passing E111/C7 tests cover branch and header `not_found`, seed header retry and the changed retry-kind controls. The same helper is used on replay error pages through `applyPage`; stored-state unreadability and lost reads retain their named same-read behavior. Contract E111 and R8 now say Retry for `not_found`/same-read; client AGENTS and local-review:638 match. The checker's `offerRule` uses the target failure retry control with no not-found exception.

### C8 — FIXED

`catalogs.mjs:5423` includes absent fields iff their schema kind is `required`, then invokes the same total renderer (`:5386`) as a null required leaf. Optional missing keys remain omitted. The graph's `code` helper applies the marker; nullable attribute/GC1 reasons and product-only specificity use `optionalCode`. The marker is local to graph schemas, preserving other screens. Passing C8 tests walk every graph record, including exact shapes and value-object records, assert the complete literal set of required coded paths, check EN and KO labels/unreadable text, assert the visited set is nonempty and show real inspector missing-attribute state. Brand specificity controls remain readable. Tests `test_graph_display.py:238` tie required records to real owner output; staged suite evidence covers those tests. Client AGENTS documents both missing-key behavior and shape-conditional specificity.

## Checker and document audit boundaries

The committed checker has a positive R10 replay-progress oracle and R9 old-read barrier oracle; their added mutations were actually run. R13's `ORACLES.R13()` body is empty because `checkState` separately checks `offerRule` and fires disallowed pairs in every reached state; it is not an unchecked rule exemption. `MUTATIONS` contains all R1–R15 and the gate/fix tables add their named mutations. The staged evidence covers the default checker; only the two correction mutation tests were rerun here.

It is a bounded model, not a proof of every event/response variant. Its world withdraws entity IDs n/m and returns no direct nonempty `unavailable_ids.relationship_ids`; the new independent R9 oracle tracks entity barriers only (`removalOf`, `carried`, `R9`). `steps` skips newSearch/listPage, does not model a second header/command lifecycle, and its drag event always ends the drag, so dragCancel is unreachable. Error envelopes, withheld and stored-state-unreadable page variants are covered by separate unit/screen tests rather than the world responder. These limitations do not reproduce a C1/C2 implementation failure; the ordered-pair supplement deliberately covers more lifecycle/replay-status interactions. They should not be represented as exhaustive checker coverage in the final review.

Tracked product docs and all AGENTS were searched for graph replay/retry/URL/lease/history statements (`verify-doc-grep.txt`, 54 matching lines across documentation, planning artifacts and instructions). Current graph statements in ADR 0025, local-review, knowledge, user-guide, checklist, API/graph/client AGENTS agree with the corrections. Traceability is expressly a planning snapshot, per the decision. One neutral-contract inconsistency remains outside C1–C8's corrections: E62 still says a pending ordinary page is aborted, whereas binding GF11/R6 and the real E62 test require it not be aborted. This verifier does not promote that previously decided GF11 text into a C1 residual.

## Residual candidate V-C5-1 — unreadable owner timestamp still makes the graph page 503

- **Origin:** accepted C5 stored datetime decode class.
- **Severity:** MINOR (retain original; not escalated).
- **Tag:** hostile-input / composition; **PRE-EXISTING: yes**.
- **Location:** `src/smi_knowledge/graph/pages.py:246–258`, reached from `:264` / `:322`; actual decode at `src/smi_knowledge/queries/store.py:139`.
- **Expected:** a damaged stored value reached by the graph read fails closed to `stored_state_unreadable` under the graph owner/page unreadability promise (graph AGENTS last paragraph, pages.py `_owner` docstring; harness C3.7). The requested full-class audit expressly includes owner reads and exempts only the decided `KnowledgeGraph.read.created_at` instance.
- **Actual:** psycopg's `TimestamptzLoader` raises `psycopg.DataError`, which `_owner` does not catch. GR1 is 200/ok; the PR that follows is 503/unavailable. The source-free header therefore opens normally but the screen's initial/revalidation read cannot obtain the unreadable page status.
- **Input realism:** real fixture produced by public owners, one SQL-corrupted stored timestamp, then real public HTTP calls. Corruption itself is synthetic (as were the accepted C5 regression inputs); no provider or unsupported direct caller is needed.
- **Proved instances:** `knowledge_query_results.queried_at` on the pinned query result, independently with `infinity`, `-infinity`, and `10000-01-01 00:00:00+00`. The owner probe (`verify-stored.log`) proves DataError for all three; the HTTP probe (`verify-stored-route.log`) proves GR1 200/ok followed by PR 503/unavailable for all three. Other owner datetime fields at the same exception boundary were inspected, but are not claimed as independently reproduced instances.
- **Baseline:** `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_knowledge/graph/pages.py` has the identical `_owner` catch of `(ValueError, RecursionError)`; the pinned-query read already used `SELECT *` at baseline. This is inherited, newly evidenced in the expressly requested class audit.
- **Correction-scope caveat:** C5 explicitly scoped its implementation to `header` and forbade changes to `read/page`. Accordingly the narrow prescribed correction is complete. This candidate is a residual class instance with new evidence, not a claim that the implementor disobeyed that scope.

Reproduction source is the self-contained `OUT/test_verify_stored.py`. Re-run only its route cases (each creates/cleans an isolated fixture schema):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider --basetemp="$OUT/verify-tmp/pytest-route-repro" "$OUT/test_verify_stored.py" -k query_timestamp_route -q -s --tb=short
```

Core reproduction, verbatim from that file:

```python
search_id = saved(client)
execute(f1.db, 'UPDATE knowledge_query_results SET queried_at=%s::timestamptz WHERE id=(SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s)', (value, search_id))
header_status, header = client.get(f'{SEARCHES}/{search_id}')
page_status, page = client.get(f'{SEARCHES}/{search_id}/pages')
# value = infinity, -infinity, or 10000-01-01 00:00:00+00
# observed: header_status=200, header.data.status=ok; page_status=503, error.code=unavailable
```

The exploratory large-producer assertion in the same external file is **not a finding**: it returned 200/ok and did not establish the hypothesized server budget refusal; the repro command deselects it. All external probe failures are intentional expected-behavior assertions against the observed residual, not failures of committed regression tests.
