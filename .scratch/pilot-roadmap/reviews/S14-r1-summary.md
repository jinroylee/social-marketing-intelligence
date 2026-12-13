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
- **Tests.** 10 new test files: 8 Python test files, `tests/a1_support.py` and `tests/client/research.test.mjs`. Existing-test edits are only the S14-Q5b and S14-Q5c lines that the owner approved, in 9 files.

## Results

- Code head `f13f6bb`; final head `e0aea81` (test-only change after the full suite).
- **Recorder.** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e0aea8159115-1797205685772824000-989314dfa1564f6ab834b3af13c9ce33.json` at `e0aea81`: exit 1, `valid` true, `source_unchanged` true. Diagnostics: 7 PROTECTED_CHANGE; 22 TEST_CHANGE, 67 ASSERTION_CHANGE and 1 PARAMETER_CHANGE, all on the S14-Q5b/Q5c approved lines. Test stages `not_run`.
- **Full suite.** One serial managed run at `f13f6bb`, run ID `implementor-20261213214019-64505`: 6390 passed, 3 failed (pytest 6834.71 s; wall 11 h 6 min with a slow database VM). Exit 1.
  - `test_edge_cases_library.py::test_e31_import_creates_no_repository_directory`: caused by the new property test (default Hypothesis database). Fixed in `e0aea81`; targeted rerun under the lock passes.
  - `test_task_callers.py::test_e62_no_agent_task_tool_and_no_tool_registry_module` (S13): finds the S14 tool names `task.status` and `task.events` in `src/smi_review/tools/__init__.py`.
  - `test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` (S13): finds 5 `compose_governed` calls (AR5 is the fifth; it passes `request_time`).
  - The two S13 tests are not changed. Their edits need owner approval; the exact lines are in the report (QUESTION).
- **Node.** 155 pass, 0 fail. Client catalogs: 1065 keys, 501 references.
- **Static stages by hand.** Ruff, mypy (28 changed files), import contracts (11 kept) and docs freshness passed.
