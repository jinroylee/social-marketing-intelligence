# C8 vote (claude-1)

Vote: NOT REAL. Severity if real: MINOR (the input is synthetic).

Evidence:
- At the review head the test asserts exactly what the E29 Expected column says: "At head, only the new section and
  `tests/edge_cases/AGENTS.md`". No wrong result is reachable at head (probe: `copy-of-head PASS`).
- The "wider than the contract row" part is wrong. The row's literal pathspec `-- docs AGENTS.md` matches only the
  root AGENTS.md, so it can never produce the `tests/edge_cases/AGENTS.md` hit that the same row expects:
    git grep -n -i "$P" bff051d -- docs AGENTS.md        -> 6 hits, all docs/development.md:179..210
    git grep -n -i "$P" bff051d -- docs '*AGENTS.md'     -> same 6 + tests/edge_cases/AGENTS.md:3,5,13
    git grep -n -i "$P" 829634d -- docs AGENTS.md | wc -l -> 0   (git ls-files '*AGENTS.md' | wc -l -> 45)
  `*AGENTS.md` is the only reading under which the row's Expected result can be observed, so the test does not
  exceed the row; it makes the row checkable.
- The "permanent ban" part reproduces mechanically, but only on synthetic input. My probe
  (scratch-vote-C8-claude-1/probe2.py, run through dbtest_lock.sh --managed review) runs the real test function
  with ROOT set to a scratch git repo that holds copies of docs/development.md, tests/edge_cases/AGENTS.md and
  src/smi_knowledge/queries/AGENTS.md, plus one appended "Hypothesis" line in the owner AGENTS.md:
    copy-of-head PASS
    owner-AGENTS-mentions-Hypothesis AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 39)
  No file in the tree and no documented caller produces that input. A later ticket that adds such a line changes a
  test that encodes a row of this ticket's contract. That is a test-lifecycle cost, not a behaviour that differs from
  the spec, contract or docs. REVIEW.md excludes that kind of wish ("refactoring wishes ... cleanup").
- No spec, contract or constraint text says that E29 must be a one-time audit and not a recorded test. The spec says
  "The result of the ticket is itself an executable check."

{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
