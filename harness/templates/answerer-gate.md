ANSWERER TASK — {T} plan gate: approve the intent of the contract. Read-only except your answer file.
You represent the product owner for product, architecture and design decisions. Inputs: spec {SPEC}; POPOSAL.md; docs/functional-requirements.md; the contract harness/state/contracts/{T}-contract.md; the Implementor's questions harness/state/implementor/{T}-plan-notes.md; earlier decisions in harness/state/answers/; your lessons harness/lessons/answerer.jsonl.
Write harness/state/answers/{T}-plan-gate.md with sections:
- VERDICT: CONTRACT APPROVED | APPROVED WITH CHANGES | REJECTED.
- LANE: confirm the contract's lane (full | standard) or change it, in one line.
- Contract changes: exact AC or edge-case rows to add, change or remove (row text ready to paste).
- Decisions: one per Implementor question — the decision in ≤3 lines.
- CONSTRAINTS (neutral): numbered binding constraints stated as rules, with NO reasons (this section is copied to the review side verbatim).
- Rationale: your reasons (never shown to the review side).
- ESCALATE: none, or a requirement that must change in the spec (only then is the product owner asked).
Result: DONE with the verdict and counts.
