# C7 vote (claude-1)

Vote: NOT REAL. Severity if real: MINOR (a test gap only; no wrong result on any input).

Evidence:
- REVIEW.md: a finding is a difference between what the spec, the approved contract or a documented interface requires and what the code does. The code matches the approved contract word for word. E9 input is `controls=QueryScope(text=t)` with expected `Result == QueryScope(text=t)`. E6 input is generated single characters plus the fixed question `Aster는 좋아`. See `tests/test_edge_cases_composition.py:31-38` and `tests/test_edge_cases_text.py:207-229`.
- Spec Req 2 asks for "one strategy for each applicable required row". `CATALOG_ROWS` maps C1.6 and C2.1 to strategies (`tests/edge_cases/__init__.py:30,32`). The catalog asks each row to be "a concrete input and the exact expected output", and E6/E9 give that. Neither the spec nor the catalog says one strategy must generate every clause of a row. H4-R0-1 tells each strategy to keep to a named class and to state that limit in the row, and E6 and E9 do state it. The narrowing was in the approved rows, so the candidate brings no new evidence (H4-decided).
- Instance 2 is also wrong on the facts. The C1.1 strategy `text.cjk_attached_latin` already generates a Hangul run (and so Korean particles) after the term, and E1 checks `derived_targets == T` on it.
- Instance 1: E16 already tests an explicit non-text filter beside a derived question (`product_controls(QueryScope(limit=k)).limit == k`, `test_edge_cases_composition.py:203-220`). The product also keeps the other filters (P2).
- Own probe (`scratch-vote-C7-claude-1/probe.py`, managed run review-20261129154330-51354, head bff051d):
```
P1 examples 100 with derived targets 0
P2 True ('instagram',) 2026-01-01T00:00:00+00:00 2026-02-01T00:00:00+00:00 60 7
P3 examples 100 Aster+Hangul suffix 13 ['Aster가', 'Asterをゑ챐や', 'Aster쉐쿊バブ', 'Aster쿊쿊バブ']
P3 fixed Aster는 True
P3 fixed Aster가 True
P3 fixed Aster를 True
P3 fixed Aster의 True
P3 fixed Aster에서 True
```
- P1 confirms the factual part of instance 1: E9's generated cases never have a derived scope. P2 shows the explicit platforms, window, max_age and limit stay beside derived targets `T`, so the product has no defect. P3 shows the C1.1 strategy generates Korean particles after `Aster`, and each one gives `T`.
- What is left is a wish for more coverage than the approved contract asks for. That is a contract or catalog question for a later round, not a difference between the code and the spec or contract.

{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
