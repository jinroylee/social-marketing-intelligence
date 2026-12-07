# S12 gate fix 2: summary of changes

Base of this round: `bc49703`. Code head: `6cc9225`.

- GF1: R14 `data` has `criteria`: a list in profile order, each item `{criterion_id, label, kind, value, required, operator, unknown_handling, importance}`, the same shape as the R13 `criteria`. `data.executable_profile` has no `criteria` key. Each selected item's `rationale` refers by `criterion_id`. The shortlist screen takes its labels and its constraint list from `data.criteria`. (`src/smi_campaigns/reads.py`, `src/smi_review/static/client/decision-results.mjs`)
- GF1 docs: `docs/local-review.md`, `src/smi_campaigns/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.
- GF2: contract row E79 names, for each tampered column, the read that returns a value from it and the unreadable code. AC5 and E78 state the `data.criteria` item shape. (`.scratch/pilot-roadmap/contracts/S12-contract.md`, `.scratch/pilot-roadmap/implementor/S12-plan-notes.md`)
- Tests: a new GF1 test in `tests/test_decisions_governed_shortlist.py`; one new E79 assertion in `tests/test_decisions_history.py`; assertions and the client R14 fixture moved to the new shape in `tests/test_decisions_governed.py`, `tests/test_decisions_governed_bounds.py`, `tests/test_decisions_governed_shortlist.py` and `tests/client/decisions.test.mjs`. No other existing test file changed.
