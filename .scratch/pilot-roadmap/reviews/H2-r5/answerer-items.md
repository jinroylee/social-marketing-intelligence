# H2 round 5 — items for the Answerer

Tally (tools/tally.py, reviews/H2-r5/tally.txt): C1 ACCEPT; C2 ACCEPT; C3 ANSWERER; C4 ACCEPT; C5 REJECT; C6 REJECT.

## Item C3 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 1, 'NOT REAL': 1, 'REAL': 1} claude-1=PRODUCT DECISION/MINOR/repro claude-2=NOT REAL/MINOR/repro validator=REAL/MINOR/repro

Candidate text (from reviews/H2-r5/candidates.md):

## C3 — acceptance entry point validates `--base`/`--sha` syntax after layout access (R135 applied to one CLI only)

- Lens: L4-1. Class: registry-drift / doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/acceptance.py:93-99` (`main` calls `Config.load(Path(args.layout))` before `accept()` reaches `revision()` at `acceptance.py:53`, `model.py:160`). Fixed ordering at `tools/role_worktrees/cli.py:38-41`.
- Expected: constraint 35 (layout-independent argument syntax and required values validated before layout/filesystem/repository access; malformed, non-full-hex or option-looking SHA exit 2 regardless of layout availability); contract R135; `docs/development.md:326` and `tools/role_worktrees/AGENTS.md`: "Operation syntax, required SHA format and command-token checks precede layout access", in a document that also names `tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA`.
- Actual: with an unavailable layout, `accept_role_worktrees.py` exits 1 `acceptance_incomplete`/`unavailable` for a malformed SHA; `manage_role_worktrees.py create --sha HEAD` exits 2.
- Reproduction (re-run by the review lead for the first line; the rest from L4):
  ```
  $ uv run --locked python tools/accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD
  {"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}   exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef0123456      (39 hex)   -> same, exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef01234567Z    (41)       -> same, exit=1
  $ ... --base HEAD --sha 0123456789abcdef0123456789abcdef01234567   -> same, exit=1
  $ uv run --locked python tools/manage_role_worktrees.py create --layout /nonexistent/x --role review --sha HEAD
  {"origin": "tool", "status": "invalid_input", "code": 2}   exit=2
  ```
  `--sha --bad` exits 2 (argparse). `tests/test_role_worktrees_round4.py::test_invalid_operation_arguments_precede_layout_load` drives only `cli.main`.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: extends H2-R4-C3 (Answerer r4, R135) to the second CLI. New evidence: acceptance entry unchanged by the round-4 fix.
- All instances: `--base` and `--sha` in `acceptance.main`. Caveat: R135's text names "create/refresh SHA"; if R135 is limited to `manage_role_worktrees`, the doc sentence is still broader than the code.
