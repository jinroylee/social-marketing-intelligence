# ORCHESTRATION — handoff for the orchestrator agent

Written 2026-11-23 for whoever runs the pilot-roadmap loop next (a new Claude Code session in the "Orchestrator" tab, `t1c`). It
explains who the agents are, how work flows between them, which tools to run, which rules are binding and what is open now.
It does not replace the sources of truth:

| File | What it holds |
| --- | --- |
| `harness/harness-v2.md` | The authority: ticket loop, review vote rules, risk tiers, metrics. Overrides any older prompt. |
| `harness/README.md` | Role tasks and the loop as a diagram. |
| `orchestration-state.md` | Ticket table, agents table, timeline. You edit it; agents never do. |
| `harness/ledger.jsonl`, `harness/metrics.md` | Findings, incidents, one metrics row per ticket. |
| `harness/role-briefs/` | The text you send to each agent as its first message after a spawn. |
| `reviews/<T>-known-issues.md` | Open known issues per ticket (the owner accepted them). |

Everything is under `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/` (called `P/` below;
`R/` is the repository root). Nothing is ever pushed.

## 1. Binding rules (the owner's words, still in force)

- Secrets rule: never open, cat, grep or otherwise print `.env`, `.env.*` or any other untracked secret or credential file; search with
  `git grep` or explicit tracked paths; never print environment variable values (database bindings live in `~/.config/smi/h2-db.env`).
- You do not implement code. Only the Implementor modifies application code. Reviewer, Validator and Answerer are read-only.
- The Reviewer must NOT receive the Implementor's reasoning, justifications or design discussions (no `implementor/` reports, no
  `answers/`, no earlier votes).
- Never mark an unresolved ticket as completed. Do not close a ticket that has open accepted findings without the owner's answer.
  After round 5 with accepted findings open the ticket is NEEDS ATTENTION: one two-option question to the owner (more rounds, or close
  with known issues).
- Run the preflight before every dispatch; a failed check means HOLD.
- Orchestrator commits end with a `Co-Authored-By: Claude …` trailer (use the one in the current system reminder). Never push.
- Never put the owner's personal details (name, email, project names) into requests to outside services.
- Docs for humans use ASD-STE100 (memory: docs-ste100-developer-audience).
- Protected changes (agent configuration, `tools/check.py`, `tools/h1/`, `AGENTS.md`/`CLAUDE.md`, `conftest.py`, CI) and edits to test
  files that exist at a ticket's base need the owner's exact approval. Only the owner writes `.git/h1-trust/context.json`; you install an
  entry only when the owner explicitly tells you to install exactly that object (they did for S19: "I approve" after the pack offered it;
  back the file up first). Never create or read the real holdout content from the review side.
- Stop for sign-off with an evidence pack of at most 20 lines (no diff) when a ticket changes protected files, adds DDL/auth, touches a
  public API, has a product diff over 2,000 lines or is NEEDS ATTENTION.
- Report faithfully. Verify every agent report yourself with scripts and file reads; agents have been wrong in small ways every ticket.

## 2. The agents (as of 2026-11-23)

| Role | Model and effort | Handle | Launcher | cwd | Orca tab |
| --- | --- | --- | --- | --- | --- |
| Orchestrator (you) | Claude | `t1c` | — | repo root | "Implementation orchestrator for roadmap" |
| Implementor — the only writer | Claude Opus 5.5 high, `/poteto-mode` | `t2v` | `~/smilaunch/ri` | managed writer tree `~/smi-h2/sources/implementor/<gen>/tree` on `integration/pilot-roadmap` | "Implementor (opus)" |
| Answerer — owner's proxy | Codex GPT-6-Astra high, Full Access | `t2t` | `~/smilaunch/ra` | repo root | "Answerer (astra)" |
| Reviewer — review lead | Codex GPT-6.1-Sol high, Full Access | `t2r` | `~/smilaunch/rr` | managed review reader tree | "Reviewer (sol)" |
| Validator — blind third vote | Claude Opus 5.5 high | `t2s` | `~/smilaunch/rv` | managed validator reader tree | "Validator (opus)" |

Handles live in `harness/roles.json` (strict schema: do not add keys; the H2 tool reads it). `t1t` ("Doc") and `t1b` are the owner's own
sessions: never touch them. Backups of the all-Claude launchers are `~/smilaunch/*.claude-backup`.

What each role does (full text in `harness/role-briefs/*.md`, plus `COMMON.md` for everyone):

- **Implementor**: writes the contract (neutral) and plan notes (reasoning and numbered questions), implements test-first, runs the
  product recorder, writes a report and a NEUTRAL summary, corrects accepted findings (failing test commit, then fix commit), writes
  approval requests on `approval/<id>` branches when asked. Returns QUESTION when it needs an approval (existing test edits, protected
  files) or SPEC CONFLICT when the spec, contract and tests cannot all hold.
- **Answerer**: decides intent only: plan gate (verdict, contract changes, decisions, neutral CONSTRAINTS separate from Rationale),
  gap decisions, PRODUCT DECISION / split / PRE-EXISTING items, confirmations during implementation. ESCALATE only when a spec
  requirement must change. Fresh sessions must re-read their lessons (`harness/playbook/answerer.jsonl`).
- **Reviewer**: coordinates FRESH subagents (never hunts or votes itself): gap examiner at the plan gate; per round 4 lens hunters
  (L1 spec intent, L2 hostile input, L3 composition/regression, L4 contracts/drift), a merge into `candidates.md` (baseline check for
  PRE-EXISTING, decided items dropped), then 2 blind voters per candidate. Subagents silent for 15 minutes are replaced. As a Codex
  session its ability to start independent fresh subagents is UNTESTED (see section 9).
- **Validator**: votes on every candidate blind (own reproduction), writes a CORRECTION INSTRUCTION per candidate derived from the
  binding rows and constraints (suggestions beyond them are marked non-binding; every symbol it names is checked against the code).
- Subagents that YOU start (Agent tool, no tab): holdout test author (fresh, from the contract only), ledger extractors, the
  Retrospector. They write only to the files you name.

## 3. Places and infrastructure

- Branches: `coord/pilot-roadmap` is the control checkout (you work here; all scratch, tickets, ledger live here). `integration/pilot-roadmap`
  is the product branch, checked out in the managed writer tree. Merges only run integration into coord (`git merge --no-ff`).
  Approval branches: `approval/H1-signoff-2026-11-17`, `H2-signoff-2026-11-18`, `H2-tests-2026-11-18`, `H2-tests-A5-2026-11-18`,
  `S19-signoff-2026-11-20` (each adds only `tools/check_approvals.json`).
- Managed layout `~/smi-h2` (read-only dir; `layout.json`; roles `implementor`, `review`, `validator`; each with `sources/<role>/<gen>/tree`,
  `environments/`, `outputs/<role>/<gen>/{dispatches,runs}/`, `state/`, `leases/`). Database bindings `H2_IMPLEMENTOR_DB`, `H2_REVIEW_DB`,
  `H2_VALIDATOR_DB` (databases `smi_h2_implementor|review|validator` in the Docker Postgres container
  `social-marketing-intelligence-postgres-1`, port 6543). The old layout is in the Trash and unusable; a fresh one was created 2026-11-19.
  Never open the env file; always `source ~/.config/smi/h2-db.env` in the same command as the tool call that needs it.
- Holdout tests live OUTSIDE every worktree in `~/smi-h2-holdout-reserved/<ticket>/` (S19, H3). The Implementor and the review side never see them.
- Terminal transport is herdr (`~/.local/bin/herdr-core`, also `P/tools/hc.sh`); each agent terminal is also shown in Orca by a tab
  that runs `herdr-core attach <handle>`. Preflight, dispatch and waiters only use herdr.
- Docker Postgres must be running (`open -a Docker`; `docker start social-marketing-intelligence-postgres-1`).

## 4. The ticket loop (what you actually do)

Phase 3 pairs one spec ticket with one harness ticket (H3 to H6). Tickets: spec tickets in `implementation-roadmap/specs/`, harness
tickets in `P/harness/tickets/`. For every ticket T:

1. **Plan.** `render.py --route implementor:T-plan implementor-plan T-plan T=T SPEC=<abs path>`; preflight; dispatch; wait. Result: neutral
   `contracts/T-contract.md` and `implementor/T-plan-notes.md` (questions). Merge integration into coord.
2. **Plan gate.** Answerer: `render.py answerer-gate T-ans-gate T=T SPEC=<abs>`; dispatch (legacy route, result in `P/dispatch/`). Commit its
   outputs (`answers/T-plan-gate.md`, result file) BEFORE the next dispatch, or the clean-tree preflight holds.
   Extract the `## CONSTRAINTS (neutral)` section into `reviews/T-constraints.md` and the `## Contract changes` section for the examiner.
3. **In parallel:** (a) Implementor merge ticket (apply the gate's contract changes and copy the constraints into its tree), and (b) the
   Reviewer's gap examination (`gate-examiner` template with `--body`; stage spec, contract, constraints and the changes file in
   `OUT/inputs/`, where `OUT` is the dispatch directory). The examiner writes `T-contract-gaps.md`.
4. **Gap decisions.** Copy the gaps to `reviews/T-contract-gaps.md`; Answerer decides all questions of intent, not-testable ACs and gaps
   (`answers/T-r0-decisions.md`, new rows and constraints numbered on). Implementor merges them (second merge ticket). Contract is final.
5. **Holdout tests.** Start a fresh Opus subagent (Agent tool) with: the contract, spec and constraints only; no `implementor/`, `answers/`,
   `reviews/` except constraints; output to `~/smi-h2-holdout-reserved/T/` with `MANIFEST.md` (first line `Hash base: <ticket base sha>`).
   Verify the manifest covers every row and AC and that function counts match.
6. **Implement.** Implementor ticket with `--body` (see section 6 for the ticket-writing pitfalls). It commits test-first, fills any
   contract appendix, runs `check_record.py` through the managed wrapper and one full managed pytest run, writes report and neutral summary.
   QUESTIONs about approvals come to you: bring them to the owner (one clear question, a recommendation).
7. **Holdout gate.** Merge integration into coord; make a temporary detached worktree of the head under `/private/tmp/claude-501/`, copy the
   holdout files into its `tests/`, run `env -u VIRTUAL_ENV P/tools/dbtest_lock.sh uv run --locked python -m pytest -q …` (legacy global lock,
   default database; no agent runs DB tests then). Classify each failure: product defect, contract gap, or holdout defect (holdout authors
   write tests they cannot run; expect one to three fix rounds, send fixes to the author with SendMessage). Remove the worktree after.
8. **Review rounds (max 5).** Refresh both reader trees to the new coord head (section 5), respawn Reviewer and Validator, stage neutral inputs in
   `OUT/inputs/` (contract, constraints, neutral summary, check record JSON, full-suite log, earlier accepted.md files, the known/decided lists in
   the ticket text). Reviewer runs hunters, merge, voters, writes `candidates.md` and `claude-votes.md`. Then the Validator gets ONLY
   `candidates.md` plus the same inputs. Copy all artifacts into `reviews/T-rN/`, run `python3 P/tools/tally.py reviews/T-rN`.
   ACCEPT (2 or 3 REAL with one own-repro) goes to the Implementor; any PRODUCT DECISION vote, split or PRE-EXISTING item goes to the
   Answerer first. Write `reviews/T-rN/accepted.md` (finding, reproduction, binding correction instruction derived from the contract rows and
   constraints), then a correction ticket. Round 1 hunts the full range, rounds 2 to 5 the correction diff and accepted classes.
9. **Close.** Risk-tier check. Ledger finding rows (an extractor subagent, then YOU verify every id, vote and result against the tally files
   with a script) and incident rows; Retrospector subagent (writes `harness/retro/T-deltas.jsonl`); validate its lines, then
   `python3 P/tools/playbook_merge.py … --ticket T`; catalog rows; metrics row; known issues file; orchestration-state update. If a protected
   file changed: Implementor writes the approval request (`approval/T-signoff-<date>`), you verify it, you give the owner a 20-line pack
   and the exact JSON to install; after the approval is installed the Implementor runs the green record (`--label T-final`); verify and
   commit it. The owner's "approved" closes the ticket; never close before.

Model and effort of the agents do not change the loop. A review round typically takes 15 to 30 minutes; a full suite 35 to 50.

## 5. Procedures you will repeat

**Preflight and dispatch.** `python3 P/tools/preflight.py --role <implementor|answerer|validator|review_lead> --phase <plan|answer|implement|correction|vote|review|gate|…>`
checks Postgres, Claude login, handles, idle target, the managed source, the Codex quota and usage limit, Full Access on Codex tabs, the
control `.venv`, and a clean tracked tree. `P/tools/dispatch.sh <role> <ticket path relative to R> <phase>` runs it, then types a one-line
pointer into the agent's terminal. Commit ticket files first (untracked files hold the preflight).

**Tickets.** `python3 P/tools/render.py [--route KEY:ID] <template | --body=FILE> <out-name> KEY=VALUE…` writes `P/tools/tickets/<out>.txt`
(and with `--route` the exact `request.txt` in `~/smi-h2/outputs/<role>/<gen>/dispatches/<id>/`, plus `<out>.route.json`; the routed result
must carry the identity lines `role:`, `generation:`, `dispatch_id:`). Implementor routes also append the note to read lessons and the catalog from
the control checkout (the writer tree's copies are older). A dispatch id can be used once; use `-2` for a corrected ticket.

**Waiting.** `P/tools/wait_role.sh <handle> <result file> <stall minutes>` exits 0 on a result, 2 on a blocked prompt, 4 when the screen and every
managed run log have been unchanged for N minutes. After a QUESTION, move `result.md` aside (`result.question-N.md`), answer in the terminal
with `herdr-core send`, and wait again. Run waiters with `run_in_background`; their completion notice wakes you.

**Merging integration into coord.** `git merge --no-ff integration/pilot-roadmap`; afterwards `git diff --name-only HEAD integration/pilot-roadmap -- . ':!.scratch'`
must be empty. Docs conflicts: resolve to the integration side (coord has no docs changes of its own beyond the base sync).

**Refreshing readers.** `source ~/.config/smi/h2-db.env; uv run --locked python tools/manage_role_worktrees.py refresh --layout ~/smi-h2 --role <review|validator> --sha <full coord sha>`
creates a new generation and removes the old tree, so afterwards: update `~/smilaunch/rr` and `rv` (generation id in the `cd` line), kill the two terminals,
respawn, replace the Orca tabs, update `roles.json` and the state table. Commit.

**Spawning an agent.** `herdr-core run --bg --json --name smi-<role> --label "where=smi / <Role>" --cwd <tree> --no-parent --outlive-parent --keep --no-notify ~/smilaunch/<r*>`;
read the banner for model and effort; skip Codex's update prompt with `esc` and answer its hooks prompt with `3` then `enter` (continue without trusting);
type slash commands with `herdr-core keys <handle> <char>…` one character at a time (`send` wraps text in tags); for the Implementor type
`/poteto-mode` and press enter (the skill has `disable-model-invocation`, so an agent cannot run it itself). Then send COMMON plus the role brief with
`herdr-core send` and ask for a one-line identification. Show it in Orca: `orca terminal create --worktree path:<R> --title "<Role> (<model>)" --command "…/herdr-core attach <handle>"`,
wait about 12 seconds for the login shell, then `orca terminal send --terminal <orca handle> --text "" --enter`. Close the old tab first (`orca terminal close`).
The launchers unset the launching session's Claude variables and set `CLAUDE_CODE_FORCE_SESSION_PERSISTENCE=1`; keep it that way, otherwise transcripts are not saved.

**Reboots (they happened three times).** After a reboot: `open -a Docker`, `docker start social-marketing-intelligence-postgres-1`, check the three `smi_h2_*`
databases, `git worktree prune`, check `manage_role_worktrees.py status` for every role, check for stale `~/smi-h2/leases/<role>.active.json` (remove only after
verifying every recorded process group is dead and archiving the record), look at each role terminal (Claude agents resume by themselves; Codex terminals come
back as bare shells and need their launcher). `/private/tmp` is wiped (scratchpad, waiter output, temporary worktrees): keep nothing important there;
ticket bodies are written under the session scratchpad and are only drafts (the rendered tickets are committed).

**Approvals.** Existing-test edits and protected paths: the Implementor stops with QUESTION and the exact change; you verify it against the base, ask the owner,
and later put the exact manifest in the sign-off pack. The owner has approved so far: H1 sign-off, H2 sign-off, H2 test approvals (installed under delegation),
S19 sign-off. For H3 the owner approved two exact helper lines (`tests/client/http-integration.mjs` and `tests/client/task-coverage.mjs` each gain `'registry'` in one list);
the manifest still has to be built and installed at the H3 close.

## 6. Pitfalls that cost time (do not repeat)

- Never build a ticket body with an unquoted shell heredoc that contains backticks: the shell executes them and a parse error empties the whole file
  (the first H3 implement ticket reached the Implementor empty). Build bodies in Python and check that every section is present in the rendered ticket.
- zsh reads `$VAR:text` as a modifier: write `${VAR}:text`.
- `git add -u` does not add new files; commit the Answerer's outputs and ticket files before dispatching.
- Check every voter or Validator suggestion against the binding rows and the code before it goes into a correction instruction (the A8 PATH/CONDA mistake, the R33 export that did not exist).
- Read an agent's whole message, including the end (a truncated QUESTION once hid an incident report).
- The Implementor's worktree does not receive coord's harness updates; the render note sends it to the control checkout copies of the playbook and catalog.
- `uv` is not on the agents' PATH by default (`/opt/miniconda3/bin`); launchers append it, tickets say how to prefix the wrapper.
- Holdout hash literals must come from the ticket base commit (`git show <base>:path`), not from a moving branch.
- Scope in ticket texts matters: an instruction that limits a fix to one file or one field produced three rounds of same-class residue in S19. Name the whole class and every layer.
- A static screen does not mean a stall (a long managed run keeps the screen still); use `wait_role.sh`, which counts run-log growth.
- A Codex tab at its usage limit looks busy; preflight now says `codex-usage-limit … clears <time>`.
- Never run `uv` with `--active` or against the control checkout's `.venv` from an agent; keep `preflight`'s `control-venv` check green.

## 7. Where each ticket stands (2026-11-23)

| Ticket | Status |
| --- | --- |
| H1 test-integrity guard | closed 2026-11-17; known issues `reviews/H1-known-issues.md` |
| H2 managed role worktrees | closed 2026-11-20; known issues `reviews/H2-known-issues.md`; R142 docs sentences still unwritten |
| S19 monitoring depth and timing | closed 2026-11-20; green record `ce91372`; known issues `reviews/S19-known-issues.md` |
| H3 docs freshness and registries | contract final (17 ACs, 149 rows, 44 constraints); implemented at `526e1f8` (code head `49ce4fa`); checks records exit 1 (17 PROTECTED_CHANGE, 2 TEST_CHANGE, all expected); holdout gate 832 of 835 passed, remaining: agreement tests (harness selection fix by the author, not rerun yet because of the reboot) and one real gap (see below); review rounds NOT started |
| H4 to H6, S20 onward | queued (Phase 3 pairing: after each spec ticket one harness ticket) |

H3 open items: (1) rerun the author's fixed agreement tests (`tests/test_h3_holdout_agreement.py`) in a fresh temporary worktree of `526e1f8`;
(2) real gap: `src/smi_review/configuration/AGENTS.md` must name the cost, recent and polling registry modules it consumes (AC16 says each owner states its registry
module); fix it with the first correction; (3) round-1 review needs the Codex Reviewer and Answerer; (4) at the close the owner must approve 17 protected paths
(11 AGENTS.md files, `tools/check_docs.py`, `tools/h1/git_inputs.py` and four AC17 paths) and the two helper lines, then the Implementor runs the green record (the single full
suite was at `ec4ccb7`, not the final head). Also record the coordinator incidents (empty first implement ticket, no-history copy in the holdout harness).

## 8. Owner decisions in force and pending items

- Lineup change after H3 (memory `agent-lineup-after-h3`): Answerer Astra, Implementor Opus 5.5 with poteto-mode, Reviewer Sol, Validator Opus 5.5, all high; only
  those four role tabs visible. Done on 2026-11-22. The Codex weekly limit was hit; it resets 2026-11-23 08:56. After the reset relaunch the Codex terminals (`ra`, `rr`)
  (they come back as shells after a reboot), send them their briefs, and test with a ping whether the Sol review lead can start independent fresh subagents
  (say so to the owner if it cannot; offer a Claude fallback only if the owner agrees).
- Protected-change requests (harness lenses, REVIEW.md, harness-v2 §4, the Validator template) are NOT applied and need the owner's decision at a checkpoint. The text of
  the H2 and S19 requests is in `harness/retro/protected-change-requests.md`; H1's four are summarized in `reviews/H1-signoff-pack.md` line 17.
- The owner closed S19 and H2 review loops with known issues. For any accepted finding left open, ask first.
- The owner wants short, plain status reports, one clear question at a time with a recommendation, and no new ticket started while an agreed pause is in force.

## 9. Immediate next steps for the orchestrator

1. After 08:56 relaunch Codex Answerer and Reviewer (`~/smilaunch/ra`, `rr`), skip prompts, send briefs, check model and quota, test the Reviewer's subagent ability.
2. Finish the H3 holdout gate (agreement tests), then fix the author's remaining issue if any.
3. Preflight, refresh the readers to the current coord head, stage the round-1 inputs and run H3 review round 1; include the AC16 configuration gap in the first correction.
4. Close H3 as in section 4, step 9, including the 20-line pack and the exact approval objects for the owner.
5. Then plan H4 with the same loop (spec file first: write `harness/tickets/H4-….md` from harness-v2 section 5).
