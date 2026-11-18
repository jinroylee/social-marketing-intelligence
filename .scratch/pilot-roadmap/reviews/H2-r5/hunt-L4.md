# H2 round 5 — hunter L4 (contracts and drift)

Review head be6db2c (product code at the working tree equals be6db2c). Probes ran against the control checkout, no network, no database; probe scripts live in the scratchpad `L4/` directory outside the repo.

## H2-R5-L4-1 — acceptance entry point validates SHA syntax after layout access (R135 applied to one consumer only)

- Class: registry-drift / doc-drift (CLI consumers of one rule disagree). Severity: MINOR. Relation to decided: extends H2-R4-C3 (Answerer r4, R135) to the second CLI consumer; round 4 changed only `tools/role_worktrees/cli.py`.
- Location: `tools/role_worktrees/acceptance.py:93-99` (`main` calls `Config.load(Path(args.layout))` before `accept` calls `revision()` at `acceptance.py:53`; `revision` is `model.py:160`). The fixed ordering is at `tools/role_worktrees/cli.py:38-41`.
- Expected:
  - Constraint 35: "Validate layout-independent operation/argument syntax and required values before layout/filesystem/repository access ... malformed/non-full-hex/option-looking SHA exit 2 with a fixed diagnostic regardless of layout availability".
  - Contract R135: "Each layout-independent argument error exits 2 with fixed invalid-input diagnostic before layout/filesystem/repository access ... unavailable layout or unsupported path remains operational exit 1" only for valid syntax.
  - `docs/development.md:326` (and `tools/role_worktrees/AGENTS.md`): "Operation syntax, required SHA format and command-token checks precede layout access". The same doc names `tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA`, which takes two full-SHA arguments.
- Actual: with an unavailable layout, `tools/manage_role_worktrees.py create --sha HEAD` exits 2, but `tools/accept_role_worktrees.py --sha HEAD` (also a 39-hex value and a 41-char value) exits 1 `acceptance_incomplete`/`unavailable`, because the layout is loaded first. The malformed SHA is only classified (exit 2) when the layout happens to load.
- Reproduction (literal output):
  ```
  $ uv run --locked python tools/accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD
  {"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}   exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef0123456      (39 hex)   -> same, exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef01234567Z    (41)       -> same, exit=1
  $ ... --base HEAD --sha 0123456789abcdef0123456789abcdef01234567   -> same, exit=1
  $ uv run --locked python tools/manage_role_worktrees.py create --layout /nonexistent/x --role review --sha HEAD
  {"origin": "tool", "status": "invalid_input", "code": 2}   exit=2
  ```
  (Only the option-looking form, `--sha --bad`, exits 2, and that comes from argparse.) The round-4 test `tests/test_role_worktrees_round4.py::test_invalid_operation_arguments_precede_layout_load` only drives `cli.main`; no test covers `acceptance.main`.
- Instances: `--base` and `--sha` in `acceptance.main`. Other entry points (`manage_role_worktrees.py`) are correct.
- Caveat: R135's text lists "create/refresh SHA"; if the Answerer reads R135 as limited to `manage_role_worktrees`, the doc sentence at `docs/development.md:326` is still broader than the code. Either the code or that sentence must change.

## H2-R5-L4-2 — credential screen accepts password assignments glued to an unterminated bracket (documented as "supported credential forms outside those spans remain screened")

- Class: hostile-input / doc-drift. Severity: MINOR (marginal; same family as H2-R4-C1, new variant). New evidence vs decided: round-4 C1 covered Unicode-attached names; this is the unbalanced bracket form that the round-4 span stripping and the lookbehind `[\[\]]` leave unscreened. At b662c7a H2 did not exist, so no pre-existing waiver applies.
- Location: `tools/role_worktrees/model.py:114-115` (`re.sub(r'\[[^\[\]]*\]','',value)` only strips balanced spans; the lookbehind `(?<![A-Za-z0-9_\[\]-])` then rejects any assignment name whose first character follows an unmatched `[` or `]`).
- Expected: `docs/development.md:326`: "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened." A token with no closing bracket contains no bracketed span; constraint 35 requires existing-detector credential-looking command tokens to exit 2.
- Actual: accepted (exit path to resource checks, no `invalid_input`).
- Reproduction (literal output, `PYTHONPATH=. uv run --locked python probe` over `credential_token`):
  ```
  'x[password=1' False
  'x]password=1' False
  '[password=1' False
  'tests/t.py::t[a]]password=1' False
  'tests/t.py::t[[password=1]]' False
  '日[password=1' False
  (controls) 'a[b]password=1' True   '[a]password=1' True   'x[a]--password=1' True
  ```
  CLI: `manage_role_worktrees.py run --layout /nonexistent/x --role review --run-id a -- cmd 'x[password=1'` exits 1 `unavailable` (reaches layout access) instead of exit 2 `invalid_input`.
- Instances: unbalanced `[` before the name, stray `]` before the name, nested `[[...]]` (inner span stripped leaves outer brackets). Same function is used for argv tokens (`cli.py:41`, `execution.py` run), layout paths (`model.py` `absolute`) and input paths (`Config.load`).

## Probes run with no finding

- Code lists: `git grep` of every `Refused(<code>, '<kind>')` literal against docs and `acceptance.py` consumers. Acceptance maps `Refused.kind` straight to `reason` and handles unknown kinds as `unavailable`; new kinds `busy`/`recovery_required`/`active_or_stale` from `Layout.status` reach `acceptance.accept` (line 57, 81) only through `Refused`, which is caught and yields incomplete. No emitter/consumer mismatch found.
- `Layout.status` lock protocol (lock SH, active.json inode LOCK_SH probe) against the `execution.stable_source` order (ownership EX before admission SH) and AGENTS.md/docs text: consistent; failure windows (`database_lease_lost` rewrite via `write_json` replacing the inode, successful unlink inside the lock) behave as documented by code reading.
- NUL/`unsafe_link`, opaque-errno (ENOENT, ENOTDIR, EACCES, EPERM, ELOOP, ENAMETOOLONG) claims in `docs/development.md:318` against `projection.py:75-148`: code matches the doc text.
- Receipt doc text (output-setup, sibling, "absent before observation") against `execution.py:28-43`: matches.
- AGENTS.md / CLAUDE.md symlink pair: `tools/role_worktrees/CLAUDE.md -> AGENTS.md` present; new AGENTS.md paragraphs repeat the docs without contradiction.
- Version/limit labels (PostgreSQL 16, Node.js 22, 30 minutes, 65,536 bytes, depth 16, label/run-id patterns) against `.github/workflows/checks.yml` and `model.py`: agree.
- manage CLI with missing layout: empty run command, credential token, missing/short/non-hex SHA, empty run-id all exit 2; status absent layout exit 0 present false; remove/create/run valid-syntax missing layout exit 1 `unavailable`.
