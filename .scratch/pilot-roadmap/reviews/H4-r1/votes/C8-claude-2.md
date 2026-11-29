# C8 vote (claude-2)

Vote: PRODUCT DECISION. Severity if real: MINOR (synthetic input; the test passes at the review head).

Evidence
- Probe `scratch-vote-C8-claude-2/probe.py` copies the tracked `docs/` and `*AGENTS.md` files of the head into scratch git
  repos and runs the real `test_e29_absence_phrases_only_in_new_section_and_library_instructions` with `ROOT` set to each
  (through `dbtest_lock.sh --managed review`, run review-20261129154013-37300):
  ```
  PROBE head-copy PASS
  PROBE owner-AGENTS AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 40)
  edited docs/architecture.md
  PROBE docs-other-file AssertionError: ('docs/architecture.md', 219)
  ```
  So the hunter is right about the mechanics: a later "Hypothesis"/"generated input" line in an owner AGENTS.md or
  any other docs file makes the shared python stage fail.
- The "wider than the contract row" part is not supported. E29's literal pathspec `-- docs AGENTS.md` is root-relative.
  At head it returns only `docs/development.md:179,181,188,195,201,210` and can never return `tests/edge_cases/AGENTS.md`.
  But the row's Expected column names `tests/edge_cases/AGENTS.md` as an allowed hit, so the row itself needs a scope
  that includes nested AGENTS.md files. `*AGENTS.md` is the reading that gives the row's expected output any meaning.
- What remains is permanence. The contract (E29, C4.4) says "No hit at base. At head, only the new section and
  `tests/edge_cases/AGENTS.md`". It does not say whether "head" means the H4 head (a one-time check at the ticket boundary)
  or every later head (a standing rule). The spec Requirement 5 and AC7 only ask for the docs section's content.
  Nothing in the spec, constraints or decided list settles this.
  Reading A: E29 is a boundary check for this ticket. A permanent test is too broad and blocks later tickets that use the
  library ("every later ticket", spec Objective) from mentioning it in owner AGENTS.md or ADRs without a guarded test change.
  Reading B: E29 is a standing rule that all Hypothesis guidance stays in the one docs section and the library AGENTS.md.
  A later ticket that wants to change the rule changes the test under its own contract. The test is then correct.
- No failure at the review head. The failing inputs are lines that no tracked file contains, so they are synthetic. MINOR at most.

{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
