# H1 round-6 intent decision

## C6 — duplicate-title identity across recognized definition APIs

**DECISION: option B; the reported cross-API behavior is intended.** The resolved definition API remains part of the static-title duplicate key, with only `suite` canonicalized to `describe` as explicitly required by R110. Within the same existing lexical region, the title categories are `{test}`, `{it}`, `{describe, suite}` and `{context}`. Consequently, a repeated title across test/it or describe/context alone does not require TEST_CHANGE; repeated titles within a category retain the existing refusal.

Supported import aliases and ES default spellings resolve to their existing API category, not to a category named after the local identifier. This preserves the accepted default-spelling correction. It does not assert that context is a native export or require runtime identity discovery.

### Contract clarification — ready to paste

Append to AC2/N3 and R110's explanatory text:

> Static Node title-duplicate identity includes the existing lexical region, resolved definition API category and statically recognized title. API categories are test, it, describe/suite and context. The suite export shares describe's category; test and it remain separate categories, as do describe and context. Supported import/local aliases preserve the resolved category. Cross-category title equality alone is not a duplicate violation; existing suppression, mutation, shadowing and executable-structure rules still apply independently.

Clarify R110's expected-output cell by appending:

> Duplicate-title equivalence here is specifically describe/suite within the same existing lexical region; it does not require test/it or describe/context title collisions.

No new acceptance row, implementation change or test run is requested for this closure decision.

### CONSTRAINTS (neutral)

1. Retain the four stated title-identity categories, canonicalizing only suite/describe across export names.
2. Preserve supported import-alias/default resolution, existing lexical-region boundaries and all independent integrity rules.
3. Record C6 as intended behavior, not an additional known defect; do not reopen or reclassify other accepted findings.
4. Do not start another correction round or treat this decision as approval of protected changes or overall H1 correctness.

### Rationale

The earlier suite decision explicitly added one export alias while preserving existing resolution. It did not require a universal runtime-equivalence relation among APIs. Duplicate-title refusal is a conservative structural check; repeating a display title across APIs does not by itself establish removal or weakening of an existing test. Keeping the expressly selected categories respects the finite scope without claiming that every semantically synonymous API has been canonicalized.

This clarifies an ambiguity rather than revising D1–D7, E1–E5, F1–F5 or G1–G4. The decision is based on the contract boundary, not on the absence of another correction round.

## ESCALATE: none

No spec requirement changes. Counts: 1 intended-behavior decision, 0 new known issues from C6, 0 scope expansions. The coordinator retains the human's existing instruction to close H1 with the other accepted round-6 findings recorded as known issues. Only this report was written; no tests, credential-file reads or environment-value output were performed.
