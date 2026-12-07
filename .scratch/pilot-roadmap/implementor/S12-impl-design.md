# S12 implementation design (lead brief for the implementation agents)

Goal: a marketer creates a campaign, gets an automatically saved supported shortlist, optionally curates it and explicitly regenerates after new knowledge, all through the C1 client and the public `/api/v1` routes R1–R17. The legacy English-only campaign forms are retired after parity.

Binding inputs (read them; every AC and row is binding):
- Contract: `.scratch/pilot-roadmap/contracts/S12-contract.md` (17 ACs, 74 rows E01–E74).
- Constraints: `.scratch/pilot-roadmap/reviews/S12-constraints.md`. **S12-E39 overrides row E39**: server 1 uses `fail_calls` {1, 2}, so R5 and the second brief both end `not_recorded`. At the S12 head the legacy recommend route is gone, so the second brief also goes through R5.
- Code maps: `.scratch/pilot-roadmap/implementor/S12-impl-codemap.md` (server, client, tests, docs; `path:line`) and `S12-impl-legacy-uses.md` (every use of a retired route).
- Plan notes: `.scratch/pilot-roadmap/implementor/S12-plan-notes.md`.
- Spec (read-only, never edit): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/implementation-roadmap/specs/12-campaign-decisions.md`.
- Lessons and catalog (read-only, control checkout): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/playbook/implementor.jsonl`, `.../harness/edge-case-catalog.md`. Apply IMPLEM-010, 011, 015, 017, 019, 020, 021, 022, 023 and catalog C3.7, C8.3, C8.4.
- Hypothesis strategies: `tests/edge_cases/` (read its AGENTS.md); use them where a row's input class fits.

## Rules for every agent

- Work in `/Users/makinarocks/smi-h2/sources/implementor/1a05a042635841a6b68b635b5f453d4c/tree` on the branch `integration/pilot-roadmap`. Never push. Never edit `tools/check.py`, `conftest.py` (any), `pyproject.toml`, CI files, the spec, or files outside your scope list.
- Existing tests, helpers and fixtures (any file under `tests/` that exists at base `5460afe`) must NOT be edited, except the 15 files the owner approved, and only by the retirement agent (C) for calls to retired routes. A new file under `tests/` is free. If you need any other existing-test edit: stop and report it (file, exact change, why).
- Secrets: never open, cat or grep `.env`, `.env.*` or untracked secret files; search with `git grep` or explicit tracked paths. Never print environment variable values.
- Database-touching commands (pytest of DB tests) ONLY through: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed implementor -- uv run --locked pytest -q <focused tests>`. One at a time. Never `uv --active`, never the control checkout `.venv`, no env-file tests, no `--parallel`. Never kill a managed run. Run focused tests only; NEVER the full suite.
- Static checks (no database): `PATH="$PATH:/opt/miniconda3/bin" uv run --locked python tools/check.py --static`. Fix what it reports in your new code; do not widen baselines.
- Simulated external I/O only; never a live provider call.
- Test-first where you add behaviour: commit the failing tests first (`test(s12): ...`), then the code (`feat(s12): ...`). Focused commits. Stage only your own paths (`git add <paths>`), never `git add -A`. If `index.lock` exists, wait a few seconds and retry. End every commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Write all new prose, docstrings and comments in ASD-STE100 (short sentences, approved words, active voice). Comments only for a non-obvious why.
- One test per edge-case row at least, plus variants of the row's input class; every expected value is a literal or follows from the fixture table (IMPLEM-022, E47), every-item assertion also asserts non-empty (E48), each expected value has a near-miss control (E49). Independent acceptance tests exist that you cannot see: implement to the contract, not to your tests alone.
- Name each test after its row: `test_e14_...`. Keep a row → test map in your final report.

## Architecture

### API envelope additions (`smi_review/api/`)

- `ApiFault` gains an optional `detail: dict | None = None` (keys `reason`, `expected_head`, `current_head` only). `error_envelope` merges `detail` into `error` when it is not None. Other routes stay byte-identical (`tests/test_graph_pages.py:1145` asserts the exact S10/S17 error object).
- `Route` gains `reasons: bool = False`. The router: when the request path full-matches the pattern of any route with `reasons=True` (any method), every error envelope of that request has `error.reason` (null when the fault has none). This covers router-level refusals (CSRF 403, 413, depth, bad query) on S12 paths (AC3: "each refused S12 command or read").
- The 4-key command body check: S12 command parsers require exactly `{request_id, target, expected_head, payload}` (contract Definitions).
- Router trap: an `ApiFault` raised after `execute` on POST, and a `ValueError` after dispatch, become 503 (`router.py:126-134`). Raise every S12 fault inside `execute` from the fault map; validate UUIDs in the parser so that no owner raises `ValueError`.

### `smi_review/decisions/` (new package, the S12 facade; holds no SQL)

| Module | Owner (agent) | Content |
|---|---|---|
| `__init__.py` | A1 | `DecisionWorkspace(campaigns, tasks, recommendations, inbox, knowledge, *, reviewer, automation)`; `routes()` returns the command routes, the source-free read routes (A1) and `governed.routes(self)` (A2). |
| `faults.py` | A1 | `campaign_fault(error) -> ApiFault`: the AC3 table (status, code, retry kind, `reason`). Conflict heads: `head_conflict(error, expected, current)`. One finite reason list `REASONS` (exported, used by the docs and client checks). |
| `commands.py` | A1 | parsers and executors of R1–R8 (body shape, brief bounds AC8, method AC1, `confirmed` AC1, `include_synthetic` refusal E12). |
| `history.py` | A1 | R9, R10, R11, R12, R15, R16, R17 projections (source-free, 2,000 cut, `original_input` uncut). |
| `governed.py` | A2 | R13, R14 projections, `result_statement` (AC7), paging (1–23), 500 cut, governed metadata. |
| `text.py` | A1 | the text cut, reusing `smi_review.workspace.excerpt` rules (add new exempt keys there only if needed; prefer a local exempt set). |

Composition: `ReviewApp` builds `self.decisions = DecisionWorkspace(...)` with `reviewer=self.actor`, `automation=self.worker`, and passes `*self.decisions.routes()` to `ApiRouter(routes=...)` beside the workspace and graph routes (`app.py:143-148`). The reviewer is read from `app.actor` at request time (the reviewer actor seam sets `app.actor` after construction), so pass a callable or read `app.actor` lazily.

### Owner changes (smallest set)

- `smi_campaigns/reads.py` (A1 adds; A2 may add only new functions at the end of the file): `readable_count(value)` (int, not bool, 0..9,007,199,254,740,991), `brief_page`, `shortlist_page`, `interpretation_page`, `read_brief` (exact brief + newest 20 interpretations + count), each with `checked_at` from `SELECT now()` and `::text` decoding through `_decode`. A2 adds `read_comparison_page` and `read_shortlist_view` (governed, with owner validity like `read_candidate_evidence`). Do not edit `store.py` unless an owner method must change; call the read functions directly from the facade.
- `smi_tasks/campaigns/__init__.py` (A1):
  - `recommend`: after the shortlist commit, any exception of the admission (`EvidenceError`, `psycopg.Error`, `OSError`, other `Exception`) gives the saved result with `disposition: {status: 'not_recorded', reason: None, task_id: None}`; success gives the disposition from `read_campaign_discovery`. One total boundary (IMPLEM-011).
  - `disposition(shortlist_id, actor)`: `not_applicable` for a human revision; `not_recorded` for a generated revision with no row; else `{status, reason, task_id}`.
  - `admit(shortlist_id, actor)` (R7): admits only in `not_recorded`; every other state returns the current disposition and writes nothing; never a second admission.
  - `regenerate`: an event has at most one successor (AC10 G6, row E72). A new request with the current heads, for an event that already has a saved successor, returns the first request's outcome as `duplicate` with the first `request_id`, and saves nothing.
- `smi_tasks/notifications/store.py`: `regeneration_href` stays unchanged (it is the admission gate at `smi_tasks/campaigns/__init__.py:107`, and `tests/test_campaign_regeneration.py:54` asserts it as an owner value). Views build the new screen URL from the event ID instead.
- Synthetic: every S12 command passes `include_synthetic=False`.

### Client (`smi_review/static/client/`, agent B)

New modules for AC13 screens, `catalogs.mjs` `decisions.*` keys (AC14), the reason map (AC3), the `api.mjs` error parser accepts `reason`, `entry.mjs` selects the screen from the `view` query key, the served asset list (`smi_review/http.py:19-21`) and `tests/client/workspace-http.mjs:15` list the new modules (the latter is an existing test file: B must not edit it; report the needed line to the lead). Node tests: new `tests/client/decisions*.test.mjs` (the Node stage runs `tests/client/*.test.mjs` only).

### Retirement (agent C, after A1, A2 and B)

Parity tests (`tests/test_decisions_parity.py`, E50) first in their own commit, then one late commit removes the legacy routes, views and `static/review.js` brief-form code, adds `GET /campaigns/{id}/dataset-comparison`, changes the frozen redirect, rewrites the links, and migrates the 15 approved test files (only calls to retired routes; owner assertions stay). Frozen-dataset shortlist saves and draft saves in migrated tests call the owner `save_shortlist` directly (no `/api/v1` route saves on a frozen comparison or saves a draft).

### Docs (agent D, last)

AC17 files, the five AGENTS.md files (each has a CLAUDE.md symlink; keep it), `docs/client-review-checklist.md`, E29–E33 tests in `tests/test_decisions_docs.py`. Keep the sentence "both comparison modes, frozen-dataset and current-knowledge" in `docs/local-review.md` (`tests/test_workspace_inspector.py:899-905`). `tools/check_docs.py` must pass.

## Row and AC assignment

- A1: AC1–AC4, AC8, AC9, AC10, AC12 (E53, command-side synthetic), AC16 (R9/R10/R11 parts); rows E03, E04, E05, E07, E09, E10, E11, E12 (commands), E15, E16, E18, E19, E21, E22, E24 (R9, R15, R16 parts), E27, E28, E34 (server part), E35, E37 (R5, R7), E39, E40 (source-free reads), E41, E42, E53, E55, E58, E62, E63, E64, E65, E66, E67, E68, E70, E71, E72, E73. Fixture module `tests/decisions_support.py` (F12, F12-tiktok, F12-sufficient, F12-large builders, the admission fault seam, server start/restart helpers).
- A2: AC5, AC6, AC7, AC11, AC12 (judgments), AC16 (R13/R14 parts); rows E01, E02, E08, E12 (reads), E13, E14, E23, E24 (R13, R14 parts), E37 (R14), E38, E40 (R13, R14), E43, E44, E51, E52, E54, E56, E57, E69, E74.
- B: AC13, AC14, AC3 (client map); rows E34 (client part), E36, E59, E60.
- C: AC15; rows E50, E61, E39 (second brief), the 15-file migration.
- D: AC17; rows E29–E33.
- E46–E49: every agent.
