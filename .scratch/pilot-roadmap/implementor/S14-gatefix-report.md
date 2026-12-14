# S14 gate fix report

Ticket `S14-gatefix`. Base `e0b0cd9` (fast-forward from `coord/pilot-roadmap`). Ticket base for the guard rule: `7cc96c9`.

## Commits

| Commit | Kind | Content |
| --- | --- | --- |
| `9db002a` | chore(scratch) | Contract: S14-D1 (AR2 `allowed_actions`), S14-D2 (AR5 `knowledge` frontier), E65 row (both directions, retry value, the check order) |
| `293918f` | test (failing) | New file `tests/test_research_gatefix.py`: 10 tests. 9 failed at this commit; the D1 test passed (D1 was already implemented, the test was missing) |
| `4782b27` | fix | The code change for item 1 and its class |
| `60c75c0` | docs | Items 2–5, the class grep, D1 and D2 text |
| (this commit) | chore(scratch) | This report and the review summary section |

## Files

- Code: `src/smi_tasks/assistant/__init__.py`, `src/smi_tasks/store.py`, `src/smi_tasks/proposals.py`, `src/smi_review/research_reads.py`.
- AGENTS.md: `src/smi_tasks/AGENTS.md`, `src/smi_tasks/assistant/AGENTS.md`.
- Docs: `docs/source-integrations.md`, `docs/local-review.md`, `docs/tasks.md`.
- Tests: `tests/test_research_gatefix.py` (new). No test, helper or fixture that existed at `7cc96c9` was changed.
- Contract: `.scratch/pilot-roadmap/contracts/S14-contract.md`.

## Item 1 (AC5, E65) and its class

Class: a check of current state that hides an idempotency conflict or an exact replay. The step-back note (IMPLEM-011) lists each command:

| Command | Check of current state before the saved request? | Result |
| --- | --- | --- |
| AC1 / `AssistantEnrichment.propose` | Yes: the synthetic visibility of the answer read | Fixed. Order now: workspace, visibility type, human kind, answer requester (an answer read with synthetic evidence visible: `_answer(..., requester_only=True)`), then the lock and the saved request (exact retry `duplicate`, changed digest `assistant_enrichment_request_conflict`), then for a new request only the answer read with the requested visibility (400 `synthetic_evidence_excluded`), the gap and the route |
| AC2 / A1 `_reviewed` + `approve_proposal` | Yes: the A1 pre-gate `proposal_view(...)['intact']` (409 `proposal_input_changed`) ran before the owner | Fixed. Pre-gate removed. `approve_proposal` calls `_require_intact` (the same `proposals.view` predicate as AR2) after the replay lookups and before the insert. The replay lookups select explicit columns, so a damaged `approved_at` cannot fail them |
| AC3 / A1 `_reviewed` + `submit_approved` | Yes: the same A1 pre-gate | Fixed in the same way: `_require_intact` after the prior-task lookups, before the live gate and the manifest check |
| Journey AC2/AC3 (`AssistantEnrichment.approve/submit`) | Yes: `_saved` → `read` → the strict `read_proposal` raised ValueError (5,000-digit integer) or failed on an out-of-range `approved_at` | Fixed. `read_proposal` decodes stored JSON with `tolerant_loads` and reads an approval time outside 0002-01-01 to 9999-12-30 as null (the shared helper `proposals.readable_time`, which the three existing queries in `proposals.py` now use too: IMPLEM-021, one copy of the rule) |
| Tool `enrichment.propose` | No: the compare with `supplied_scope` is an authority check of the fixed context, and it must stay first | No change |
| Tool `enrichment.submit` | No: it uses the immutable saved synthetic choice, then the owner | No change; it gets the owner order above |
| Tool `campaign.recommend` | No: it checks `request_records` first | No change |

The requester and workspace checks still come before any saved request is revealed: another human gets `answer_requester_required`, and a foreign workspace gets a workspace error before the lookup (tested).

Evidence (`tests/test_research_gatefix.py`):

- `test_e65_changed_synthetic_choice_of_a_saved_request_conflicts_before_the_visibility_check`: a synthetic answer; AC1 with true is saved; the same request with false and with the field omitted → 409 `conflict`, `assistant_enrichment_request_conflict`, retry `new-human-request`, no row (snapshot). Owner level: the same conflict; another human → `answer_requester_required` for both choices; HTTP: other human 503, foreign workspace not a conflict. Exact replay → `duplicate` with the first receipt. A new request ID with false → 400 `synthetic_evidence_excluded`.
- `test_ac5_exact_ac2_and_ac3_replays_win_over_a_damaged_stored_scope`: 6 cases (journey and supplied proposals × E15 `max_bytes` removed, E28 5,000-digit `max_records`, E28 `subject_ids` `{}`). After damage: AR2 200 with `allowed_actions` []; the exact AC2 and AC3 replays → the original receipts with `duplicate`; a changed AC3 body and a second AC3 request for the same approval → `task_request_conflict`; a second AC2 request → `approval_request_conflict`; new work (AC3 of an approved proposal, AC2 of a fresh proposal) → 409 `proposal_input_changed`; no row (snapshot), one task.
- `test_ac5_exact_ac2_replay_wins_over_a_damaged_stored_approval` (E30 class): `approved_at` `infinity`, `approver_kind` `{}` → the exact AC2 replay is `duplicate`; AC3 → `proposal_input_changed`; no row.

Known limit: `_require_intact` opens a second connection for `proposals.view` while the write transaction holds its lock. The read takes no lock, and the stored scope is immutable apart from tampering, so the order of the result does not change.

## Item 2 (AC15)

`docs/source-integrations.md`, new section "Agent tools and the route boundary": no `/api/v1` route serves a tool and no tool calls a source; `enrichment.propose` saves only the human-supplied scope and grants no approval; `proposal.approve` is human-only; `enrichment.submit` needs a saved human approval and submits through `AcquisitionTasks.submit_approved` with the agent as initiator.

## Item 3 (AC14, AC15, E37)

`docs/local-review.md` (task screen T1): the 303 `Location` sentence no longer names `POST /proposals/{id}/approve`. It says S14 retired that route (404) and that the A1 screen links to `/tasks/{id}` after AC3 (`research.mjs` lines 172, 248, 289).

## Item 4 (AC15)

`docs/tasks.md` (assistant knowledge-gap enrichment): `enrichment.submit` submits a saved approved proposal through `AcquisitionTasks.submit_approved` with the agent as initiator; the tool cannot approve; `enrichment.propose` saves only the human-supplied scope. A second new paragraph gives the AC5 check order of `propose`, `approve_proposal` and `submit_approved`.

## Item 5 (AC15, E37)

`docs/tasks.md` (task reads): "the agent tools for task status and task events are not installed" is replaced: `task.status` and `task.events` are the S14 read-only tools over TR2 and TR3, and no `/api/v1` route serves a tool.

Class grep (IMPLEM-014): `git grep` over `docs`, every `*.md` and every `AGENTS.md` for the retired routes, tool statements, approve-and-submit statements, the synthetic choice and `proposal_input_changed`. Other changes:

- `docs/local-review.md` A1 commands: the check order (AC5).
- `src/smi_tasks/AGENTS.md`: the tolerant `read_proposal`, the owner intact gate after the replay lookups, the antipattern.
- `src/smi_tasks/assistant/AGENTS.md`: the `propose` order.

No other sentence was false. `FR.md`, `docs/functional-requirements.md` and `docs/implementation-spec.md` name "MCP-compatible tools" as requirements, and they are still true. `docs/tasks.md:484` and `docs/user-guide.md:589` (`smi-ingest approve-proposal`) describe the CLI, which S14 keeps.

## Item 6 (S14-D1, S14-D2)

- Contract: `9db002a`.
- D1: the code was already correct. The new test `test_s14_d1_allowed_actions_list_approve_and_submit_only_for_the_requester` makes another human a configured approver: on a journey proposal that reader gets `[]` before and after the approval, and AC3 gives 503 `answer_requester_required`; the requester gets `["approve"]`, then `["submit"]`; on a supplied proposal both readers get `["approve"]`.
- D2: the code was already correct; the negative case is in `test_ac4_e54_e62` (frontier `{'ingestion'}`). The new positive test `test_s14_d2_evidence_frontier_holds_knowledge_only_with_an_interpretation` builds an answer whose support is a published interpretation: AR5 is governed with frontier `{'ingestion', 'knowledge'}`.
- Docs: `docs/local-review.md` A1 states both rules.

## Checks

- New file at the code commit: 10 passed (managed lock).
- Focused files under the lock, run `implementor-20261214092145-94834`: 29 files (every test file that calls the proposal, approval, submission or journey commands, and `test_research_docs.py`): 931 passed, 0 failed, 811 s. This run imported the code before the last edit of `propose` (the visibility-type check order), so a second run followed.
- Second run `implementor-20261214093529-98758` at the final code and docs: 20 files (`test_research_gatefix`, `test_assistant_enrichment`, `test_research_commands`, `test_agent_tools`, `test_research_reads`, `test_research_features`, `test_research_parity`, `test_tasks`, `test_task_parity` and every test file that reads the changed docs or AGENTS.md: `test_research_docs`, `test_decisions_docs`, `test_task_docs`, `test_source_capability_docs`, `test_runtime_docs`, `test_h3_docs_freshness`, `test_s19_regression_docs`, `test_graph_pages`, `test_workspace_inspector`, `test_decisions_parity`, `test_decisions_revocation_http`): 904 passed, 0 failed, 1036 s.
- Ruff, mypy (4 changed modules), import contracts (11 kept, 0 broken), docs freshness: passed.
- Node stage: not run; no client file changed.
- Full suite: not run (the ticket says so).

AC map (IMPLEM-017, IMPLEM-019): E65 both directions (the false-to-true direction in `test_research_commands::test_e64_e65_e70_...`; true-to-false and omitted here), AC5 replay for AC1, AC2 and AC3, supplied and journey kinds, E15, E28, E30 damage classes; D1 and D2 each have a positive and a negative assertion.
