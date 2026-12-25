# S30 fix F1: summary

- `KnowledgeQueries.read` has a new keyword, `ordered_locks`. The default is `False`.
- With `ordered_locks=True`, a result of several publications first locks all its source rows and then all its interpretation rows, each in ID order. Without it, `read` runs the statements of the base.
- LR3, LC2 and each packet operation (LR5, LC3, `export`, `read`, `record`) use `ordered_locks=True`. No other caller does.
- `KnowledgeAssistant.read`, `CampaignStore.read_comparison`, and `CampaignStore.read_shortlist` pass the keyword on.
- New test file: `tests/test_s30_lock_ask.py`. No existing test changed. No client file changed.
- Changed documents: `docs/planning.md`, `docs/evaluation.md`, `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/quality/AGENTS.md`.
- Open: 12 other readers of a saved query do not use the keyword. Beside LR3, each gave a 503 in round 1 of the barrier measurement: the plain query read, `read_comparison`, `read_shortlist`, R13, R14, `CampaignPlanning.read`, the answer read, the graph read, the graph seed page, the graph branch, the alert investigation and the conversation log.
