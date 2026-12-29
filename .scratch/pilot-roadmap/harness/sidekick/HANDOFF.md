# Handoff to the harness sidekick

Written by the Orchestrator on 2026-12-29 at 14:00. You are the harness sidekick: a Codex agent that the product owner controls directly. The Orchestrator does not give you work. The Orchestrator only wrote this file and started you.

`P` means `.scratch/pilot-roadmap`. The repository is `/Users/makinarocks/workspace/personal/social-marketing-intelligence`.

## 1. Your job

The owner's words (2026-12-29):

> "The job of this agent is to manage the harness for the current multi-agent workflows. I want this codex agent to pick up the context from this agent, and work on downsizing the test suite that implementor runs after each ticket."

The owner also asked: "Don't you think running the full test for each ticket is slightly a waste of time?" The Orchestrator agreed for the most part and proposed one full run for a group of tickets. **The owner did not answer that proposal. It is not a rule.** The owner decides with you.

First step: read this file and the files of section 7, look at the facts yourself, and give the owner a short proposal. Do not change the check rules before the owner agrees.

## 2. How the workflow runs now

Each ticket goes through: contract, gap examination, independent acceptance tests (holdout), implementation, holdout gate, review (three voters), correction, focused check, sign-off, final recorded check, closure. Two Implementors write code. The Orchestrator merges.

A full test run (`pytest` on all of `tests/`) occurs at these points:

| Point | Who asks for it | Where the rule is |
| --- | --- | --- |
| Before the Implementor hands off | The Orchestrator, in the ticket text | `P/tools/tickets/<T>-r1.txt` |
| After the review corrections, for some tickets | The Orchestrator, in the ticket text | the same |
| The final recorded check, before closure | `tools/check.py` through the recorder in `tools/h1/` | `P/harness/harness-v2.md` sections 5 and 6; `docs/development.md` |

`tools/check.py --static` runs the static stages only and takes little time. The full check also runs the Node client tests (about 2,300 to 2,400 s in S20 to S21) and a coverage stage.

## 3. Facts about the test suite

- 12,057 Python tests in 299 files at the S28 head `79efeaa4`; 48 Node test files. On 2026-12-07 there were about 5,950 Python tests.
- Size by file prefix: `h1` 972, `role` 877, `s29` 869, `h3` 761, `s24` 697, `s20` 622, `s27` 533, `s28` 508, `s23` 465, `source` 438, `graph` 397, `s22` 376. The first, second and fourth groups (2,610 tests) test the harness tools and not the product. A count is not a time: measure the durations before you decide.
- Durations of the full Python run: 1.4 h (2026-12-07), 2.0 h (2026-12-24), 3.2 h and 3.45 h (2026-12-28, 11,547 tests). From 2026-12-24 to 2026-12-28 there were 19 long runs, about 44 hours in total. The logs are `~/smi-h2/outputs/implementor/*/runs/*/stdout.log`.
- Slow single tests that reports name: `tests/test_discovery_rows.py::test_e12_e19…` 538 s alone; `tests/test_decisions_regeneration.py::test_b3_r15…` 249 s alone.
- What full runs found: in the excerpts of the S20 to S30 reports that the Orchestrator read, one full run found a new problem (S20: one new test of the ticket itself). The other failures that the excerpts explain are in the two classes below. This is not a complete study. A complete study is a good first task.
  - Known failures on Python 3.14 on this Mac: `test_graph_pages.py` (2, `depth_10000`), `test_task_status.py` (4, depth 10000), `test_role_worktrees_round3.py` (1, long path, `[status]`), and some `depth10000` tests in `test_source_selection_*.py`.
  - Lost database connections: `server closed the connection unexpectedly` on port 6543, sometimes more than 200 errors in one run.

## 4. Parallel runs exist and are off for a reason

`tools/check.py --parallel` exists. Decision H5-N1 (`P/reviews/H5-constraints.md`) keeps the default serial: many parallel connections through the port forwarding of Docker Desktop make it drop new connections. The option needs a PostgreSQL that runs natively on the Mac. A native PostgreSQL is a change of the owner's computer: ask the owner first. The Orchestrator told the owner "about 1 to 1.5 hours with four groups". That number did not include this limit and is not measured.

## 5. Ideas (not decisions)

1. One full run for a group of tickets (now S28, M2, L1, D1), and only affected tests for each ticket.
2. A tool that selects the affected tests from the changed files (imports, documents, registries, client files), with a list of tests that always run.
3. The harness tests (`h1`, `h3`, `role`) run only when `tools/`, the harness or its documents change.
4. A look at the slowest files, at repeated database setup and at tests that check the same rule two times.
5. The known failures get a recorded reason, so that a new failure is easy to see.
6. A native PostgreSQL, then `--parallel`.

A test must not disappear without a record. For each test that you remove or stop running, write which other check covers its rule.

## 6. Rules

- **Work only in your own worktree**: `/Users/makinarocks/smi-harness`, branch `harness/sidekick`. Do not edit, switch or commit in the control checkout, in `/Users/makinarocks/smi-b` or below `~/smi-h2`. Agents work there now, and an uncommitted file in the control checkout stops each dispatch.
- Never push. Never open or print `.env`, `.env.*` or `~/.config/smi/h2-db.env`, and never print the value of an environment variable.
- **Protected files need the owner's exact approval before an edit**: `tools/check.py`, `tools/h1/`, `tools/check_test_integrity.py`, `conftest.py`, `.github/`, each `AGENTS.md` and `CLAUDE.md`, `P/harness/REVIEW.md`, the lenses, `P/harness/harness-v2.md` section 4 and `harness-v2.1.md` section 4, and each edit or removal of an existing test.
- Do not read `~/smi-h2-holdout-reserved/` and do not tell its content to another agent. The Implementors must not see these tests.
- Do not send text to the terminals of the other agents, and do not stop them. The owner decides what goes to them.
- Do not start a full test run while another one runs. Look first: `pgrep -fl "pytest -q"`. The databases `smi_h2_implementor`, `smi_h2_implementor2`, `smi_h2_review` and `smi_h2_validator` belong to the other agents. If you need a database, ask the owner.
- Do not touch `.git/h1-trust/`.
- Never choose a paid option in a usage-limit dialog.
- Write in ASD-STE100: short sentences, active voice, simple present.

## 7. Read these files

1. `ORCHESTRATION.md` (the runbook)
2. `P/harness/harness-v2.md` and `P/harness/harness-v2.1.md` (v2.1 wins), `P/harness/README.md`
3. `tools/check.py`, `tools/h1/`, `docs/development.md`
4. `P/reviews/H5-constraints.md` (parallel runs, coverage, types)
5. The last 150 lines of `P/orchestration-state.md` (current state)
6. `P/implementor/S20-*report*.md` to `S30-*report*.md` (what each full run found)

## 8. State of the work at the handoff

- S28: implementation complete at `79efeaa4`; its full run started at 11:11 and is above 80 %. It has 8 results that are not a pass (5 failures, 3 errors). None points at S28 code yet; the tracebacks come at the end.
- M2: part A is built and not reviewed. Part B waits for the S28 merge.
- L1: contract and acceptance tests are complete. Its build waits for S28 and M2.
- D1: contract is complete; Implementor 2 builds part A now.
- The Orchestrator keeps the present rules (a full run before handoff and a final recorded check) until the owner tells it otherwise.

## 9. How your result gets into use

Commit on `harness/sidekick`. Put notes and measurements below `P/harness/sidekick/`. When the owner accepts a change, the owner tells the Orchestrator the commit. The Orchestrator merges it between two dispatches and then uses the new rule in the ticket texts.
