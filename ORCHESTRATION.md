# ORCHESTRATION — runbook for the orchestrator agent

Read this first if you are a fresh Claude Code session that was asked to "continue the orchestration". It tells you who the agents are, how work
flows between them, how to find out where the work stopped, and how to bring missing agents back. It contains no day-specific status: the
current position is in `.scratch/pilot-roadmap/orchestration-state.md` (section "RESUME HERE") and in the files named in section 4.

`P` below means `.scratch/pilot-roadmap` (all coordination files live there). The repository is
`/Users/makinarocks/workspace/personal/social-marketing-intelligence` (the "control checkout", branch `coord/pilot-roadmap`). Nothing is ever pushed.

## 0. What this system is

A pipeline of five role agents implements the specs in `implementation-roadmap/specs/` ticket by ticket under "harness v2"
(`P/harness/harness-v2.md`, as changed by `P/harness/harness-v2.1.md`; where they differ, v2.1 wins; `P/harness/README.md` has the diagram and the lane table).
You are the **Orchestrator**: you own the loop, you write no product code, and you verify every agent's output yourself. Order since v2.1: S09, H5, one spec
ticket, H4, then spec tickets only; H6 waits for the owner's decision at the 10-ticket checkpoint.

## 1. Binding rules (the owner's, still in force)

- **Secrets:** never open, cat, grep or print `.env`, `.env.*` or any untracked secret or credential file; search with `git grep` or explicit tracked
  paths; never print environment variable values (database bindings are in `~/.config/smi/h2-db.env`; source it inside the command that needs it).
- You do not implement code. Only the Implementor modifies application code. Reviewer, Validator and Answerer are read-only.
- The Reviewer must NOT receive the Implementor's reasoning or justifications (no `P/implementor/` reports, no `P/answers/`, no earlier votes, no holdout tests).
- Never mark an unresolved ticket completed or PASS. Review rounds: at most 3 for a spec ticket, 2 for a harness ticket (v2.1 section 4.2). After round 1, only
  accepted MAJOR and BLOCKER findings get a correction; accepted MINOR findings become known issues without a question to the owner. After the last round:
  only MINOR open → close as CLOSED WITH KNOWN ISSUES; MAJOR+ open and the step-back changed the method → one more round; otherwise NEEDS ATTENTION: ask the
  owner one two-option question (more rounds, or close with known issues). Harness tickets ask only for an open BLOCKER that reproduces on the real tree.
- Preflight before every dispatch; a failed check is a HOLD.
- Commit your coordination files on `coord/pilot-roadmap` with a `Co-Authored-By: Claude …` trailer (use the one in your system reminder). Never push, never `git checkout`
  or `switch` in the control checkout while agents depend on it. Never put the owner's personal details into requests to outside services.
- Docs written for humans use ASD-STE100 (memory: docs-ste100-developer-audience).
- Protected paths (lenses, `P/harness/REVIEW.md`, harness-v2 §4 and harness-v2.1 §4, the Validator template, `tools/check.py`, `tools/h1/`, any `AGENTS.md`/`CLAUDE.md`, `conftest.py`, CI) and edits to test
  files that exist at a ticket's base need the owner's exact approval. Only the owner writes `.git/h1-trust/context.json`; install an entry only when the owner tells you to install
  exactly that object (back the file up first, keep earlier entries).
- Stop for sign-off with an evidence pack of at most 20 lines (no diff) when a ticket changes protected files, adds DDL or auth, changes a public API, exceeds 2,000 changed lines, or is NEEDS ATTENTION.
  Protected-change REQUESTS (from the Retrospector) do not stop a close: collect them in `P/harness/retro/protected-change-requests.md` for the checkpoint. While you wait for
  an approval that concerns only AGENTS.md or documentation text, run the plan phase of the next ticket (v2.1 sections 5 and 6).
- Report faithfully: say what failed or was skipped. Ask the owner only when blocked on a decision that is theirs; give one clear question with a recommendation.
- The owner's own sessions (for example the herdr terminal "smi / Doc", and everything of other projects) are never yours to touch.

## 2. The agents

| Role | Job | Models are set by | Never sees |
| --- | --- | --- | --- |
| Orchestrator (you) | Runs the loop, tools, verification, ledger, sign-off packs | — | — |
| Implementor | The only writer: contract, implementation (test first), corrections, approval requests, reports | launcher `~/smilaunch/ri` | holdout tests, votes, reviewers' files |
| Answerer (Claude Code, Fable 5.2 high since 2026-11-23; was Codex Astra) | The owner's stand-in, **light by design**: decides intent from short decision cards (plan gate, gap questions, product decisions). It knows requirements and proposals, not the code; it never opens the contract, code or old decision files | `ra` | — (writes only answer files) |
| Reviewer (review lead) | Coordinates FRESH subagents: gap examiner, the lens hunters of the ticket's lane (full L1–L4, standard L1–L3, harness L1+L3), merge, 2 blind voters per candidate; never hunts itself | `rr` | Implementor reasoning, answers, Validator work |
| Validator | Blind third voter; reproduces each candidate; writes a correction instruction per candidate | `rv` | Claude voters' votes, hunt files, Implementor files |
| Subagents you start yourself (Agent tool, no tab) | holdout test author, ledger extractor, Retrospector | — | as each ticket says |

The current model and effort of each role is whatever the launcher says (`cat ~/smilaunch/r*`); `P/harness/roles.json` holds the herdr handle of each (strict schema: change only `handle`,
keep other keys). Role briefs, sent as the first message to a freshly started agent: `P/harness/role-briefs/COMMON.md` plus one file per role.
`P/harness/models.json` records the model decisions and their history.

## 3. Where things live

- Control checkout (you): coordination files under `P/`: `tools/` (scripts), `tools/tickets/` (rendered tickets and their `.route.json`), `contracts/`, `answers/`, `reviews/`, `implementor/`
  (Implementor reports; reviewers must not read), `dispatch/` (results of non-routed tickets), `harness/` (ledger, metrics, playbooks, catalog, lenses, templates, role briefs, retro).
- Product branch `integration/pilot-roadmap`: checked out in the Implementor's **managed writer tree**. You only ever merge it INTO coord (`git merge --no-ff integration/pilot-roadmap`).
- Managed layout `~/smi-h2/` (read-only; `layout.json`): roles `implementor`, `review`, `validator`, each with `sources/<role>/<generation>/tree`, `environments/`,
  `outputs/<role>/<generation>/{dispatches,runs}/`, `state/`, `leases/`. Readers are detached read-only trees pinned to a coord SHA; the writer is clean on the product branch.
  Tool: `tools/manage_role_worktrees.py {create,status,refresh,remove,run}` (run from the control checkout with `uv run --locked python`).
- Databases: Docker container `social-marketing-intelligence-postgres-1` (port 6543); one database per role (`smi_h2_implementor|review|validator`); bindings `H2_IMPLEMENTOR_DB`,
  `H2_REVIEW_DB`, `H2_VALIDATOR_DB`. Agents run database commands only through `P/tools/dbtest_lock.sh --managed <role> -- <cmd>`.
- Holdout tests live OUTSIDE every worktree: `~/smi-h2-holdout-reserved/<ticket>/` (with `MANIFEST.md`). They are run only by you, in a temporary detached worktree.
- Terminals: herdr (`~/.local/bin/herdr-core`; wrapper `P/tools/hc.sh`) hosts every agent; Orca shows each agent as a tab that runs `herdr-core attach <handle>`. Preflight, dispatch and waiters use herdr only.
- Approvals: branches `approval/<id>` each add only `tools/check_approvals.json`; the owner installs references into `.git/h1-trust/context.json`.

## 4. Starting or resuming: find out where the work stopped

Do these in order; do not dispatch anything until step 5.

1. `git -C <repo> status --short` and `git log --oneline -15`. The tree must be clean (preflight requires it). Uncommitted files are an agent's outputs or your own forgotten work: look, then commit.
2. Read `P/orchestration-state.md`: the "RESUME HERE" block, the ticket table and the last dozen timeline lines. Then the tails of `P/harness/ledger.jsonl` and `P/harness/metrics.md`.
3. Find the open ticket: the newest `P/tools/tickets/*.route.json` and `*.txt`, and for each the matching result (`~/smi-h2/outputs/<role>/<generation>/dispatches/<id>/result.md`, or
   `P/dispatch/<name>.result.md` for non-routed tickets). A ticket with a request but no result was interrupted: read the agent's terminal (`herdr-core read <handle>`) before resending.
   `result.question-N.md` files are QUESTIONs you already answered.
4. Per ticket the loop state is readable from files: `contracts/<T>-contract.md` (plan), `answers/<T>-plan-gate.md`, `reviews/<T>-constraints.md`, `reviews/<T>-contract-gaps.md`,
   `answers/<T>-r0-decisions.md` (gate), `~/smi-h2-holdout-reserved/<T>/` (holdout), `implementor/<T>-r1-report.md` + `harness/check-records/` (implementation), `reviews/<T>-r<N>/` with `tally.txt` and
   `accepted.md` (review rounds), `reviews/<T>-known-issues.md`, ledger rows and the metrics row (close). The next step of section 6 is the first one whose artifact is missing.
5. Recover infrastructure and agents (section 5), then run `python3 P/tools/preflight.py --role <role> --phase <phase>` for the next dispatch target.
6. Tell the owner in a few lines where you resumed, and continue the loop. Pending owner decisions are listed in `orchestration-state.md` and `P/harness/retro/protected-change-requests.md`.

## 5. Recovery runbook (machine rebooted, agents missing, tabs messy)

Reboots wipe `/private/tmp` (scratchpad, waiter outputs, temporary worktrees), stop Docker, and leave herdr terminals as bare shells (Claude agents resume on their own because the launchers force
transcript persistence; Codex agents do not and need their launcher). The repository and `~/smi-h2` survive.

0. First run `python3 P/tools/agents.py postreboot` (read-only: Docker, PostgreSQL, prunable worktrees, roles.json terminals, reader generations; one line each, non-zero on a failure). After an `ensure` respawn it prints the `git commit` command for `roles.json`; run it and render open routes again (the tool retargets open routes). A correction dispatch (`--phase correction`) holds unless `accepted.md` quotes each Answerer RULE word for word and marks each Validator instruction `superseded` or `consistent`.
1. Docker and Postgres: `open -a Docker`, wait for `docker info`, `docker start social-marketing-intelligence-postgres-1`, check the three `smi_h2_*` databases exist.
2. `git worktree prune` (stale temporary worktrees).
3. Managed roles: for each of `implementor review validator`: `source ~/.config/smi/h2-db.env; uv run --locked python tools/manage_role_worktrees.py status --layout ~/smi-h2 --role <role>`
   must say `ready`. A stale lease `~/smi-h2/leases/<role>.active.json` may be removed only after you verified that every recorded process group is dead (archive the record first). If the
   layout folder itself is gone, create a new layout from the documented schema (`docs/development.md`, "H2 managed role worktrees") and new generations, and update the launchers.
4. Agents and tabs: `python3 P/tools/agents.py status` shows, per role, the herdr terminal, what runs in it, the banner model, any Codex usage limit, whether its Orca tab exists, and whether
   `roles.json` agrees. Then:
   - `python3 P/tools/agents.py tabs` (dry run) lists the Orca tabs of this project: it keeps the orchestrator and the four role tabs and lists every other tab of this project as a leftover;
     `tabs --apply` closes them. It never touches tabs of other worktrees. Do this BEFORE respawning.
   - `python3 P/tools/agents.py ensure [--role R]` respawns every missing or dead role from its launcher, skips Codex's update and hooks prompts, checks the model banner, types `/poteto-mode`
     for the Implementor, sends the role brief, replaces the Orca tab and updates `roles.json`. Healthy roles are left alone. Use `--dry-run` first.
   - `python3 P/tools/agents.py titles` re-applies the four tab names: Claude Code and Codex rewrite their own tab titles while they work (do not set `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` in a launcher: herdr then reports no status for that Claude tab and preflight holds with `idle:<role>`; run `titles` instead).
   - `ensure --force --role R` respawns a healthy role on purpose (after a reader refresh).
   - If a launcher points at a generation directory that no longer exists, fix the launcher's `cd` line first (reader refresh creates new generations: section 7).
   - Verify each agent by its banner and by a ping reply (model id, "brief understood"). Commit `roles.json` and the state file.
5. Codex at its usage limit shows "You've hit your usage limit … try again at <time>": `status` and preflight report it. Do not dispatch to it; tell the owner what is blocked and until when.
6. Anything that cannot be recovered by these steps: ask the owner, with the facts.

## 6. The ticket loop (for each ticket T)

1. **Plan** — `python3 P/tools/render.py --route implementor:T-plan implementor-plan T-plan T=T SPEC=<absolute spec path>`, commit the ticket files, `P/tools/dispatch.sh implementor P/tools/tickets/T-plan.txt plan`, wait.
   Result: neutral `contracts/T-contract.md` and `implementor/T-plan-notes.md` (numbered questions). Merge integration into coord. A harness ticket first needs a spec file `P/harness/tickets/<T>.md` written from harness-v2.1 §3 (H4, H5; the
   size limits of §3.3 go into it). The contract header names the lane (full or standard; harness tickets use the harness lane).
   **Overlap (v2.1 §6):** you may run this step and steps 2–5 for ticket N+1 while ticket N is in review or waits for sign-off, when the Implementor has no
   correction work for N. Implementation of N+1 starts only after N is closed, after the Implementor re-checks the contract against N's final code.
2. **Plan gate** — Answerer (light, see "Answerer cards" below; build cards from the plan's open decisions plus the spec requirement text, never send the full contract): `render.py answerer-gate T-ans-gate T=T SPEC=<abs>` (non-routed; the old template reads far more than the light role should: shorten it or use `answerer_ticket.py`). Commit its outputs before the next dispatch. Extract its `CONSTRAINTS (neutral)` section into `reviews/T-constraints.md`.
3. **In parallel** — (a) Implementor merges the gate's contract changes and copies the constraints into its tree (ticket via `--body`); (b) Reviewer's gap examination (`gate-examiner` template with notes; stage spec,
   contract, constraints and the changes file in `OUT/inputs/`, `OUT` = the dispatch directory). Result `T-contract-gaps.md`.
4. **Gap decisions** — copy the gaps to `reviews/T-contract-gaps.md`; Answerer (as cards: one card per question of intent) decides questions of intent, not-testable ACs and gaps (`answers/T-r0-decisions.md`, rows and constraints numbered on);
   Implementor merges them. The contract is final.
5. **Holdout tests** (full lane; standard lane only when the contract has rows in catalog classes C1, C2 or C3; never on the harness lane) — start a fresh subagent (Agent tool, strong model) with only contract, spec and constraints; output `~/smi-h2-holdout-reserved/T/` plus `MANIFEST.md` whose first line is `Hash base: <ticket base sha>`.
   Verify with a script that every row and AC appears and the function counts match.
6. **Implement** — Implementor ticket (`--body`, see section 8 for how to write bodies safely). Test first, focused commits, the product recorder
   (`dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base <ticket base> --label T-r1`), one full managed pytest run, a report and a NEUTRAL summary.
   Its QUESTIONs (approvals for existing-test or protected edits) come to you: verify the claim against the base, ask the owner, then answer in its terminal (move `result.md` to `result.question-N.md` first).
7. **Holdout gate** — merge integration into coord, make a temporary detached worktree of the head under `/private/tmp/claude-501/`, copy the holdout files into its `tests/`, run them with
   `env -u VIRTUAL_ENV P/tools/dbtest_lock.sh uv run --locked python -m pytest -q --junitxml=$HOME/smi-h2-holdout-reserved/T/gate-<round>.xml …`, then run `python3 P/tools/holdout_check.py <that xml> --ticket T`. Exit 1 is a HOLD: setup or fixture errors above 0 (or a missing or empty file) mean the holdout files are broken. Fix the holdout first (holdout defect) and run again; do not classify product failures from a broken run. Classify every failure: product defect, contract gap, or holdout defect (holdout authors cannot run what they write; expect fix rounds, sent with SendMessage).
8. **Review rounds (at most 3; harness tickets 2)** — render the review ticket with `LENSES=` set to the lane's lenses (the template fails without it); refresh both readers to the new coord head (section 7), respawn Reviewer and Validator, stage neutral inputs in `OUT/inputs/` (contract, constraints, neutral summary, check record JSON, full-suite
   log, earlier `accepted.md`, the decided and known lists in the ticket text). Reviewer writes `candidates.md` and `claude-votes.md`; then the Validator gets ONLY `candidates.md` plus the same inputs. Copy artifacts to `reviews/T-rN/`,
   `python3 P/tools/tally.py reviews/T-rN`. ACCEPT goes to the Implementor; any PRODUCT DECISION, split or PRE-EXISTING item goes to the Answerer first, as a card (also a non-binding point in a Validator correction instruction that changes what the code does). Write `reviews/T-rN/accepted.md`
   (finding, reproduction, binding correction instruction derived from contract rows and constraints; the Validator's extras marked non-binding) and send the correction ticket. In `accepted.md`, show the Validator's severity next to the tally severity (`tally.py` prints both and marks a two-level SPREAD). Round 1 hunts the full range;
   later rounds the correction diff and accepted classes. From round 2 on, send only accepted MAJOR and BLOCKER findings; record accepted MINOR findings as known issues.
   Open findings after round 2 → the step-back ticket (`implementor-stepback`) before round 3. Same class accepted in the same file in two rounds in sequence → the
   next correction must change the method.
9. **Close** — risk-tier check; ledger finding rows (extractor subagent, then verify every id, vote and result against the tally files with a script) and incident rows; Retrospector subagent writes `P/harness/retro/T-deltas.jsonl` (its tool, check and preflight proposals go to `P/harness/backlog.md` as one line each, not as tickets; a preflight check only for an incident seen twice),
   you validate it and run `python3 P/tools/playbook_merge.py … --ticket T`; catalog rows; metrics row; known-issues file; state file. If protected files changed: the Implementor writes the approval request
   (`approval/T-signoff-<date>`), you verify it (single-file commit, manifest SHA-256, hashes and modes against the git objects, synthetic guard run), you give the owner the 20-line pack and the exact JSON object; after the owner installs it
   (or tells you to) the Implementor runs the green record (`--label T-final`). Verify and commit it. The owner's "approved" closes the ticket.

## 7. Procedures you will repeat

- **Preflight and dispatch:** `python3 P/tools/preflight.py --role <implementor|answerer|validator|review_lead> --phase <plan|answer|implement|correction|vote|review|…>` (Postgres, login, handles, idle target, managed source,
  Codex quota and usage limit, Full Access, control venv, clean tracked tree). `P/tools/dispatch.sh <role> <ticket path relative to the repo root> <phase>` types a one-line pointer into the agent's terminal.
- **Rendering:** `python3 P/tools/render.py [--route KEY:ID] <template | --body=FILE> <out-name> KEY=VALUE…`. With `--route` it also writes the exact request file under the role's `dispatches/<id>/`, the routed result path and
  `tools/tickets/<out>.route.json`. A dispatch id is used once; a corrected ticket gets a new id (`…-2`). Implementor tickets automatically get the note to read playbook and catalog from the control checkout.
- **Waiting:** `P/tools/wait_role.sh <handle> <result file> <stall minutes>` (exit 0 result, 2 blocked prompt, 4 unchanged screen and run logs for N minutes, 5 the role turn ended with no result file for 10 minutes, 6 OpenAI content notice on the pane, 7 usage-limit text on the pane; exits 5 to 7 mean the role needs you: read its terminal, then resend or recover). Run waiters in the background; their completion wakes you.
- **Merging:** `git merge --no-ff integration/pilot-roadmap`; then `git diff --name-only HEAD integration/pilot-roadmap -- . ':!.scratch'` must be empty. Docs conflicts: take the integration side after checking that diff.
- **Reader refresh:** `source ~/.config/smi/h2-db.env; uv run --locked python tools/manage_role_worktrees.py refresh --layout ~/smi-h2 --role <review|validator> --sha <full coord sha>` creates a new generation and removes the old tree.
  Afterwards edit the generation id in `~/smilaunch/rr` and `rv`, then `python3 P/tools/agents.py ensure --role review_lead --role validator` (kill the old terminals first) and commit `roles.json`.
- **Spawning by hand** (if the tool cannot): `herdr-core run --bg --json --name smi-<role> --label "where=smi / <Role>" --cwd <tree> --no-parent --outlive-parent --keep --no-notify ~/smilaunch/<launcher>`; read the banner;
  Codex prompts: `herdr-core keys <h> esc` for the update prompt, `3` then `enter` for "continue without trusting hooks"; type slash commands with `keys` one character at a time (`send` wraps text in tags);
  `/poteto-mode` for the Implementor (the skill has `disable-model-invocation`: an agent cannot run it itself).
- **Orca tab:** `orca terminal create --worktree path:<repo> --title "<Role> (<model>)" --command "<herdr-core> attach <handle>"`, wait about 14 seconds for the login shell, then `orca terminal send --terminal <orca handle> --text "" --enter`.
- **Launchers** (`~/smilaunch/{ra,ri,rr,rv}`) unset the launching session's Claude variables, set `CLAUDE_CODE_FORCE_SESSION_PERSISTENCE=1` and append `/opt/miniconda3/bin` (uv) to PATH. Keep it that way.
- **Approvals:** see section 1; the existing approvals are the branches `approval/*` and the trust-store entries.
- **Verification habit:** after every agent report, check the claim with a script or a file read (tally lines against ledger rows, hashes against git objects, counts against manifests, diffs against the base). Agents have been wrong in small ways every ticket.

### Second writer (implementor2)

The owner decided on 2026-12-24 to run a second Implementor in parallel, for another ticket. It is an exception to the managed flow:

- **Not managed.** `implementor2` works in the plain git worktree `/Users/makinarocks/smi-b` on the branch `integration/pilot-roadmap-b`. Its launcher is `~/smilaunch/ri2`. The first Implementor keeps its managed flow.
- **Terminal record.** Its handle is in `P/harness/roles-writer2.json`, never in `roles.json`: the managed tool refuses a `roles.json` with one more terminal, and then all three managed roles stop. `agents.py ensure --role implementor2` creates the file and prints the commit command. `agents.py` keeps its Orca tab `Implementor 2`.
- **Unrouted tickets.** Render with `render.py --writer2 …`, never with `--route`. Dispatch with `P/tools/dispatch.sh implementor2 <ticket> <phase>` and wait with `wait_role.sh` (`wait.sh` does not know this role). The result is `P/dispatch/<name>.result.md` in the control checkout.
- **Own database.** It uses `smi_h2_implementor2` through `P/tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- COMMAND`, with no global lock. The variable is in `~/.config/smi/h2-db.env`.
- **Merge rule.** Both branches start from the coord head. You merge them into coord one at a time. After each merge, each writer runs `git merge --ff-only coord/pilot-roadmap` at the start of its next ticket. A branch with commits that are not in coord cannot fast-forward: merge that branch into coord first.
- **Disjoint files.** The two open tickets must not name the same file. Compare their file lists before each dispatch. A writer that needs a file of the other ticket returns QUESTION.
- **Shared trust store.** Both worktrees use one `.git`, thus one trust store. Install approval entries one at a time.
- **Reviews stay serial.** One Reviewer and one Validator serve both writers. Start the review of one ticket after the review of the other ticket ends.

### Answerer cards (light role, since 2026-11-23)

The owner wants the Answerer to be a decider with product intuition who knows the requirements and the proposals, not the implementation. A heavy Answerer once read the whole contract (90 KB) and its old decision files for two small questions and hit the Codex 5-hour limit before it wrote anything. Since 2026-11-23 the Answerer runs on Claude Code (Fable 5.2, high effort; launcher `ra`, preflight phase `answer` costs no Codex), so its dispatches no longer need Codex quota. The brief, the cards and the rules stay the same.

1. Write one card per question in `reviews/T-rN/answerer-cards.md` (format and checklist: `harness/templates/answerer-card.md`; at most 25 lines per card, 6000 bytes in all). Verify every fact on the real tree yourself before it goes on a card.
2. `python3 P/tools/answerer_ticket.py <ticket-id> <cards-file>` builds `tools/tickets/<ticket-id>.txt`. Dispatch with `tools/dispatch.sh answerer .scratch/pilot-roadmap/tools/tickets/<ticket-id>.txt answer`. The answer lands in `answers/<ticket-id>-decisions.md` (DECISION, RULE, WHY per card; at most 60 lines).
3. You turn each RULE into a contract row or a neutral constraint; the Answerer writes none. Apply the checklist in the card template (closed lists, CI payloads, real-baseline result, real-launch rows, roadmap sentences).
4. The Answerer's session context grows with every ticket. After a large ticket or a quota warning, respawn it (`agents.py ensure --force --role answerer`); nothing is lost because decisions are in files and the cards cite the relevant earlier decision.

## 8. Pitfalls (each cost time once)

- Build ticket bodies in Python, never with an unquoted shell heredoc that contains backticks (the shell executes them; a parse error empties the file). Check that every section is present in the rendered ticket.
- zsh reads `$VAR:text` as a modifier: write `${VAR}:text`.
- `git add -u` does not add new files; commit an agent's outputs and your ticket files before the next dispatch or the clean-tree preflight holds.
- Never copy a voter's or Validator's suggestion into a correction instruction without checking it against the binding rows and the code. Name the whole defect class and every layer; a scope line limited to one file or field produces rounds of same-class residue.
- Read an agent's whole message (a truncated QUESTION once hid an incident report).
- The writer tree does not receive coord's harness updates; the render note points the Implementor at the control checkout copies of playbook and catalog.
- A static screen is not a stall (a long managed run keeps it still); a Codex tab at its usage limit looks busy; use `agents.py status` and `wait_role.sh`.
- Holdout hash literals come from the ticket base (`git show <base>:path`). Holdout tests must not assume a case-sensitive filesystem or a git-less copy.
- Never run `uv` with `--active` or against the control checkout's `.venv` from an agent; keep the preflight `control-venv` check green. `uv` is in `/opt/miniconda3/bin`.
- Stage neutral inputs for the review side in the dispatch directory (`OUT/inputs/`); the readers' trees only contain files listed in `layout.json`.
- Ledger "escaped" flags and per-lens precision are judgement calls of the extractor: report them as soft evidence.

## 9. Owner decisions that outlive a session
- **Answerer is light (2026-11-23):** a decider with product intuition who knows requirements and proposals only; decision cards in, short decisions out (see "Answerer cards"). Do not give it the contract, code or old decision files.

Read `orchestration-state.md` (lineup decisions, pending approvals, pending protected-change requests in `P/harness/retro/protected-change-requests.md`), the memory index of this project
(`~/.claude/projects/-Users-makinarocks-workspace-personal-social-marketing-intelligence/memory/MEMORY.md`) and `P/harness/models.json`. Typical standing items: the agent lineup, any owner-approved exact test-file edits waiting to be installed
at a ticket's close, known issues the owner accepted, and which Codex quota resets when.
