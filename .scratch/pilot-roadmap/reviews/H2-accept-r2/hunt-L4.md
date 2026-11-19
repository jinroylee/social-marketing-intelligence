# Hunt L4 (contracts and drift), H2-accept-r2, subject H2-A8 (R140, constraint 40)

Head 503f88b. Diff hunted: `git diff 415e1c0 HEAD -- tools tests` (execution.py, runtime.py, two test files). docs/development.md read for comparison.

Findings: 2 (both minor). No finding in classes (b), (c), (e). Class (a) normalization gap and class (d) test gap are below.

## H2-R2-L4-1  doc-drift / contract gap  MINOR  tools/role_worktrees/runtime.py:33-45 (search_path)

Expected: constraint 40 and R140 say the child's PATH "has no entry for the `bin` directory of the inherited VIRTUAL_ENV (compare after path normalization)". docs/development.md:472 says "It also removes the entry for the `bin` directory of the inherited VIRTUAL_ENV from PATH". The text states no limit on how entries are compared.

Actual: search_path compares only `os.path.normpath` strings (runtime.py:43-44). A PATH entry that names the same directory by another spelling (symlinked parent, different case on the case-insensitive macOS file system) stays on PATH after the role bin. normpath does not follow symlinks and does not fold case. The doc does not say this.

Reproduction (probe in scratchpad, `PYTHONDONTWRITEBYTECODE=1 python3 probe.py`, run from the repo root; `p/link` is a symlink to `p/real`; scratchpad prefix shortened to `S`):

    symlink-entry  (PATH=S/p/link/.venv/bin:/usr/bin, VIRTUAL_ENV=S/p/real/.venv)
      -> /role/env/bin:S/p/link/.venv/bin:/usr/bin
    symlink-venv   (PATH=S/p/real/.venv/bin:/usr/bin, VIRTUAL_ENV=S/p/link/.venv)
      -> /role/env/bin:S/p/real/.venv/bin:/usr/bin
    case           (PATH=/Users/X/.VENV/bin:/usr/bin, VIRTUAL_ENV=/Users/x/.venv)
      -> /role/env/bin:/Users/X/.VENV/bin:/usr/bin
    relative-entry-vs-abs (PATH=<cwd>/.venv/bin:/usr/bin, VIRTUAL_ENV=.venv)
      -> /role/env/bin:<cwd>/.venv/bin:/usr/bin

Other forms are handled: trailing slash, `/v/x/../bin`, duplicate role bin, empty entry (kept), empty VIRTUAL_ENV (no drop), absent or empty PATH (unchanged), CONDA_PREFIX bin (kept; test_A8_path_keeps_the_inherited_conda_prefix_bin).

Effect: because the role bin is first, bare python, python3 and pytest still resolve to the role. A tool that exists only in the control environment, reached through such a spelling, still resolves to the control checkout's environment. `uv run` writes the same string to VIRTUAL_ENV and to PATH, so the documented invocation is not affected. This is a limit of the comparison rule, not a break of R140 for the documented case. Instances found: 1 (search_path). Label: low-probability, POTENTIAL RISK for real use; the literal output above is the probe result. If the Answerer's "path normalization" means normpath only, the fix is one doc sentence at docs/development.md:472.

## H2-R2-L4-2  contract-test-gap  MINOR  tests/test_role_worktrees_evidence.py:197-263 (A8 tests)

Expected: R140 requires, for each of implementor, review and validator, in turn: bare `python -c`, bare `pytest` on one test, the explicit interpreter, and `uv run --locked python -c`, each reporting prefix and module path. Constraint 40 says "a bare `python`, `python3` or `pytest` ... and a `uv run --locked` command". The neutral fix summary says 17 A8 cases cover bare python and python3, the explicit interpreter, the uv-shaped stand-in and PATH shape, and that the bare pytest and `uv run --locked` forms were checked by hand only.

Actual: no automated test runs bare `pytest` and none runs a real `uv run --locked` command. The "uv-shaped" test runs a stand-in script through `sys.executable`, not through a real `uv`, and not the `python -c` report form. The explicit-interpreter test is for the review role only. Only bare `python`/`python3` is covered for all three roles.

Reproduction:

    $ git grep -n "'pytest'\|\"pytest\"\|run','--locked'\|'uv'" -- tests/test_role_worktrees_evidence.py
    tests/test_role_worktrees_evidence.py:78:        command=[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
    tests/test_role_worktrees_evidence.py:127:    sync,=[call for call in calls if call[0][0]=='uv']
    tests/test_role_worktrees_evidence.py:226:    command=lambda run_id:[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',

(no line runs a bare `pytest` command in a managed run.) The A8 tests pass at the head: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -m pytest -p no:cacheprovider -q tests/test_role_worktrees_evidence.py -k A8` gave `17 passed, 10 deselected`. The role bin-first rule is also asserted directly (test_A8_path_*), so a regression that puts the control bin first would fail these tests. A regression that makes only `pytest` resolve elsewhere (for example a role environment without the dev group) would pass them. Instances: bare `pytest` (none), real `uv run --locked` (none), explicit interpreter for implementor and validator (none).

## Checked and not a finding

- Call sites: execution.run (execution.py:76), reader_environment (runtime.py:49) and Runtime.prepare (runtime.py:69) all pass the role environment. `git grep` shows no other `managed_environment` or `reader_environment` caller in tools/ (acceptance.py runs through execution.run; its subprocess calls are `ps` only). database.lease builds `clean` from the managed env, so the helper gets the new PATH but starts `sys.executable` explicitly. launch-failure, signal and lock-probe paths use the same `env`.
- A6 interaction: the new PATH logic prints nothing; the uv-shaped test checks `outcomes(...)` on stdout.log and events.jsonl; attempt-6 evidence frames match the log (review.events.jsonl offsets end at 7910). The witness reads `<environment>/bin` of the state, unchanged.
- Existing test edits: tests/test_role_worktrees.py:565 and tests/test_role_worktrees_evidence.py:112 only add the new required argument; no assertion weakened. (The fix summary lists these as exceptions to "tests that existed at base unchanged"; the correction instruction said no change to existing tests; this is a signature-forced edit, not a behaviour change.)
- AGENTS.md/CLAUDE.md: unchanged and does not state PATH behaviour, so no drift.
- docs/development.md:472: PATH sentences match the code for an absent or empty PATH, role bin first, CONDA_PREFIX untouched, other entries in order, and the list of variables not removed (UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE, RUST_LOG are not in SELECTIONS or OVERRIDES at runtime.py:11-16). Only the normalization limit in H2-R2-L4-1 is unstated. The ASCII layout path and "output before the first frame" sentences match R141 and constraints 41-42.
