# S12 correction round 3: summary of changes

Base of this round: `cbc338d`. Code head: `47ed054`.

- One reply budget for the S12 routes (S12-R3-B1):
  - New module `src/smi_review/decisions/reply.py`. Every S12 route registers through `reply.read` (GET, with a `ReplyShape`) or `reply.command` (POST, behind an admission check).
  - The measure is `contracts.encoded` against `contracts.read_data_budget`. `read_data_budget` accepts the frontier `None` of a source-free read.
  - Reads: the `data` of each read is fitted to the budget. A paged read holds at most `limit` items and at least one, and stops before the next item would not fit; `next_cursor` then names its last held item. A value or item that cannot fit is replaced by `{"state": "unreadable", "code": <code>}`, the largest values first.
  - `governed._fitted` and `governed._POSITION` are removed. `history._VERSION` and `history.MAX_VERSION` are replaced by `reply.decimal_cursor`.
- Commands:
  - Every S12 command refuses a body string with U+0000 or a lone surrogate: 400 `invalid_request`, reason `invalid_brief` (R1, R2), `invalid_selection` (R6) or null.
  - R6 refuses repeated `support_ids` or `acknowledged_unknowns`: 400 `invalid_request`, reason `invalid_selection` (S12-R3-C1).
  - R1 and R2 refuse a brief whose R9 read, with 20 interpretation outcomes and the other values at their longest, would not fit: 400 `invalid_request`, reason `invalid_brief` (S12-R3-C2). `reply.brief_data` is the projection of both R9 and this check.
- Cursor domain (S12-R3-B2): R13 and R14 take a cursor from 0 to 2,147,483,647. The owner `MAX_POSITION` in `src/smi_campaigns/reads.py` is 2,147,483,647.
- R15 (S12-R3-B3): the 20 newest succeeded interpretations and the 20 newest actions, newest first, with `campaign.interpretation_count`, `campaign.interpretations_truncated`, `action_count` and `actions_truncated`.
- Client (S12-R3-C4): `readHeads` in `src/smi_review/static/client/decision-ui.mjs` reads R10 and R11 with `limit=1` in place of the S10 campaign read. Its result shape does not change.
- Docs (S12-R3-C10 and the rules above): `docs/tasks.md`, `docs/user-guide.md`, `docs/local-review.md`, `docs/campaigns.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_campaigns/AGENTS.md`.
- Tests:
  - New: `tests/test_decisions_reply_budget.py` (one structural test, one property test with 12 explicit examples and 10 generated inputs); new tests in `tests/test_decisions_commands.py`, `tests/test_decisions_governed_bounds.py`, `tests/test_decisions_history.py`, `tests/test_decisions_regeneration.py`, `tests/test_decisions_docs.py` and `tests/client/decisions.test.mjs`.
  - Changed: `tests/test_decisions_governed.py` and `tests/test_decisions_governed_bounds.py` (`cursor=100` becomes `cursor=2147483648`), `tests/test_decisions_regeneration.py` (the R15 count keys), `tests/client/decisions.test.mjs` and `tests/client/decisions-retirement.test.mjs` (the heads stub serves R10 and R11 with `limit=1`).
- Contract (`.scratch/pilot-roadmap/contracts/S12-contract.md`): AC1, AC5, AC6, AC8, E30 and E49 are amended, and the rows E82–E90 are added (90 rows).
