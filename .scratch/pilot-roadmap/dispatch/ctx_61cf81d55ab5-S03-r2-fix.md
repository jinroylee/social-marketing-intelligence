You are working inside Orca, a multi-agent IDE. You are a dispatched worker.
Your coordinator's terminal handle is: term_93bd34c1-c2ee-4a55-bc16-afe488054b04
Your task ID is: task_fe2094e777df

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
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type worker_done --subject "<short status>" --body "<3-sentence summary: what you did, what you found, what's left>" --task-id task_fe2094e777df --dispatch-id ctx_61cf81d55ab5 --outcome succeeded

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
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type heartbeat --subject "alive" --task-id task_fe2094e777df --dispatch-id ctx_61cf81d55ab5 --phase "<short: investigating|implementing|reviewing|waiting>"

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
  orca orchestration send --from term_6dcfd528-36b5-453d-9965-44c3ae910b2b --type escalation --subject "Blocked: <reason>" --body "<details>" --task-id task_fe2094e777df --dispatch-id ctx_61cf81d55ab5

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
TICKET S03 — correction round 2 (Implementor). You retain your context for this ticket.
Target: accepted review findings for implementation-roadmap/specs/03-operator-commands.md. Current head: 99484a8 on integration/pilot-roadmap.
Input: the Validator's accepted findings and instructions in .scratch/pilot-roadmap/reviews/S03-r2-validation.md (section "Implementor instructions" and the per-finding judgments). Only ACCEPTED / PARTIALLY ACCEPTED findings are in scope; for partial accepts follow the Validator's modified correction. Do not make unrelated changes.
Change: apply the corrections with /poteto-mode, run the verification the instructions name (tests sequential, never parallel) plus `uv run --locked python tools/check.py` if anything beyond docs changed or the instructions ask for it, and commit on integration/pilot-roadmap (never push). Update the issue file's Completion section.
If you disagree with an accepted finding, do not silently skip it: explain with evidence via your preamble's `ask` command before proceeding.
Output: .scratch/pilot-roadmap/implementor/S03-r2-fix-report.md with: findings addressed (each id -> change -> evidence/proof command output), files changed (git diff --stat 99484a8..HEAD), commands run with results, new commit SHAs, remaining concerns.
Observable acceptance: worker_done --outcome succeeded --report-path .scratch/pilot-roadmap/implementor/S03-r2-fix-report.md --files-modified <list>.
Waiting rule: run your own checks (including the full shared check) to completion within your turn and then finish with worker_done; never yield while your own command is still running. End your turn early only when you are waiting on someone else's reply (an ask), and say so explicitly.
Notes: the only accepted finding is S03-R2-F1 (MINOR, PARTIALLY ACCEPTED): documentation drift. Apply exactly the Validator's modified correction — replace the two named sentences in docs/development.md (~line 168) and docs/user-guide.md (~line 891) with the Validator's wording, keeping the rest of each paragraph; no runtime, test, local-review or AGENTS.md change. Proof: read both paragraphs in context, confirm both anchors resolve, and run `uv run --locked python tools/check.py --static` (docs links/ERD/symlinks); a full suite rerun is not required for this docs-only change. The current HEAD 99484a8 and its scratch parents 9eb651c, a53da33 are orchestrator commits on top of your be5c78d; the product diff base for this correction is be5c78d. Stage only your doc changes, issue file and fix report with explicit paths; do not stage orchestrator files (orchestration-state.md, reviews/, answers/, dispatch/). This is the last correction round: the next review (round 3) is the final one allowed for S03.