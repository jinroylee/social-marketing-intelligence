# Harness backlog

Harness v2.1 section 3.5. One line for each proposed tool, check or preflight item that is not a ticket yet.
Each line cites the finding IDs or incident names. At the 10-ticket checkpoint, the orchestrator proposes to the owner
only the lines whose class occurred in 2 or more spec tickets. A preflight item needs the same incident 2 times or more.

## Tools and checks

- tally.py: print the Validator severity beside the tally severity and flag a two-level spread. (H3 retro; incident REVIEW SEVERITY SPREAD) — done in the v2.1 adoption, 2026-11-24.
- tally/ledger lint: raise SERIES when two rounds in sequence accept 3 or more findings of one tag in one file, before the next fix round. (H3-R2-C1, H3-R3-C2, H3-R4-C1, H3-R4-C2, H3-R4-C3, H3-R5-C1)
- contract lint: flag a contract that makes a Python test or tool read .mjs/.js/.sql/.toml text but has no "parser" decision row. (H3-R3-C1, H3-R4-C2, H3-R5-C2; H2-R2-C1, H2-R3-C3)
- holdout runner: before mutation runs, check each copy against a list of required untracked paths and run one real-tool smoke call per copy. (H3-R5-C1, H3-R5-C2; incident HOLDOUT HARNESS ASSUMPTIONS)
- check tool: run each new JavaScript scan helper with `node --check` on its own inputs (keywords as optional member names) as a self-test. (H3-R6-C1)

## Preflight proposals (add only when the incident occurs a second time)

- Holdout preflight: verify required untracked tool dependencies in each copy; abort when baseline failures exceed zero before mutations. (incident HOLDOUT HARNESS ASSUMPTIONS, H3; seen once)
- Dispatch preflight: refuse a ticket body below a minimum size or without the contract section headings. (incident EMPTY FIRST IMPLEMENT TICKET, H3; seen once)
- Dispatch preflight: map role to phase and refuse a mismatch. (incident PREFLIGHT PHASE MISTAKE, H3; seen once)
- Launcher preflight: grep launcher scripts for the name CLAUDE_CODE_DISABLE_TERMINAL_TITLE (name only). (incident LAUNCHER TITLE VARIABLE REGRESSION, H3; seen once)
- Quota preflight: estimate one Codex review round at about 45% of a 5-hour window before dispatch. (incidents CODEX LIMIT HIT MID ROUND 3 and CODEX REVIEW LEAD LIMITS AND LITERAL READING, H3; seen twice — eligible now)
- Dispatch preflight: make the Codex cost table depend on the target agent (Claude target = 0). With the Codex 5h window near empty, the vote/correction phases HELD Claude dispatches; S09 round 1 used the zero-cost phase `review` for the Validator and the Implementor (S09-r1-validate, S09-fix1). (incident CODEX QUOTA HOLD FOR CLAUDE TARGET, S09; seen once)
- Dispatch preflight (third incident, S09 round 3 Validator vote): the Codex weekly quota (3%) held a Claude target again; the owner approved ONE zero-cost-phase dispatch on 2026-11-25. Needs the per-target cost table (Claude target = 0) or an owner decision on the rule.
- tally.py: print the lowest REAL severity as the ticket severity (v2.1 4.3) with the tally severity beside it. (S09-R1-C1, C2, C3, C6; incident SEVERITY RULE MISMATCH BETWEEN tally.py AND v2.1)
- SERIES lint: also fire when two consecutive rounds accept the same class at different call sites of one file; block the next hunt while a step-back note has an undecided open point. (S09-R1-C4, S09-R2-C1, S09-R3-C3)
- Docs lint: when a contract marks a feature installed, grep active docs for absence phrases ("not installed", "stays future", "future work", "no continuous") near the feature name. (S09-R1-C5, S03-R2-F1)
- Registry round-trip check: every code constant that an owner exports and a module forwards must be in the consumer's stored-reason registry. (S09-R1-C6, S06-R1-F2)
- Test lint: a source-scan class test must find call sites by AST, including aliases and repeated calls, not by owner.method strings. (S09-R3-C4; Validator voted NOT REAL)
- PREFLIGHT proposal (eligible, 3 incidents): per-target Codex cost table, Claude target cost = 0; this merges the two backlog lines above. (CODEX QUOTA HOLD FOR CLAUDE TARGET: S09-r1-validate, S09-fix1, S09-r3-validate)
- PREFLIGHT proposal (eligible, 2 incidents): after a Codex usage limit the waiter reads fresh limit text and sends the resume message at the reset time; the stale limit text on the screen also blocks other dispatches. (S09 round 3; H3 CODEX LIMIT HIT MID ROUND 3)
- Ruling/correction-instruction check: a text that quotes the contract carries the AC line verbatim and a tool diffs the quote against the contract. (S09 HOLDOUT GATE NEEDED THREE RULINGS, H2 COORDINATOR INSTRUCTION ERROR, S19 COORDINATOR AND VALIDATOR INSTRUCTION DRIFT)
- Dispatch preflight (owner decision 2026-11-25, 3 incidents plus): the owner allows Claude-role dispatches under the zero-cost phase `review` until the Codex weekly quota recovers; each use is logged here: S09-record (green record), then H5-r0-merge, then H5-record (green record, 2026-11-25 22:57; no Codex role in roles.json, so the phase is only nominal). A per-target cost table in preflight.py is still the proper fix.
- Zero-cost dispatch used (owner decision 2026-11-25, 'Allow zero-cost dispatches'): H5-implement (Implementor, real phase implement held by codex-quota: 5h 73%, weekly 2%, need 60/10), dispatched under phase `review` at 11:28. Claude target only; no Codex work is started by this dispatch.
- Stale managed-run lease recoveries (owner decision 2026-11-25: coordinator may stop an implementor database helper with ppid 1 whose run_id matches the lease and whose other groups are empty, back up and remove only that lease; log each): (1) implementor-20261125133304-51933 (helper 52023; the Implementor's own over-limit connection probe), (2) implementor-20261125141233-61633 (helper 61730; a stalled -n 6 diagnostic run: all workers blocked 25 min after Docker forwarding resets). Proposal: the wrapper kills the database helper when its run ends or times out.
- Fallback review lead used (owner decision 2026-11-25: Fable 5.2 medium, fifth tab; interim manual setup until H7): H5-r1-review on t3q (Codex weekly quota 2%, a vote needs 4%). roles.json review_lead points at t3q; the Codex Reviewer tab is t3m (restore {t3m, 'smi / Reviewer', codex} when the quota returns; the reader generation changed to a9a3e09f so respawn t3m from ~/smilaunch/rr first).
- Fallback review lead used again: H5-r2-review on t3s (review reader gen 68325c1f; Validator t3t gen f41eaae7). Same reason (Codex weekly quota). Correction H5-fix1 ran under the real phase `correction` (no zero-cost relabel needed once roles.json held no Codex role).
- Handoff lint (H5-R1-C1): an Implementor report may not list a gate stage that the ticket itself adds as 'not run'.
- Docs-command side-effect check (H5-R1-C8, H5-R2-C2): run each documented command in a clean copy and diff git status.
- Coverage-source completeness check (H5-R2-C3): every tracked Python file is inside the coverage source.
- Types stage self-test (H5-R1-C4, H5-R2-C1): a corpus of mypy diagnostic shapes (unknown option, overrides table, file-level) must each fail the stage; better, fail on any nonzero mypy exit and not only on a text pattern.
- AST test lint (H5-R1-C2): a fixture that copies a tree and then writes must not keep file modes; the H3 tests have about 7 old instances.
- Ticket edit-scope list built by a tool from the contract's 'Interfaces touched'; never chain `git merge` and `git commit` in one command (incident COORDINATOR ERRORS, H5).
- CREATEDB role-privilege check before a ticket that needs per-worker databases (incident CREATEDB MISSING, H5).
- Native test PostgreSQL (not through Docker Desktop forwarding) so that parallel pytest can be the default again (incident PARALLEL PYTEST RESETS, H5; owner decision n1 2026-11-25).
- Plan-gate examiner (GATEEX-new idea, dropped delta line 6): for each AC that needs a new tool to exit 0, run the tool on a sample new test file and a new import before the contract is final (incident CONTRACT ROWS CONTRADICTED BY TOOL BEHAVIOUR, H5; near-match of S19 PLAN-GATE CLAIM WRONG).
- PREFLIGHT proposal (eligible, 2 incidents): stale managed-run lease detector: before dispatch, report a live database helper with ppid 1 whose run_id matches an active lease (H5: implementor-20261125133304-51933 and implementor-20261125141233-61633); extends the wrapper-kills-helper line above.
- PREFLIGHT proposals with new citations: per-target Codex cost table (adds H5-implement and H5-r0-merge); fallback review lead use (S09, H3, H5 round 1 and 2: the quota incidents); waiter ends early when a Claude 429 stops voters (H5 round 1) joins the waiter-resume proposal.
- Fallback review lead is now in use by hand (owner decision 2026-11-25); H7 (harness/tickets/H7-fallback-reviewer.md) builds the automatic choice, the fifth tab in agents.py and the tally identity line.
- Retro/incident 2026-11-26 (S10 round 0): a chained dispatch script did not commit the previous answer files; preflight's clean-worktree check held batches b and c silently and the waiter stalled 25 minutes each. Proposal: dispatch.sh or the chain helper should fail fast (exit within a minute) when preflight HOLDs, and the waiter should not start after a HOLD.
- S10 G16 note: a record whose retention field is damaged stays stored and is never purged; add a read-only integrity report (operator list of unreadable stored policies) if the pilot needs it.
- Stale lease recovery #3 (owner-allowed class, 2026-11-26 10:55): S10-implement. The Implementor stopped its own background full-suite run (run implementor-20261126105039-85777); the lease stayed with process groups 85905 and 85907, both empty, no helper process with ppid 1 and no process with that run id. Lease backed up to /private/tmp/claude-501/leases-backup/implementor.active.S10-20261126105039-85777.json and removed by the orchestrator. Lesson for tickets: never stop a managed run by killing the background task; let it finish or ask the coordinator (the stale lease detector in this file is still open).
- 2026-11-26 S10-r1-review: zero-cost phase review used for the Claude fallback review lead (t3z, generation 5a70a63b).
- 2026-11-26 S10-r2-review: zero-cost phase review used for the Claude fallback review lead (t40, generation d202532c).
- 2026-11-26 S10-r2-review: the Claude fallback review lead hit its 5-hour usage limit (~18:30 KST reset); all 5 subagents failed with HTTP 429 and the waiter stalled 40 min. Proposal: wait_role.sh should detect 'hit your 5-hour limit' / 'Usage limit reached' on screen and report it at once (fail fast), and preflight should show the Claude plan usage for Claude roles.
- 2026-11-27 S10-r2-review: the Fable 5.2 fallback review lead hit its weekly Fable limit (resets Nov 28 14:00) after 11 of 16 votes. Owner decision 2026-11-27: fallback review lead = Opus 5.5 high (~/smilaunch/rf; Fable launcher saved as rf.fable-backup). New lead t42 took over the ticket (votes only).
- 2026-11-27 S10 step-back follow-ups (not in S10 scope; harness rule: a correction changes only the accepted findings): (1) migrate smi_review.quality.sources.published_at and the inline rule in smi_knowledge.graph.store._support to the new shared smi_ingestion.support subject_published_at; (2) Implementor reported, unreproduced, two pre-existing subject-unbound date reads: smi_knowledge/store.py:398 and :464 (interpretation published_at), smi_ingestion/retrieval/candidates.py:_within_publication_window. Candidate spec/harness ticket after S10.
- 2026-11-27 Owner decision: Answerer temporarily on Opus 5.5 high (~/smilaunch/ra; Fable launcher saved as ra.fable-backup) while the weekly Fable limit blocks it (reset Nov 28 14:00); go back to Fable after the reset. New handle t43.
- 2026-11-27 Owner decision (permanent): Answerer = Opus 5.5 xhigh by default (~/smilaunch/ra), not back to Fable after the reset. New handle t44. TODO (orchestrator tool): agents.py ROLES answerer expect/title still say Fable 5.2 -> update to Opus 5.5 / 'Answerer (opus xhigh)'.
- 2026-11-27 S10-r3-review: zero-cost phase review used for the Claude fallback review lead (t45, Opus 5.5 high, generation d8668db4).
- 2026-11-27 incident (review reader drift): the git worktree admin dir .git/worktrees/tree3 of review generation d202532c disappeared between ~13:00 and 15:28 (cause not found; no tracked tool or test runs `git worktree prune`). manage_role_worktrees refused status/refresh/remove with "drift". Owner chose restore-then-refresh: the coordinator recreated only the admin dir as materialize() does (gitdir, commondir, HEAD e081f29, read-tree + skip-worktree for the 2439 hidden paths); status validated; normal refresh to 10fd76a (generation d8668db4). Proposal (if it recurs): preflight runs `manage_role_worktrees.py status` for both readers and shows the drift cause (missing admin dir) at once.
- 2026-11-27 S10-r3-validate: zero-cost phase review used for the Claude Validator (t46).
- S10 retro (2026-11-27), tool: C3 tamper harness: SQL-tamper every jsonb column that a public read selects with the catalog C3.7 values and assert no 5xx. (S19-R1-C1, S19-R2-C1, S19-R3-C1, S10-R2-C3, S10-R2-C4, S10-R3-C3)
- S10 retro, tool: AST test lint: a loop or all() assertion over items needs a non-empty check of the same set. (H5-R1-C3, S10-R3-C2)
- S10 retro, tool: server/client bounds agreement check (depth, digits, size): every value the server accepts as readable must pass the client's bounded reader. (S10-R2-C5)
- S10 retro, extends the "Registry round-trip check" line: every documented or client-mapped code has an emitter, and an unknown code fails closed. (S10-R2-C6, S10-R1-C9)
- S10 retro, PREFLIGHT-ELIGIBLE (4 tickets): holdout self-check before the gate: abort when holdout setup or fixture errors are above 0. (S10 HOLDOUT FIXTURE DEFECT, S19 HOLDOUT-TEST AUTHOR DEFECTS, S09 HOLDOUT GATE NEEDED THREE RULINGS, H3 HOLDOUT HARNESS ASSUMPTIONS)
- S10 retro, PREFLIGHT-ELIGIBLE (3 tickets): post-reboot check: Docker and PostgreSQL up, prunable worktrees, roles.json terminals alive, managed readers validate. (S10 MACHINE REBOOT, H3 THREE HOST REBOOTS, H2 INFRASTRUCTURE DOWN AFTER REBOOT, H2 TERMINAL SESSIONS MISMATCHED)
- S10 retro, PREFLIGHT-ELIGIBLE (2 tickets; extends the 2026-11-26 S10-r2 line): waiter and preflight fail fast on Claude limit text ("hit your 5-hour limit", "weekly limit"). (S10 CLAUDE USAGE LIMITS, S10 IMPLEMENTOR STOPPED ON A WEEKLY-LIMIT SCREEN, H5 CLAUDE ACCOUNT USAGE LIMIT)
- S10 retro: stale-lease detector: S10 recovery #3 is a further citation for the existing stale-lease line (not a new proposal).
- S10 retro, incident once: render the route after the roles.json respawn update, or let dispatch.sh re-render when the terminal differs. (S10 ROUTE FILE NAMED THE OLD TERMINAL)
- S10 retro, incident once: decided-list lint: every line cites an Answerer or constraint ID, never an implementor/ file. (S10 DECIDED LIST CARRIED IMPLEMENTOR-ONLY CLAIMS)
- 2026-11-27 H4-gate: zero-cost phase review used for the Claude fallback review lead (t45).
- 2026-11-29 H4-r1-review: zero-cost phase review used for the Claude fallback review lead (t47, Opus 5.5 high, generation fd53de8e).
- 2026-11-29 H4-r1-validate: zero-cost phase review used for the Claude Validator (t48).
- 2026-11-29 H4-r2-review: zero-cost phase review used for the Claude fallback review lead (t49, Opus 5.5 high, generation 3f76ce3b).
- 2026-11-29 H4-r2-validate: zero-cost phase review used for the Claude Validator (t4b).
- H4 plan (2026-11-27), known limits found by the plan gate (product defects, not fixed in H4 per H4-Q4; one line each):
  - H4-KL1: `derive_scope` makes question negation (`not Aster`, `-Aster`, `without Aster`, `exclude Aster`) a positive target. Only brief exclusions are resolved (catalog C1.8).
  - H4-KL10: with `offline.manifest`, absent offline limits get two defaults: `PilotConfig.limits.max_records` 100 against `offline_route.limits.max_records` 10 (catalog C2.5).
  - H4-KL11: `tools/h1/git_inputs._path` accepts case, Unicode-form and backslash aliases (`A/B`, NFD `é/x`, `..\\a`), which can alias or traverse on case-insensitive or Windows volumes (catalog C3.4).
  - H4-KL12: `uv sync --locked --offline` needs a cached wheel of each locked package for the selected interpreter. Hypothesis 6.170.15 has per-version wheels, so a fresh environment on another Python minor version needs one online sync. The repository has no `.python-version` that pins the interpreter (H4 requirement 1, AC1). Found by the H4 implement run 2026-11-29.
  - H4-KL2: `tools/h1/common.strict_json` counts the minus sign in its 4,300-character integer bound, so a negative 4,300-digit integer is refused (catalog C3.3).
  - H4-KL3: `edge_cases.CATALOG_ROWS` lists catalog row IDs as literals. A new catalog row is not detected automatically.
  - H4-KL4: H4 shows offline operation with `uv run --locked --offline` only. There is no socket-level network block in tests.
  - H4-KL5: `derive_scope` lets a CJK compatibility character with a Latin NFKC form (`㎓`, `㉐`) join an attached Latin alias, so `Aster㎓` gives no target (catalog C1.1).
  - H4-KL6: emoji with a compatibility decomposition (`🈁`, `™`, `ℹ️`, `Ⓜ️`, `1️⃣`, `🈚`, `🉐`) give logical terms or `insufficient`, not `browse` (catalog C1.7).
  - H4-KL7: `derive_scope` drops explicit control text that consists only of Python-whitespace control characters (`\x1c`–`\x1f`, `\x85`, U+2028) and derives the question instead (catalog C2.1).
  - H4-KL8: `terms.contains` normalizes the whole literal, so a combining-mark or conjoining-jamo suffix can widen the match. A longer literal matches more values (catalog C2.3).
  - H4-KL9: a brief exclusion that masks one word of a multi-word alias hides the alias, and the other word becomes a new logical term (catalog C2.3).
- H4 known issues (2026-11-29, reviews/H4-known-issues.md): H4-R2-C1 (E21 `+`/`@` fixed examples missing), H4-R2-C2 (E6 property does not assert the diagnostic), H4-R2-C3 (C1.6 docstring class; kana fixed examples). Tests and comments only; a later ticket that touches tests/edge_cases/ can fix them.
- H4 retro (2026-11-29), tool candidates:
  - Contract row-edit follow check: in a correction range, flag each contract row whose expected cell changed while its test_e<N>_* test did not (H4-R2-C2, H4-R1-C7).
  - Strategy coverage-claim check: compare each tests/edge_cases comment or docstring that says fixed examples cover a group, and each row's class/fixed list, with the real ranges and parametrize lists (H4-R1-C6, H4-R2-C1, H4-R2-C3).
  - H6 input (do not start H6): near-miss mutants per row claim for the E10 filter order, the E16 explicit limit and the E24 ::text read (H4-R1-C3, H4-R1-C4, H4-R1-C5).
  - Ticket render: when the contract expects PROTECTED_CHANGE diagnostics, the implement and correction templates require one full serial python-stage run beside the recorder (H4 incident; earlier unlogged instances in H2 r1-r4 fix results).
  - dispatch.sh: resolve tools/tickets/<ID>.txt from a bare ID, or print the expected path when it refuses (H4 incident).
  - PREFLIGHT PROPOSAL (2 instances: H2-A8, H4-R1-C8 binding line): refuse a correction dispatch unless accepted.md quotes the Answerer RULE verbatim for each decided finding and marks each Validator instruction line for it "superseded" or "consistent". For the owner's 10-ticket checkpoint.
  - Hunter playbooks reuse lesson IDs HUNTER-001.. across the four lens files; IDs collide across lenses (rename at the checkpoint).
