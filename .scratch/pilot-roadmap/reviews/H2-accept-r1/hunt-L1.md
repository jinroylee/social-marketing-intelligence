# Hunt L1 (spec intent), H2-accept-r1, SHA 415e1c03ab4869731c4c2bfcf98908ca1f8b4efb

Subject: `git diff 7238df5 HEAD -- tools tests` (A1..A7). Baseline for PRE-EXISTING: b662c7a. Note: `tools/role_worktrees/` does
not exist at b662c7a (the whole tool is new), so no finding below is PRE-EXISTING.

## S01-RK-L1-1  MAJOR (proposed)  spec-intent / behaviour-change  A6 correction is incomplete for venv selection

- File: `tools/role_worktrees/runtime.py:14-23` (`SELECTIONS`, `managed_environment`); used by `execution.py:76-80` and `runtime.py:47`.
- Expected: accepted.md H2-A6: "Managed children must not inherit the caller's virtual-environment selection (VIRTUAL_ENV and any
  equivalent uv/venv selection variables) — the role's own environment is selected by the tool." Contract AC18: "The environment
  used for tests imports application modules from that role's pinned source path."
- Actual: `managed_environment` drops `VIRTUAL_ENV`, `CONDA_PREFIX` and four `UV_*` names, but keeps `PATH`. A caller started with
  `uv run` (the documented acceptance invocation, and `dbtest_lock.sh --managed`) has `<control>/.venv/bin` first on `PATH`. That is
  how a venv is "selected" for a bare command. So a managed `run -- python ...` (or `-- pytest ...`) resolves `python` to the
  control checkout's interpreter, which imports the control checkout's editable `src`, not the role's pinned source. No error, no
  warning; the result is silently a test of the wrong source. `uv run --locked ...` is not affected (uv prepends the role
  environment), which is why the documented check and attempt 5 pass.
- Reproduction 1 (function level, no database):
  `cd /private/tmp && REPO=<tree> python3 -B <scratchpad>/path_probe.py` (script builds a caller env `VIRTUAL_ENV=<control .venv>`,
  `PATH=<control .venv>/bin:$PATH`, calls `managed_environment`, runs bare `python -c "import sys,smi_ingestion;..."`). Output:
  ```
  VIRTUAL_ENV in managed env: False
  PATH first entry: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/src/smi_ingestion/__init__.py
  ```
- Reproduction 2 (end to end, real managed review run through the wrapper):
  `PATH=/opt/miniconda3/bin:$PATH .scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -c "import sys,smi_ingestion,os;print('prefix',sys.prefix);print('module',smi_ingestion.__file__);print('VIRTUAL_ENV' in os.environ)"`
  stdout.log:
  ```
  prefix /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv
  module /Users/makinarocks/workspace/personal/social-marketing-intelligence/src/smi_ingestion/__init__.py
  False
  ```
  Control, same layout, same generation, `-- uv run --locked python -c ...` (correct):
  ```
  prefix /Users/makinarocks/smi-h2/environments/review/197e8844d9ed4b0aac5b06416e1616d2
  module /Users/makinarocks/smi-h2/sources/review/197e8844d9ed4b0aac5b06416e1616d2/tree/src/smi_ingestion/__init__.py
  ```
- Instances: every managed `run` whose command is not `uv run`/an explicit interpreter path (`execution.run`, all roles); the same
  `PATH` is also given to `Runtime.prepare` (uv sync / npm ci / import probe; the probe uses an explicit `environment/bin/python`, so it is not affected).
- Not decided before; the tests added for A6 (`test_role_worktrees_evidence.py`) only model the uv `VIRTUAL_ENV` warning, never `PATH`.
- Note: our own review instructions give `dbtest_lock.sh --managed review -- <command>` with bare pytest as an example form.

## POTENTIAL RISK P1 (MINOR)  spec-intent  AC18 text versus the post-freeze sync, not covered by contract/constraints

- `layout.py:186-191` and `runtime.py:39-77`: for readers `uv sync --locked` is run again after `enforce`/`modes` (post-freeze).
  AC18 says "Locked Python/Node dependencies are prepared before freezing each reader". The implementor's own fix summary
  (H2-accept-fix5) records the deviation ("re-sync runs after the freeze ... writes only to the external environment and cache"), but
  the contract (no R-row, AC18 unchanged) and `H2-constraints.md` carry no matching decision. Behaviour checked and fine: the freeze
  promises are not weakened (`self.validate(role,state)` runs after the settle step and `dependency_signature(base)` is taken after
  it; a managed run after creation left `bytecode/`, `uv-cache/`, log only, source unchanged; three successive managed runs on this
  generation printed no uv text before the first byte). So: a contract/decision record is missing, not a defect in behaviour.
- Related, unchanged line: `Runtime.prepare` runs uv (and so the project's PEP 517 build backend) with the full inherited env,
  including all three role credential bindings (`managed_environment(os.environ)` keeps `H2_*_DB`). The settle step runs this a second
  time after the freeze. Constraint 8 speaks of the managed child, not of preparation, so this is only a risk to confirm.

## POTENTIAL RISK P2 (MINOR)  test isolation

- `tests/foreign_advisory_support.py` `overlap_two_runs` failure path terminates `pids` filtered by `usename = current_user` only
  (foreign sessions live in `postgres`, so a database filter is impossible). If both roles use the same database user and a recorded
  pid was already closed and reused by the other suite's backend, that backend would be signalled. Only on an already-failing path;
  no reproduction (needs pid reuse); not rated a finding.

## Checked, no defect found (probes)

- A1: `database.lease` now starts the helper with `-B` and without `PYTHONPYCACHEPREFIX`. Managed runs on the review generation:
  `run_id`s `review-20261119204833-10665`, `-20261119205017-12091`, `-20261119205033-12657`, `-20261119205046-13104` all exit 0,
  origin child, lock_probe receipt matches (three acquisitions true, fourth_review false, cleanup true). Run directories contain only
  `bytecode`, `uv-cache`, `result.json`, `stdout.log`. Only `database.py` launches an interpreter before output exists (`git grep Popen|sys.executable`).
- A2: `tests/test_role_worktrees.py::test_R70_R116...` change only adds `env=managed_environment(os.environ)` to the stand-in child
  (hermetic, matches execution.run); the child still asserts the OVERRIDES are absent; the product-level assertion that managed
  children never see OVERRIDES is the separate test at `test_role_worktrees.py:709` (unchanged). Attempt-5 evidence: both suites 3112 passed under managed runs.
- A3: `role_pytest` (acceptance.py:20-29): escaped env bin path, name restricted to `python`, `python3`, `python3.N`, entry must
  exist in that bin, `-m pytest` followed by end/space only. Tests cover python/python3/python3.X across both roles with real
  children, an interpreter outside the env, the other role's interpreter, a non-pytest script, `-m pytest_stand_in`. Attempt-5
  evidence: `overlap_witness.pytest_children` review 94779 / validator 94774, `complete: true`.
- A4/A5: every corrected site filters to its own database (`pid IN (... datname=current_database())` or `database=` oid) and
  all five count sites call `pg_stat_clear_snapshot()` before reading `pg_stat_activity` in the long transaction. The new
  `mutation.done()` exit does not weaken the assertion (a mutation that finished before the gate commit leaves `blocked` False,
  same failure message). Deadlines raised 5/8/10 -> 30 s (10 s for count sites unchanged).
- A7 (real, through the wrapper, scratch test outside the repository, `<scratchpad>/scratch_isolation.py`): (E1) a body that
  raises inside `foreign_waiters(937430, 3)` exits in under 5 s and leaves the same number of sessions in `postgres` as before;
  (E2) two separate OS processes enter `foreign_waiters(937430, 3)` at the same time against the review database server: both
  entered after 0.05 s and left after 3.06 s (`['entered 0.05\nleft 3.06\n', 'entered 0.05\nleft 3.06\n']`, `2 passed`). The repository's four
  `-k A7` tests: `4 passed, 28 deselected in 0.75s`. Other fixed-key users (`git grep` of pg_locks/pg_stat_activity/pg_advisory/
  dbname=postgres): remaining fixed keys are in each role's own database; `src/smi_tasks/execution.py:26` reads `pg_locks`
  cluster-wide but is anchored on the session pid and `objsubid=1`, so the foreign two-int locks (`objsubid=2`) cannot match.
  Unbounded waits: none in the new helpers (connect_timeout, lock_timeout, bounded waits, `shutdown(wait=False)`).
- Not run (not possible or not allowed): full suite; a concurrent two-role suite; any test needing a second role database.
