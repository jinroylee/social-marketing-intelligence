# H2-accept-fix2 report — H2-A2, H2-A3

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/20e6ab11eb9a4409bc6791eb9d92ca71/tree
$ git rev-parse HEAD
c2adbd116be6a53766dee3d90da43274646c1c73
$ git branch --show-current
integration/pilot-roadmap
```

## H2-A3 — overlap witness: Response: fixed
- Test commit: c95d3da — `test(H2): failing regression for A3`
- Fix commit: e838d28 — `fix(H2): A3 recognise each role environment interpreter name in the overlap witness`
- Fix: `tools/role_worktrees/acceptance.py` adds `role_pytest(args, interpreters)`, which matches `<role environment>/bin/<python|python3|python3.X> -m pytest` followed by a space or the end of the args. The name must be an entry of that role's own bin directory (lexists); its link target is not followed. `python_witness` uses it in place of the `.../bin/python -m pytest ` prefix check. The other conditions are unchanged: same run_id, two process groups, open python frames and live re-observation. One sentence added to docs/development.md.
- Tests (`tests/test_role_worktrees_accept.py`): real children run in their own process groups behind synthetic active leases. `-m pytest` resolves to a sleeping stand-in in the child's cwd.
  - Positive cases `(python,python)` (control), `(python3,python)`, `(python,python3)`, `(python3,python3.13)`: the witness returns both child PIDs.
  - Negative controls: an interpreter outside the role environment, the other role's interpreter, `python3 pytest.py` (not `-m pytest`) and `-m pytest_stand_in` each return None.
- Failing at c95d3da: `H2-accept-fix2-A3-failing.log`. The three non-`python` cases fail with `assert (None is not None)`; the control and the negatives pass (3 failed, 5 passed).
- Passing at e838d28: `H2-accept-fix2-A3-passing.log` (9 passed).

## H2-A2 — default suite inside a managed reader run: Response: fixed, pending exact human approval (guard TEST_CHANGE)
- Discovery: the full H2 test files were run under an outer environment built with `runtime.reader_environment`, the managed run's own construction (PYTEST_ADDOPTS cache redirect, PYTHONPYCACHEPREFIX, UV_*, RUFF_CACHE_DIR). Only `test_R70_R116_acceptance_evaluator_uses_full_commands[None|overlap|child|counts|stage]` failed (5 failed, 836 passed), the same set as attempt 2. No other H2 test depends on the managed environment.
- Cause: R70's controlled runner launched the H1 `child_script` stand-in with the ambient `os.environ`. Inside a managed run that contains the run's `PYTEST_ADDOPTS` cache redirect, which the stand-in forbids. The product code is correct: `execution.run` must supply that redirect, and R67/R114 assert it.
- Test commit: a61a8d4 — `test(H2): failing regression for A2`. `test_A2_h2_suite_is_hermetic_under_a_managed_run_environment` runs R70 in a nested pytest whose environment is `reader_environment(...)`.
- Fix commit: 56179b6 — `fix(H2): A2 launch the R70 stand-in child without outer managed-run redirects`. The R70 stand-in child now gets `env=managed_environment(os.environ)`, the same inherited-override removal as `execution.run`. The stand-in's assertion about what children may inherit is unchanged.
- Failing at a61a8d4:
  - `H2-accept-fix2-A2-failing.log`: the nested run shows 5 failed.
  - `H2-accept-fix2-A2-managed-failing.log`: via `dbtest_lock.sh --managed implementor -- uv run --locked pytest -q tests/test_role_worktrees.py -k R70`, run_id implementor-20261118202345-39194, source_sha a61a8d4. The child was reached with a matching lock_probe; 5 failed, 1 passed; wrapper exit 1.
- Passing at 56179b6:
  - `H2-accept-fix2-A2-passing.log`: A2 + R70 7 passed; H2 suite 850 passed.
  - `H2-accept-fix2-A2-managed-passing.log`: run_id implementor-20261118202535-47979, source_sha 56179b6, status child, code 0; 6 passed, 179 deselected; wrapper exit 0.
- **Guard:** the fix edits an existing test, so the H1 guard reports `"tests/test_role_worktrees.py":547: TEST_CHANGE`. That diagnostic is the only one over c2adbd1..56179b6 (standalone guard, exit 1). It needs exact product-owner approval. I did not approve or bypass it. No guard-clean alternative exists:
  - Removing the managed PYTEST_ADDOPTS redirect would break the cache-redirect contract (R67/R114).
  - conftest.py and tools/check.py are protected.
  - tests/h1_support.py is a monitored helper.
  - A hidden os.environ mutation would be an evasion.

## Product recorder (writer worktree, at 56179b6, as instructed)
`uv run --locked python tools/check_record.py --label H2-accept-fix2` → exit 1, `CHECK_FAILED`. The guard (base a61a8d4) printed the TEST_CHANGE diagnostic above, and the python/node stages are not_run. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/56179b64612d-1795001888248608000-6ebc08dceb3f43f1a85a15a64b20754e.json`.

## H2 test files
`tests/test_role_worktrees*.py` at 56179b6: 850 passed in 723.78s.

## Not changed
- tools/role_worktrees/AGENTS.md: no edit needed.
- tests/test_operational_reviews.py (A4): untouched.
- Coordinator-owned paths: untouched.
- Nothing pushed, h1-trust not written, no H2_*_DB values read or printed.
- Real-layout commands were limited to the two allowed managed implementor pytest runs.
