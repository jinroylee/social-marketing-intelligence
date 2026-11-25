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
