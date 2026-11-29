# C5 vote (claude-2)

Vote: NOT REAL (severity if real: MINOR; synthetic wrong implementation, product correct)

Evidence (own probe, `scratch-vote-C5-claude-2/probe.py`, run through dbtest_lock.sh --managed review, head bff051d):
mutant = function-word filter, then sort, then cap 64, then overlong (>256) and single-CJK filters.
```
E10 property PASSED for mutant (cap before overlong/CJK filters)
fixed instance PASSED for mutant
a*257 + 70 w-words: product 64 mutant 63
가 + 70 w-words: product 64 mutant 64
```
So the mechanics are as the hunter says: E10 only tells the function-word filter order apart from the cap order.
But the test does what the approved contract asks, so it is not a difference from the contract:
- H4-contract E10 fixes the input: "70 generated distinct lowercase ASCII words of 10–12 letters that start
  with `w`, plus `about`, `and`, `any`, `the`, `not`, one 257-letter word `y…y` and `가`". The run is `y…y`,
  which always sorts after `w…`. The contract does not ask for a run that sorts before `w`.
- The same row gives the expected value "The cap-then-filter result for the same runs has 59 terms", which is
  64 − 5 function words. That count holds only if `y…y` and `가` never take a cap slot. If the contract wanted
  E10 to detect a cap before the overlong and CJK filters, the count would be 57. The test asserts
  `len(other) == 59` (tests/test_edge_cases_composition.py:65), which is the contract literal.
- The row covers the overlong and CJK filters through the diagnostics (`derived_overlong_runs_omitted`,
  `insufficient_single_character_cjk`), and the test checks them (:75-77).
- H4-R0-3 says "check the filter-then-cap rule in both orders with both the word filter and the date-window
  selection". The test checks both orders (filter_then_cap plus the 59-term cap-then-filter result and the near
  miss). Nothing in H4-R0-3 or C2.2 ("state which applies first and the result count") requires a separate
  order check for each of the three filters.
- The product is correct on the distinguishing question (64 terms). Only a synthetic mutant shows the gap. A
  stronger E10 input would be a contract change, not a defect at this head.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
