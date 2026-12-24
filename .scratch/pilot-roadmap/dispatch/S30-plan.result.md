DONE
role: implementor2
generation: none (second writer; the ticket has no generation line)
dispatch_id: S30-plan
head: 998ab2a0 (integration/pilot-roadmap-b, worktree /Users/makinarocks/smi-b; fast-forward to coord/pilot-roadmap was already up to date at a23a75a6; not pushed)

Outcome: the S30 contract and the plan notes are written and committed (scratch only). No product code, tests or tools/ changed.

Files:
- .scratch/pilot-roadmap/contracts/S30-contract.md (neutral)
- .scratch/pilot-roadmap/implementor/S30-plan-notes.md (reasoning, options, questions)

Counts: 23 ACs; 153 edge rows (E01–E153); 46 parity items (P01–P46); 5 existing-test edits for approval; 7 questions.
Lane: full — public /api/v1 change (8 routes LR1–LR5, LC1–LC3), retired form routes, protected AGENTS.md files. No DDL.

Files that S30 touches (for the comparison with S20–S22):
- New: src/smi_review/learning_reads.py; static/client/learning.mjs, learning-form.mjs, learning-display.mjs; docs/adr/0027-p1-packet-preview-without-browser-review-records.md; tests/test_s30_*.py, tests/s30_support.py, tests/client/learning*, tests/fixtures/s30/.
- Removed: src/smi_review/planning_views.py.
- Owner changes: src/smi_campaigns/planning/store.py (PO1 replay order; plan_page, note_page, heads), src/smi_campaigns/reads.py (shortlist_owners), src/smi_review/quality/store.py (export_with_disposition, preview, packet_page, tolerant decode).
- Shared, additive: src/smi_review/app.py, views.py, http.py, static/client/entry.mjs, catalogs.mjs (learning.* block), navigation.json (learning href and prefixes only); AGENTS.md in src/smi_review/, src/smi_review/static/client/, src/smi_review/api/, src/smi_review/quality/, src/smi_campaigns/, src/smi_campaigns/planning/; docs/planning.md, evaluation.md, local-review.md, user-guide.md, architecture.md, client-review-checklist.md, implementation-roadmap/traceability.md; tools/registry_literal_exceptions.toml (one entry, conditional).
- Existing tests: tests/test_monitoring_planning.py (two HTTP tests), tests/test_decisions_retirement.py (:106-114), tests/test_decisions_commands.py (route union), tests/test_graph_screen.py (STATIC_FILES).
- Not touched: src/smi_monitoring/**, monitoring*.mjs, investigation*.mjs, review.css.

Questions (each with options and my recommendation in the plan notes; the contract uses the recommended option):
- S30-Q1 Review records from the browser: (a) none, CLI only [recommended]; (b) P1 review form.
- S30-Q2 "Original language" in the packet envelope: (a) `not_recorded` [recommended]; (b) brief target market; (c) reviewer-supplied field (record schema change).
- S30-Q3 Plan and note length bounds: (a) P1 parser only [recommended]; (b) in the owner contracts for all callers.
- S30-Q4 Who exports a packet from the browser: (a) server human actor, no new setting [recommended]; (b) new trusted setting; (c) CLI only.
- S30-Q5 Note citations: (a) API field, form sends [] [recommended]; (b) citation picker.
- S30-Q6 Approve the 5 existing-test edits of the contract table.
- S30-Q7 LC3 result kinds: (a) all three owner kinds, screen offers recommendation only [recommended]; (b) recommendation only.
