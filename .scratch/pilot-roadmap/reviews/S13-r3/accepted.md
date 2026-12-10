# S13 round 3 accepted findings (reviews/S13-r3/)

Tally: `python3 tools/tally.py reviews/S13-r3` (2 Claude votes and 1 Validator vote for each candidate). The step-back note (implementor/S13-stepback.md) changed the method; one more round follows (harness v2.1 4.4). Binding lines: reviews/S13-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MAJOR | fix by the step-back method (one display schema and one total render function) |
| C2 | MINOR | MINOR | known issue |

## C1 — Partial R2-C12 localization correction (reviews/S13-r3/candidates.md C1)
METHOD (binding, from implementor/S13-stepback.md, accepted by the coordinator because it changes the method): one display schema (TASK_DISPLAY) and one total render function under every T1 and task_lineage inspector site; remove `taskValue` string passthrough and JSON.stringify; every coded leaf goes through its owner map with the unknown fallback and keeps its code in data-value; a Node walk test over every code of every owner set in EN and KO; a schema-against-owner Python test; a static guard. The kind `data` is allowed only for leaves with an open, unbounded value set (free text, identifiers, timestamps); the ingestion run status, the run count names, the allowance enforcement, the discovery decision and reason, and the supplementation reasons get maps.
**CORRECTION INSTRUCTION C1** (covers C1 only; one root cause: T1 and inspector consumers that call `taskValue` for coded values instead of `taskText`/`taskCodeText`)
- Behaviour to reach (AC11, E23, E24, R2-C12 accepted instruction):
  - Inspector `[data-phases]` (`workspace.mjs:392-393`): each entry renders `taskText(TASK_PHASE_TEXT, entry)`. The `unknown` entry and any value outside the map show `task.phase.unknown`.
  - Inspector `[data-run-waiting]` (`workspace.mjs:400`): `run.waiting.code` renders `taskText(TASK_CODE_TEXT, code)`, with unknown → `task.code.unknown`.
  - T1 `[data-fact="waiting"]` (`tasks.mjs:367`, `FACT_VALUES.waiting`): show no raw code. A readable waiting object shows its code through `TASK_CODE_TEXT`, and `resumable`/`retry_not_before` as values. Null and unreadable values keep the `task.fact.none` and `task.value.unreadable` texts.
  - T1 `[data-discovery="outcome"]` (`tasks.mjs:429`): `taskCodeText(value.outcome, TASK_OUTCOME_TEXT)`.
  - Inspector `[data-fact="authority"]` (`workspace.mjs:379`): `authority.origin` renders through `TASK_ORIGIN_TEXT`. Non-binding: the shape of the rest of the authority text.
  - Each coded element keeps the raw code in a `data-value` attribute (as R2-C12). Wire values, option values and query values do not change.
  - Non-binding: `run.status`, discovery `decision`/`reason`, allowance `enforcement`, run/allowance count names, and nested scope/limits keys may stay as they are (decided known limits; no task-owned value set).
- Failing regression test to commit first: `tests/client/tasks.test.mjs` test `C12 class: the waiting fact, discovery outcome, recorded phases, run wait and authority origin render through the catalog in KO`.
  - Input: locale `ko`. Stub TR2: `waiting {code:'provider_pending', resumable:true, retry_not_before:null}` and `discovery_history {decision:'skip', outcome:'no_usable_update', …}`. Stub TR4 attempt: `phases ['collecting','waiting','unknown']`, `run.waiting {code:'provider_pending', resumable:true}`, `authority.origin 'campaign'`.
  - Expected: `[data-fact="waiting"]` contains `ko['task.code.provider_pending']`. `[data-discovery="outcome"]` contains `ko['task.outcome.no_usable_update']`. `[data-phases]` equals the label plus `ko['task.phase.collecting']`, `ko['task.phase.waiting']` and `ko['task.phase.unknown']`. `[data-run-waiting]` contains `ko['task.code.provider_pending']`. `[data-fact="authority"]` contains `ko['task.origin.campaign']`. None of these texts contains `provider_pending`, `no_usable_update`, `collecting` or `"origin":"campaign"`.
  - Optional real-producer pin (EN, existing harness): in `tests/test_task_parity.py`, the lineage parity test asserts that `report['text']` does not contain the raw `Recorded phases: collecting,` and contains `en['task.phase.collecting']`.
- Scope limits:
  - Change only `src/smi_review/static/client/tasks.mjs`, `workspace.mjs` (imports from `catalogs.mjs`; add no catalog key unless a check needs one) and S13-new tests.
  - Update the S13-new expectation `tests/client/tasks.test.mjs:367` ('Recorded phases: collecting, resumed') to the catalog text.
  - Update docs `docs/local-review.md:650-651` (T1 element contract) and `src/smi_review/static/client/AGENTS.md` if it lists the translated facts.
  - No change to TR2/TR4 Python projections, owner reads, option values or `data-value` codes.
