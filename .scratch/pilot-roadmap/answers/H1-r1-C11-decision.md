# H1 round-1 C11 intent decision

## C11 — suppression association after a compound-body addition

**DECISION: intended behavior is whole-region association; retain Q02.** When a suppression is associated with a class/describe compound construct, its identity includes that construct's body. Adding a test inside that region requires approval and may produce `SUPPRESSION_ADDED` even if the comment text is unchanged. Do not implement the proposed header-only exemption; the reported whole-region refusal is intended behavior, subject to the reviewers applying correctness votes.

### Contract clarification — ready to paste

Append to Q02 (AC3):

> For a suppression associated with a compound class/describe construct, the associated region includes its body, not merely its header. An independent test added inside that region changes the suppression association and produces SUPPRESSION_ADDED without exact approval. This also applies to a standalone suppression associated with the enclosing compound region. Adding a test outside that region, or shifting its line numbers without changing its syntax/comment association, does not itself introduce a suppression. AC2's additive-test permission remains conditional on AC3.

Add the following row and extend AC12's retained-row coverage through R96:

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| R96 | C6 behaviour-change | Append `test_b` inside a Python class whose header has `# type: ignore[misc]`; separately append a test inside a class with a standalone pragma associated with that class, or an `it` inside a Node describe construct with an associated `// type: ignore`. Controls: add a test outside the unchanged region; shift the unchanged construct with blank lines; retarget the comment to another construct. | Inside-region additions and retargeting: exit 1 SUPPRESSION_ADDED without exact approval. Outside-region addition and line-only shift: exit 0 if no other rule applies. | AC2, AC3 |

### CONSTRAINTS (neutral)

1. Retain whole-region suppression association for compound constructs, including their bodies.
2. Do not introduce a header-only or independent-inner-test exemption to Q02.
3. Preserve outside-region additive tests and line-only movement of an unchanged suppression/region.
4. Exact human approval remains necessary to authorize a changed suppression association; this decision grants none.
5. Limit C11 handling to the clarified association behavior and its evidence; keep other decisions unchanged.

### Rationale

The prior Q02 deliberately made association part of suppression identity. An unchanged marker is not sufficient when the region it annotates grows; adopting header-only identity would narrow that approved conservative policy. H1 does not need separate semantic models for every suppression tool to distinguish harmless body growth from newly suppressed coverage or diagnostics.

AC2 explicitly conditions ordinary additions on AC3, so these requirements can coexist. A test can be added outside the suppressed region, or the exact changed region can undergo the existing human approval procedure. This is a local harness trade-off, not a product-spec conflict requiring a human requirement change. The Implementor was right to request intent clarification rather than silently narrow Q02.

## ESCALATE: none

Counts: 1 intended-behavior decision, 0 policy reversals, 1 added clarification row, 0 spec changes. Only this report was written; no tests or credential-file reads were performed.
