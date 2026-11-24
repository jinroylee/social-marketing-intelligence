SUBJECT: Harness version 2.1. Changes to reduce the time for each ticket.

0. PURPOSE
This message changes harness version 2. It does not change the goal or the specs.
This message is saved as .scratch/pilot-roadmap/harness/harness-v2.1.md.
If this file and harness-v2.md do not agree, obey this file.
The static harness documents are already changed to agree with this file (uncommitted in the control checkout):
- .scratch/pilot-roadmap/harness/: README.md, REVIEW.md, backlog.md (new), harness-v2.1.md (new)
- .scratch/pilot-roadmap/harness/templates/: implementor-stepback.md, review-lead-round.md (new required placeholder {LENSES}),
  voter.md, retrospector.md, implementor-plan.md, answerer-gate.md, validator-vote.md
- .scratch/pilot-roadmap/harness/role-briefs/reviewer.md, .scratch/pilot-roadmap/tools/tally.py, ORCHESTRATION.md (repository root)
Examine the diff. Tell me if a change does not agree with this file. Then commit these files on coord/pilot-roadmap before the next preflight.
This message is my approval, as product owner, of the changes to the protected items in sections 4 and 5:
section 4 of harness-v2.md, REVIEW.md, lens L4, tools/tally.py rules and the step-back template.
Reason for the change:
- Under version 2, H1 took about 24 hours, H2 about 66 hours and H3 about 4 days. S19 took about 5.5 hours.
- Most of the time went to harness tickets, review rounds 2 to 6, waits for me and 42-minute check runs.
- Review rounds 2 to 6 of H3 found mostly regressions of earlier corrections, on synthetic input only.
- The research report (.scratch/harness-research/2026-11-16-orchestration-guardrails-self-improvement.md)
  planned H4 to H6 as small additions of standard tools, and planned 2 lenses in round 1 (section 3, B2.1).

1. RULES THAT STAY THE SAME
- The Implementor is the only agent that changes repository code. You write no product code, tests or code in tools/.
- Continue to control the loop yourself. Do not replace it with a script-driven state machine.
- Keep: the preflight, the contract with its edge-case table, the Answerer plan gate, the gap examiner,
  the test-integrity guard, the script-written check record, failing-test-first corrections,
  the blind third vote, the Retrospector and the playbooks.
- Keep the secrets rule word for word. Do not push.
- Stop for my approval after each 10 completed spec tickets.

2. ORDER OF WORK
This replaces the Phase 3 rule in harness-v2.md section 10 ("one ticket from H3 to H6 after each spec ticket").
1. Continue S09 with the rules in this file, from its current phase.
2. Then do H5 (section 3). H5 makes the check faster, and every later ticket gets the benefit.
3. Then do one spec ticket. Then do H4.
4. Do not start H6. I decide about H6 at the 10-ticket checkpoint, from the ledger data.
5. After H4, do spec tickets without harness tickets between them.

3. HARNESS TICKETS H4 AND H5
These replace the H4, H5 and H6 items in harness-v2.md section 5.
3.1 H5: check speed, then standard static tools. Use configuration of existing tools only.
- Check speed:
  - Run pytest in parallel (pytest-xdist), with one test database for each worker.
  - The recorded full run continues to run every test, without --maxfail=1.
  - Make the flaky CPU-timing test (test_c5_doubling…, H3 incident) stable, or measure it with a method that does not depend on load.
  - Target: a full check record in 15 minutes or less on this machine. Record the before and after durations in the metrics row.
- Static tools:
  - ruff: add the rule sets B, S, UP, SIM and PERF. Put the existing violations in a baseline. New violations fail.
  - A type checker (pyright or mypy): no new errors on changed files.
  - import-linter: contracts from the dependency rules in the AGENTS.md files.
  - Coverage of changed lines (diff-cover), 90 % or more.
  - Secret and dependency scans (gitleaks, pip-audit) if they install from the lock file. If a tool does not install that way, leave it out and record it.
3.2 H4: Hypothesis strategy library and metamorphic helpers.
- One strategy for each applicable row class in edge-case-catalog.md classes C1, C2 and C3.
- Metamorphic helpers, for example "an added filter never adds results" and "a cap and a filter give the documented result in each order".
- Use Hypothesis strategies. Do not write a parser or a scanner.
3.3 Size limits for H4 and H5
- If a requirement needs a custom scanner, a parser or more than configuration and a small fixture, do not build it.
  Record it as a known limit and continue.
- If the contract has more than 40 edge-case rows, stop and tell me before the plan gate.
3.4 The harness lane (H4, H5 and every later harness ticket)
- No holdout tests. The result of a harness ticket is itself an executable check.
- Review: lenses L1 and L3 only. A maximum of 2 rounds.
- After round 2, record the open accepted findings as known issues and close.
  Ask me only if an open finding is a BLOCKER that reproduces on the real tree.
- The risk-tier sign-off in harness-v2.md section 6 stays for changes to tools/check.py, CI and the test-integrity guard.
3.5 New harness tickets
- Do not make a harness ticket from a Retrospector proposal immediately.
- Write each proposal for a tool, check or preflight item as one line in .scratch/pilot-roadmap/harness/backlog.md.
  Each line cites the finding IDs or incident names. The H3 retro proposals are already there.
- At the 10-ticket checkpoint, propose to me only the lines whose class occurred in 2 or more spec tickets.
- Add a preflight check only when the same operational incident occurs 2 times or more.
  This replaces "When an operational incident occurs, add a preflight check" in harness-v2.md section 7.

4. REVIEW: CHANGES TO HARNESS-V2.MD SECTION 4 (PROTECTED, APPROVED HERE)
4.1 Lanes for spec tickets
- Full lane: the ticket meets a condition in harness-v2.md section 6, or the ticket size is L.
  - Use all 4 lenses and the holdout tests.
- Standard lane: all other spec tickets.
  - Use lenses L1, L2 and L3. Do not use L4. The docs-freshness check and the registry tests from H3 now catch doc drift and registry drift.
  - Use holdout tests only if the contract has rows in catalog classes C1, C2 or C3.
- Before you stop L4 on the standard lane, examine each replay case tagged doc-drift or registry-drift.
  For each case, write which check, test or lens now catches it. If no check catches a case, add that class to lens L3 and tell me.
- Write the lane and the reason in the contract header. The Answerer confirms the lane at the plan gate.
4.2 Rounds
- Maximum 3 review rounds for each spec ticket. This replaces the maximum of 5.
- Round 1: send all accepted findings to the Implementor, as now.
- Rounds 2 and 3: only accepted MAJOR and BLOCKER findings get a correction round.
  Record each accepted MINOR finding as a known issue in the ledger and the tracker. Do not ask me about it.
- The Implementor writes the step-back note when accepted findings are open after round 2. This replaces "after round 3".
- Series rule: when 2 rounds in sequence accept findings of the same class in the same file,
  the next correction must change the method (a real parser, a total boundary, one shared reader).
  It must not add one more variant. The Validator's correction instruction names the method.
4.3 Severity (changes REVIEW.md and tools/tally.py)
- If the REAL votes do not agree about severity, use the lower severity. This replaces "use the higher severity".
- A finding that reproduces only on synthetic input is MINOR at most.
  Synthetic input is input that no file in the tree and no documented caller or user path can produce.
- In accepted.md, write the Validator's severity next to the tally severity for each accepted finding.
- tools/tally.py, REVIEW.md, templates/voter.md, templates/validator-vote.md and templates/implementor-stepback.md already agree with this section.
  tally.py now prints validator_severity and SPREAD on each line.
4.4 NEEDS ATTENTION
- After round 3, if only MINOR findings are open: close with known issues. Do not ask me.
- If MAJOR or BLOCKER findings are open and the step-back note changed the method: do one more round. Do not ask me.
- In all other cases, ask me the two-option question in harness-v2.md section 4.4.
- Do not mark a ticket PASS when accepted findings are open. Mark it CLOSED WITH KNOWN ISSUES.
4.5 Codex quota
- The review lead stays on Codex. It gives a check from a different model family than the Claude Implementor.
- Fewer lenses and fewer rounds reduce its quota use. Do not move it to Claude without my approval.

5. STOPS FOR ME
- Protected change requests: add them to harness/retro/protected-change-requests.md. I decide them all at the 10-ticket checkpoint.
  A request does not stop the close of a ticket.
- Approvals that the test-integrity guard needs only for AGENTS.md or documentation text:
  prepare the approval, then continue with the plan phase of the next ticket while you wait (section 6).
- The sign-off conditions in harness-v2.md section 6 stay the same.

6. OVERLAP OF THE PLAN PHASE
This changes "Do one ticket at a time" in harness-v2.md section 1.
- While ticket N is in review, or waits for my sign-off, you can start the plan phase of ticket N+1:
  the contract, the Answerer gate, the gap examiner and the holdout tests.
- The Implementor writes the contract of N+1 only when it has no correction work for N. Corrections for N come first.
- Do not start the implementation of N+1 until N is closed.
- Before the implementation of N+1, the Implementor examines the contract again against the code at the close of N.
  If a correction of N changed an interface that the contract names, the contract goes through the Answerer gate again.
- Only one implementation ticket at a time. Only the Implementor writes.

7. ORCHESTRATOR CONTEXT
- At each ticket close, write a short NEXT block at the top of orchestration-state.md.
  A fresh orchestrator session must be able to continue from ORCHESTRATION.md and that block only.
- In the close report, tell me that a fresh session is possible.

8. MEASUREMENT AND REVERSAL
- Add these columns to the metrics row of each ticket: lane, wall time for agent work, wait for me, wait for quota, and total check-run time.
- At the 10-ticket checkpoint, compare the spec tickets under version 2.1 with S19 and S01 to S07:
  - escaped defects
  - accepted MAJOR and BLOCKER findings for each ticket
  - known issues recorded without a question to me
- If escaped MAJOR or BLOCKER defects in spec tickets increase, tell me which rule in sections 3 to 6 to reverse first.

9. REPORT TO ME NOW
Before you continue, tell me in 15 lines or less:
- what changes for S09 now, and its lane
- the result of your examination of the changed files, and the commit
- the result of the replay examination in section 4.1
- the risks that you see
Then continue with S09.
