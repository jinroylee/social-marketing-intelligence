# S26 gate fix 2 report

Base: `coord/pilot-roadmap` at `4d927e5b` (fast-forward). Decision lines S26-GF2 to S26-GF5 bind.

| Item | Status | Product change | Tests |
|---|---|---|---|
| 1 `apply_cost_definition` in `configuration/operator.py` | not done: QUESTION | none | none |
| 2 blocked reason over damaged reconciliation lists (AC6, E33) | done | `src/smi_costs/ledger.py` `allowance_figures` (first reason branch) | `tests/test_s26_gf2.py::test_e33_blocked_reason_is_unreadable_when_the_resolved_ids_are` (4 cases), `::test_e33_control_readable_lists_keep_the_reason` |
| 3 allowance view keys (AC12) | not done: QUESTION | none | none |
| 4 `spending.code.*` namespace (AC15, E56, E126, E97) | done | `src/smi_review/static/client/catalogs.mjs` (62 EN and 62 KO keys renamed), `spending-display.mjs` (`NAMES`, the three `codeOrText` leaves) | `tests/client/spending-display-gf2.test.mjs` (namespace, E126); `tests/test_s26_client_display.py:139` map key `code` |
| 5 `GUARD_REASONS` export (AC15 G17, E60, E127) | done | `spending-display.mjs` (`export const GUARD_REASONS = SPENDING_MAPS.guardReason`) | `tests/client/spending-display-gf2.test.mjs` (G17) |
| 6 per-list cut of SR3 `unresolved` (S26-GF3, E163) | done | `src/smi_review/decisions/reply.py` (`CappedList.count_at`, `truncated_at`, `_owned`, `_at`; `_copied`, `_flagged`, `_slots`), `src/smi_review/spending_reads.py` (`SHAPES['operation']`: three capped lists) | `tests/test_s26_gf2.py::test_e163_each_unresolved_list_is_cut_on_its_own` |
| S26-GF4 (E59) | contract only | none | `tests/client/spending-display-gf2.test.mjs` (E164) |

Instruction file: `src/smi_review/AGENTS.md` (the `CappedList` path form; the SR3 `unresolved` capped lists).
Contract: AC4 sentence (S26-GF3), E59 sentence (S26-GF4), rows E163 and E164.
