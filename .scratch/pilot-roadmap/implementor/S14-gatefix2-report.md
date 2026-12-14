# S14 second gate fix report

Ticket `S14-gatefix2`. Base `25903e4` (fast-forward from `coord/pilot-roadmap`). Ticket base for the guard rule: `7cc96c9`.

## Defect

Contract AC5: "AC2 and AC3 read the stored proposal through the AR2 projection first." `AcquisitionTasks.submit_approved` looked up the approval before the proposal. Two symptoms:

1. AC3 with an unknown proposal ID, or the ID of a proposal of another workspace, gave 409 `proposal_approval_required`. Expected: 404 `not_found`, `enrichment_proposal_not_found`.
2. AC3 with a proposal whose stored `limits` has no `max_bytes` key (E15) and with no saved approval gave 409 `proposal_approval_required`. Expected: 409 `proposal_input_changed`.

## Commits

| Commit | Kind | Content |
| --- | --- | --- |
| `aa1bb46` | test (failing) | New file `tests/test_research_gatefix2.py`: 4 tests, all failed at this commit |
| `05f5932` | fix | `src/smi_tasks/store.py`, `src/smi_tasks/AGENTS.md` |
| `ba4f54a` | docs | `docs/tasks.md`, `docs/local-review.md` |
| (this commit) | chore(scratch) | This report and the review summary line |

## Step-back note (IMPLEM-011, IMPLEM-019): the order of the lookups in every caller

The new order in both owner writes:

1. The proposal of this workspace. If there is none: `enrichment_proposal_not_found`.
2. The saved rows of the request. `approve_proposal` looks for the approval of the request ID and the approval of the proposal. `submit_approved` looks for the task of the request ID and the task of the approval.
3. Only if there is no saved row (new work): `proposals.view(...)['intact']`. If it is false: `proposal_input_changed`.
4. The digest and the saved approval (`proposal_scope_conflict`, `proposal_approval_required`), then the replay or conflict result of the saved rows, then the live gate and the route manifest.

For a proposal that reads whole, the outcomes are the same as before, except the new 404 (step 1). Steps 3 and 4 keep the old order among themselves.

| Caller | Lookups before the fix | After the fix |
| --- | --- | --- |
| `submit_approved` (A1 AC3 supplied, CLI `submit-approved-task`) | approval → digest → saved tasks → intact | Defect fixed: proposal → saved tasks → intact (new work) → approval and digest |
| `approve_proposal` (A1 AC2 supplied, CLI `approve-proposal`) | proposal → digest → saved approvals → intact | Same class: a changed digest on a damaged scope gave `proposal_scope_conflict`. Now proposal → saved approvals → intact (new work) → digest |
| Journey `AssistantEnrichment.approve` / `submit` (A1 AC2/AC3 for a journey) | The journey and its own proposal ID, then the owner | No own lookup of the proposal or the approval. They get the owner order. Test row `journey` |
| Tool `enrichment.submit` | `_synthetic` (the immutable saved choice; `find_journey` gives None for an unknown or foreign ID), then the owner | No change. The owner gives 404 → tool `not_found`; E15 → tool `conflict`, `proposal_input_changed` (tested) |
| A1 `_reviewed` | `find_journey` only (the pre-gate was removed in S14-gatefix) | No change |

The replay rules of S14-gatefix stay. An exact replay is `duplicate`, also over a damaged scope or approval. A changed body keeps its conflict (`task_request_conflict`, `approval_request_conflict`). All 10 tests in `tests/test_research_gatefix.py` still pass.

## Evidence (`tests/test_research_gatefix2.py`)

- `test_ac3_unknown_or_foreign_proposal_is_not_found_before_the_approval_lookup`: an unknown UUID and a proposal saved in workspace `foreign` of the same database. Each is tried with a real approval ID and with an unknown one. A1 AC3 → 404 `not_found`/`enrichment_proposal_not_found`. The owner `submit_approved` → `enrichment_proposal_not_found`. Tool `enrichment.submit` → `not_found`/`enrichment_proposal_not_found`. A1 AC2 → 404. No row (snapshot), no task.
- `test_e15_ac3_without_a_saved_approval_reads_the_stored_limits_first[journey|supplied|tool]`: the stored `limits` loses `max_bytes`. AC3 then gives 409 `proposal_input_changed` in three cases: an unknown approval ID, an approval of another proposal, and an approval of another proposal with that proposal's digest. This holds at A1, at the owner and at the tool. The tool rows are for the supplied proposal and the tool journey; the tool refuses a synthetic journey earlier (S14-G4). AC2 with a changed digest also gives `proposal_input_changed`. No row, no task.

## Docs (IMPLEM-014)

- `docs/tasks.md`: the paragraph on the check order now gives the full order.
- `docs/local-review.md`: the A1 commands paragraph states the 404 for an unknown or foreign proposal, and that the stored proposal comes before the approval.
- `src/smi_tasks/AGENTS.md`: the order.
- A `git grep` for `proposal_approval_required` in the docs found only the closed reason list. That list is still true.

## Guard

No test, helper or fixture that existed at `7cc96c9` was changed, except the approved line `tests/test_tasks.py:476` (S14-Q7). The existing row `test_agent_tools.py::test_ac11_...` (an intact proposal with no approval gives `proposal_approval_required`) still holds, because the intact check passes first.

## Checks

- New and earlier gate fix files under the lock: 14 passed.
- Focused files under the lock, run `implementor-20261214101035-7443` (30 files): 1143 passed, 1 failed, 680 s. The failure is `tests/test_tasks.py::test_proposal_approval_rejects_missing_changed_foreign_and_unconfigured_human_authority` at line 476: that row expects the old (defective) result `proposal_approval_required` for `submit_approved` of a local proposal from workspace `foreign`; the fix gives `enrichment_proposal_not_found` (symptom 1). The test existed at `7cc96c9`, so the guard rule applies: QUESTION S14-Q7 (see below).

## Question S14-Q7 (answered: option A, approved 2026-12-14)

`tests/test_tasks.py:476` (unchanged since `7cc96c9`, where it is line 472):

```python
    with pytest.raises(EvidenceError, match='proposal_approval_required'):
```

Requested edit, this line only:

```python
    with pytest.raises(EvidenceError, match='enrichment_proposal_not_found'):
```

Line 477 (the call `AcquisitionTasks(tasks.db, 'foreign').submit_approved(...)`) stays. No other existing test failed.

The coordinator approved option A on 2026-12-14 (record: `answers/OWNER-2026-12-09-s12-signoff.md`, S14-Q7). The edit is in the contract Risk flags. After the edit, run `implementor-20261214102416-11870` under the lock (`tests/test_tasks.py`, `tests/test_research_gatefix.py`, `tests/test_research_gatefix2.py`): 51 passed, 0 failed.

Existing-test edit lines of this ticket: `tests/test_tasks.py:476` only (S14-Q7).
- Ruff, mypy (`store.py`), import contracts (11 kept, 0 broken), docs freshness: passed.
- Node: not run (no client file changed). Full suite: not run (ticket).
