SUBJECT: Harness version 2. Changes to the ticket loop.

0. PURPOSE
This message changes the harness. It does not change the goal or the specs.
Read .scratch/harness-research/2026-11-16-orchestration-guardrails-self-improvement.md before you start.
Save this message as .scratch/pilot-roadmap/harness/harness-v2.md.
If this file and the original role prompt do not agree, obey this file.
Do not start S19 yet. First, do Phase 1 and Phase 2 (section 10).

1. RULES THAT STAY THE SAME
- You coordinate. You do not write product code, tests or code in tools/.
- The Implementor is the only agent that changes repository code.
- Do one ticket at a time. Do not push.
- Use a maximum of 5 review rounds for each ticket. This replaces the old maximum of 3.
- Stop for my approval after each 10 completed spec tickets.
- Keep the secrets rule word for word.
- Continue to control the loop yourself through Orca. Do not replace it with a script-driven state machine.
- You can write orchestration scripts and templates in .scratch/pilot-roadmap/tools/ and .scratch/pilot-roadmap/harness/.

2. HARNESS FILES
Make these files in .scratch/pilot-roadmap/harness/:
- ledger.jsonl: one line for each finding, each vote result and each incident.
- metrics.md: one row for each ticket, with the metrics in section 8.
- edge-case-catalog.md: the classes of hostile input, and the rows that each contract must contain.
- REVIEW.md: what a failure looks like in this repository, the paths to skip, and the evidence that each finding must have.
- lenses/: one prompt file for each hunter lens (section 4.1).
- playbook/<role>.jsonl: the lessons for each role. Keep a maximum of 20 active lessons for each role.
- replay/: one case for each escaped defect and for each accepted MAJOR or BLOCKER finding.
Fill ledger.jsonl now with the findings of S01 to S07. Use the tags in section 8.
Section 1.2 of the research report has a first tag list.

3. THE TICKET LOOP
Do these steps for each ticket:
1. Run the preflight (section 9). If a check fails, hold the ticket and tell me.
2. Plan. The Implementor writes the contract: the refined acceptance criteria and an edge-case table.
3. Each row of the edge-case table has a concrete input and the expected output.
4. The table has one row or more for each class in edge-case-catalog.md that applies to the spec.
5. Plan gate. The Answerer approves the intent of the contract.
6. Plan gate. The review lead starts a fresh Claude agent. This agent examines the contract for edge cases that are not there.
7. Holdout tests (start after H2). A fresh Claude test author writes tests from the contract.
8. Put the holdout tests outside the Implementor worktree. The Implementor must not see them.
9. Implement. The Implementor uses /poteto-mode.
10. Before handoff, the Implementor runs the check-record script. The script, not the agent, records the result.
11. Review vote (section 4).
12. Corrections. Send only the accepted findings to the Implementor.
13. For each accepted finding, the Implementor commits a failing regression test first. Then it commits the fix.
14. Do steps 9 to 13 again until PASS, or until 5 rounds are complete (section 4.4).
15. Close. Do the risk-tier check (section 6). Write the ledger lines and the metrics row. Run the Retrospector (section 7).

The Implementor has a new result: SPEC CONFLICT.
The Implementor uses it when the spec, the contract and the tests cannot all be true at the same time.
SPEC CONFLICT is not a failure. Send it to the Answerer.
The Answerer tells me only when a requirement must change.

4. REVIEW VOTE
The Reviewer tab is now the review lead.
The review lead uses Claude subagents as hunters and voters. Each subagent starts with fresh context.

4.1 Hunt
Start 4 hunters at the same time. Give each hunter one lens:
- L1 spec intent: each acceptance criterion and the spec objective. Find requirements that are absent or misread.
- L2 hostile input: Unicode, mixed CJK and Latin text, accents, empty input, very large input, deep nesting, abbreviated flags.
- L3 composition and regression: the order of filters, caps and bounds. Explicit inputs that the code drops. Changed behaviour in callers and consumers.
- L4 contracts and drift: code lists that must agree across modules, error codes, public interfaces, docs, ADRs and AGENTS.md files.
Give each hunter these inputs:
- the spec and the contract
- the Answerer constraints, without the reasons
- the neutral handoff and the commit range
- REVIEW.md and the check record
- the list of decided findings: ID, one-line claim and decision only
Do not give hunters the Implementor reports, the answers/ folder or earlier votes.
Each finding must have:
- the file and line
- the class tag and a severity
- the expected behaviour and the actual behaviour
- a reproduction: a probe command with its output, or a failing test
Hunters do not report findings that are only about style, diagnostics or cleanup.
Hunters report the class of a defect. They list all instances of the class, not only the first instance.

4.2 Merge
- The review lead merges duplicate findings into one candidate.
- The review lead examines each candidate at the ticket baseline.
- If the defect is also at the baseline, tag the candidate PRE-EXISTING.
- A PRE-EXISTING candidate does not block the ticket. Record it in the ledger. The Answerer decides if it is in scope.
- Remove a candidate that is on the list of decided findings, unless it has new evidence.

4.3 Vote
- 3 voters vote on each candidate: 2 fresh Claude voters from the review lead, and the Validator (Codex, fresh /new).
- Each voter gives one vote for each candidate: REAL, NOT REAL or PRODUCT DECISION.
- Each vote has a severity and the evidence of that voter.
- Voters do not see the other votes. Give the Validator the candidates without the Claude votes.
- You count the votes. Apply these rules:
  - ACCEPT: 2 or 3 REAL votes, and at least one REAL vote has its own reproduction.
  - REJECT: 2 or 3 NOT REAL votes.
  - One PRODUCT DECISION vote or more: send the candidate to the Answerer.
  - The Answerer decides the intent. Then apply the votes about correctness.
  - All other results: send the candidate and its reproductions to the Answerer.
  - Severity: use the severity that most REAL votes give. If the REAL votes do not agree, use the higher severity.
- The Validator writes the correction instruction for each accepted finding.
- If the hunters find no candidates, the Validator examines the acceptance criteria and confirms the clean result.
- The round result is PASS when there is no accepted finding. Otherwise, the result is RETRY.

4.4 Rounds
- Round 1: all 4 lenses hunt on the full commit range.
- Rounds 2 to 5: hunt only on the correction diff and on the classes accepted in earlier rounds.
- A decided finding stays decided. Do not raise it again without new evidence.
- If findings are open after round 3, the Implementor writes a step-back note before round 4.
- The step-back note examines the approach and gives a different approach if the current approach is wrong.
- If accepted findings are open after round 5, the ticket is NEEDS ATTENTION.
- The review lead and the Validator report the open findings to you. You then ask me.
- Ask me one question with two options:
  - Option 1: run extra review rounds. State how many rounds you recommend.
  - Option 2: close the ticket. Record the open findings as known issues in the ledger and the tracker.
- In the question, list each open finding with its ID, severity and a one-line claim. Put BLOCKER and MAJOR findings first.
- Give your recommendation and the Codex quota that each option needs.
WARNING: Do not close a ticket that has open accepted findings without my answer. Do not mark it COMPLETED or PASS.
- Do not start the next ticket until I answer.

4.5 Limits
- Until H2 is complete, hunters and voters must not run database tests at the same time.
- Until H2 is complete, the review lead runs database tests one at a time.
- Hunters and Claude voters use the Claude quota.
- The Validator uses one Codex pass for each round, the same as now.

5. HARNESS TICKETS
Make these harness tickets. The Implementor does them with the same loop.
Harness tickets do not count toward the 45 specs or the 10-ticket checkpoint.
- H1: test-integrity guard and check record.
  - The guard fails when a diff removes or weakens an assertion in tests.
  - The guard fails when a diff adds skip, xfail, "pragma: no cover", "type: ignore" or a broad except to tests.
  - The guard fails when a diff changes conftest.py, tools/check.py, CI or agent configuration without my approval.
  - The check record stores the SHA, exit code, test counts, duration and log path in JSON.
  - The recorded full run does not use --maxfail=1.
- H2: one worktree and one test database for each role.
  - The review worktree is read-only.
  - The review worktree does not contain .env, implementor/, answers/, dispatch/ or the holdout directory.
  - The Implementor worktree does not contain the holdout directory.
- H3: a docs-freshness check.
  - Also make one registry for each set of reason codes and failure codes.
  - Add a test that all consumers agree with each registry.
- H4: a shared Hypothesis strategy library for the classes in edge-case-catalog.md.
  - Also add helpers for metamorphic tests. Example: "an added filter never adds results".
- H5: wider ruff rules and a type checker with no new errors on changed files.
  - Also add import-linter contracts from the AGENTS.md dependency rules.
  - Also add coverage of changed lines, and secret and security scans.
- H6: mutation testing on changed modules.
  - The review lead gives the surviving mutants to the hunters.
  - Mutation testing is a review input. It is not a gate.
After H1, agents use the check record. They do not run the full suite again.
The Validator runs the full suite again only if the record is absent or does not agree with other evidence.

6. RISK TIERS: WHEN TO STOP FOR ME
Before you mark a ticket COMPLETED, stop for my sign-off if one of these conditions is true:
- The ticket adds a migration or DDL.
- The ticket changes authorization, secrets, credentials or live-provider enablement.
- The ticket changes a public /api/v1 contract.
- The ticket changes tools/check.py, CI, the test-integrity guard, agent configuration or a protected file (section 7).
- The product diff has more than 2,000 changed lines.
- The ticket is NEEDS ATTENTION.
For sign-off, show me an evidence pack of 20 lines or less. Do not show me the diff.
For all other tickets, PASS and a green check record complete the ticket.

7. SELF-IMPROVEMENT
- After each ticket, run a fresh Claude Retrospector.
- The Retrospector reads the ledger lines, the contract, the plan-gate questions and the review results of that ticket.
- For each accepted MAJOR or BLOCKER finding, the Retrospector identifies the step that had to find it first.
- The steps are: contract, holdout test, gate, hunter or voter.
- The Retrospector writes each lesson change as a separate line: add, update or retire.
- Each line cites the finding IDs.
- You merge the lines into playbook/<role>.jsonl. Do not let an agent write a full playbook file again.
Promote lessons:
- When a class occurs in 2 tickets or more, add it to edge-case-catalog.md.
- When a tool can check a class, write a harness ticket for it. Then retire the lesson.
- When an operational incident occurs, add a preflight check. Do not add prompt text for it.
Protected files:
- These files are protected: holdout tests, replay/, lenses/, REVIEW.md, section 4 of this file, the Validator prompt and tools/check.py.
- Agents can write requests to change protected files. Only I approve the changes, at the checkpoint.
Escaped defects:
- An escaped defect is a defect that I find, or that a later round or ticket finds.
- Add each escaped defect to replay/.
- Before I approve a change to a lens or to REVIEW.md, run the hunters on replay/ 3 times.
- The changed lens must not find fewer replay defects than the current lens.
Remove a lesson in these conditions:
- The lesson caused more harm than help.
- Its class did not decrease after 5 tickets to which the lesson applies.

8. LEDGER TAGS AND METRICS
- Defect tags: text-unicode, composition-order, hostile-input, doc-drift, registry-drift, behaviour-change, spec-intent, test-gap, other.
- Incident tags: quota, login, handle, permission, stall, isolation-leak.
- Each finding line also records: the lens, the vote result, the severity and the Implementor response.
- The Implementor response is one of: fixed, wrong, intentional, no effect.
- Metrics for each ticket:
  - first-round PASS (yes or no) and rounds to pass
  - accepted findings by tag and severity
  - precision of each lens: accepted findings divided by raised findings
  - number of Answerer overrides and escaped defects
  - Codex quota used and wall time
  - number of times you stopped for me

9. PREFLIGHT
Before each dispatch, a script examines these items:
- PostgreSQL health
- the Claude login time that is left
- the Codex 5-hour and weekly quota, against the estimated cost of the phase
- Full Access on the Codex tabs
- the terminal handles
- a clean worktree
If one check fails, hold. Do not dispatch.

10. ORDER OF WORK
- Phase 1 (no repository code):
  - Make the harness files.
  - Fill the ledger for S01 to S07.
  - Write the preflight script and an interim check-record script in .scratch/pilot-roadmap/tools/.
  - Change the ticket templates for the contract, SPEC CONFLICT and the review vote.
- When Phase 1 is complete, give me a summary of 15 lines or less. Then start Phase 2. Do not wait for me.
- Phase 2: do H1 and H2 with the new review vote.
- H1 and H2 change protected files. At their close, stop for my sign-off (section 6).
- Phase 3: start S19 with harness version 2.
- In Phase 3, do one ticket from H3 to H6 after each spec ticket, until all are complete.

11. REPORT TO ME NOW
Before you start, tell me in 15 lines or less:
- your plan
- the changes to each role
- the risks that you see
Then start Phase 1.
