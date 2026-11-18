# H2 round-4 correction summary

- C1. Unicode-attached password assignments are screened outside literal bracket spans.
- C2. Unrelated inaccessible, looping, missing and long writer-link targets retain compatibility; NUL targets refuse unsafe_link before checkout.
- C3. Pure invocation syntax is validated before layout access; resource checks remain at their existing boundary.
- C4. Host symlink traversal precedes subsequent parent components while preserving committed target bytes.
- C5. External status holds a coherent read-only admission view, reports busy during lifecycle work and supports stable managed runs; stale ownership retains recovery refusal.
- C6. Observed receipts survive post-readiness refusals, including output setup and sibling pre-child failures.

R135–R136, matching documentation and the integration handoff are updated. Per-finding commits and failing/passing logs are retained. Final verification and recorder results are in the implementor report.

Standalone results are 840 H2 passed, 972 H1 passed and 49 Node pass; lint, documentation and client catalog checks exit 0. Product recording at 3c300a2ef70e82ec61f793b18ca3fef8849bb1c9 exited 1 with PROTECTED_CHANGE only on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. Shared Python/Node stages are not_run.
