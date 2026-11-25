# H7 — Fallback review lead on Claude Code (Fable 5.2, medium effort)

Harness ticket (harness v2.1 section 3.1). Does not count toward the 45 specs or the 10-ticket checkpoint. The number H7 is only a label: H6 stays unstarted.
Lane: harness (v2.1 section 3.4): no holdout tests; review lenses L1 and L3; at most 2 review rounds.
Product owner decision 2026-11-25 (replaces "review lead stays on Codex" for the quota case only): when the Codex quota is too low for a review round, the review lead role runs on a Claude Code agent as a fallback. Codex stays the first choice. The owner chose model Fable 5.2, effort medium, and a fifth, separate tab (the "four role tabs" limit becomes five).
Expected to change tools (agents.py, route.py, preflight.py, dispatch.sh, tally.py, wait scripts as needed), `harness/roles.json`, templates and ORCHESTRATION.md: close needs the product owner's sign-off (harness-v2 section 6).
Use configuration and small edits of existing tools. If a requirement needs more than that, record a known limit and continue (v2.1 section 3.3). If the contract has more than 40 edge-case rows, stop and tell the coordinator before the plan gate.

## Objective
Let a review round run on a fresh Claude Code review lead when Codex cannot run it, with no loss of the review rules.

## Requirements
1. **Fifth role tab.** `agents.py` gets a role `review_fallback`: Claude Code, model Fable 5.2, effort medium, own herdr terminal and own Orca tab, label `smi / Reviewer fallback`. Launcher `~/smilaunch/rf` (the orchestrator creates it; same pattern as `rv`, cwd = the managed review reader tree of the current generation, `--model claude-fable-5-2 --effort medium --permission-mode auto`). `status`, `tabs`, `titles` and `ensure` know the fifth tab and no longer close it as a leftover. `roles.json` gets the key `review_fallback`.
2. **Same reader, one at a time.** The fallback reads the same managed review reader worktree, database binding and generation as the Codex review lead (`manage_role_worktrees.py` role `review`). Only one of the two review leads is active in a dispatch; the lease for role `review` stays single.
3. **Choice by rule, not by hand.** For a review-lead dispatch, preflight picks Codex when the Codex quota check passes (5h and weekly need as in the cost table) and no usage-limit text shows on its screen; otherwise it picks the fallback and says so in one line (`reviewer=codex|fallback reason=...`). `route.py` routes the review lead to the chosen terminal. An owner flag or an environment-free marker file may force either choice; the default is automatic.
4. **Fallback behavior.** Same template and rules as the Codex review lead (4 lens hunters, 2 blind voters, no implementor reasoning, read-only, same candidate and vote files). The brief names the identity (model and effort). The hunters and voters it starts are fresh Claude subagents. The Validator vote stays a separate Opus agent.
5. **Record.** Each round records which review lead ran (codex or fallback, model, effort) in `reviews/<T>-r<N>/` (a one-line `reviewer.txt`) and `tally.py` prints it. Each fallback use adds one line to `harness/backlog.md`; the Retrospector reads it.
6. **No silent downgrade.** If both Codex and the fallback are unavailable, the dispatch HOLDs. A review round never runs without a review lead identity line.
7. **Docs.** ORCHESTRATION.md and the role table describe five tabs and the fallback rule; `harness/roles.json` note updated.
8. **Tests.** Preflight choice (codex ok, quota low, usage-limit text, both down, forced choice), route target, `agents.py` role table and tab tidy-up, `tally.py` identity line. Use existing test helpers; add no scanner or parser.
