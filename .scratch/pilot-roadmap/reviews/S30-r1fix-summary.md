# S30 fix F1: summary

- `KnowledgeStore.read_interpretations` and `KnowledgeQueries._lock_support` lock the `knowledge_assertions` rows with `FOR SHARE OF a`. Before, they used `FOR UPDATE OF a`.
- A search (`retrieval_candidates`) and a purge (`_purge_withdrawn`) still use `FOR UPDATE OF a`. The purge now locks only copies that are not yet `withdrawn`.
- `_lock_support` now purges the copies of each source that lost retention before it takes the shared lock. A source with an unreadable policy is not purged.
- `KnowledgeQueries.read` has a new keyword, `ordered_locks`. The default is `False`.
- With `ordered_locks=True`, a result of several publications first locks all its source rows and then all its interpretation rows, each in ID order. Without it, `read` locks the interpretation rows of one publication after the other.
- LR3, LC2 and each packet operation (LR5, LC3, `export`, `read`, `record`) use `ordered_locks=True`. No other caller does.
- `KnowledgeAssistant.read`, `CampaignStore.read_comparison` and `CampaignStore.read_shortlist` pass the keyword on.
- `src/smi_knowledge/store.py` has three new type annotations and one renamed local variable.
- New test file: `tests/test_s30_lock_ask.py`. No existing test changed. No client file changed.
- Changed contract item: "Lock order" in `contracts/S30-contract.md`.
- Changed documents: `docs/planning.md`, `docs/evaluation.md`, `docs/knowledge.md`, `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/quality/AGENTS.md`.
- `tests/test_s30_lock_ask.py` has 13 new rows for reads after a retention loss.
- Open: when a source expires while two P1 reads run, one read gets a deadlock on `source_observations`.
- Open: when two sources lost retention and their copies are still active, the first plain read beside LR3 can give LR3 one 503.
- Open: a plain read of a saved query beside `KnowledgeQueries.search` gave a deadlock in 5 of 5 rounds, before and after the change of the lock mode.
