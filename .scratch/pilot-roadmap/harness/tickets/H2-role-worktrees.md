# H2 — One worktree and one test database for each role

Harness ticket (harness v2 section 5). Does not count toward the 45 specs or the 10-ticket checkpoint.
Changes agent configuration and isolation (protected): close requires the product owner's sign-off (section 6).

## Objective
Enforce isolation by layout instead of by instruction, and let roles run database tests concurrently.

## Requirements
1. A repository tool that creates, refreshes and removes per-role worktrees for: implementor (writer), review
   (review lead, hunters, voters), validator; and documents which Orca tab uses which path.
2. The review and validator worktrees are checked out read-only at a given SHA (detached), and refreshed to a new SHA
   on request. "Read-only" is enforced by the file system or tool permissions, not only by instruction; a write attempt fails.
3. The review and validator worktrees do not contain `.env`, `.env.*`, `.scratch/pilot-roadmap/implementor/`,
   `.scratch/pilot-roadmap/answers/`, `.scratch/pilot-roadmap/dispatch/`, `.scratch/pilot-roadmap/issues/`,
   `.scratch/pilot-roadmap/orchestration-state.md`, `.scratch/pilot-roadmap/harness/ledger.jsonl`, or the holdout directory.
   (These paths are tracked by git: use sparse checkout or an equivalent, and test that they are absent.)
   They do contain the spec, contracts, neutral handoffs, REVIEW.md, lenses and templates the review side needs,
   and reviewers still have a way to write their report files outside the read-only tree.
4. The Implementor worktree does not contain the holdout directory. The holdout directory lives outside every worktree.
5. Each role gets its own test database in the local PostgreSQL (for example via `SMI_TEST_DATABASE_URL` set per
   worktree without printing credentials), so two roles' suites can run at the same time without advisory-lock
   interference. Show two concurrent shared-check runs (two roles) passing.
6. Tests for the tool (layout, absence of excluded paths, read-only enforcement, database separation) and docs in
   `docs/development.md` (and an AGENTS.md if the tool is a substantial module).

## Out of scope
Changing Orca itself; holdout test content (written per ticket after H2); per-role Codex accounts.
