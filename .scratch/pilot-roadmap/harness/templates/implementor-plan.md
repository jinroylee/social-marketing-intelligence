IMPLEMENTOR TASK — {T} plan: write the contract (harness v2 steps 2–4). Do not change product code, tests or tools/ in this task.
Inputs: spec {SPEC}; POPOSAL.md and docs/functional-requirements.md where the spec cites them; .scratch/pilot-roadmap/harness/edge-case-catalog.md; your lessons .scratch/pilot-roadmap/harness/playbook/implementor.jsonl; the code the spec touches.
Write two files:
1. .scratch/pilot-roadmap/contracts/{T}-contract.md — NEUTRAL (no reasoning, no alternatives, no justifications; the review side reads it). Sections:
   - Header line: `Lane: full | standard` and the reason in ≤12 words (harness v2.1 section 4.1). Full lane: a risk flag below is set, or the ticket size is L.
   - Objective (one paragraph, the spec's words).
   - Acceptance criteria: numbered AC1..ACn, each observable and testable, each citing the spec section.
   - Edge-case table: | Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
     At least the required rows of every catalog class that applies; for a class that does not apply, one line "Cn not applicable: <reason in ≤12 words>".
     Harness tickets: at most 40 rows; if more are needed, stop and return a QUESTION before the plan gate (harness v2.1 section 3.3).
   - Interfaces touched (modules, CLI, /api/v1, tables, code lists, docs) and Out of scope.
   - Risk flags: migration/DDL, auth/secrets/credentials/live-provider, public /api/v1 change, tools/check.py/CI/agent config/protected file, expected product diff size.
2. .scratch/pilot-roadmap/implementor/{T}-plan-notes.md — your reasoning, design options and QUESTIONS for the product owner (numbered, each with the options you see and your recommendation).
If the spec, the contract and testability cannot all be true at once, return SPEC CONFLICT instead (see below).
Result: worker_done --outcome succeeded with the two paths, the number of ACs, rows and questions. If you have questions, also list them in the worker_done body.
SPEC CONFLICT: a first-class, non-penalized outcome. Use worker_done --outcome blocked, subject starting "SPEC CONFLICT:", body: the conflicting statements (file:section each), why they cannot all hold, and the options you see. Do not work around a conflict by special-casing code or tests.
Commit the contract and notes (scratch only) with a chore(scratch) message. Do not push.
