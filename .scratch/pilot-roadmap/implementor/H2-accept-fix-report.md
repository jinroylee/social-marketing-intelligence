# H2-accept-fix report — H2-A1

Response: fixed (finding confirmed; no SPEC CONFLICT).

## Commits
- Test commit: 2da92affec5a6cfa3be21a754fa3a6fc8af62dfe — `test(H2): failing regression for A1`
- Fix commit: 8a2d6c9e45539584c8195fc09fc2331e3b8b4682 — `fix(H2): A1 start the database helper without writing bytecode into the run output`

## Cause (verified)
`execution.run` puts `PYTHONPYCACHEPREFIX=<output>/bytecode` in the managed env. `database.lease` launched the helper (`sys.executable database.py`) with that env, so the helper's imports wrote bytecode under `<output>`, creating it. `output.mkdir(parents=True)` then raised FileExistsError, which became path_refusal `unavailable`.

## Fix
`tools/role_worktrees/database.py` `lease`: the helper is started as `[sys.executable, '-B', database.py]` and `PYTHONPYCACHEPREFIX` is dropped from the helper env (along with the existing `SMI_TEST_DATABASE_URL` removal). The helper writes no bytecode anywhere: not in the run output, other runs' outputs, the source tree or the tool tree. The managed child keeps the run's `PYTHONPYCACHEPREFIX`. run_id_used, pre-child ownership release and receipts are unchanged.

## Regression test
`tests/test_role_worktrees_accept.py::test_A1_real_helper_launch_leaves_run_output_to_the_tool`. It runs the real `database.lease` pool, which launches the real helper script through a real interpreter honouring the managed env (including `PYTHONPYCACHEPREFIX`). A wrapper executable adds only a `sitecustomize` that replaces `psycopg.connect` with in-process advisory-lock namespaces, so no real database is used. It asserts:
- two runs (probe-1, probe-2) reach the child with status child, code 0
- each `lock_probe` matches through `database.receipt_matches`
- result.json and stdout.log exist and the active lease is released
- each helper had `dont_write_bytecode` set and no pycache prefix inside the outputs
- a repeated run id still refuses `1 run_id_used`

- Failing on 2da92af (before the fix): `.scratch/pilot-roadmap/implementor/H2-accept-fix-A1-failing.log`. The test fails with `Refused: unavailable` raised at `execution.py:89` (`raise path_refusal(error)` after `output.mkdir`), the same mechanism as the acceptance finding.
- Passing on 8a2d6c9: `.scratch/pilot-roadmap/implementor/H2-accept-fix-A1-passing.log` (1 passed; H2 suite `tests/test_role_worktrees*.py`: 841 passed in 724.25s).

## Product recorder
`uv run --locked python tools/check_record.py --label H2-accept-fix` → exit 0, RECORDED, sha 8a2d6c9e45539584c8195fc09fc2331e3b8b4682, valid true; python 3061 passed / 0 failed / 0 errors / 0 skipped / 0 deselected; node 49 pass / 0 fail / 0 cancelled. Guard comparison base 2da92af printed no diagnostic (clean). The record is under the main repository harness root, `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/8a2d6c9e4553-1794995833665341000-8cc312a227514616ac72945065fa8767.json`. The recorder asked for no record files to be committed in this worktree.

## Docs
No documentation change. docs/development.md already says bytecode caches are external, and that still holds. tools/role_worktrees/AGENTS.md is unchanged, so no new human approval is needed.

## Limits observed
No create/refresh/remove/run/acceptance against /Users/makinarocks/smi-h2 and no real database. h1-trust was not written. No H2_*_DB value was read. Nothing was pushed.
