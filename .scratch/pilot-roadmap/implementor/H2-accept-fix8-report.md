# H2-accept-fix8 report: H2-A8 (a managed run's bare `python`/`pytest` uses the caller's environment through PATH)

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/1a05a042635841a6b68b635b5f453d4c/tree
$ git rev-parse HEAD
9b09d79b7e5df5cbd29bee0177c9c1273bd1bf4a
$ git branch --show-current
integration/pilot-roadmap
```
This is the same session and writer generation (1a05a042635841a6b68b635b5f453d4c) as H2-accept-fix7.

## Coordinator answers during the ticket
- **Question 1** (result.question-1.md): the instruction says to drop the CONDA_PREFIX `bin` entry, but decision C2 and constraint 40 forbid that removal. The answer was option 1: keep the CONDA_PREFIX `bin` entry, and add a test that shows it stays. An absent or empty PATH is left as it is. The CONDA_PREFIX clause in accepted.md was corrected in the control checkout (4f55abe).
- **Question 2** (result.question-2.md): `dbtest_lock.sh` runs the control checkout's tool code, so a check after the fix needs the fix there. The answer was option 1: the coordinator merged b20ecdb..2612124 into the control checkout (coord/pilot-roadmap 1891a5a) and resolved the docs/development.md conflict.

## Commits
| Commit | Content |
|---|---|
| b20ecdb36c5dae20d68093d2fbb6e47a9e4e18a0 | `test(H2): failing regression for A8` |
| d6bfaa4 | `fix(H2): A8 lead every managed child's PATH with the role's environment` |
| 2612124 | Merge: R140 and R141 into contracts/H2-contract.md, constraints 40–42 into reviews/H2-constraints.md, and the R141 sentences into docs/development.md |
| b6f8137 | A8 failing and passing logs. This is the recorded SHA |
| this commit | The report and the neutral summary |

## Fix
**`tools/role_worktrees/runtime.py`**
- `managed_environment(inherited, environment)` now takes the role's dependency environment.
- When the inherited PATH is non-empty, `search_path` builds the child's PATH:
  - `<environment>/bin` first.
  - Then the inherited entries in their order.
  - Without the entry equal to `<inherited VIRTUAL_ENV>/bin` and without other copies of the role's `bin`. Both are compared after `os.path.normpath`.
- Empty PATH entries and every other entry stay, including a CONDA_PREFIX `bin`.
- An absent or empty PATH is left as it is.
- The six selection names, `OVERRIDES` and `UV_NO_ENV_FILE` are unchanged. VIRTUAL_ENV stays absent.

**Callers**
- `execution.run`, `reader_environment` and `Runtime.prepare` pass the role's environment.
- The preparation's explicit `<environment>/bin/python` import probe is unchanged.
- No refusal, warning, argv rewrite or echo was added.

**Not touched**
- `tools/h1/`
- `tools/role_worktrees/AGENTS.md` and its CLAUDE.md symlink. They name no environment variables, so they stay accurate.
- Every test that existed at b662c7a.

Two call sites in H2's own test files pass the new argument: `tests/test_role_worktrees.py:565` and `tests/test_role_worktrees_evidence.py:112`.

## Regression
The new tests are in `tests/test_role_worktrees_evidence.py`, which is an H2 file.

**Run-level tests.** These use real `execution.run` over a synthetic layout, with a controlled pool.
- A controlled dependency port creates a real interpreter environment (`venv`, without pip) for each role, with a `.pth` to the role's `src`.
- The caller fixture is a separate real environment for a "control checkout", with its own `smi_ingestion`. Its `bin` is put first on the inherited PATH.
- The tests:
  - `test_A8_managed_run_bare_python_uses_role_environment[python|python3 × implementor|review|validator]`: with an inherited VIRTUAL_ENV.
  - `test_A8_bare_python_uses_role_environment_without_inherited_virtual_env[×3 roles]`
  - `test_A8_explicit_role_interpreter_still_uses_role_environment`
  - `test_A8_uv_shaped_child_keeps_framed_evidence_and_selects_role_environment`: the A6 stand-in child with a bare-`python` guard stage. `tools.h1.evidence.outcomes` must accept its log and frames, and the stage must report the role's environment.

**PATH-rule tests**, through `reader_environment` and `Runtime.prepare`:
- `test_A8_path_puts_role_bin_first_and_drops_only_the_inherited_virtual_env_bin`: `/control/./.venv/bin/` is dropped after normalization, an existing copy of the role's `bin` is dropped, and the CONDA bin and system entries keep their order.
- `test_A8_path_keeps_the_inherited_conda_prefix_bin`
- `test_A8_path_without_inherited_virtual_env_only_leads_with_role_bin`
- `test_A8_absent_or_empty_path_is_left_as_it_is[None|'']`
- `test_A8_preparation_leads_with_role_bin_and_keeps_its_explicit_probe`

**Failing run** on 9b09d79 plus the uncommitted regression, through the managed wrapper:
- Run id: `implementor-20261119211457-34794`
- Result: `14 failed, 13 passed in 22.16s`, exit 1
- Each run-level failure asserts `prefix == role environment` and gets `…/control-checkout/.venv`. Each PATH-rule failure gets the inherited PATH unchanged.
- The tests that pass on the old head are the A6 cases, the explicit-interpreter case and the absent/empty PATH cases.
- Log: `H2-accept-fix8-A8-failing.log`

**Passing run** with the fix:
- Run id: `implementor-20261119211605-37308`
- Result: `27 passed in 21.87s`, exit 0
- Log: `H2-accept-fix8-A8-passing.log`

**All `tests/test_role_worktrees*.py`** with the fix, through the managed wrapper:
- Run id: `implementor-20261119211639-39690`
- Result: `877 passed in 710.33s`, exit 0

## R140 end-to-end check (managed implementor, through `dbtest_lock.sh --managed implementor`)
The check was started with VIRTUAL_ENV and PATH set to the control checkout's `.venv`.

One managed run executes `e2e/r140.sh` (under `outputs/implementor/<generation>/dispatches/H2-accept-fix8/`). It runs these forms in turn:
1. bare `python -c`
2. bare `python3 -c`
3. bare `pytest` on one test
4. the explicit role interpreter
5. `uv run --locked python -c`

Each form runs `e2e/report.py`, which prints `sys.prefix` and the path of `smi_ingestion`. It also checks them against this role's environment and source, checks whether the first PATH entry is the role's `bin` and whether the control `.venv/bin` is on PATH, and reports whether VIRTUAL_ENV is absent.

### Before the fix
The control tool code did not yet have A8. Run `implementor-20261119212937-13231`, exit 0.

| Form | prefix / module | role env | role source | PATH[0] = role bin | control venv bin on PATH |
|---|---|---|---|---|---|
| bare python | control `.venv` / control `src/smi_ingestion` | False | False | False | True |
| bare python3 | control `.venv` / control `src/smi_ingestion` | False | False | False | True |
| bare pytest | control `.venv` / control `src/smi_ingestion` | False | False | False | True |
| explicit role interpreter | role env / role source | True | True | False | True |
| uv run --locked python | role env / role source | True | True | True | True |

### After the fix
Control 1891a5a, with b20ecdb..2612124 merged. Run `implementor-20261119213134-15507`, exit 0.

| Form | prefix | module | role env | role source | PATH[0] = role bin | control venv bin on PATH |
|---|---|---|---|---|---|---|
| bare python | `/Users/makinarocks/smi-h2/environments/implementor/1a05a042635841a6b68b635b5f453d4c` | `…/sources/implementor/1a05a042635841a6b68b635b5f453d4c/tree/src/smi_ingestion/__init__.py` | True | True | True | False |
| bare python3 | same | same | True | True | True | False |
| bare pytest | same | same | True | True | True | False |
| explicit role interpreter | same | same | True | True | True | False |
| uv run --locked python | same | same | True | True | True | False |

VIRTUAL_ENV is absent in every form except under `uv run`, where uv sets it to the role's environment.

## Managed proof run
Command:
```
dbtest_lock.sh --managed implementor -- uv run --locked python tools/check.py \
  --base b662c7a346cda5e62b6013fac5a0904d6905162c \
  --events-file /Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/dispatches/H2-accept-fix8/proof.events.jsonl
```
It ran after the control merge, with VIRTUAL_ENV and PATH set to the control `.venv`.

| Field | Value |
|---|---|
| run_id | `implementor-20261119213150-15784` |
| status / origin | `child` / `child` |
| child code | 0 |
| wrapper exit | 0 |
| duration | 2214 s |
| source_sha | 26121249b2be6306235d34b15dea973a2c1c1ddc |
| lock_probe | three acquisitions true, `fourth_review` false, cleanup true |
| guard | base b662c7a, no diagnostic |
| `tools.h1.evidence.outcomes(stdout.log, frames of the events file, 0)` | verdict **True** |
| states | python `completed`, node `completed` |
| Python | 3129 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected |
| Node | 49 pass, 0 fail, 0 cancelled |
| frames | `finish` offset 7909 = stdout.log size 7909 bytes; the log starts with `comparison base=` |

## Product record
Command, in the writer on clean commit b6f8137:
```
uv run --locked python tools/check_record.py --base b662c7a346cda5e62b6013fac5a0904d6905162c --label H2-accept-fix8
```
- exit 0, `check_record: RECORDED`, valid true, `source_unchanged` true
- record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b6f813720620-1795093750945950000-086a524b0a2a478fbbb504ba206f7ce0.json`
- sha b6f813720620d5ff64e4d2383eaf69b8cbf61861, base b662c7a
- guard clean (no diagnostic)
- Python: 3129 passed, 0 failed, 0 errors, 0 skipped, 0 deselected
- Node: 49 pass, 0 fail, 0 cancelled
- both stages completed; duration 2300 s

## Incident during the ticket (repaired)
At about 21:12 a lint command, `uv run --locked --active ruff check …`, ran with VIRTUAL_ENV set to the control checkout's `.venv`. It re-synced that `.venv`, so its editable `smi-ingestion` install pointed at this writer tree.
- **Repair:** about one minute later, `env -u VIRTUAL_ENV uv sync --locked --inexact --project <control checkout>` restored the install from the control checkout's own lock.
- **Effect:** only `smi-ingestion` was reinstalled. No tracked control file changed. `--active` was not used again.
- **Already reported:** the coordinator was told in result.question-2.md.
