QUESTION

Outcome: planning deliverables complete; awaiting product-owner decisions and the plan gate.
Head SHA (contract/notes commit): 2242e8a09406cad85c22166547defa625b780180
Contract: .scratch/pilot-roadmap/contracts/H2-contract.md
Report/notes: .scratch/pilot-roadmap/implementor/H2-plan-notes.md
Counts: 20 acceptance criteria, 82 concrete edge-case rows, 6 questions.
Catalog: C2–C6 applicable with required categories present; C1 marked not applicable with a ten-word reason.
Verification: document structure, numbering, citations, AC references, question/options/recommendations and neutral contract sections checked. No product tests, database operations, worktree changes or tools/ changes performed.

Questions for the product owner:
1. Q1 isolation boundary: A, enforce physical view exclusions and ordinary worker write failures, with deliberate same-UID permission/Git-history bypass outside scope; or B, enforce stronger OS/capability confinement too. Recommend A, explicitly bounded.
2. Q2 writer transition: A, coordinator-approved clean branch handover to a managed linked implementor worktree; or B, retain the primary checkout as writer with an exception to all-role create/remove behavior. Recommend A; the tool never force-detaches the control checkout.
3. Q3 databases: A, bind three operator-provisioned test databases through environment-variable references; or B, add administrative provisioning/removal to the tool. Recommend A; no automatic database DDL/deletion.
4. Q4 H1 recording: A, retain H1 flag/identity rules, record from the clean full writer and obtain two actual reader shared-check runs; or B, approve an amended protected H1 design for sparse/role-specific recording. Recommend A; reused evidence cannot satisfy the paired-run criterion.
5. Q5 visibility: A, physically enforce the union of H2 exclusions and the current review-isolation list, with explicit neutral/current-phase input delivery; or B, physically enforce only H2’s minimum paths. Recommend A.
6. Q6 concurrency: A, three database assignments, with serialization among the review lead/hunters/voters sharing the review database; or B, extend to per-hunter/voter worktrees and databases. Recommend A.

The contract follows these recommendations as proposals, not approved product decisions. No unavoidable SPEC CONFLICT was established. Notes separately identify a code-reading risk in database-wide pg_locks diagnostics; actual concurrent checks must establish behavior before any scope change. New protected module instructions and the Validator template require exact H2 human approval before green shared-check proof.

Files modified:
- .scratch/pilot-roadmap/contracts/H2-contract.md
- .scratch/pilot-roadmap/implementor/H2-plan-notes.md
- .scratch/pilot-roadmap/dispatch/H2-plan.result.md

This completion file is committed separately from the contract/notes commit. Only scratch files changed. No push was performed. Implementation has not started.
