# S12 gate fix 1 summary

Base `c6f5238`, head `0c9c029`, branch `integration/pilot-roadmap`.

## Behaviour

- One request ID names one S12 command in the workspace. Each command R1–R8 first reads every record of its `request_id`. A record of another command, the other R5 method or another campaign gives 409 `conflict` with the request-conflict reason of the command sent:
  - R1 and R2: `campaign_request_conflict`.
  - R3: `criteria_interpretation_request_conflict`.
  - R4: `comparison_request_conflict`.
  - R5: `shortlist_request_conflict` (deterministic) or `ranking_request_conflict` (ranked).
  - R6 and R7: `shortlist_request_conflict`.
  - R8: `campaign_regeneration_request_conflict`.

  The refusal comes before any head check, model call or write.
- `recommend_with_disposition` reports a replay only for a record of the same method.
- Each command head (R2, R3, R4, R6, and both heads of R5 and R8) is an integer from 1 (brief) or 0 (shortlist) to 9,007,199,254,740,991. A larger value gives 400 `invalid_request` and writes nothing.

## Code

- `src/smi_campaigns/reads.py`: new `request_records(store, request_id)`.
- `src/smi_tasks/campaigns/__init__.py`: new module function `campaign_request_records(campaigns, tasks, request_id)`. The replay check of `recommend_with_disposition` uses the method's own record kind.
- `src/smi_tasks/__init__.py`: exports `campaign_request_records`.
- `src/smi_review/decisions/commands.py`: `Commands._own_request`, called first in each executor. `_head` has the upper bound `MAX_READABLE_COUNT`.

## Docs

- `docs/local-review.md`, `docs/campaigns.md`, `src/smi_review/AGENTS.md`, `src/smi_campaigns/AGENTS.md`, `src/smi_tasks/campaigns/AGENTS.md`.

## Contract (`.scratch/pilot-roadmap/contracts/S12-contract.md`)

- AC2: the head bound (S12-GC1) and the one-request-one-command rule.
- AC4: R8 receipt with five keys (S12-GC3).
- AC7: `source_coverage` equals `data.coverage` (S12-GC2).
- AC9: the action name in `allowed_actions` and the R7 path in `data.links.retry_discovery_admission` (S12-GC4).
- Rows E13, E18, E66 and E69 rewritten.
- New rows E75 and E76. 76 rows in total.

## Tests

- New file `tests/test_decisions_request_identity.py`: 28 tests (GF1 and GF2).
- `tests/test_decisions_history.py`: new E66 tamper test.
- `tests/test_decisions_governed_bounds.py`: new E13 and E69 tests for 33 accounts with 3 members each and for 100 real candidates with 1 member each.
- No existing test, helper or fixture changed.
- Check record at `0c9c029`: valid, exit 1 at the guard. Diagnostics: only PROTECTED_CHANGE and the approved TEST_CHANGE and ASSERTION_CHANGE.
- Full serial managed run `implementor-20261207165955-33747` at `0c9c029` (one run, no `--parallel`): 5950 passed, 0 failed, 0 errors, in 5118.06 s (1:25:18).
- Node: 95 passed, 0 failed.
