DONE
role: implementor2
generation: none (second writer)
dispatch_id: S30-gapmerge
head: 690d5fc4 (integration/pilot-roadmap-b, worktree /Users/makinarocks/smi-b; fast-forwarded to coord/pilot-roadmap cb89eb7a at the start; not pushed)

Outcome: the 14 Answerer decisions are copied into reviews/S30-constraints.md (S30-G4, G6, G16, G23, G24, G27, G28, G32, G33, G38, G39, G41, G43, G44), and the contract matches every constraint line and every gap G1–G45. Scratch files only; no product code, tests or tools/ changed. The S30 implementation did not start.

Files modified (one chore(scratch) commit):
- .scratch/pilot-roadmap/contracts/S30-contract.md (neutral; rewritten)
- .scratch/pilot-roadmap/implementor/S30-plan-notes.md (new section "Gap merge")
- .scratch/pilot-roadmap/reviews/S30-constraints.md (14 decision lines added)

Counts: 23 ACs; 199 edge rows (E01–E199, 46 new); 74 parity items (P01–P74, 28 new: legacy spellings, error texts, recovery steps, the three S30-G44 decision rows); 45 of 45 gaps mapped to rows (table "Gap coverage"); the 5 S30-Q6 existing-test edits are unchanged; 12 more existing tests listed as reached with no edit; 0 questions.

Owner changes that the decisions need (in Interfaces, Risk flags and the ACs, each with a regression test that existing results stay):
- planning owner: PO1 (saved request first), PO2 (new code planning_state_unreadable for a damaged brief or catalog, or a missing catalog), `guard` keyword, reads `context`, `plan_page`, `note_page`, `request_holder` (takes a request lock `learning-request:<workspace>:<request_id>`).
- campaign reads: `learning_context`, `shortlist_owners`.
- quality owner: `export_with_disposition` (own saved request before `_view`; `export` unchanged), `preview`, `packet_page`, `packet_counts`, `request_holder`, tolerant decode of every packet and record fetch, `record` raises operational_review_state_unreadable.

Code facts that differ from the gap table (followed the code; reasons in the notes):
- G2: the router admits the envelope key `target`, so `target` gets 400 invalid_learning_payload from the P1 parser, not invalid_request.
- G36: the 8,192-byte target bound applies only to /api/v1; page paths are not percent-decoded; HEAD gives 501 as at the base.
- G6: a request lock is added beside the campaign lock and the workspace advisory lock, because those two locks do not serialize the same request ID on two commands or two campaigns.

Shared files: unchanged from S30-plan, plus static/client/navigation.json listed with the S30-Q8 set.
