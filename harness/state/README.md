# Harness runtime state

This directory holds the files that the harness writes and reads while it runs: roles, contracts, tickets, dispatches, reviews, lessons and check records. Git ignores each file here except this one.

The tools use these fixed paths:

| Path | Use |
| --- | --- |
| `roles.json` | The terminal of each role. The layout configuration names this file |
| `check-records/` | The immutable records of the full check |
| `implementor/` | The output artifacts of the writer |
| `holdout/` | Tests that the writer does not see |

See [the harness tools](../docs/tools.md) for the rules of each path.
