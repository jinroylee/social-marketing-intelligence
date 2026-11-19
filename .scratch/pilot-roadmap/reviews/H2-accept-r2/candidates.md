# Candidates — H2-accept-r2 (subject: H2-A8 correction, R140, constraint 40)

Review head 503f88b1d81e34e18cfbbb3ee637b07825fd5519 (detached). Diff hunted: `git diff 415e1c0 HEAD -- tools tests` (execution.py, runtime.py, tests/test_role_worktrees.py, tests/test_role_worktrees_evidence.py).
Hunt files: hunt-L1.md, hunt-L2.md, hunt-L3.md (NO CANDIDATES + 2 potential risks), hunt-L4.md.

PRE-EXISTING check: `git ls-tree -r b662c7a -- tools` has no `tools/role_worktrees/` at all (`git grep managed_environment b662c7a -- tools` and `git grep VIRTUAL_ENV b662c7a -- tools` print nothing). The H2 product code does not exist at b662c7a, so no candidate can be present there; every candidate is tagged PRE-EXISTING: no. Decided-list check: `H2-decided.md` has no entry on PATH construction, normalization, or A8 test coverage; `H2-known-issues.md` lists H2-AR1-C1 (other uv variables) and H2-AR1-C3 (non-ASCII layout path) only, and states that H2-AR1-C2 (PATH) became H2-A8. No candidate was dropped as decided. C2 is about a colon, not non-ASCII, so it is not H2-AR1-C3.

Common probe prefix (read-only tree, run from the repo root):
`PYTHONDONTWRITEBYTECODE=1 python3 -I -c "import sys;sys.path.insert(0,'.');from tools.role_worktrees.runtime import search_path as s; ..."`

## C1 — lexical-only comparison of the inherited VIRTUAL_ENV bin entry
- Lens(es): L1 (H2-R2-L1-2), L2 (H2-R2-L2-3), L3 (H2-R2-L3-P1), L4 (H2-R2-L4-1)
- Tag: hostile-input / doc-drift; proposed severity MINOR (hunters label it POTENTIAL RISK: no failing real scenario for the documented `uv run`)
- File:line: tools/role_worktrees/runtime.py:33-45 (`search_path`, `os.path.normpath` only, lines 43-45); docs/development.md:472 states no limit
- PRE-EXISTING: no (code absent at b662c7a)
- Expected: constraint 40 / accepted.md H2-A8: "no entry for the `bin` directory of the inherited VIRTUAL_ENV (compare after path normalization)"; R140 "no control-checkout import". Normalization is named with "trailing slash, symlinks, relative or empty entries, duplicates, case" in the hunt classes.
- Actual: an entry naming the same directory by another spelling stays on the child's PATH after the role bin: symlinked parent, leading `//`, letter case (macOS case-insensitive volume), NFC vs NFD, relative entry vs absolute VIRTUAL_ENV. Bare `python`, `python3`, `pytest` stay shadowed by the role bin; only a name absent from the role environment resolves to the control checkout. With uv 0.9.10 `uv run` writes VIRTUAL_ENV and PATH from the same string (hunters checked through a symlinked directory), so reaching it needs an operator-set VIRTUAL_ENV.
- Reproduction (verbatim):
  ```
  s('/real/.venv/bin:/usr/bin','/roles/env','/link/.venv')  ->  /roles/env/bin:/real/.venv/bin:/usr/bin     (my re-run at head)
  L1:  '//a/.venv/bin:/usr/bin' with '/a/.venv'   -> /role/env/bin://a/.venv/bin:/usr/bin
       '.venv/bin:/usr/bin' with '/abs/.venv'     -> /role/env/bin:.venv/bin:/usr/bin
       '/A/.venv/bin:/usr/bin' with '/a/.venv'    -> /role/env/bin:/A/.venv/bin:/usr/bin
  L2:  VIRTUAL_ENV $S/linkdir/.venv | PATH entry $S/real/.venv
         child PATH -> $S/ab/venv/bin:$S/real/.venv/bin:/usr/bin:/bin ; caller-only-tool -> control-checkout-tool
       unicode NFD vs NFC -> '/roles/env/bin:/c/café/bin:/usr/bin'
  L4:  case (PATH=/Users/X/.VENV/bin:/usr/bin, VIRTUAL_ENV=/Users/x/.venv) -> /role/env/bin:/Users/X/.VENV/bin:/usr/bin
  ```
- All instances: `search_path` only; reached from all three call sites (execution.py:76, runtime.py:49, runtime.py:69).

## C2 — layout root containing the PATH separator splits the role bin entry
- Lens(es): L2 (H2-R2-L2-1)
- Tag: hostile-input; proposed severity MINOR
- File:line: tools/role_worktrees/runtime.py:41-44 (`own=os.path.join(environment,'bin')` then `os.pathsep.join([own,*kept])`); layout root acceptance at tools/role_worktrees/model.py:123-128 (`absolute` rejects only control characters, `..`, symlinks, non-absolute)
- PRE-EXISTING: no (code absent at b662c7a)
- Expected: constraint 40 / R140: the child's PATH has the role's environment `bin` first; bare `python`/`python3`/`pytest` execute from the role's environment.
- Actual: when the role environment path contains `:`, the role bin string is two PATH entries, so the role bin is not an entry. A bare `python3` then resolves to a third interpreter (neither role's nor caller's); with no interpreter on the rest of PATH it is a launch failure. No refusal, no warning. `uv venv a:b/venv` creates such an environment; stdlib `venv` refuses.
- Reproduction (verbatim):
  ```
  s('/c/.venv/bin:/usr/bin','/tmp/a:b/venv','/c/.venv')  ->  /tmp/a:b/venv/bin:/usr/bin      (my re-run at head; the role bin splits at ':')
  L2 p2.py (role env $S/a:b/venv, caller env bin first, /opt/homebrew/bin:/usr/bin:/bin after):
    PATH = $S/a:b/venv/bin:/opt/homebrew/bin:/usr/bin:/bin
    bare python prefix: /opt/homebrew/opt/python@3.14/Frameworks/Python.framework/Versions/3.14
    expected role env : $S/a:b/venv
    no-colon control   : $S/ab/venv
  ```
- All instances: any layout root and role, all three call sites; the preparation `uv sync` PATH gets the same split string.

## C3 — an inherited VIRTUAL_ENV that is a system prefix removes the system bin from PATH
- Lens(es): L2 (H2-R2-L2-2)
- Tag: hostile-input; proposed severity MINOR (contrived input)
- File:line: tools/role_worktrees/runtime.py:43-45
- PRE-EXISTING: no (code absent at b662c7a)
- Expected: constraint 40: "no removal of CONDA_PREFIX or system directories"; other entries keep their order so uv, git, npm and ps stay resolvable. (The literal rule "no entry for the inherited VIRTUAL_ENV's bin" conflicts with that sentence for this input; two readings.)
- Actual: the dropped set is `normpath(VIRTUAL_ENV/bin)` with no check that it names an environment. `VIRTUAL_ENV=/usr`, `/` or `/opt/homebrew` removes `/usr/bin`, `/bin` or `/opt/homebrew/bin`; `git` stops resolving and the run ends as `launch_failure`.
- Reproduction (verbatim):
  ```
  s('/c/.venv/bin:/usr/bin:/bin','/roles/env','/usr')  ->  /roles/env/bin:/c/.venv/bin:/bin      (my re-run at head)
  L2: managed_environment({'VIRTUAL_ENV':'/usr','PATH':'/c/.venv/bin:/usr/bin:/bin'},'/roles/env') -> /roles/env/bin:/c/.venv/bin:/bin ; FileNotFoundError: [Errno 2] No such file or directory: 'git'
      VE=/ -> '/roles/env/bin:/c/.venv/bin:/usr/bin' ; VE=/opt/homebrew -> '/roles/env/bin:/usr/bin'
  ```
- All instances: `search_path`, three call sites.

## C4 — the new A8 tests do not run bare `pytest` or a real `uv run --locked python -c`, and cover the explicit interpreter for one role
- Lens(es): L1 (H2-R2-L1-1), L2 (H2-R2-L2-4), L3 (H2-R2-L3-P2), L4 (H2-R2-L4-2)
- Tag: test-gap; proposed severity MINOR
- File:line: tests/test_role_worktrees_evidence.py:196-263 (A8 section)
- PRE-EXISTING: no (tests absent at b662c7a)
- Expected: R140 and constraint 40: for each of implementor, review and validator, a managed run executes bare `python -c` reporting prefix and module path, bare `pytest` on one test reporting the same, the explicit role interpreter, and `uv run --locked python -c`. Constraint 40 also lists `python3`.
- Actual: covered for all three roles: bare `python` and `python3`, and `python` with no inherited VIRTUAL_ENV. Not covered: bare `pytest` (test environments are `with_pip=False`, no `pytest` entry), real `uv run --locked python -c` (the "uv-shaped" test is a stand-in script run through `sys.executable`, review role only), the explicit interpreter for implementor and validator (the review-only test also passes on the old code). A regression that breaks only console-script resolution would pass. Behaviour itself is not shown wrong; the same PATH rule serves every bare name. The fix summary says bare `pytest` and `uv run --locked` were checked by hand outside the suite. Mutation check by L3: removing the PATH line gives `14 failed, 3 passed` in `-k A8` (the 3 are the explicit interpreter and absent/empty PATH cases); at head `17 passed, 10 deselected`. No existing H2 test was weakened (only the new second argument at tests/test_role_worktrees.py:565 and tests/test_role_worktrees_evidence.py:112).
- Reproduction (verbatim):
  ```
  $ grep -n "'pytest'" tests/test_role_worktrees_evidence.py        (exit 1; no bare pytest command in a managed run)
  $ git grep -n "'pytest'\|\"pytest\"\|run','--locked'\|'uv'" -- tests/test_role_worktrees_evidence.py
  tests/test_role_worktrees_evidence.py:78:        command=[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
  tests/test_role_worktrees_evidence.py:127:    sync,=[call for call in calls if call[0][0]=='uv']
  tests/test_role_worktrees_evidence.py:226:    command=lambda run_id:[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
  ```
- All instances: bare `pytest` (3 roles), real `uv run --locked` (3 roles), explicit interpreter (implementor, validator).

## Probes with no candidate (all four lenses agree)
Role bin first; VIRTUAL_ENV bin removed for trailing slash, `..`, doubled inner slash, relative VIRTUAL_ENV, duplicates and role-bin copies; CONDA_PREFIX bin kept; empty entries kept in order; absent and empty PATH left alone; VIRTUAL_ENV, CONDA_PREFIX and the four UV selection names absent; all three call sites pass the role environment and `git grep managed_environment` shows no other builder; the lease helper starts `sys.executable` by absolute path; launch-failure, signal and lock-probe paths reuse the same `env`; A6 (nothing printed before the first frame, frames match the log), overlap witness (`<environment>/bin/python* -m pytest` by full path) and lock-probe receipts unaffected; no existing H2 test weakened; docs/development.md:472 otherwise matches the code; earlier decided classes show no regression.
