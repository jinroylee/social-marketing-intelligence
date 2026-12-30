# Agent harness

This directory holds a workflow in which several AI agents build and check one change (a **ticket**) at a time. One agent
writes the code. Other agents, which do not see the reasons of the writer, look for faults. The product owner decides
what the product must do.

The harness is not part of the product. The product and its normal check do not import it and do not need it. It holds
no ticket and no history: all files that a run makes go to `state/`, which git ignores.

## Two ways to use it

| Way | What you need | When |
| --- | --- | --- |
| **Light** | One Claude Code session with subagents (the Agent tool) | Most changes. Start here. |
| **Full** | Five agent terminals, a terminal host, separate git worktrees and databases | Many large tickets, or two writers at the same time |

Both ways use the same rules, templates, review lenses and lessons. The full way adds isolation: an agent cannot read a
file that it must not see. In the light way, the brief of the subagent states what it must not open.

### Light way, step by step

1. Write the ticket: the goal and the acceptance criteria, in one short file `state/tickets/<T>.md`.
2. Start a subagent with `roles/implementor.md` and `templates/implementor-plan.md`. It writes the contract.
3. Start a fresh subagent with `templates/gate-examiner.md`. It lists the cases that the contract misses. Decide the open questions of intent, or ask the owner.
4. Continue the writer with `templates/implementor-implement.md`.
5. Start one fresh subagent for each lens in `review/lenses/` (see the lanes in [RULES.md](RULES.md)), at the same time. Give each one `review/REVIEW.md`, the contract and the commit range. Do not give them the writer's reasons.
6. Merge the findings. For each one, start two fresh voters with `templates/voter.md`, and one validator with `templates/validator-vote.md`.
7. Count the votes with `coordinator/tally.py`. Send the accepted findings to the writer with `templates/implementor-correction.md`.
8. Run the full check of the repository. Close the ticket.

For a small and safe change, use steps 1, 4, 5 (lenses L1 and L3) and 8 only.

For the full way, read [RUNBOOK.md](RUNBOOK.md).

## Files

| Path | Contents |
| --- | --- |
| [RULES.md](RULES.md) | The rules: who may do what, the lanes, the votes, the rounds, when to stop for the owner |
| [RUNBOOK.md](RUNBOOK.md) | The full way: setup, ticket loop, recovery, known traps |
| `roles/` | The first message to each agent |
| `templates/` | The text of each kind of ticket. `{T}`, `{SPEC}`, `{R}` and the other placeholders are in `templates/COMMON.md` |
| `review/REVIEW.md` | What a finding is, and the evidence that it needs |
| `review/lenses/` | One question for each hunter: L1 intent, L2 hostile input, L3 composition and regression, L4 contracts and drift |
| `review/edge-case-catalog.md` | Classes of input that caused faults, and the rows that a contract must have for each class |
| `lessons/<role>.jsonl` | Short lessons from earlier work, at most 20 for each role |
| `coordinator/` | Scripts of the coordinator: preflight, render, dispatch, wait, tally, agent recovery. Tests are in `coordinator/tests/` |
| `launchers/` | Example start scripts for the agents |
| `config.json` | Paths, branches and names. Every script of the coordinator reads them here |
| `roles.example.json` | The form of `state/roles.json`, which names the terminal of each agent |
| `tools/`, `tests/`, [docs/tools.md](docs/tools.md) | Heavy tools: the test-integrity guard, the check recorder and the separate worktrees of the roles |
| `state/` | Runtime files. Git ignores them |

## Tests of the coordinator scripts

```bash
python3 -m unittest discover -s harness/coordinator/tests
```

The tests use temporary directories. They start no agent and use no database. They take about one minute.
