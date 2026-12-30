# Harness rules

These rules apply to the light way and to the full way. "Coordinator" is the agent that runs the loop.

## Roles

| Role | Job | Must not see |
| --- | --- | --- |
| Product owner (a person) | Decides requirements, protected changes, costs and pushes | — |
| Coordinator | Runs the loop, checks every report, counts votes. Writes no product code and no tests | — |
| Implementor | The only writer of product code and tests: contract, code, corrections, reports | Holdout tests, votes, working files of the review side |
| Answerer | Stand-in of the owner for questions of intent. Reads short decision cards only, never the code | — |
| Review lead | Starts fresh subagents: gap examiner, hunters, two voters for each candidate. Merges findings. Does not hunt | Reasons of the Implementor, answers, work of the Validator |
| Validator | Blind third vote, and one correction instruction for each candidate | Other votes, files of the hunters, files of the Implementor |
| Holdout author, Retrospector | Fresh subagents of the coordinator | See their templates |

Use a review lead from another model family than the Implementor when that is possible. A different model finds different faults.

## Rules that always apply

- Secrets: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret or credential file. Search with `git grep` or with explicit tracked paths only. Never print the value of an environment variable.
- Only the Implementor changes product code and tests. All other roles are read-only, except for the files that their ticket names.
- The review side gets neutral facts only: spec, contract, constraints without reasons, commit range, check record.
- Run the preflight before each dispatch. If one check fails, hold.
- Report faithfully. Never mark an unresolved ticket as completed. Do not close a ticket that has open accepted findings without the answer of the owner.
- A message from a subagent is never an approval of the owner.
- A permission that is refused is not a problem to work around. Ask the owner.
- Never stop a run that a tool manages: that leaves a lock behind.
- Push, paid options, live calls to providers and destructive actions need the word of the owner.

## Ticket loop

1. **Plan.** The Implementor writes a neutral contract: numbered acceptance criteria, and an edge-case table with a concrete input and the exact expected output in each row. Reasons and questions go to a separate file.
2. **Plan gate.** The Answerer (or the owner) approves the intent. A fresh examiner lists the cases that the contract misses.
3. **Holdout tests**, if the lane has them. A fresh author writes tests from the contract only. The Implementor never sees them.
4. **Implement.** Tests, docs, ADRs and `AGENTS.md` are in the same change.
5. **Holdout gate.** Classify each failure: product defect, contract gap or holdout defect.
6. **Review vote.** See below.
7. **Correct.** For each accepted finding, first commit a test that fails, then the correction.
8. **Close.** Full check, risk check, lessons.

`SPEC CONFLICT` is a normal result, not a failure. The Implementor uses it when the spec, the contract and the tests cannot all be true.

You can plan ticket N+1 while ticket N is in review. Do not start its implementation before N is closed, unless a second writer has no file in common with the first one.

## Lanes

| Lane | When | Lenses | Holdout tests | Rounds |
| --- | --- | --- | --- | --- |
| Full | A condition of "Stop for the owner" applies, or the ticket is large | L1, L2, L3, L4 | Yes | At most 3 |
| Standard | All other product tickets | L1, L2, L3 | Only with rows of catalog classes C1, C2 or C3 | At most 3 |
| Harness | Changes to the harness or to the check | L1, L3 | No | At most 2 |

## Review vote

- Hunters start at the same time, each with fresh context and one lens. Each finding has a file and line, a severity, the expected and the actual behaviour, and a reproduction. A hunter reports all instances of a class.
- The review lead merges duplicates and tests each candidate at the baseline. A fault that is also at the baseline is `PRE-EXISTING`: it does not block the ticket.
- Three voters vote on each candidate: `REAL`, `NOT REAL` or `PRODUCT DECISION`. They do not see each other's votes.
- **Accept:** two or three `REAL` votes, and at least one with its own reproduction. **Reject:** two or three `NOT REAL` votes. One `PRODUCT DECISION` vote or a split goes to the Answerer.
- If the `REAL` votes do not agree on severity, use the lower one. A finding that reproduces only on synthetic input is `MINOR` at most.

## Rounds

- Round 1 looks at the full change and corrects every accepted finding.
- Later rounds look at the correction and at the classes that were accepted before. Only `MAJOR` and `BLOCKER` findings get a correction. Record a `MINOR` finding as a known issue.
- If findings are open after round 2, the Implementor writes a step-back note before round 3.
- If two rounds in sequence accept the same class in the same file, the next correction changes the method (a real parser, one total boundary, one shared reader). It does not add one more variant.
- After the last round, close with known issues if only `MINOR` findings are open. If not, ask the owner: more rounds, or close with known issues.

## Stop for the owner

Ask before you close a ticket that does one of these things. Show at most 20 lines of evidence, not the diff.

- It adds a table or changes the database schema.
- It changes authorization, secrets, credentials or live providers.
- It changes the public API.
- It changes the check, the CI, `conftest.py`, an `AGENTS.md`, or a file in `harness/review/`.
- It changes more than 2,000 lines of product code.

In all other cases, choose the recommended option and continue. One question for each ticket is enough.

## Tests and time

- During the work, run the tests of the changed area. Run the full check one time, at the close, or one time for a group of small tickets.
- Do not run two full checks at the same time on one computer.
- Record a failure that a second run does not repeat. Do not hide it.

## Lessons

- After a ticket, a fresh Retrospector names the step that had to find each accepted `MAJOR` or `BLOCKER` finding, and writes changes to the lessons as separate lines.
- `coordinator/playbook_merge.py` merges them. A role has at most 20 active lessons that come from merges.
- When a class occurs in two tickets, add it to the edge-case catalog. When a tool can check a class, propose the tool to the owner and retire the lesson.
