# H2-accept-fix summary (H2-A1)

- tools/role_worktrees/database.py `lease`: the database helper is launched as `[sys.executable, '-B', <database.py>]`, and `PYTHONPYCACHEPREFIX` is removed from the helper environment in addition to `SMI_TEST_DATABASE_URL`. The docstring states this.
- tests/test_role_worktrees_accept.py (new): `test_A1_real_helper_launch_leaves_run_output_to_the_tool` drives `execution.run` with the default `database.lease` pool. A wrapper interpreter adds a `sitecustomize` that replaces `psycopg.connect` with in-process lock namespaces. The test checks two completed child runs, receipt matching, result.json/stdout.log, lease release, the helper bytecode flags and a repeated-run-id refusal.
- .scratch/pilot-roadmap/implementor/: H2-accept-fix-A1-failing.log, H2-accept-fix-A1-passing.log, H2-accept-fix-report.md.
- Commits: 2da92af (test), 8a2d6c9 (fix), followed by this record commit.
- No changes to docs/development.md, tools/role_worktrees/AGENTS.md, execution.py or other modules.
