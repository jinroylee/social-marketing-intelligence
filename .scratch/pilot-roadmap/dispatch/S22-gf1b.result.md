DONE
S22-gf1b (S22 gate fix 1, decisions S22-GF3 and S22-GF4, option A)

Writer: implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b. No merge, fast-forward or rebase onto coord (S22-D5). Nothing pushed.
Head: a5e01948349e7fe32789a960e0032cb23078e84c (git status clean).
Commits: 18c248aa (failing tests), 5b8b26f4 (fix), a5e01948 (report section and summary).

Outcome: a revoked, denied or superseded KB member, or one with a claim that is not supported, now gives `withheld`, and the owner stores the flag, also when the stored policy of another member of the same pinned result is damaged (`true`, `9`x5000, `{"a":1}`). With damage alone the state stays `unreadable` and no flag is stored. `knowledge` stays the unreadable marker (E27 and E139 unchanged).
- New method `KnowledgeQueries.member_support` (new lines only in src/smi_knowledge/queries/store.py; no change to `read`, `statuses`, `_lock_support` or any existing line). It checks each member alone through `IngestedEvidence.validity` and `KnowledgeQueries.validity`.
- `AlertInvestigations.record` uses it through `_lost_member` when the KB result is DAMAGED.
- Class check (report lists each place): `record` is the one decision point. `read`, `investigate` and IR2 get the state from it, and IR1 shows the stored flag (both tested). `_knowledge_owners` makes no damaged-versus-lost decision (no change). The alert path is already per dependency. IC1, IC2, IR3 and IR4 read no KB member.

Files modified: src/smi_knowledge/queries/store.py, src/smi_monitoring/context/store.py, src/smi_knowledge/queries/AGENTS.md (one new paragraph), docs/knowledge.md (one new paragraph), src/smi_monitoring/context/AGENTS.md (protected; 2 sentences), docs/monitoring.md (one sentence), tests/test_s22_gate_fix.py (new, 14 tests), .scratch/pilot-roadmap/implementor/S22-r1-report.md (section "Gate fix 1"), .scratch/pilot-roadmap/reviews/S22-r1-summary.md (section "Gate fix 1").

Checks:
- Failing-test commit 18c248aa: 6 failed (the defect), 3 passed (controls). The 4 loss-kind tests added in the fix commit fail with the context store of 18c248aa and pass with the fix.
- pytest via dbtest_lock (H2_IMPLEMENTOR2_DB) at 5b8b26f4: tests/test_s22_*.py (13 files) + test_alert_investigations, test_lock_coordination_isolation, test_quantitative_alerts, test_s19_live_volume, test_s19_r1_proofs, test_s20_enablement, test_semantic_alerts, test_knowledge_queries: 502 passed, 0 failed, 0 errors, 493.48 s.
- ruff (3 changed Python files): passed.
- mypy (same 3 files): no issues.
- tools/check_docs.py: passed (links, ERD, symlinks, freshness).
- Node: not run (no client file changed). No full-suite run and no recorder run (per the ticket). No existing test edited.
Report: .scratch/pilot-roadmap/implementor/S22-r1-report.md, section "Gate fix 1".
