# S13 parity check: Validator report

- Voter: validator (claude-opus-5-5), generation 90fec8924c824c6599e7f7f32ea91381, dispatch S13-parity-check.
- Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/90fec8924c824c6599e7f7f32ea91381/tree; `git rev-parse HEAD` = 248050a20e4f0323d4cd072d00acef22ad73ce79; `git branch --show-current` = empty (detached HEAD). Product files equal 7cc96c9.
- Scope: `git diff 4499aa6 7cc96c9 -- src tests docs`.
- Base pages read from a `git archive` of 4499aa6 (scratchpad copy):
  - `src/smi_review/app.py:289-316` (the routes);
  - `src/smi_review/task_views.py` (the old `/tasks` and `/tasks/{id}`);
  - `src/smi_review/lineage_views.py` (the old `/tasks/{id}/lineage`);
  - `cost_views.task_summary` and `schedule_views.allowance_panel`.
- Method: own probes only.
  - Node stub probes on a scratchpad copy of HEAD's client and tests.
  - One database probe through `dbtest_lock.sh --managed validator`.
  - No full suite, no live provider call, nothing written in the tree.
- Not re-reported: every item of S13-decided.md and S13-known-issues.md. In particular, R2-C8 covers the reduced discovery-history projection, R4-C2 the TR4 fact labels, and R2-C13 the E30 state coverage.

## Result: 2 findings, both MINOR (0 BLOCKER, 0 MAJOR)

## F1: no control on T1 or in the inspector includes synthetic support; the retired lineage page linked it (MINOR, new in S13)

- Base: `src/smi_review/lineage_views.py:15-17` at 4499aa6. With synthetic support excluded, the old lineage page showed "Synthetic support excluded." and the link `/tasks/{id}/lineage?include_synthetic=yes` ("Include synthetic development support").
- HEAD:
  - The T1 button `[data-open-lineage]` (`src/smi_review/static/client/tasks.mjs:352-358`) sets only `lineage=<id>`.
  - The inspector (`src/smi_review/static/client/workspace.mjs`, `renderLineage`) shows "Synthetic development support included: No" with no link or control.
  - `git grep "synthetic=true" -- src/smi_review/static` has no hit. The only way to include synthetic support is to edit the URL by hand, and the docs checklist says so (`docs/local-review.md:704`: "make sure … that `&synthetic=true` changes the support list").
- Effect on real input: every task on the offline fixture route has synthetic support. From T1, the inspector shows no support item and counts all of them as restricted.
- Reproduction 1 (Node stub, T1 opened at `/tasks/<T>` with no query, then a click on `[data-open-lineage]`):
  ```
  VPROBE url after click: ["/tasks/1111…?lineage=1111…"]
  VPROBE TR4 call: [["/tasks/1111…/lineage?synthetic=false"]]
  VPROBE inspector links: [["/knowledge/publications/2222…","/tasks/1111…/costs"],"buttons:",0,"any element linking synthetic=true:",0]
  VPROBE inspector text: [["Synthetic development support included: No", …,"Support count: 2","Support restricted: 2"]]
  ```
- Reproduction 2 (database probe, a real F13 task with 2 inputs run to `usable_update`):
  ```
  PROBE /tasks/T/lineage:                200 state=governed support_count=2 restricted=2 shown=0
  PROBE /tasks/T/lineage?synthetic=true: 200 state=governed support_count=2 restricted=0 shown=2
  ```
- Why the tests pass: the E53 lineage parity test (`tests/test_task_parity.py:229`) and E47 (`tests/client/tasks.test.mjs:364`) open the screen at `/tasks/<id>?synthetic=true`, a URL that no screen control produces.
- Severity: MINOR.
  - It is a missing action of a retired page (the request asks for "a field, a link, a state or an action"), and it is reachable on real input.
  - But AC12's binding fact list for the lineage page ("stages, original authority, … publications with current availability, cost links") does not name the synthetic toggle. AC6 makes `synthetic` default to `false`, and S13-G14 says that leaving synthetic items out is correct.
  - So no acceptance criterion fails. Whether T1 must offer the toggle is an owner choice.
- Suggested correction (non-binding): an inspector link or button that sets `synthetic=true` (and back), with an EN/KO `task.lineage.*` key. `openInspector` already reads TR4 again when the `synthetic` value changes (`workspace.mjs:466-471`). Also a Node test that opens T1 without the query, uses that control, and expects the TR4 call `?synthetic=true`.

## F2: the inspector has no empty-state text for "no attempt" and "no publication receipt" (MINOR, new in S13)

- Base: `src/smi_review/lineage_views.py:50-51` ("No worker attempt or ingestion run recorded.") and `:61-62` ("No publication receipt recorded for this task.") at 4499aa6.
- HEAD: `renderLineage` shows only the `h4` headings. The catalogs have no such key: the `task.lineage.*`, `task.attempts.*` and `task.publications.*` keys hold no empty text, and only the timeline has `task.timeline.empty`.
- Reproduction (Node stub, TR4 with `attempts: []` and `publications: []`, inspector opened from T1):
  ```
  VPROBE2 {"attempts":["H4:Attempts"],"publications":["H4:Publications"]}
  ```
- Real input: a queued task, or a task refused before dispatch, has no attempt and no publication (S13-G15: such a read is a normal 200 read).
- Severity: MINOR. It is a missing empty state of the retired page, but AC12's fact list and the AC11 element contract do not require it, and the view does not misstate anything (the counts are visible in T1).
- Suggested correction (non-binding): two EN/KO `task.lineage.*` texts shown when the list is empty, and one Node stub assertion.

## Checked, no finding

### 1. Parity (AC12)

- **Old `/tasks`** (`task_views.py:11-16`): T1 list rows show the task link, status, outcome, origin and submitted time (`tasks.mjs:195-202`), and the empty state is `task.list.empty`. E53 list test: `tests/test_task_parity.py:131`.
- **Old `/tasks/{id}`** (`task_views.py:39-77`, `app.py:311-316`). T1 and TR2 have:
  - the costs, lineage, completion, offer and proposal links (`tasks.mjs:339-358`);
  - the live/synthetic route note (`:338`);
  - the facts (`[data-fact]`);
  - the failure and waiting codes;
  - the interpretation panel: status and the six counts, including catalogs and published claims;
  - discovery history, with the skip note, the prior-task link and the prior-publication link (`:425-446`);
  - the allowance panel: day, timezone, limit, used, remaining and enforcement, plus the counts (`:457-477`);
  - supplementation (the closed projection);
  - the publication links.
  
  The old `cost_views.task_summary` ("Current cost control") is now on `/tasks/{id}/costs` through `cost_views.task_operations` (`app.py:294-298`, `cost_views.py:30-46`), as AC12 says. The base execution `execution_id`, `request_id`, `selection` and the whole-JSON discovery fields are outside the AC4 closed projections (decided by the contract, or R2-C8).
- **Old `/tasks/{id}/lineage`** (`lineage_views.py:9-71`):
  - The inspector shows the stages, authority, limits, attempts (producer, recovery count, resumed by, phases, run), publications with availability and member counts, support and the costs link.
  - The submitted and finished times, execution, progress, failure and coverage come from TR2 in T1.
  - The publication link shows only for `available`, as before.
  - The cost operation details are on `/tasks/{id}/costs`.
  - Observations, derivations and publication method or coverage are outside the AC12 list (decided by the contract).
  - Missing beyond the list: F1 and F2 above.
- **One parity test for each retired page:** present. `tests/test_task_parity.py:131` (list), `:159` (task page) and `:220` (lineage page), each parametrized over the four kinds.

### 2. Secrecy and access

Database probe: a real F13 task with 2 inputs, all four reads over loopback, and the retired HTML routes.
```
PROBE outcome usable_update AC8 rows equal: True
PROBE /tasks: 200 bytes=599 hits={}
PROBE /tasks/T: 200 bytes=2466 hits={'manifest_file': 1}        <- the key `manifest_hash` (AC4 allows it)
PROBE /tasks/T/events: 200 bytes=3376 hits={'execution_id_key': 10}   <- TR3 wire key (contract)
PROBE /tasks/T/lineage?synthetic=true: 200 bytes=2672 hits={}
PROBE /tasks/T/events?after=999999: 200 … reset={'oldest_sequence': 1} events=10   (AC2: after > head gives reset)
PROBE html /tasks/T -> 200 (client shell, no task data); /tasks/T/lineage and ?include_synthetic=yes -> 404
```
- The probe searched for the tmp path, the manifest file name, `account.json`, the `synthetic://` references, the account handle, the account native ID and `operation_id`. Apart from the two allowed keys, there were 0 hits.
- TR2 `scope` held only allowed keys plus `reference_count`. TR4 `authority` held only the closed scope keys, and `run` held only the AC6 keys.
- The AC8 rows of all eight tables were equal before and after the reads.
- Cursors: TR1 `next_cursor` is a task ID, and TR3 uses the decimal domain with a reset. The reads are bounded and far under 1 MiB, and the budget tests exist (`tests/test_task_reply_budget.py`).
- The `/tasks/{id}/costs` HTML now shows the per-operation cost detail. The retired lineage page already showed it, so this is not new exposure.

### 3. Existing tests (S13-Q3 to Q3e)

- All 16 changed existing test files were read in `git diff 4499aa6 7cc96c9`.
- Each base assertion stays, with only these kinds of change:
  - a route-call change (`request(...)` to `task_page(...)` or `/api/v1/...`);
  - a catalog-text literal (`'Origin: &quot;campaign&quot;'` to `'Origin: Campaign'`, `'Ingestion: partial'` to `'Ingestion: Partial'`, the stage texts, `'resumable'` to `'Resumable: Yes'`, the last one stronger);
  - the listed count and route-set edits (`test_graph_pages.py:1265,1833`, `test_decisions_commands.py:404-405`);
  - `task-coverage.mjs:12`.
- Two moves are not plain route-call changes. Both keep their assertions and follow binding text:
  - (a) `test_task_lineage.py:165-187`: the cost assertions moved to `/tasks/{id}/costs` (AC12 puts the cost detail there). The secret-absence assertions now cover both pages, which is stronger. The forged-actor status 422 became 400 on the API route (AC5).
  - (b) `test_task_concurrency.py:244-252`: `'offline-task-worker'` moved from the task page to the TR4 attempt producer, because S13-G11 makes the TR2 owner null for a recoverable task.
- One narrowing that is not a weakening: `test_task_lineage.py:200-201` checks the absence of the revoked-publication link only in the inspector region. The T1 region links every publication ID, as the retired `/tasks/{id}` page did (`task_views.py:75-76`).
- Note: `task_page` markup includes attribute values, so a code assertion (for example `'normalization_failed' in page`) can match the element's `data-value` rather than visible text. The code is still shown through its catalog text on that element (R3-C1). The assertion is not empty, so this is not a finding.
