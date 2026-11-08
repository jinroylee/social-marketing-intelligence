You are working inside Orca, a multi-agent IDE. You are a dispatched worker.
Your coordinator's terminal handle is: term_93bd34c1-c2ee-4a55-bc16-afe488054b04
Your task ID is: task_44f5669d775a

The coordinator cannot see this terminal, so reach it with the `orca orchestration`
commands below; a question or result left only in this terminal never gets to it.
Don't post to Slack, GitHub, or other channels during the run; report through these commands.

=== CLI COMMANDS ===

```sh
  # Report the task outcome (required, exactly once).
  #
  # --body must be a 3-sentence executive summary (what you did,
  # what you found, what's left). Never send an empty body; the coordinator
  # reads the body first and only opens artifacts if it needs more detail.
  # Append --files-modified only when files changed, and append --report-path
  # only when you produced a durable report. Always pass real values; do not
  # send the example placeholders literally.
  #
  # Send worker_done exactly once. Use --outcome succeeded when the
  # requested work is done, or replace it with --outcome failed when it is not.
  # Never encode failure only in prose and never silently exit.
  # Include BOTH taskId and dispatchId in the payload so a late completion
  # from a failed retry cannot complete the current dispatch.
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type worker_done --subject "<short status>" --body "<3-sentence summary: what you did, what you found, what's left>" --task-id task_44f5669d775a --dispatch-id ctx_e615f06f66ab --outcome succeeded

  # Send a heartbeat every 5 minutes
  # while actively working on the task. The coordinator uses this to
  # distinguish "still thinking" from "hung / crashed." Skip heartbeats only
  # while blocked inside `check --wait` or `ask` — those calls are
  # themselves liveness signals.
  #
  # Include BOTH taskId and dispatchId in the payload: the coordinator
  # attributes the heartbeat to the specific dispatch context, not just
  # the task, so a straggler heartbeat from a previously-failed dispatch
  # cannot mask a hung retry.
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type heartbeat --subject "alive" --task-id task_44f5669d775a --dispatch-id ctx_e615f06f66ab --phase "<short: investigating|implementing|reviewing|waiting>"

  # Ask the coordinator a question and block until it answers.
  #
  # Use this instead of AskUserQuestion: that opens a local prompt the
  # coordinator cannot see or answer, so the task would stall until someone
  # happened to look at this terminal. Send every question through `ask`.
  #
  # The `ask` verb durably records a question in this Dispatch's Run and
  # blocks until the coordinator replies, then prints the reply body. If the
  # call times out or disconnects, resume with the returned message ID instead
  # of creating a duplicate question.
  orca orchestration ask --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --question "<your question>" --options "<optional,comma,separated>" --timeout-ms 600000

  # Escalate a blocker or failure (pre-completion, when you need the
  # coordinator to do something before you can continue):
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type escalation --subject "Blocked: <reason>" --body "<details>" --task-id task_44f5669d775a --dispatch-id ctx_e615f06f66ab

  # Read coordinator follow-ups. Nothing interrupts you: a durable message only
  # arrives when you look, so run this at each natural checkpoint — before you
  # start a new file and after a test run — and once more immediately before
  # you send worker_done, so a redirect lands before the task settles.
  orca orchestration check --terminal term_6dcfd528-36b5-453d-9965-44c3ae910b2b --json
```

=== AFTER YOU SEND worker_done ===

worker_done ends your turn for this task. Your dispatched work is complete:
stop, return to an idle prompt, and take no further actions — do NOT start
new or unrelated work, do NOT run a sleep/poll loop, and do NOT keep calling
`orca orchestration check`. The coordinator has already recorded your
completion and expects no further output.

A direct instruction from the user takes precedence over this idle rule.
Treat it as new user-owned work: follow it without coordinator approval or a
fresh Dispatch, and do not send lifecycle messages using the settled task or
Dispatch IDs. Never refuse a direct user request because you were a worker.

Do not exit the shell. Your terminal stays available, and if the
coordinator has more for you it will re-engage this terminal with a fresh
preamble + TASK block, which arrives as new input. Treat that as supervised
work under the new Dispatch; ignore stale follow-ups from the settled task.

=== TASK ===
TICKET S07 — implement implementation-roadmap/specs/07-pilot-scale-retrieval.md (Implementor, review round 0)

Target: the spec above and the code/tests/docs it names. Baseline revision: 9677c42. Branch: integration/pilot-roadmap (already exists; continue on it)
Use /poteto-mode for the whole ticket. Follow CLAUDE.md/AGENTS.md, docs/agents/issue-tracker.md and docs/agents/domain.md.

PHASE 1 — PLAN (gate; do this before changing code):
1. Read the spec, its linked evidence, direct blockers' outcomes, and the relevant code, callers, tests and docs. Identify gaps against the existing codebase.
2. Create the local execution issue .scratch/pilot-roadmap/issues/07-pilot-scale-retrieval.md per docs/agents/issue-tracker.md (Status: claimed, links, direct blockers) containing: gap analysis summary, testable acceptance criteria (cover EVERY spec acceptance ID S07-A01..S07-A06 — refine, never weaken), and the planned approach.
3. Send ONE blocking `ask` to the orchestrator (use your preamble's ask command) with: (a) the acceptance criteria list, (b) numbered questions on any ambiguity, product/design trade-off or architecture choice (grilling questions — be thorough; they go to the Answerer who represents the product owner), (c) one-paragraph approach. If you truly have no questions, say "No questions" — the plan still needs approval. Wait for the reply; it will contain the Answerer's decisions and approval. Record the decisions in the issue file before implementing.

PHASE 2 — IMPLEMENT:
4. Implement per the approved plan with minimal changes that fit the existing architecture. No speculative or production-scale extras. Update docs/ in the same change where behavior/architecture changes (see CLAUDE.md).
5. Verify: run the relevant unit/integration/e2e tests against real PostgreSQL and `uv run --locked python tools/check.py`. You are authorized to start the local dev database with `docker compose up -d --wait postgres` (local only). External providers stay simulated unless live execution is separately authorized (currently it is NOT).
6. Commit on integration/pilot-roadmap (one or more focused commits; never push). Use the commit attribution trailer your environment requires, if any.
7. Write the report to .scratch/pilot-roadmap/implementor/S07-r0-report.md with sections: Implementation summary; Files changed (git diff --stat 9677c42..HEAD); Affected components and blast radius; Acceptance criteria addressed (each criterion -> evidence: test name/command/output); Test results and verification evidence (exact commands + pass/fail counts); Remaining limitations or concerns; Commit SHAs. Keep design reasoning in a separate final section "Implementor notes (private)".

Constraints: do not weaken tests to make them pass; do not claim anything works without verification; non-clock/unrelated failures discovered must be reported (and filed per the spec if it says so), not masked. Do not edit .scratch/pilot-roadmap/orchestration-state.md.
Ownership: you may edit application code, tests, docs, and .scratch/pilot-roadmap/issues/ and .scratch/pilot-roadmap/implementor/.
Observable acceptance: worker_done --outcome succeeded --report-path .scratch/pilot-roadmap/implementor/S07-r0-report.md --files-modified <list>, after commits exist. Use --outcome failed if the spec cannot be implemented or verified (state why — e.g. BLOCKED prerequisite).
Waiting rule: run your own checks (including the full shared check) to completion within your turn and then finish with worker_done; never yield while your own command is still running. End your turn early only when you are waiting on someone else's reply (an ask), and say so explicitly.
Execution mode: WAYFINDER (L). The spec names decisions that chat (S15), campaign comparison (S12) and graph seeds (S17) inherit and that are hard to change later: (1) index mechanism for Korean/Japanese text — own term table, pg_trgm or tsvector (PostgreSQL has no KO/JA parser); (2) NFKC normalization and CJK n-gram rules; (3) the deterministic, versioned ranking rule among matches (spec recommends exact subject-ID matches, then derived-term match count, then recency, stable tie-break); (4) scan/member bounds and keyset continuation reported in coverage (result_limit_reached + continuation, never completeness); (5) index ownership by ingestion with purge-with-source semantics and idempotent rebuild that never resurrects withdrawn values. Your Phase 1 ask must chart each of them explicitly — options considered, your recommendation with its trade-offs, how you will benchmark on the 1,000-post / 200-publication fixture and record a latency budget, and what S12/S15/S17 will depend on — so the Answerer can decide them before you write code. Also ask about the exact derive_scope contract (inputs, catalog alias → subject_ids, digest stability, where the scope is pinned in the answer/turn record and comparison) and how the installed answer and comparison paths (legacy form and CLI) adopt it when no explicit terms are supplied. Non-goals per spec: embeddings/semantic ranking (S36) and model-proposed terms.
Context: S01, S02, S03, S04 and S06 are COMPLETED (S06 final 19d5a72 / product 27c7161: catalog-scoped task interpretation, successor selection per observation/derivation before filters in KnowledgeQueries.search, support-based knowledge runs). Current HEAD 9677c42 (latest commits are .scratch-only orchestrator records; product state equals 27c7161). Phase 1 is read-only analysis plus the issue file; the shared database is free, so Phase 2 may run tests once the plan is approved. Do not stage orchestrator files (orchestration-state.md, reviews/, answers/, dispatch/); stage with explicit paths. While blocked on your plan-gate ask, if the ask returns without a reply or times out, end your turn and say so explicitly; I will re-engage you with the reply.
Usage note: the shared Codex 5h quota is low (about 14% left; resets 12:40 KST). Keep Phase 1 proportionate. If your turn is cut off by the usage limit, stop; I will resume you after the reset and you must re-check git state before continuing. After plan approval I may hold Phase 2 until the reset.