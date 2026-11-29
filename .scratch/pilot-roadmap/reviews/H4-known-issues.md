# H4 known issues (CLOSED WITH KNOWN ISSUES, 2026-11-29)

Review round 2 was the last round of the harness lane (v2.1 4.2, 4.4). Its accepted findings are all MINOR, so they are known issues and were not corrected. Tally: reviews/H4-r2/tally.txt. Correction instructions: reviews/H4-r2/validator-vote.md. In all three, the product behaviour is correct; only tests, comments or docstrings are affected.

- H4-R2-C1 (MINOR, verify of H4-R1-C6 PARTIAL): the `NAME_ALPHABET` comment in tests/edge_cases/hostile.py and row E21 say that fixed examples cover `+` and `@` names, but no fixed example has them. Fix later: add `a+b/x` and `a@b/x` (both give True) to the E21 fixed list.
- H4-R2-C2 (MINOR): the generated E6 property (tests/test_edge_cases_text.py) checks only the selection mode, not the `insufficient_single_character_cjk` diagnostic that row E6 names. Fix later: also assert the diagnostic, with a near-miss control that drops it.
- H4-R2-C3 (MINOR): the `single_cjk_and_particle` docstring in tests/edge_cases/text.py says "CJK unified ideograph" but does not state that Extensions A/B and kana are not generated; one-character Hiragana questions give `browse` and have no fixed example. Fix later: state the class in the docstring and row E6, and add kana fixed examples with the current values.

Known limits KL1-KL12 (contract and harness/backlog.md) are separate: they are product defects found by the plan and implementation, recorded under H4-Q4.
