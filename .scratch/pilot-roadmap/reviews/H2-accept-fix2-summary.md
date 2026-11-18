# H2-accept-fix2 summary (H2-A2, H2-A3)

- tools/role_worktrees/acceptance.py: new `role_pytest(args, interpreters)`. `python_witness` matches `<role environment>/bin/{python|python3|python3.X} -m pytest` (the name must be an entry of that bin directory) instead of the `bin/python -m pytest ` prefix.
- docs/development.md: one sentence on the interpreter names the overlap witness accepts.
- tests/test_role_worktrees.py `test_R70_R116_acceptance_evaluator_uses_full_commands`: the stand-in child is launched with `env=managed_environment(os.environ)` (local import, comment). Guard: TEST_CHANGE at line 547, awaiting exact approval.
- tests/test_role_worktrees_accept.py: three new tests:
  - `test_A3_witness_recognises_each_role_environment_interpreter` (4 cases)
  - `test_A3_witness_still_refuses_other_processes` (4 cases)
  - `test_A2_h2_suite_is_hermetic_under_a_managed_run_environment`
- .scratch/pilot-roadmap/implementor/: H2-accept-fix2-report.md and these logs:
  - H2-accept-fix2-A2-failing.log, H2-accept-fix2-A2-passing.log
  - H2-accept-fix2-A2-managed-failing.log, H2-accept-fix2-A2-managed-passing.log
  - H2-accept-fix2-A3-failing.log, H2-accept-fix2-A3-passing.log
- Commits: c95d3da (A3 test), e838d28 (A3 fix), a61a8d4 (A2 test), 56179b6 (A2 fix), followed by this record commit.
- Recorder at 56179b6: CHECK_FAILED, exit 1 (guard TEST_CHANGE).
