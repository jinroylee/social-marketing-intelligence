# S30 fix F1: summary

- `KnowledgeQueries.read` has a new keyword, `ordered_locks`. The default is `False`.
- With `ordered_locks=True`, a result of several publications first locks all its source rows and then all its interpretation rows, each in ID order. Without it, `read` runs the statements of the base.
- LR3, LR5 and LC2 use `ordered_locks=True`. No other caller does.
- `KnowledgeAssistant.read`, `CampaignStore.read_comparison`, `CampaignStore.read_shortlist` and `OperationalReviews._view` pass the keyword on.
- New test file: `tests/test_s30_lock_ask.py`. No existing test changed. No client file changed.
- Changed documents: `docs/planning.md`, `docs/evaluation.md`, `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/quality/AGENTS.md`.
- Open: LC3 and the CLI `record` do not use the keyword. Together with LR3 or LR5 over several publications they can deadlock, and the read then gives 503. Contract row E179 names the pair LR5 and CLI `record`.
