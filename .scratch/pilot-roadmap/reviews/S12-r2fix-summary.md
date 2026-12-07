# S12 correction round 2: summary of changes

Base of this round: `5b17394`. Code head: `42079b9`.

- S12-R2-C2 and C3:
  - R13 (`GET /api/v1/comparisons/{id}`) and R14 (`GET /api/v1/shortlists/{id}`) pages hold at most `limit` items. A page stops before the next item would make the response larger than 1,048,576 bytes, and it always holds at least one item.
  - When a page stops early, `next_cursor` is the cursor of its last item: the position for R13 and the rank index for R14.
  - `limit` 1–23, the default 20, the cursor domain 0–99 and the response keys do not change.
  - The fit is in `src/smi_review/decisions/governed.py` (`_fitted`). It uses the budget and the serialization of `src/smi_review/api/contracts.py` (`read_data_budget`, `encoded`; `json_response` uses `encoded`).
- Tests:
  - Three new tests in `tests/test_decisions_governed_bounds.py` cover these inputs at `limit` 1, the default and 23: 6-byte criteria, a maximal selected interpretation, and both together.
  - One new Node test in `tests/client/decisions.test.mjs` covers `readAllSelected` with pages of fewer than 23 items.
  - No existing test changed.
- Docs: `docs/local-review.md`, `docs/campaigns.md`, `docs/user-guide.md`, `src/smi_review/AGENTS.md` and `src/smi_review/api/AGENTS.md`.
- Contract (`.scratch/pilot-roadmap/contracts/S12-contract.md`):
  - AC5 and AC6 state the page rule and the worst admitted profile.
  - E69 and E78 state that the rule gives their page counts.
  - The new row E81 is added, and E49 covers E01–E81.
  - The plan notes are appended.
