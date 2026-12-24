DONE
role: implementor2
generation: none (second writer; the ticket has no generation line)
dispatch_id: S26-plan

Head SHA: ebd89927 on integration/pilot-roadmap-b (worktree /Users/makinarocks/smi-b; fast-forwarded to coord/pilot-roadmap at c04585b2 before work; not pushed).
Outcome: contract and plan notes written and committed (scratch only). No product code, test or tools/ file changed.

Files modified:
- .scratch/pilot-roadmap/contracts/S26-contract.md (NEUTRAL)
- .scratch/pilot-roadmap/implementor/S26-plan-notes.md

Counts: 22 acceptance criteria, 110 edge-case rows (E01-E110) and 31 parity rows (P01-P31), 6 questions.
Lane: full (DDL, public /api/v1 change, protected files, retired pages).
The edge-case table covers C1 (exact-match rows only), C2, C3, C4, C5, C6 and C8; C7 is not applicable.

Interfaces (for the conflict check against S20-S22):
- New: smi_review/spending_reads.py; smi_costs/ledger.py; client spending.mjs, spending-form.mjs, spending-display.mjs; table cost_scope_requests (97 -> 98 tables); ADR 0026.
- Edited: smi_costs/store.py, codes.py, schema.sql; smi_review/app.py, views.py (a new function only), http.py, configuration/operator.py, settings.py, entrypoints.py, composition.py, tools/__init__.py (Q4); client entry.mjs (one import and one branch), catalogs.mjs (one spending.* block before the first task. key in each locale).
- Not changed: navigation.json, workspace.mjs, monitoring*.mjs, tasks.mjs, review.css. No new inspector kind. The URLs /costs, /costs/{id} and /tasks/{id}/costs stay and serve the S1 shell, so no link site changes.
- Shared with the first writer: app.py, http.py, catalogs.mjs, composition.py (S20), the smi_review and client AGENTS.md files, docs/local-review.md, architecture.md, data-model.md, user-guide.md, development.md, client-review-checklist.md, implementation-roadmap/traceability.md. Tests: test_decisions_commands.py::test_e64, test_graph_screen.py STATIC_FILES, test_semantic_alerts.py (S22 also edits it; S26 edits lines 321-322), h3_registry_scan.py (S26 edits line 76; S20 changed line 80).

Questions (plan notes, section "Questions for the product owner"):
Q1 Request-ID storage: (a) new owner table cost_scope_requests (DDL, 97 -> 98 tables) [recommended]; (b) no storage, which does not meet rule (5) or C6.9; (c) a column on cost_scopes.
Q2 Operator context: (a) new [review].spending_operator and --spending-operator, the monitoring_operator pattern [recommended]; (b) reuse monitoring_operator; (c) any local human actor.
Q3 S26-A05 source-dependent view (all S1 reads are source-free): (a) the task_lineage inspector that the S1 task view opens [recommended]; (b) SPEC CONFLICT; (c) drop the clause.
Q4 "Agent tools can read allowance": (a) add the read tool cost.allowance, with an optional constructor argument [recommended]; (b) no tool.
Q5 Approve the 17 existing-test edits of the contract table and the protected AGENTS.md edits (smi_costs, smi_review, smi_review/api, smi_review/configuration, static/client, plus tools with Q4 (a)): (a) approve as written [recommended]; (b) approve with changes.
Q6 (coordinator) Shared files with S20-S22: (a) the ticket that merges second adds both changes, the S22 rule [recommended]; (b) S26 waits for S22; (c) move one shared file to one writer.
