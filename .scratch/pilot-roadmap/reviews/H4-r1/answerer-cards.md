## H4-R1-C7 — Must a strategy generate every part of its catalog row?
Situation: Two strategies generate only part of their catalog row. C2.1 ("explicit controls win over derived values"): the strategy gives only explicit text, not the other explicit controls (platforms, dates, age, limit). C1.6 (CJK runs and particles): the strategy gives one CJK character only; particles are fixed examples. The approved contract rows E9 and E6 state exactly these narrower inputs, and the product results are correct.
Requirement: "One strategy for each applicable required row of catalog class C1, C2 and C3. A row that no strategy can express is listed as not applicable with a one-line reason." (H4 spec, requirement 2)
Options:
  (a) A strategy plus the approved fixed examples is enough; the contract rows E6 and E9 state which part is generated and which part is fixed examples. No new strategies.
  (b) Each strategy must generate every part of its row: add a strategy for the other explicit controls beside a derivable question, and a particle strategy (Aster + a stated particle list), each with a near-miss control.
Proposal: coordinator (a): the rows are approved, the product is right, and the fixed examples cover the rest; H4 is a library ticket with at most 2 rounds.
Earlier decision: H4-R0-1 (keep each strategy to the class its row names and state that limit in the row).

## H4-R1-C8 — Is the "no Hypothesis words outside the library docs" test a lasting rule?
Situation: Contract row E29 checks that the words "Hypothesis" and "metamorphic" appear in the docs only in the new library section and in tests/edge_cases/AGENTS.md. The test is in the shared check, and it searches all 45 AGENTS.md files. So a later ticket that mentions the library in another module's AGENTS.md or in another docs page fails the check. Nothing fails today.
Requirement: "Developer documentation (ASD-STE100) says where the library is, how a contract row names a strategy, the Hypothesis profile, and how to reproduce a failing example." (H4 spec, requirement 5); catalog C4.4 (no stale or extra statements in the change range)
Options:
  (a) One-time check of the H4 change: the test checks only the H4 range (hits at head that are absent at the H4 base 829634d) or only the contract pathspec, so later tickets can mention the library.
  (b) Lasting rule: only the library section and tests/edge_cases/AGENTS.md may mention Hypothesis; a later ticket that mentions it elsewhere must change this test.
Proposal: coordinator (a): later tickets are expected to use the library and say so in their own docs.
Earlier decision: none
