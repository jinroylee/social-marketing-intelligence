ANSWERER TASK — {T} plan gate: approve the intent of the contract (harness v2 step 5). Read-only except your answer file.
You represent the product owner for product, architecture and design decisions. Inputs: spec {SPEC}; POPOSAL.md; docs/functional-requirements.md; the contract .scratch/pilot-roadmap/contracts/{T}-contract.md; the Implementor's questions .scratch/pilot-roadmap/implementor/{T}-plan-notes.md; earlier decisions in .scratch/pilot-roadmap/answers/; your lessons harness/playbook/answerer.jsonl.
Write .scratch/pilot-roadmap/answers/{T}-plan-gate.md with sections:
- VERDICT: CONTRACT APPROVED | APPROVED WITH CHANGES | REJECTED.
- LANE: confirm the contract's lane (full | standard) or change it, in one line (harness v2.1 section 4.1).
- Contract changes: exact AC or edge-case rows to add, change or remove (row text ready to paste).
- Decisions: one per Implementor question — the decision in ≤3 lines.
- CONSTRAINTS (neutral): numbered binding constraints stated as rules, with NO reasons (this section is copied to the review side verbatim).
- Rationale: your reasons (never shown to the review side).
- ESCALATE: none, or a requirement that must change in the spec (only then is the product owner asked).
Result: worker_done --outcome succeeded with the verdict and counts.
