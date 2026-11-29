# C7 vote (claude-2)

Vote: NOT REAL. Severity if real: MINOR (a test gap only; no wrong result on any input).

The facts are correct: `explicit_with_derivable` generates explicit text only, and with explicit text nothing is derived; `single_cjk_and_particle` generates one character only. The claimed requirement violation is not.
- Spec Requirement 2 asks for "One strategy for each applicable required row". C2.1 and C1.6 each have one. The spec Objective allows rows to be "tested with generated input as well as with fixed examples". It does not say that one strategy must generate every clause of a row.
- The approved contract fixes these inputs: E9 (C2.1, `controls=QueryScope(text=t)`) and E6 (C1.6, question `가` plus the fixed `Aster는 좋아`). The code does what E9 and E6 say. The "new evidence" is a new reading of the catalog text that was already visible at the plan gate. It is not a new behaviour.
- The parts said to be missing are covered elsewhere in the library. The C1.1 strategy generates a Hangul run (particles included) right after `Aster`. C2.7/E16 (`around_bound`) generates an explicit `limit` beside a derived question.
- No reachable wrong result: when explicit filters are passed beside a derived question, the product keeps all of them.

Own probe (`scratch-vote-C7-claude-2/probe.py`, through the managed wrapper, head bff051d):
```
P1 C2.1 examples 100 with derived targets 0
P2 C1.1 examples 100 Aster+Hangul-run 10 ['Aster가', 'Aster룬', 'Aster쉍', 'Aster가ガ']
P3 C1.6 examples 100 max len 1
P4 True ('instagram',) 3600 2026-06-01T00:00:00+00:00 2026-06-30T00:00:00+00:00 7
P5 Aster는 True
P5 Aster가 True
P5 Aster를 True
P5 Aster에서 True
```
P1 and P3 confirm the narrow strategies. P2 shows that particle-after-term cases are generated (C1.1). P4 shows that platforms, `max_age_seconds`, the publication window and `limit` survive beside `derived_targets == T`. Generated coverage of the platform and window filters beside derivation would be good to add, but no requirement or contract row demands it. It does not change behaviour.

{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
