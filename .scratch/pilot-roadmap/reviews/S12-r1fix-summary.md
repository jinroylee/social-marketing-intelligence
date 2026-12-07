# S12 review fix 1: summary of changes

Base of this round: `8896bcc`. Code head: `888ba6e`.

- S12-R1-C1: R4 with the same request ID, the same body and another `expected_head` gives 409 `comparison_request_conflict`. (`src/smi_review/decisions/commands.py`)
- S12-R1-C8: R14 takes `cursor` (rank index 0–99) and `limit` (1–23, default 20). `data` has `selected_count` and `next_cursor`. `criteria` comes one time at the top. Each item `rationale` reference is `{criterion_id, state, review_status, acknowledged}`. `gaps` and `acknowledged_unknowns` hold no `criterion:<id>` code. The shortlist screen pages the selected items; the curation dialog reads all pages. (`src/smi_campaigns/reads.py`, `src/smi_review/decisions/governed.py`, `src/smi_review/static/client/decision-results.mjs`)
- S12-R1-C9: an owner code that ends in `not_found` and is not in `NOT_FOUND_REASONS` gives 404 `not_found` with reason null. (`src/smi_review/decisions/faults.py`)
- S12-R1-C5: a current-knowledge candidate body with `source_dates` of another shape is `candidate_body_unreadable`. (`src/smi_campaigns/reads.py`)
- S12-R1-C6: R12 reads through `smi_campaigns.reads.read_interpretation_view`. R15 and the R14 successor lookup read through `CampaignRecommendations.offer_view` and `smi_campaigns.reads.offer_context`. A tampered brief or interpretation value gives an unreadable value or no change, not 503. (`src/smi_campaigns/reads.py`, `src/smi_tasks/campaigns/__init__.py`, `src/smi_review/decisions/history.py`, `src/smi_review/decisions/governed.py`)
- S12-R1-C7: the excerpt rule does not cut `publication_from`, `publication_to`, `requested_publication_from` and `requested_publication_to`. (`src/smi_review/workspace.py`)
- S12-R1-C4: a malformed value of any decision ID key shows the not-found text and sends no request. (`src/smi_review/static/client/decisions.mjs`)
- S12-R1-C10: the offer screen section of `docs/local-review.md` and one sentence of `docs/user-guide.md` state the installed content.
- S12-R1-C2, S12-R1-C3, S12-R1-C8 contract: `.scratch/pilot-roadmap/contracts/S12-contract.md` AC2, AC5, the route table, rows E77–E80 (80 rows); `.scratch/pilot-roadmap/implementor/S12-plan-notes.md`.
- Docs and AGENTS.md: `docs/local-review.md`, `docs/campaigns.md`, `docs/user-guide.md`, `src/smi_review/AGENTS.md`, `src/smi_campaigns/AGENTS.md`, `src/smi_tasks/campaigns/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.
- Tests: new tests in the S12 test files `tests/test_decisions_*.py`, `tests/decisions_support.py`, `tests/client/decisions.test.mjs` and `tests/client/decisions-retirement.test.mjs`. No other existing test file changed.
