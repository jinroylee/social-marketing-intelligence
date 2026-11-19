# Hunt L3 (composition and regression), H2-accept-r1, SHA 415e1c0

Scope: `git diff 7238df5 HEAD -- tools tests` (A1..A7). Probes ran in my own scratch dir only; nothing was written in REPO; no database was touched (no pytest run was needed; the records in inputs/ were used for the recorded results).
uv 0.9.10 from /opt/miniconda3/bin was used for probes on a `git archive` copy of pyproject.toml, uv.lock and src.

## S01-RK-L3-1 - MINOR - behaviour-change (incomplete A6 correction: caller `UV_*` variables still reach managed uv)

File:line: `tools/role_worktrees/runtime.py:13-26` (`OVERRIDES`, `SELECTIONS`, `managed_environment`); the same dict feeds `Runtime.prepare` (`runtime.py:47`), `reader_environment` (`runtime.py:27`) and `execution.run` (`execution.py:76`).

Expected: A6 correction instruction (reviews/H2-accept/accepted.md): "Managed children must not inherit the caller's virtual-environment selection (VIRTUAL_ENV and any equivalent uv/venv selection variables) - the role's own environment is selected by the tool", and the documented acceptance invocation must yield evidence whose frames match the log. Contract AC18: the test environment imports application modules from the role's pinned source path; mutable environments are external.

Actual: the fix removes a fixed list of six names (`VIRTUAL_ENV`, `CONDA_PREFIX`, `UV_PROJECT`, `UV_WORKING_DIRECTORY`, `UV_PYTHON`, `UV_PROJECT_ENVIRONMENT`). Other uv variables that select the environment or change what `uv run`/`uv sync` builds are still inherited by every managed child and by the dependency preparation. Three reproduced effects:

1. `UV_ISOLATED=1` makes `uv run` ignore `UV_PROJECT_ENVIRONMENT` and use an ephemeral environment under the cache directory. It prints uv install lines before `tools/check.py`'s runner starts, which is exactly the A6 RECORD_INVALID mechanism. It also runs the check outside the role's environment (AC18).
2. `UV_NO_EDITABLE=1` makes preparation install a copy of the project into the environment's site-packages, so application modules are no longer imported from the pinned source path (AC18); the run still passes.
3. `UV_FROZEN=1` makes both the preparation `uv sync --locked` and the child `uv run --locked` fail (`--locked` cannot be used with `--frozen`), so the role cannot be created or every run refuses/fails. `UV_NO_DEV=1` drops pytest and ruff from the environment.

Reproduction (probe commands and literal output; `<S>` is my scratch dir):

```
$ cd REPO && UV_ISOLATED=1 UV_NO_EDITABLE=1 UV_NO_DEV=1 UV_FROZEN=1 VIRTUAL_ENV=/x UV_PYTHON=/y \
    python3 -B -c "import os; from tools.role_worktrees.runtime import managed_environment as m; e=m(os.environ); print(sorted(k for k in e if k.startswith('UV_') or k in ('VIRTUAL_ENV','CONDA_PREFIX')))"
['UV_FROZEN', 'UV_ISOLATED', 'UV_NO_DEV', 'UV_NO_EDITABLE', 'UV_NO_ENV_FILE']
   (VIRTUAL_ENV and UV_PYTHON are dropped; the four above pass through)

# the child shape: uv run --locked with the tool's own UV_PROJECT_ENVIRONMENT, cwd = project
$ UV_PROJECT_ENVIRONMENT=<S>/e3 UV_CACHE_DIR=<S>/cache UV_NO_CONFIG=1 uv run --locked python -c "import sys;print(sys.prefix)"
<S>/e3
$ UV_ISOLATED=1 <same> uv run --locked python -c "import sys;print(sys.prefix)"
Installed 10 packages in 7ms                      <- uv output before the runner's first byte
<S>/cache/builds-v0/.tmp5qazQ3                    <- not the role environment

$ UV_NO_EDITABLE=1 UV_PROJECT_ENVIRONMENT=<S>/e1 uv sync --locked --no-config --project src ; <S>/e1/bin/python -c "import smi_review;print(smi_review.__file__)"
<S>/p2/e1/lib/python3.12/site-packages/smi_review/__init__.py     (default: <S>/p2/src/src/smi_review/__init__.py)

$ UV_FROZEN=1 UV_PROJECT_ENVIRONMENT=<S>/e4 uv sync --locked --no-config --project src
error: the argument '--locked' cannot be used with '--frozen'
$ UV_NO_DEV=1 ... uv sync --locked ... ; <S>/e2/bin/python -c "import pytest"
ModuleNotFoundError: No module named 'pytest'
```

Every instance of the class found: `UV_ISOLATED`, `UV_NO_EDITABLE`, `UV_FROZEN`, `UV_NO_DEV` (also `UV_NO_DEFAULT_GROUPS` and `UV_NO_BUILD` fail uv with a flag error; `uv run --help` lists the other env-driven options `UV_NO_SYNC`, `UV_NO_SOURCES`, `UV_OFFLINE`, `UV_COMPILE_BYTECODE`, `UV_INDEX_*`, `UV_CONFIG_FILE`; these did not break the probe but are in the same inherited set).

What is new versus decided/accepted: the decided list (H2-decided.md) has no entry on uv variables; A6 (accepted.md) asked for "any equivalent uv/venv selection variables" and the fix is a fixed six-name list. The evidence in inputs/ (attempt at 415e1c0) is valid only because the acceptance caller had none of these set. Not a regression of the recorded run; a gap in the accepted correction.

Possible direction (not prescriptive): drop the whole `UV_*` namespace except what the tool sets itself, or add the output/selection-changing ones (`UV_ISOLATED`, `UV_NO_EDITABLE`, `UV_FROZEN`, `UV_LOCKED`, `UV_NO_DEV`, `UV_NO_GROUP`, `UV_NO_DEFAULT_GROUPS`, `UV_NO_SYNC`, `UV_NO_BUILD`, `UV_CONFIG_FILE`).

## Checked and found sound (no finding)

- (a) A1: `lease` now starts the helper with `-B` and without `PYTHONPYCACHEPREFIX`; `execution.run` still raises `run_id_used` before the lease, `starting_pool` and receipts are unchanged. The A1 test drives the real `database.lease` pool with a real interpreter subprocess; its bytecode assertions are not vacuous (`dont_write_bytecode is True`).
- (a) A6 env: `reader_environment` and `execution.run` set `UV_PROJECT_ENVIRONMENT` after `managed_environment`, so dropping it from the inherited set does not unset it for the child; `uv run` under 0.9.10 also exports its own `VIRTUAL_ENV`/`UV`/`UV_RUN_RECURSION_DEPTH` to its children, which is harmless here.
- (b) Settle sync after the freeze: `enforce(source)` does `modes(source,True)` then `modes(source,False)` (permissions.py:28-62), which updates the ctime of `pyproject.toml` and `src`; I reproduced the first-run rebuild on a frozen copy (`Building smi-ingestion ... Uninstalled 1 package ... Installed 1 package` on the first `uv run --locked`, none after a re-sync). The re-sync runs with the external `UV_CACHE_DIR`/`UV_PROJECT_ENVIRONMENT`, writes nothing into the frozen source (it succeeded on a copy chmod 555/444), runs before `self.validate` computes `dependency_signature`, and failure follows the existing `dependency_setup` refusal and cleanup path. Nothing the freeze promised (read-only source, signature, node_modules fingerprint) changes. AC18 ("prepared before freezing") is still met: the first install precedes the freeze; the re-sync is an audit that re-records freshness in the external environment. Nothing later in `validate` (read-only git and stat calls) changes those ctimes. Note for the record: contract AC18 wording is not amended for the post-freeze sync (the fix summary notes it); this is a doc/contract-wording matter, not a behaviour defect.
- (c) `role_pytest`: matches only `<this role's env>/bin/python[3[.N]] -m pytest[ ...]` and requires the name to exist in that bin directory; the four negative cases (outside interpreter, other role, `pytest.py` script, `pytest_stand_in` module) are real child processes. The evidence shows `overlap_witness` with both pytest pids and `complete: true`. A nested `python3 -m pytest` started by the A2 test inside the suite is in the same process group and would also match, but the main pytest is alive in the same window, so the witness is not weakened. The A1/A3 lock-probe receipts are untouched by the diff and `receipt_matches` still passes in the evidence.
- (d) Own-database filters: every `pg_locks`/`pg_stat_activity` probe in tests that matches a fixed key now filters to the current database (`git grep` over tests/tools/src: the only remaining unfiltered probes use a specific own backend pid: test_alert_investigations.py:389, test_monitoring_promotion.py:208/357, test_ranked_recommendations.py:277/332, test_assistant.py:414, test_semantic_alerts.py:214). A7 helper: the holder lock is the two-int key (own backend pid, key), so two concurrent suites never share a lock; connect, acquire (`lock_timeout`), queueing, release and cleanup are bounded; `overlap_two_runs` bounds every step and only terminates backends it opened as `current_user`. Fixed keys elsewhere live in each role's own database. The `while ... and not mutation.done()` change is safe: the "unblocked" control tests keep the raced write in flight for 2 s, so they still fail with the original assertion messages.
- (e) No weakened assertion found. `test_R70_R116...` now passes `managed_environment(os.environ)` to the stand-in child; the child's inherit-check on the seven override variables is unchanged, and the A2 regression runs the test under `reader_environment` output and asserts `5 passed`.
- (f) No regression of H2-R1..R5 decided classes found in the diff (credential screen, path/containment, lifecycle, status/busy and receipt-on-mkdir-failure paths are untouched).

## POTENTIAL RISK (no reproduction, not findings)

- tests/test_current_comparisons.py:233/240 and tests/test_recommendations.py:175/188 keep fixed 10 s waits per phase, and several `blocked_by` helpers (test_alert_investigations.py:384, test_monitoring_promotion.py:352, test_ranked_recommendations.py:329) keep 5 s. A4 was a load-sensitive 5 s deadline on a loaded shared machine; these have the same shape but passed concurrently in the recorded runs (3112 passed in both roles).
- The legit A4/A5 tests still use `with ThreadPoolExecutor(...)`, which joins without a limit if a worker never ends. Pre-existing and out of the A7 helper's scope.
- `foreign_waiters`: if a waiter backend survives `pg_terminate_backend`, `ExitStack` closes its connection while a thread is still inside `execute`; the fix summary lists this as a noted limit.
