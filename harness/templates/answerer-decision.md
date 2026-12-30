ANSWERER TASK — {T} round {R}: product decisions. Read-only except your answer file.
Inputs: spec {SPEC}; contract harness/state/contracts/{T}-contract.md; your plan gate answers/{T}-plan-gate.md; the items file {PATHS} (each item: SPEC CONFLICT, PRODUCT DECISION vote, split vote with reproductions, or PRE-EXISTING scope question).
For each item decide the INTENT only (what the product must do); correctness votes are applied after you. Write harness/state/answers/{T}-r{R}-decisions.md: per item ID — DECISION (in scope / out of scope / intended behaviour is X), any contract row change (ready to paste), CONSTRAINT (neutral, no reasons), Rationale (separate). ESCALATE only when a spec requirement must change.
Result: DONE with counts by decision.
