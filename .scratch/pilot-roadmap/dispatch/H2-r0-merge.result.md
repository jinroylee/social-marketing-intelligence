DONE

Outcome: succeeded; the contract is finalized from the round-0 decisions.
Merge commit SHA: a533b9c19e69ae426677693f8c970047db801373
Head SHA when the contract/notes merge was committed: a533b9c19e69ae426677693f8c970047db801373
Contract: .scratch/pilot-roadmap/contracts/H2-contract.md
Report/append-only application notes: .scratch/pilot-roadmap/implementor/H2-plan-notes.md
Final AC count: 20.
Final edge-case row count: 125.
Decisions that could not be applied: none.
New questions: none.

Applied verbatim: 21 intent rules, 10 intended-verification groups with their neutral constraints, 5 operational paragraphs, and the 30 prescribed gap rows R88–R117. The decision Rationale was not copied into the contract. All constraints 1–25 remain binding. Earlier examples were reconciled with the new accepted-input/exit/recovery rules without removing any required row.

Row accounting: existing R01–R87 retained; exact R88–R117 added; R118–R125 cover the eight required C1 catalog cases because round-0 Q2/R90 introduce explicit NFC/casefold comparison. The old C1-not-applicable statement is removed. These extra fixtures exercise only literal public path retention and the authorized normalization collision rule, with no linguistic/NFKC/confusable detector.

The notes append an application map for every Q1–Q21 and N1–N10, operational boundaries and constraints 15–25. Document checks confirm exact copies, consecutive row IDs, valid AC references, applicable C1 coverage, append-only notes and the unchanged protected Validator template/role map. No product tests, database operations, worktree changes, product code or tools/ changes were performed. No credentials, actual holdout contents or environment values were read or printed. Implementation has not started; this merge grants no protected-file approval.

Files modified:
- .scratch/pilot-roadmap/contracts/H2-contract.md
- .scratch/pilot-roadmap/implementor/H2-plan-notes.md
- .scratch/pilot-roadmap/dispatch/H2-r0-merge.result.md

Only the contract and notes are in the merge commit above. This completion file is committed separately. No push was performed.
