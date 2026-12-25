# S22 decided points, known limits and expected checks (do not re-report)

Ticket base `1ca76ac785fa34728de4768471ac0b3a241f5586`. The S22 branch (second writer) holds S22 only (no S30). Code head to review: the coord head named in the routing note; its S22 product code equals the branch head `a5e01948` (gate fix 1 on top of `dd84f7f7`/`6b8a7760`). Only S22 files are in scope; S21, S26 and S30 files in the range are not.

## Decisions (they bind; text in S22-constraints.md)
S22-Q1 (retire five old pages), S22-Q2 (edits of existing tests, 22 entries in the contract table; entry 22 is the S21 history routes test), S22-D1 (M1 53 reasons; MR2 extra key `blocking_attempt`), S22-D2 (damaged-window predicate), S22-D3 (route count 16 now, 22 after S22), S22-D5 (S22 branch finished without merging coord), gate decisions S22-GF1 (older read answer ignored once a newer read of the key started), S22-GF2 (IR2 reply bound uses `reply.read` unchanged: largest values first become the unreadable marker, then list items are cut), S22-GF3 and S22-GF4 (post-gate defect AC4: lost support is found per knowledge member, new method `KnowledgeQueries.member_support`; `knowledge` stays the unreadable marker).

## Known limits and not findings
- The full Python run of the Implementor (Python 3.13.9) gave 8723 passed, 6 failed, 51 errors: connection drops of the shared database port (environmental; reruns alone pass) and two S12 tests that also fail at the base 1ca76ac7 (`test_b3_r15_…` in tests/test_decisions_regeneration.py and `test_every_s12_reply_fits_…` in tests/test_decisions_reply_budget.py). Not findings.
- The one test outside the contract table that the retirement changed (entry 22, tests/test_s21_history_routes.py) was decided under S22-Q1. The module docstring of tests/test_s20_retirement.py also changed (comment only; entry 21 is edited); the guard may list it.
- The recorder stops at the guard before sign-off (expected 92 diagnostics at 6b8a7760: 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 4 PROTECTED_CHANGE (four AGENTS.md files), 1 EXCEPTION_GUARD_CHANGE); the gate fix adds the AGENTS.md of `src/smi_monitoring/context/` and one of `src/smi_knowledge/queries/`. Sign-off comes after the review.
- Hidden holdout tests passed after the gate fix (Node 229, Python 1113 of 1113). Do not look for them.
- Client call shapes (target keys `window:<id>` and `alert:<method>:<id>`, `readStarted` then `loaded {key, seq}`) are the product's own documented shape; the contract fixes facts and rules, not the call shape.

## Open items kept for the correction round
none yet.
