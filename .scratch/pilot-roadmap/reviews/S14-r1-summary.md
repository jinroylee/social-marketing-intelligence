# S14 round 1 summary (neutral)

Ticket: S14-implement. Base `7cc96c9efbeb1ce9b158e8fead289be231c24490`. Contract `.scratch/pilot-roadmap/contracts/S14-contract.md`. Report: `.scratch/pilot-roadmap/implementor/S14-r1-report.md`.

## What changed

- **Owners.**
  - `AcquisitionTasks.proposal_page` and `proposal_view` (`src/smi_tasks/proposals.py`) are new read ports: proposal pages newest first, and the scope review projection with tolerant decoding of each stored value.
  - `AssistantEnrichment.approve` now records only the approval. A new `submit` step submits one task from a saved approval.
  - `read`, `approve` and `submit` take no synthetic argument; they use the synthetic choice saved by `propose`.
  - `context` takes `limit` (owner code `invalid_enrichment_journey_limit`).
  - `find_journey` is new. It returns None when the journey table does not exist.
- **A1 API.** `src/smi_review/research_reads.py` adds 5 reads (AR1–AR5) and 3 commands (AC1 save, AC2 approval, AC3 submission) under `/api/v1`. They register through `decisions.reply`, and `A1_REASONS` holds 25 reason codes. No new API error code.
- **Agent tools.** `src/smi_review/tools/` holds the in-process `AgentTools` adapter: 9 tools, 2 human-only names and 9 tool errors. It has no HTTP route and is not composed in `ReviewApp`.
- **Client.**
  - `research.mjs` is new. `catalogs.mjs` gets `RESEARCH_DISPLAY` and the `research.*` keys in EN and KO.
  - `workspace.mjs` gets the inspector kind `scope_review`, and `entry.mjs` mounts the new screen.
- **Retirement.**
  - `GET /proposals`, `/proposals/{id}`, `/knowledge/answers/{id}/enrichment/new` and `/assistant-enrichments/{id}` serve the A1 shell.
  - `POST /proposals/{id}/approve`, `POST /knowledge/answers/{id}/enrichments` and `POST /assistant-enrichments/{id}/approve` give 404 and write no row.
  - `GET /proposals/new` and `POST /proposals` stay.
- **Docs.**
  - `docs/local-review.md` has a new A1 section and an "Internal agent tools" section.
  - `docs/tasks.md`, `docs/architecture.md` and `docs/client-review-checklist.md` changed.
  - 6 AGENTS.md files changed or added.
- **Tests.** 10 new test files: 8 Python test files, `tests/a1_support.py` and `tests/client/research.test.mjs`. Existing-test edits are only the approved S14-Q5b, S14-Q5c and S14-Q6 lines, in 11 files.

## Results

- Code head `f13f6bb`; test-only changes after the full suite in `e0aea81` and `ac3be4b` (S14-Q6).
- **Recorder.** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/ac3be4b679f9-1797205952539698000-e99e712d95fb4728ab31ee3178d7e76f.json` at `ac3be4b`: exit 1, `valid` true, `source_unchanged` true. Diagnostics: 7 PROTECTED_CHANGE; 24 TEST_CHANGE, 69 ASSERTION_CHANGE and 1 PARAMETER_CHANGE, all on the approved S14-Q5b, S14-Q5c and S14-Q6 lines. Test stages `not_run`.
- **Full suite.** One serial managed run at `f13f6bb`, run ID `implementor-20261213214019-64505`: 6390 passed, 3 failed (pytest 6834.71 s; wall 11 h 6 min with a slow database VM). Exit 1.
  - `test_edge_cases_library.py::test_e31_import_creates_no_repository_directory`: caused by the new property test (default Hypothesis database). Fixed in `e0aea81`; targeted rerun under the lock passes.
  - `test_task_callers.py::test_e62_no_agent_task_tool_and_no_tool_registry_module` (S13): finds the S14 tool names `task.status` and `task.events` in `src/smi_review/tools/__init__.py`.
  - `test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` (S13): finds 5 `compose_governed` calls (AR5 is the fifth; it passes `request_time`).
  - S14-Q6 (approved 2026-12-13): `test_task_callers.py:569` excludes only `src/smi_review/tools/__init__.py` from the grep; `test_task_reads_http.py:485-487` counts 5 calls and adds `research_reads.py`.
- **After the fixes.** Run `implementor-20261214085040-83233` under the lock (`test_task_callers.py`, `test_task_reads_http.py`, `test_research_reply_budget.py`, `test_edge_cases_library.py`): 95 passed, 0 failed. No second full run (coordinator decision).
- **Node.** 155 pass, 0 fail. Client catalogs: 1065 keys, 501 references.
- **Static stages by hand.** Ruff, mypy (28 changed files), import contracts (11 kept) and docs freshness passed.

## Gate fix (S14-gatefix)

- **Scope.** Six gate items: AC5/E65 (the order of the saved-request check and the checks of current state), four documentation items (AC14, AC15, E37), and the contract points S14-D1 and S14-D2.
- **Commits.** `9db002a` contract; `293918f` failing tests (9 of 10 failed); `4782b27` code; `60c75c0` docs; then the report commit.
- **Code.** `AssistantEnrichment.propose` checks the workspace, the actor and the answer requester, then the saved request, then (new request only) the synthetic visibility, the gap and the route. The A1 intact pre-gate of AC2 and AC3 moved into `approve_proposal` and `submit_approved`, after the replay lookups. `read_proposal` reads damaged JSON and an out-of-range approval time without an exception. The tool commands needed no change (see the report table).
- **Tests.** One new file, `tests/test_research_gatefix.py` (10 tests). No existing test, helper or fixture changed.
- **Docs.** `docs/source-integrations.md` (agent tools and the route boundary), `docs/local-review.md` (retired approve route, A1 check order, D1, D2), `docs/tasks.md` (tool submission, installed task tools, check order), two AGENTS.md files.
- **Checks.** Focused runs under the lock: 931 passed (29 files) and 904 passed (20 files, final code and docs), 0 failed. Ruff, mypy (4 modules), import contracts (11 kept) and docs freshness passed. Node not run (no client file changed). Full suite not run (ticket).
- **Report.** `.scratch/pilot-roadmap/implementor/S14-gatefix-report.md`.
- **Second gate fix (S14-gatefix2).** `approve_proposal` and `submit_approved` check the proposal of the workspace first (404 `enrichment_proposal_not_found`), then the saved rows of the request, then for new work the stored scope and limits (`proposal_input_changed`), then the digest, the approval and the configuration. Commits `aa1bb46` (4 failing tests), `05f5932` (code), `ba4f54a` (docs). Existing-test edit: `tests/test_tasks.py:476` only (S14-Q7, approved 2026-12-14). Runs under the lock: `implementor-20261214101035-7443` (30 files) 1143 passed, 1 failed (the S14-Q7 row before the edit); `implementor-20261214102416-11870` (`test_tasks.py` and the two gate fix files) 51 passed, 0 failed. Ruff, mypy, import contracts and docs freshness passed. Report: `.scratch/pilot-roadmap/implementor/S14-gatefix2-report.md`.
