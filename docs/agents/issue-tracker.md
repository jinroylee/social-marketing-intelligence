# Local Markdown issue workflow

Use one file for each active implementation issue under `harness/state/tickets/`. Git ignores that directory. Number the files in dependency order. Link the [accepted requirements](../functional-requirements.md), the [interface/acceptance contract](../implementation-spec.md), the relevant owner contracts and the direct blockers. Keep the product truth in those durable documents. Do not make a second copy in the ticket.

1. Read the issue, its direct blockers and the relevant domain guidance. Start when the blockers are resolved and the shared checks of the integration branch pass. If an exception is explicitly authorized, document it.
2. To claim the issue, set `Status: claimed`. If the implementation needs separation, use an isolated branch or worktree. Follow the approved test boundary for public operations. Use real PostgreSQL and simulated external I/O, unless actual execution is separately authorized.
3. Commit the implementation and the validation evidence. Integrate and run the shared checks before you set `Status: resolved`. Record the implementation commit and the check result under `## Completion`.
4. Keep genuine blockers and partial work explicit. Actual human-validation work needs actual reviewer input. Software fixtures cannot resolve it.

Publication of an issue sets `Status: ready-for-agent` and the explicit numbers and titles of the blocking issues. The published issue owns the active execution status. Comments append under `## Comments`. Drafts are temporary proposals. After a batch is complete, move the genuine remaining requirements and readiness into the [roadmap](../roadmap.md). Keep durable trade-offs in ADRs, and use Git for the history of completed implementation. It is not necessary to keep obsolete drafts, completed ticket copies and session narratives in the working tree. Keep source and verification artifacts as their applicable retention requirements specify.
