# Runbook for the full way

Read [README.md](README.md) and [RULES.md](RULES.md) first. This document is for the coordinator. Commands start in the
repository root. `S` means `harness/state`.

## 1. What runs where

- **Control checkout:** the normal checkout of the repository, on the branch `coordinator_branch` of `config.json`. The coordinator works here. Do not change its branch while agents use it.
- **Managed worktrees:** the directory `layout` of `config.json`. `harness/tools/manage_role_worktrees.py` makes one writable tree for the Implementor and one read-only tree each for the review lead and the Validator. Each role has its own test database. See [docs/tools.md](docs/tools.md).
- **Holdout tests:** the directory `holdout` of `config.json`, outside every worktree.
- **Terminals:** the terminal host `herdr` runs each agent. Orca can show each agent as a tab. Orca is optional.
- **Runtime files:** `S/contracts`, `S/answers`, `S/reviews`, `S/implementor`, `S/dispatch`, `S/tickets`, `S/launchers`, `S/roles.json`, `S/ledger.jsonl`, `S/backlog.md`.

## 2. Setup from zero

1. Examine `harness/config.json`. Change the paths and names for your computer.
2. Make the runtime directories: `mkdir -p harness/state/{contracts,answers,reviews,implementor,dispatch,tickets,launchers,retro}`.
3. Make the coordinator branch and the writer branch from `main`.
4. Start PostgreSQL. Make one test database for each role. Write the connection values to the `database_env_file` of `config.json`, outside the repository, as `HARNESS_IMPLEMENTOR_DB`, `HARNESS_REVIEW_DB` and `HARNESS_VALIDATOR_DB`. Do not print them.
5. Copy `roles.example.json` to `S/roles.json`.
6. Make the managed worktrees as [docs/tools.md](docs/tools.md) describes.
7. Copy each file of `launchers/` to `S/launchers/` without `.example`. Set its tree.
8. Run `python3 harness/coordinator/agents.py ensure --dry-run`, and then without `--dry-run`. It starts each agent, sends its role brief and writes the terminal to `S/roles.json`.
9. Run `python3 harness/coordinator/agents.py status`. Every role must be healthy.

## 3. One ticket

1. **Render.** `python3 harness/coordinator/render.py [--route KEY:ID] TEMPLATE NAME T=... SPEC=...` writes the ticket to `S/tickets/`. `--route` is for the managed roles (`implementor`, `review`, `validator`). `--body=FILE` uses your own text. Use a dispatch ID one time only.
2. **Dispatch.** `harness/coordinator/dispatch.sh ROLE harness/state/tickets/NAME.txt PHASE` runs the preflight and types one line into the terminal of the agent. Phases: `answer`, `correction`, `gate`, `holdout`, `implement`, `plan`, `retro`, `review`, `stepback`, `vote`.
3. **Wait.** `harness/coordinator/wait_role.sh TERMINAL RESULT MINUTES` in the background. Exit 0: the result is there. All other exits: read the terminal, then act.
4. **Check the result yourself.** Compare each claim with the files, the counts and the git objects. Reports have small errors often.
5. **Merge** the writer branch into the coordinator branch with `git merge --no-ff`.

The order of the tickets is in [RULES.md](RULES.md), "Ticket loop". Details for some steps:

- **Decision cards.** Write the questions as cards (`templates/answerer-card.md`). `answerer_ticket.py ID CARDS` makes the ticket. Examine each fact on a card yourself first. Copy each `RULE` of the answer word for word into `accepted.md`: the preflight of a correction holds if you do not.
- **Holdout.** `holdout_coverage.py T` shows the contract rows without a test. Run the tests in a temporary worktree with `--junitxml`, then run `holdout_check.py`. It holds when the tests themselves are broken. Run each helper once before the gate.
- **Review.** Refresh the read-only trees to the new commit before each round, set the new tree in the launchers, and start both agents again. Then no agent keeps old context.
- **Votes.** `tally.py S/reviews/T-rN` applies the rules. Write `accepted.md` from its output: finding, reproduction and correction instruction. Mark advice that goes beyond the contract as not binding.

## 4. Start again after a stop or a restart of the computer

1. `git status` and `git log`. Uncommitted files are the work of an agent or your own work. Look before you do anything.
2. `python3 harness/coordinator/agents.py postreboot` tests Docker, PostgreSQL, the worktrees and the terminals. It changes nothing.
3. Start Docker and the PostgreSQL container. Run `git worktree prune`.
4. `agents.py status`, then `agents.py ensure`. A healthy agent stays as it is.
5. Find the newest ticket in `S/tickets` that has no result. Read the terminal of its agent before you send the ticket again.
6. A stale lease in the layout can go only after you make sure that its processes are dead. Keep a copy.

Temporary directories do not survive a restart. Keep all state in `S` or in git.

## 5. Second writer

- The second writer is optional. It works in a plain git worktree (`writer2_tree`, `writer2_branch`) with its own database `HARNESS_IMPLEMENTOR2_DB`.
- Its terminal is in `S/roles-writer2.json`, never in `S/roles.json`: the managed tool refuses a sixth terminal.
- Render with `--writer2`, never with `--route`. The result is `S/dispatch/NAME.result.md`.
- Two open tickets must not name the same file. Merge the branches one at a time. Each writer runs `git merge --ff-only` from the coordinator branch before the next ticket.

## 6. Traps

- **Idle agents.** An agent can end its turn without a result file, or wait at a question. Run `watchdog.sh` in the background: it ends after one hour, and then you examine every agent. Then start it again.
- **A quiet screen is not a stall.** A long test run changes nothing on the screen. Look at the run log.
- **Usage limit.** An agent at its limit can look busy. `agents.py status` shows the limit.
- **Login.** An expired login stops an agent without a message. The preflight tests the time that is left.
- **Ticket text.** Write ticket bodies to a file. Do not use a shell heredoc without quotes: the shell runs the text in backticks.
- **zsh** reads `$VAR:text` as a modifier. Write `${VAR}:text`.
- **`uv`.** Agents do not run `uv` with `--active` and do not use the `.venv` of the control checkout.
- **Slash commands.** Type them with `keys`, one character at a time. `send` puts the text into tags.
- **A correction that names one file only** gives more rounds of the same fault. Name the whole class and each layer.
- **Agent sessions grow.** Start an agent again after a large ticket. Decisions are in files, so nothing is lost.
- **The approval list of the guard** is in the git directory. Do not change it while a recorded check runs: the record becomes invalid.
