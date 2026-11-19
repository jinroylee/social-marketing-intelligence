NO CANDIDATES

Lens L4 (contracts and drift), hunt H2-accept-r1, review head 415e1c03ab4869731c4c2bfcf98908ca1f8b4efb.
Subject: `git -C $REPO diff 7238df5 HEAD -- tools tests` (A1..A7). No database test was run (see "Not run").

## Probes run

1. Read the whole diff of `tools/role_worktrees/{acceptance,database,layout,runtime}.py` and every changed/new test file.
2. Env-list agreement. `SELECTIONS` (runtime.py:16) = VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT.
   It agrees with: the docs/development.md paragraph (line 472), the accepted.md A6 instruction, the parametrised test
   `test_A6_managed_environment_drops_environment_selection` and `execution.run` (re-adds UV_PROJECT_ENVIRONMENT after
   `managed_environment`, execution.py:76-79). `Runtime.prepare` builds `uv_env` from `managed_environment(os.environ)` and the
   npm env derives from `uv_env` (same content as before). No other caller of `managed_environment` or `Runtime.prepare`
   (`git grep`). The helper env (`lease`) drops `SMI_TEST_DATABASE_URL` and `PYTHONPYCACHEPREFIX` and the helper runs `-B`
   (database.py:137-139); no other pre-output Python child exists (execution.py:73-95).
3. uv selection variables. `uv run --help` on uv 0.9.10 lists `[env: UV_PROJECT/UV_WORKING_DIRECTORY/UV_CACHE_DIR/UV_NO_CONFIG/...]`;
   `uv run --locked python -c ...` exports only `UV`, `UV_RUN_RECURSION_DEPTH`, `VIRTUAL_ENV` (+ inherited UV_*) to the child, so a
   documented `uv run ... accept_role_worktrees.py` caller hands VIRTUAL_ENV (stripped) and `UV`/`UV_RUN_RECURSION_DEPTH` (harmless) to a managed run.
4. Freeze versus settle (class b). Scratch probe (outside REPO), toy project with a `uv_build` backend:
   `uv sync --locked` -> `chmod -R a-w` project -> `uv run --locked python -c pass` printed `Building/Built/Uninstalled/Installed`
   (the A6 mechanism, confirmed); then `uv sync --locked` on the frozen project printed only `Resolved/Audited` and
   `find <project> -newer uv.lock` listed nothing; the next `uv run --locked` printed nothing. So a post-freeze sync on a read-only source
   writes nothing into the source domain, only into the external environment. In `layout._prepare` (layout.py:186-193) the settle runs after
   `enforce(source)` and `modes(base, False)`, before `parent.chmod(0o555)`, and `self.validate(role, state)` (layout.py:199) still runs
   afterwards, so any source change by the sync would refuse `dependency_setup`/drift. `profile.dependencies` is computed after the settle.
   AC18 (contract line 47: "prepared before freezing") is still met: dependencies are prepared before the freeze; the settle is an extra
   idempotent re-sync. docs/development.md:472 states the second sync; the contract text itself is unchanged (see risk R3).
5. Acceptance evidence (OUT/inputs/evidence.json, review.stdout.log, review.events.jsonl). Log size 7915 = `finish` offset 7915; first
   bytes are `comparison base=...` (no uv output before the runner frame); both roles `child`, code 0, 3112 Python / 49 Node passed,
   `overlap_witness.pytest_children` both set, both `lock_probe` receipts shape/identity-valid (attempt, request_role, bindings, three
   true acquisitions, `fourth_review` false, cleanup true). Receipts of the two roles share `observed_at`; I measured two concurrently released
   Python children (scratch script, 40 trials): equal `time.time()` in 1 of 40, so this is not by itself evidence of a shared observation.
6. `role_pytest` (acceptance.py:20-28). Pattern `^<env>/bin/(python(3(.N)?)?) -m pytest( .*)?$` plus `lexists(<env>/bin/<name>)`. Env path is
   regex-escaped and followed by `/bin/`, so a sibling generation (`gen2`) or another role's environment cannot match; `python -m pytest_x`
   does not match; `-c ... -m pytest` does not match. Tests `test_A3_witness_*` cover 4 name pairs and 4 refusals with real child processes.
7. Concurrency of the foreign-database holder (class d). `tests/foreign_advisory_support.py::foreign_waiters` locks the two-int key
   `(holder backend pid, key)` in `postgres`; backend pids are unique among live sessions, so two concurrent suites hold different locks;
   `pg_locks.objid = key` still matches key-only probes. Checked every `pg_locks`/`pg_stat_activity`/`pg_advisory`/fixed-key use in `tests/`
   (`git grep`): all A4/A5 observation sites are filtered to the own database (`pid IN (... datname=current_database())` or
   `database=<own oid>`); the remaining unfiltered `pg_blocking_pids(pid)` probes (test_alert_investigations.py:389,
   test_monitoring_promotion.py:208/357, test_ranked_recommendations.py:277/332, test_assistant.py:414) are anchored to a concrete backend pid and cannot
   see another suite's sessions. Each fixed advisory key (937430/1/2/8, 140014, 150015, 937490, hashtext keys) is taken inside the suite's own role
   database via the per-test schema fixture, never in `postgres`. Wait bounds in the helper: connect_timeout 10 s, holder `lock_timeout` 10 s,
   queueing 10 s, release 10 s, cancel then terminate 5 s each, `pool.shutdown(wait=False)`; `overlap_two_runs` bounds every step at 10 s and
   terminates only recorded pids of `current_user`. No unbounded wait found in the new tests (`witnessed.start` 30 s, A2 nested pytest `timeout=300`).
8. Weakening (class e). Each A4/A5 edit keeps its assertion text (`assert blocked, '...escaped...'`, `raise AssertionError('...did not reach...')`);
   the `and not mutation.done()` exit only ends the wait early when the racing write finished, which leaves `blocked` False and the original
   assertion fires (also exercised by the `*_unblocked_*_still_fails` and `*_needs_its_own_writer` controls). Deadline growth 5/8 s -> 30 s is a
   bound, not a relaxation. `test_R70_R116...` stand-in now receives `managed_environment(os.environ)`; the child's assertion on the seven
   override names is unchanged.
9. Decided-class regression sweep (class f): no change to model.py credential screen, projection, status/admission, receipts, run_id or path
   refusals; `run_id_used` and pre-child output refusal paths are untouched (execution.py has no diff); test_A1 asserts the repeated
   `run_id_used` refusal still holds.
10. Docs against code (lens core): docs/development.md lines 472 and 480 (post-freeze sync, removed variables, witness interpreter names
    `python`/`python3`/`python3.X`) agree with runtime.py and acceptance.py. `tools/role_worktrees/AGENTS.md` and its `CLAUDE.md` symlink make no statement
    about the settle, the selection list or the witness names, so there is nothing to contradict (PROTECTED_CHANGE is expected and not a finding).

## Not run

- The A4/A5/A7 isolation tests and the A1/A3/A6 test files were not re-run: REPO is read-only and the DB wrapper path was not needed for a
  contracts/drift hunt; I relied on the check records (3702f58, 060cd3e), the fix summaries and the attempt-5 evidence. No PostgreSQL connection was made.

## POTENTIAL RISKS (no literal reproduction; not candidates)

R1. `managed_environment` is a denylist. Other uv variables listed by `uv run --help` that change what uv selects or installs and are still inherited:
    UV_MANAGED_PYTHON, UV_NO_MANAGED_PYTHON, UV_NO_EDITABLE, UV_NO_DEV, UV_NO_GROUP, UV_NO_DEFAULT_GROUPS, UV_NO_SOURCES, UV_NO_BUILD_ISOLATION,
    UV_FROZEN, UV_NO_SYNC, UV_COMPILE_BYTECODE, UV_OFFLINE, UV_PYTHON_INSTALL_DIR, UV_PYTHON_PREFERENCE. A value that differs between the (earlier)
    `create`/`refresh` invocation and the later managed `run` can make the child's first `uv run` reinstall and print before the runner frame, the same
    symptom as A6. I could not reproduce this without network access to a real dependency set, and the accepted A6 instruction names only VIRTUAL_ENV and
    "equivalent selection variables". docs/development.md:473 ("leaves nothing for uv to report before the runner of tools/check.py starts") is therefore
    stronger than the code guarantees for those variables.
R2. `python_witness` still takes the first matching pid of the group in `ps` order (acceptance.py:51-55). Nested `sys.executable -m pytest` children of the
    suite (tests/test_h1_corrections.py:15, test_h1_round2.py:221, test_h1_round3.py:84, test_role_worktrees_round1.py:97 and the new A2 test) share the
    role's process group and, after the A3 change, also match `role_pytest` (they use `<env>/bin/python3`). The main pytest normally has the lower pid, so the
    first match is the main process; after pid wraparound a short-lived nested pytest could be recorded as the witness. The live re-observation (line 61-63)
    only checks that the recorded pid is still alive. No reproduction.
R3. Contract AC18 and the R67 row still say "prepared before freezing"; only docs/development.md and the fix summary mention the extra post-freeze sync.
    Behaviour is compatible (probe 4); the text is not amended in the contract.
