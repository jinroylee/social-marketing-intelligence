# S13 step-back note: coded values that T1 and the task_lineage inspector show as raw text

Dispatch: S13-stepback. Generation: 1a05a042635841a6b68b635b5f453d4c. Product head: `ab2c07e`. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`.

Inputs:
- `reviews/S13-r3/candidates.md` and `reviews/S13-r3/validator-vote.md`.
- `reviews/S13-r1/accepted.md`, `reviews/S13-r2/accepted.md` and `reviews/S13-r2/candidates.md`.
- `reviews/S13-decided.md` and `contracts/S13-contract.md` (AC11, AC12, E23, E24, E25 and E53).
- The active lessons and the edge-case catalog of the control checkout.

Lessons applied:
- IMPLEM-011: a second correction of one class needs a step-back note and one total boundary with a structural test.
- IMPLEM-019: AC11 has sibling clauses, so every render site of T1 and of the inspector is in scope.
- IMPLEM-017: each AC11, E23, E24 and E53 clause maps to one assertion.
- IMPLEM-022: the expected codes come from the owner literals and the expected text comes from the catalog file. Each set that an every-item check uses is asserted to be non-empty.
- IMPLEM-021: the value sets have one owner. The client does not keep a second copy that can disagree.

Catalog rows: C5.1 (registry and consumer drift), C5.2 (an unknown code), C6.1 (existing consumers) and C8.4 (test oracle).

## 1. What the open findings have in common

### The class

The class is a coded value that T1 or the task_lineage inspector shows as raw text, not through a `task.*` catalog key. A coded value comes from a closed owner set, for example a phase, a status, an outcome, an origin, a wait code or a reason. The consumers are `src/smi_review/static/client/tasks.mjs`, `workspace.mjs` and `catalogs.mjs`.

### The findings of the class

| Finding | Severity | Sites |
|---|---|---|
| R2-C12 | MAJOR, fixed in `d4ce260` and `ab2c07e` | The filter options, the list-row status, outcome and origin, the facts status, outcome, origin, execution and progress, and the five inspector stages. |
| R2-C7, the T1 part | MAJOR, fixed in `2c80d2d` | The supplementation state, decision and reason. |
| R3-C1 | MAJOR, open (a partial correction of R2-C12) | The waiting fact, the failure fact, the discovery outcome, the authority origin, the recorded phases, the run status and the run wait code. |
| The S13-r2fix class check | Recorded as known limits in `S13-decided.md` | The recorded phases, the run status, the run wait code, the run count names, the discovery decision and reason, the allowance enforcement, and the unknown supplementation reasons. R3-C1 shows that maps already exist for some of these codes, so the decided text "no map covers" is wrong for them. |

### MINOR findings of the same class or of an adjacent class

- R2-C4 (known issue). TR2 and TR4 `scope_version` and the TR3 `events[].phase`, `status` and `outcome` copy the stored text. This is the server half of the same class: the owner set closes a value on the wire only for some fields. TR2 also closes only the keys of `discovery_history` and `daily_allowance` (`status._closed`). It does not close the values `decision`, `reason`, `outcome` and `enforcement`.
- R2-C3 and R2-C5 (known issues). A field that must have a closed form (an identifier, a request ID) echoes other text. T1 then shows that text.
- R2-C8 (known issue). `docs/local-review.md:401` claims T1 shows facts that it does not show. The docs list fields one at a time, so they drift as the code does.

### The common cause

1. The default renderer is not safe. `taskValue` (`catalogs.mjs`) gives a string as it is and gives an object as `JSON.stringify`. The catalog path (`taskText`, `taskCodeText`) applies only when a site asks for it. Every site that does not ask shows the code.
2. Objects hide codes. The facts `initiator`, `scope`, `limits`, `proposal_approval`, `historical_coverage`, `failure`, `waiting` and `attempts`, and the inspector `authority` and `limits`, show as JSON. Each nested code shows raw, and no field-level check sees it.
3. The work is a list of named fields. Each round fixed the fields that the finding named, and the class check read fields by name. No artifact lists every visible leaf of TR1, TR2 and TR4.
4. The tests prove the catalog side only. `test_c12_the_value_maps_equal_the_owner_lists` and the import-time check prove that each map is complete. No test proves that each consumer calls a map. Some S13 tests fix the defect in place: `tests/client/tasks.test.mjs:367` expects `Recorded phases: collecting, resumed`, `:370` expects `Original authority: {`, and `tests/test_task_parity.py:159-160` expect the raw coverage statement codes.

### Inventory of the visible leaves that are still raw at `ab2c07e`

| Screen | Site | Leaf | Current render | Owner set |
|---|---|---|---|---|
| T1 facts | `tasks.mjs:367` `initiator` | `kind` | JSON | `progress.known_actor` kinds |
| T1 facts | `scope` | `route`, `intent`, schedule keys | JSON | `status.TASK_ROUTES`, `status.INTENTS` |
| T1 facts | `limits` | the 4 key names | JSON | `status.LIMIT_KEYS` |
| T1 facts | `proposal_approval` | the key names | JSON | the TR2 projection |
| T1 facts | `coverage` | the 19 key names, `scope` and `market_coverage` | JSON | `status.COVERAGE_KEYS`, `status.COVERAGE_STATEMENTS` |
| T1 facts | `failure` | `phase`, `code` | JSON | `progress.FAILURE_PHASES`, `progress.EVENT_CODES` |
| T1 facts | `waiting` | `code` | JSON | `progress.EVENT_CODES` |
| T1 facts | `attempts` | the key names | JSON | the TR2 projection |
| T1 discovery | `tasks.mjs:425-429` | `decision`, `reason`, `outcome` | raw | the discovery owner literals, `status.OUTCOMES` |
| T1 allowance | `tasks.mjs:460` and `counts()` | `enforcement`, the count names | raw | `schedules/allowance.py` literals |
| Inspector | `workspace.mjs:379-380` | `authority` (`origin` and the nested keys), `limits` | JSON | `status.ORIGINS`, `current.AUTHORITY_SCOPE_KEYS`, `current.LIMIT_KEYS` |
| Inspector | `workspace.mjs:393` | each `phases[]` entry | raw | `progress.PHASES` |
| Inspector | `workspace.mjs:397` | `run.status` | raw | the ingestion run writer (a free `TEXT` column) |
| Inspector | `workspace.mjs:400` | `run.waiting.code` | raw | `progress.EVENT_CODES` |
| Inspector | `workspace.mjs:404` | the run count names | raw | the ingestion observation states |
| Inspector | `workspace.mjs:427` | publication `availability` | raw | the TR4 availability set |

That is 16 sites, with about 40 coded leaves (an estimate), as against the 7 sites that R3-C1 names. The other visible leaves are IDs, times, counts, flags or data text. The data text is the three free-text scope keys, the provider, adapter and format version, the time zone, `scope_version` and the actor IDs.

## 2. Can the current approach satisfy AC11, E23, E24 and E53?

No.

- AC11 says "Every text uses `task.*` catalog keys with EN and KO values". This is a rule for all of the text. The current approach is a list of sites, and nothing proves that the list is complete. Round 2 fixed the sites that R2-C12 and R2-C7 named, and round 3 found 7 more. The inventory above has 16 sites that are still raw. A fourth round of the same kind fixes the sites that it names and leaves the next ones.
- E23 and E24 say that T1 renders each phase and each event code through `task.phase.*` and `task.code.*`. Phases show at three places (the timeline, the recorded phases, the progress fact). Event codes show at five places (the timeline, the failure line, the waiting line, the failure and waiting facts, and the run wait code). The map applies at some of these places only. An approach that fixes one place at a time cannot show that it reached all of them.
- E25 says that an unknown code shows `task.phase.unknown` or `task.code.unknown`. A code inside a JSON object or a raw string bypasses the fallback, so an unknown code shows raw.
- E53 says that T1 renders each fact of the retired pages. The parity tests find each value as a substring of the page. A raw code passes this check, so the oracle cannot find the defect. `test_task_parity.py:159-160` asserts the raw code.

The cause is the method, not the effort of one round. The safe path must be the default, and one test must reach every leaf.

## 3. A different approach

### Design

1. **One display schema.** A new module `src/smi_review/static/client/task-display.mjs` holds `TASK_DISPLAY`. It declares every visible leaf of TR1, TR2 and TR4 with one kind each:
   - `code(...maps)`: a closed owner set, shown through its catalog maps;
   - `id`, `time`, `count`, `flag`;
   - `data`: text of the data. This is allowed only for the leaves listed in section 1, and each one has a comment with its reason;
   - `record({key: kind})`: an object. Each key has a label `task.field.<key>`, and an undeclared key is not shown;
   - `list(kind)`: an array of one kind.
2. **One total render function.** `display(kind, value)` returns one text function. `displayNode(region, kind, value, attributes)` builds the element.
   - null gives `task.fact.none`, and the unreadable value gives `task.value.unreadable`;
   - a value of the wrong JSON type gives `task.value.unreadable`;
   - a code outside its maps gives `task.value.unknown`. For phases and event codes it gives `task.phase.unknown` and `task.code.unknown` (E25);
   - a record gives one child element for each declared key, as "label: value". A list gives one child element for each item;
   - each code leaf keeps its code in `data-value` on its own element (R2-C12 rule);
   - no branch gives a raw string of a `code` kind or uses `JSON.stringify`.
3. **One path for every site.** Every T1 and inspector site calls `displayNode` with its schema entry. `taskValue` is removed from `catalogs.mjs`, together with its callers (principle: migrate callers, then delete the old API). The interpretation status map stays a `code` kind.
4. **One owner for each value set.** Each `code` map gets its keys from an owner list in Python. New maps cover these sets:
   - `TASK_ROUTE_TEXT`, `TASK_INTENT_TEXT` and `TASK_FAILURE_PHASE_TEXT`;
   - `TASK_COVERAGE_STATEMENT_TEXT`, `TASK_ACTOR_KIND_TEXT` and `TASK_AVAILABILITY_TEXT`;
   - `TASK_DISCOVERY_DECISION_TEXT` and `TASK_DISCOVERY_REASON_TEXT`;
   - `TASK_ALLOWANCE_ENFORCEMENT_TEXT` and `TASK_COUNT_NAME_TEXT` (the allowance and run count names);
   - `TASK_RUN_STATUS_TEXT` (the ingestion run writer literals, with the unknown fallback).

   Each new map is also in the import-time check. The field labels are `task.field.*`. The new EN and KO key pairs are about 100 (an estimate: about 45 field labels and about 55 values).
5. **No wire change.** TR1 to TR4 and the owner reads do not change (AC13). The client closes the display, so a tampered server value shows `task.value.unknown` on the screen. The wire half of R2-C4 stays a known issue, because S14 agent tools read the wire.

### Files

- New: `src/smi_review/static/client/task-display.mjs`. It is served as a bundled asset by `src/smi_review/http.py`, as the client AGENTS.md rule requires for a new module.
- Changed: `tasks.mjs` (every fact, panel and list site), `workspace.mjs` (`renderLineage` only), and `catalogs.mjs` (the new maps and keys, `taskValue` removed).
- Docs: `docs/local-review.md` (the T1 element contract and the R2-C8 sentence at `:401`), `src/smi_review/static/client/AGENTS.md`, `src/smi_review/AGENTS.md`, and the decided-limits line of `reviews/S13-decided.md` (for the coordinator).
- Tests: S13-new test files only, as listed under the test plan.

### Migration of existing behaviour

- The element contract stays the same: `data-fact`, `data-field`, `data-task-*`, `data-phases`, `data-run`, `data-run-waiting`, `data-stage` and `data-value`.
- The option `value` attributes and the query values stay the codes (AC3).
- The visible text of the object facts changes from JSON to labelled lines. Each code is also in a `data-value` attribute.
- Pre-existing tests read the T1 page through `tests/task_page_support.py`, and that page includes the attributes. Examples are `tests/test_discovery_history.py:97` (`'unchanged_fresh_published' in page`), `test_schedule_allowance.py`, `test_supplementation.py:139` and `test_task_lineage.py`. A substring check of a code keeps passing because of `data-value`, as in R2-C7 and R2-C12. Before the fix commit, I run each pre-existing file that calls `task_page`. If a pre-existing line fails, I return QUESTION with the file and the line, and I do not edit it.
- S13-new expectations change to the catalog text. These are `tests/client/tasks.test.mjs:171-183`, `:367` and `:370`, and `tests/test_task_parity.py:159-160` and the list and lineage parity rows.

### Test plan

Each test fails at `ab2c07e` and is committed before the fix.

1. **The R3-C1 regression.** This is the test of the validator instruction: `tests/client/tasks.test.mjs` `C12 class: the waiting fact, discovery outcome, recorded phases, run wait and authority origin render through the catalog in KO`, with its literal input and expected values.
2. **The structural walk (Node).** `tests/client/tasks.test.mjs` `every coded leaf of T1 and the inspector renders through the catalog in EN and KO`.
   - The test builds one stub TR2 and one stub TR4 for each code of each `code` leaf of `TASK_DISPLAY`. It mounts T1 and the inspector in EN and in KO.
   - For each code leaf, it asserts that the element text contains the catalog text of the code and does not contain the code itself. It also asserts that `data-value` equals the code.
   - It asserts that an unknown code (`zz_unknown`) shows the unknown text at each code leaf.
   - It asserts that no element text in the whole document contains a token of the union of the code sets. Word boundaries apply, and attributes are not checked.
   - It asserts that the set of leaves that it visited equals the set of leaves of `TASK_DISPLAY`, and that the set is not empty (IMPLEM-022).
3. **The schema against the owners (Python).** `tests/test_task_parity.py::test_the_display_schema_equals_the_wire_and_the_owner_sets`.
   - Each key path of the TR2 and TR4 projections (`status.status`, `lineage/current.current` on the F13 tasks of `built()`) has an entry in `TASK_DISPLAY`. Each schema path is a wire path, so the schema has no extra path.
   - The keys of each `code` map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets, as in the R2-C7 test.
4. **The static guard (Python).** `tests/test_task_parity.py::test_no_task_render_site_bypasses_the_display_function`. In `tasks.mjs` and in `renderLineage` of `workspace.mjs`, `git grep` finds no `JSON.stringify` and no `taskValue`. `catalogs.mjs` exports no `taskValue`.
5. **The real producers (EN pin).** The E53 parity tests of `tests/test_task_parity.py` run the real F13 producers (campaign, assistant, schedule, discovery and the simulated wait) through `tests/client/tasks-http.mjs`. Each one also asserts that `report['text']` contains no token of the union of the code sets. If the HTTP script can pass the locale, the test also runs in KO.

Then: the class check against the inventory of section 1, `check.py --static`, the recorder, one full serial managed pytest run, and Node.

### Cost in rounds

- One correction round (round 4). The fix is larger than round 2: one new module of about 150 lines, about 25 render sites, about 100 EN and KO key pairs, five tests and the docs. The order is the R3-C1 test, the four structural tests, and then one fix commit.
- One review round. The structural walk and the static guard make the class reviewable by one test result, not by a reading of the sites. A hunter can still find wrong wording, but a raw code of a declared set fails the walk test.
- The risk is a pre-existing test line that reads the visible text of a fact. Section 3 says how it is found. If such a line fails, it needs one owner question.

## 4. Recommendation

Change the method. Put one display schema and one total render function under every T1 and inspector site, remove `taskValue`, and prove the class with a walk test that renders every code of every owner set in EN and KO, plus a schema-against-owner test and a static guard.

This closes R3-C1 by construction. Every R3-C1 site is a leaf of the schema, and the walk test covers each one. C1 does not need a separate narrow fix. The R3-C1 regression test of the validator instruction is still the first commit, so the accepted reproduction is kept. The method also closes the display half of the decided known limits (the run status, the count names, the discovery decision and reason, the allowance enforcement) and of R2-C4. The wire half of R2-C4 and R3-C2 are outside this class and stay known issues.

Decisions for the coordinator:
- The kind `data` is allowed only for the leaves listed in section 1. If the owner wants the ingestion run status or the count names to stay raw, that is a product decision, and the schema records it as `data` with the reason.
- I estimate about 100 new EN and KO keys. A KO wording review is outside the gate (S25 and S35).
