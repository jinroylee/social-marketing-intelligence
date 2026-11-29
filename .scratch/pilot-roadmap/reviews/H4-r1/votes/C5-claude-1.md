# C5 vote (claude-1)

Vote: NOT REAL. Severity if it were real: MINOR. The input is synthetic: a wrong implementation, and the product is correct on every input.

Evidence
- The observation reproduces. My own probe is `scratch-vote-C5-claude-1/probe.py`, managed run review-20261129154001-36093, head bff051d. It runs the real `filter_then_cap` and `capped_filtered_terms()` against a wrong impl that does function-word filter -> cap 64 -> overlong/single-CJK filters:
  ```
  E10 property PASSED for wrong impl (cap before overlong/CJK filters)
  real question with overlong run "a"*257: product 64 wrong 63
  real question with single CJK "ㄱ": product 64 wrong 64
  sorted tail of E10 fixed tokens: yyy '가'
  ```
- But the cited requirements do not say what the candidate claims:
  - Contract row E10 fixes the input itself: the runs `about, and, any, the, not`, "one 257-letter word `y…y` and `가`". It fixes the expected values as `logical_terms == tuple(sorted(words)[:64])` and "The cap-then-filter result for the same runs has 59 terms". 59 = 64 - 5 means that only the five function words take cap slots. So the contract's own both-orders figure assumes that `y…y` and `가` sort after the `w` words. The test (`tests/test_edge_cases_composition.py:59-78`, `tests/edge_cases/composition.py:9,29-33`) does exactly this row.
  - For the overlong and CJK runs, the row requires only diagnostics (`derived_overlong_runs_omitted`, `insufficient_single_character_cjk`). The fixed test asserts them. It does not require a per-filter order check.
  - H4-R0-3 says "check the filter-then-cap rule in both orders with ... the word filter". AC5 says the helper "returns the cap-then-filter result ... so a row can state both orders". Spec Req 3/4 says "a cap and a filter give the documented result in each order" and asks for a near-miss control. These are all met. The word filter is checked in both orders (64 vs 59), and `test_e10_near_miss_cap_then_filter` fails a cap-before-filter implementation. No text requires that each sub-filter (overlong, single CJK) separately breaks the property.
- Product behaviour is correct (`src/smi_knowledge/queries/scope.py:222-232`: all filters, then `terms[:64]`). My probe agrees: 64 terms for the 'a'*257 question. The only gap is that the test is weaker than it could be against a hypothetical mutant. A stronger test would need a different contract input, for example an overlong run that sorts before `w`. That is a change to the contract, not a defect of the implementation against it.
- Note: no ASCII-word question can expose the single-CJK order, because every CJK run sorts after ASCII (the probe shows 'ㄱ' gives 64 in both orders).

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
