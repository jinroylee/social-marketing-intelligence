# S11 round 1 summary (neutral)

Range: `8ca1200f9ac2098316669ce05de2df552e58cfb8..HEAD` on `integration/pilot-roadmap`. Contract: `.scratch/pilot-roadmap/contracts/S11-contract.md` (13 ACs, 89 rows; S11-Q5b applied).

## Files

- **New:**
  - `src/smi_ingestion/adapters/capabilities.py`
  - `src/smi_ingestion/adapters/selection.py`
  - `src/smi_ingestion/stored_json.py`
  - `src/smi_tasks/discovery/selection.py`
  - `src/smi_review/configuration/sources.py`
- **Changed:**
  - `src/smi_ingestion/adapters/keyword_fixture.py`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`
  - `src/smi_ingestion/evidence.py`, `src/smi_ingestion/support/reader.py`
  - `src/smi_tasks/contracts.py`, `store.py`, `worker.py`, `execution.py`, `discovery/__init__.py`, `discovery/history.py`, `lineage/__init__.py`
  - `src/smi_review/api/router.py`, `workspace.py`, `app.py`, `configuration/settings.py`, `configuration/composition.py`
- **Instruction files:** 8 `AGENTS.md` files (the contract's protected-change list).
- **Docs:** `docs/source-integrations.md`, `docs/tasks.md`, `docs/local-review.md`, `docs/development.md`, `docs/data-model.md`, `docs/architecture.md`, `docs/implementation-spec.md`.
- **New tests:** `tests/test_source_capabilities.py`, `tests/test_selection_policy.py`, `tests/test_source_selection_tasks.py`, `tests/test_source_selection_live.py`, `tests/test_source_selection_history.py`, `tests/test_source_selection_campaign.py`, `tests/test_source_capabilities_api.py`, `tests/test_source_capability_receipts.py`, `tests/test_source_namespaces.py`, `tests/test_source_capability_docs.py`. 302 tests are collected.
- No existing test, helper or fixture changed.

## Behaviour

- **Registry.**
  - `capabilities.entries()` returns 11 literal route entries at `source-capabilities-v1`, each with an entry digest and a literal baseline digest.
  - `SourceCapabilities(workspace_id, readiness).read/read_all` returns an entry plus readiness facets; an unknown route gives `unknown_source_route`.
- **API.**
  - `GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/{route_id}` are source-free reads.
  - A query, also `?`, gives 400. A route ID outside `[a-z0-9-]{1,64}` gives 400. An unknown ID gives 404 `same-read`. An empty segment gives the router's 404. Without composition, the reads give 503 `configuration_required`.
  - The facets come from the `/readiness` reader on each read. `Route` has a `no_query` flag (default off).
- **Configuration.**
  - `[sources].capability_registry` is optional; another value gives `capability_registry_mismatch`.
  - `[offline.selection]` gives `SelectionPolicy`; an invalid table gives `invalid_selection_policy`.
  - Configurations without the tables keep their digest and readiness output.
- **Ordering.**
  - With a pinned policy, the offline and live keyword collectors order the candidates: known candidates by recency bucket, engagement and source position, then unknown-input candidates in source order.
  - Observation coverage holds `selection_policy`, `selection_rank` and `rank_inputs`. The run checkpoint holds `selection` (`policy_digest`, `ranked`, `omitted`).
  - A live out-of-window record gets no rank and an `outside_query_scope` omission.
- **Scope.**
  - New discovery scopes hold `capability`, and `selection_policy` when one is configured, on the proposal, campaign and schedule paths.
  - Live schedule authority holds the pin and the policy. Legacy authority is compared without them and against the baseline digest.
  - The discovery history context holds both keys; legacy rows default to no policy and the baseline pin.
- **Dispatch.**
  - Before a task's first run, a changed capability ends the task with `source_capability_changed` (in `TASK_FAILURE_CODES`), with no attempt, run, request, cost operation or observation.
  - A digest mismatch keeps `task_configuration_changed`.
- **Reads.**
  - `AcquisitionTasks.read` returns `selection` (`recorded`, `not_started`, `source_response_order`, `legacy_unrecorded`, `unreadable`), with omissions that include run-limit or run-failed reasons for finished tasks.
  - `IngestedEvidence.run_selection` and `IngestedEvidence.rank_inputs` are new reads.
  - The task, worker and run row reads decode stored JSON with `tolerant_loads`.
  - `TaskExecution` selects only `outcome`.

## Checks

- Guard: the 8 PROTECTED_CHANGE lines only.
- ruff, mypy (21 changed files), import-linter (11 kept), docs and client catalog: pass.
- Record: `.scratch/pilot-roadmap/harness/check-records/51484c845131-1795999671216531000-c4cace40f71f47b6a2f42e0fdc5ef958.json`, exit 1, valid, python and node not run.
- Node: 68 of 68.
- Focused managed run: 1,353 passed.
- Full managed run: 5,292 passed and 1 failed (`tests/test_runtime_health.py::test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`, a literal `TASK_FAILURE_CODES` set without `source_capability_changed`).
- Existing-test edit: `tests/test_runtime_health.py` line 260 adds `'source_capability_changed'` to the literal `task_codes` set of `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`. Record `3c288a38cff5-1796002924365878000-c2f9dd8a744947ab9d37a66a2a0dd794.json`, exit 1: 8 PROTECTED_CHANGE and 1 TEST_CHANGE. The rerun of that file: 24 passed.
