# H2-accept-fix5 report — H2-A6 (acceptance evidence RECORD_INVALID)

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/20e6ab11eb9a4409bc6791eb9d92ca71/tree
$ git rev-parse HEAD
9fc04d76ada5bf4e89d76408d77a601b005d7d09
$ git branch --show-current
integration/pilot-roadmap
```

## Diagnosis
In attempt 3, review stdout.log was 8482 bytes but the runner's `finish` frame was at offset 7899. `outcomes` requires the `finish` offset to equal the log size. The 583 extra bytes are exactly the pre-runner lines of attempt-3-review-log-head.txt; the validator log has the same lines:

| Bytes | Line(s) | Cause |
|---|---|---|
| 299 | `warning: \`VIRTUAL_ENV=<control>/.venv\` does not match the project environment path …` | 1. The managed child inherits the caller's VIRTUAL_ENV, as described in the finding |
| 114 + 114 + 29 + 27 = 284 | `Building smi-ingestion @ file://…/tree`, `Built …`, `Uninstalled 1 package in 1ms`, `Installed 1 package in 2ms` | 2. uv reinstalls the editable project on the first managed run (not in the finding) |

**Cause 1:** I probed uv 0.9.10 against a throwaway project, outside any layout:
- `VIRTUAL_ENV` that differs from `UV_PROJECT_ENVIRONMENT` prints the warning.
- `CONDA_PREFIX` and `CONDA_DEFAULT_ENV` print nothing.
- `UV_PYTHON` and `UV_PROJECT` change which interpreter or project uv selects (error or `--locked has no effect`).

**Cause 2:** uv records the ctime of an editable project's freshness keys (`pyproject.toml` and the `src` directory) in the installed `uv_cache.json`, and compares ctime, not mtime. In `layout._prepare`, `Runtime.prepare` runs `uv sync` first, and only then does the reader freeze (`enforce(source)`, `modes(base, False)`) chmod every source entry. The chmod changes ctime, so the first managed `uv run` in every new reader generation sees a stale install and reinstalls, printing into stdout.log. Observed:
- `environments/review/bd52302…/…/smi_ingestion-0.1.0.dist-info/uv_cache.json` holds timestamp 1795011344 (src 1795011342). These are the values written by the acceptance run's reinstall.
- The frozen `pyproject.toml` and `src` have mtime 1795011342 and ctime 1795011344.
- RECORD was rewritten at 23:16:34, the moment the acceptance run started.
- The writer (implementor) is never frozen. Its earlier managed runs (e.g. runs/implementor-20261118202535-47979) show only the VIRTUAL_ENV warning and no reinstall.

## Fix — 3702f581ecd7272de5b30a0c321e14bccf79ffd1 `fix(H2): A6 keep managed run logs framed for uv-launched checks`
- **`tools/role_worktrees/runtime.py`, environment selection:** a new `SELECTIONS` tuple (`VIRTUAL_ENV`, `CONDA_PREFIX`, `UV_PROJECT`, `UV_WORKING_DIRECTORY`, `UV_PYTHON`, `UV_PROJECT_ENVIRONMENT`) is dropped by `managed_environment`, next to the existing `OVERRIDES`. This covers managed runs, the database helper's environment, `reader_environment` and `Runtime.prepare`. Each of these sets its own `UV_PROJECT_ENVIRONMENT` where one is needed.
- **`tools/role_worktrees/runtime.py`, re-sync step:** `Runtime.prepare` now returns a `settle` step that repeats the same captured `uv sync --locked --no-config --project <source>` with the same uv environment. A failure refuses `dependency_setup`, as in prepare.
- **`tools/role_worktrees/layout.py`:** `_prepare` calls `settle()` once after the reader freeze and before publication. It is also called for the writer, where it is a no-op re-sync. A port that returns None (the controlled test runtimes) is unaffected. A settle failure follows the existing failed-preparation cleanup.
- **`docs/development.md`:** the managed-dependency paragraph now states the post-freeze re-sync, the removed selection variables, and that frames must account for every log byte.
- **Not touched:** `tools/h1/` (offset/size validation unchanged), `tools/role_worktrees/AGENTS.md`, every existing test, `PATH` and the child command.

**AC18 note:** AC18 says "Locked Python/Node dependencies are prepared before freezing each reader." Preparation still precedes the freeze. The post-freeze step only re-runs the same locked sync, so that uv's freshness record matches the frozen source's ctime; it writes only into the external environment and uv cache, and the source is unchanged (`validate` runs after it as before). A stricter reading that forbids any dependency step after the freeze would conflict with this fix. The alternative would be uv no longer keying on ctime, which the tool cannot control.

## Regression — ad0f2893db291bb626608f00c09494a53c0e016c `test(H2): failing regression for A6`
New file `tests/test_role_worktrees_evidence.py` (H2's own test files only):
- The real `execution.run` runs over a synthetic layout with a controlled pool.
- The child is a uv-shaped stand-in for `uv run --locked python tools/check.py --base … --events-file …`. It writes uv's VIRTUAL_ENV warning when VIRTUAL_ENV differs from UV_PROJECT_ENVIRONMENT. It writes uv's reinstall lines when the source's `pyproject.toml`/`src` ctimes differ from those recorded at install time. It then runs the real `tools.h1.events.Runner`.
- `FreshnessRecorded` is a controlled dependency port that records those ctimes at prepare time and again in its returned finishing step.
- Each run's evidence is checked with the unchanged `tools.h1.evidence.outcomes(stdout.log, frames, code)`.

The cases:
- `test_A6_first_reader_run_after_freeze_has_framed_evidence`: the first reader run after create (cause 2).
- `test_A6_foreign_virtual_env_is_not_inherited`: a warm-up run, then a run whose inherited environment carries a foreign VIRTUAL_ENV (cause 1).
- `test_A6_documented_invocation_environment_is_not_inherited`: the same, through `os.environ` (`inherited=None`), as acceptance does.
- `test_A6_managed_environment_drops_environment_selection[×6]`.
- `test_A6_runtime_resyncs_after_the_source_is_frozen`: the real `Runtime.prepare` with a faked `subprocess.run`. The returned step issues exactly the prepare-time uv sync call, and that call's environment has no VIRTUAL_ENV.

Failing on 9fc04d7 (log `H2-accept-fix5-A6-failing.log`): `10 failed in 6.20s`. The three run cases fail in `tools/h1/evidence.py:61` with `Invalid: RECORD_INVALID`; the others fail on the inherited key or the missing step.
Passing on 3702f58 (log `H2-accept-fix5-A6-passing.log`): `10 passed in 15.62s`.

## Verification at 3702f58
- `uv run --locked python -m pytest -q tests/test_role_worktrees*.py`: `860 passed in 675.94s` (850 before, plus 10 new).
- Managed proof run: **replaced by acceptance attempt 4, coordinator decision.** No proof run was made. dbtest_lock.sh runs the control checkout's tool code, which did not yet contain the fix. Attempt 4 runs the readers, so it covers both causes; an implementor run could show only cause 1.
- `uv run --locked python tools/check_record.py --base b662c7a346cda5e62b6013fac5a0904d6905162c --label H2-accept-fix5`:
  - exit 0, `check_record: RECORDED`
  - record: `.scratch/pilot-roadmap/harness/check-records/3702f581ecd7-1795015855480280000-6e056d398d5f4828bd64f52b0747d423.json`
  - sha 3702f581ecd7272de5b30a0c321e14bccf79ffd1, base b662c7a
  - guard clean
  - Python 3108 passed / 0 failed / 0 errors / 0 skipped; Node 49 pass / 0 fail; both stages completed; duration 2315 s

## Commits
ad0f289 (test), 3702f58 (fix), followed by this record commit (report, summary, logs).
