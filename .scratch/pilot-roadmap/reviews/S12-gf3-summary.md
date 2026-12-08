# S12 gate fix 3: summary of changes

Base of this round: `84bd8bc`. Code head: `9c8b90f`.

- S12-gate8: a capped list in a read header (R9 `interpretations`, R15 `campaign.interpretations` and `actions`, R18 `catalogs`, R19 `ranking_assessments`) stays a list under the reply budget. The item identity keys stay. Large item values become the unreadable value of the read. If that is not sufficient, the oldest items leave the list. Each `*_truncated` flag is set after the budget: true when the list holds fewer items than its count. (`src/smi_review/decisions/reply.py`, `src/smi_review/decisions/history.py`)
- Docs: `docs/local-review.md`, `docs/campaigns.md`, `src/smi_review/AGENTS.md`.
- Contract (`.scratch/pilot-roadmap/contracts/S12-contract.md`): AC5 reply-budget clause for capped lists; E79 now says that R12 returns `configuration` and `usage`, as E94 says; E90 has the new tamper and the capped-list check; new row E99; E49 names E01–E99.
- mypy: `tests/decisions_support.py` `sql` accepts `str | psql.Composable` (type only).
- Tests: a new E99 test in `tests/test_decisions_parity_reads.py`; a structural test, a parametrized capped-list test, a new tamper and a new property check in `tests/test_decisions_reply_budget.py`; a new client test in `tests/client/decisions.test.mjs`. No test file that existed at the approval base changed.
