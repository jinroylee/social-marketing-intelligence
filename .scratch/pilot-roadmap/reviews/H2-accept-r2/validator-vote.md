# Validator vote — H2-accept-r2 (subject: H2-A8 correction, R140, constraint 40)

Activation: cwd `/Users/makinarocks/smi-h2/sources/validator/d2d5d6cef72f4d5bb3c56e0d0675162d/tree`, HEAD `503f88b1d81e34e18cfbbb3ee637b07825fd5519` (= pinned SHA), branch: empty (detached).
Diff read: `git diff 415e1c0 HEAD -- tools tests` (runtime.py +30, execution.py 1 line, two test files). All probes are pure-function calls of `tools.role_worktrees.runtime` (no database), run from the read-only tree with `PYTHONDONTWRITEBYTECODE=1 python3 -I`; uv probes used `/opt/miniconda3/bin/uv` (0.9.10) on a scratch project in the session scratchpad, which I deleted afterwards. I wrote nothing in the tree. I did not rerun the suite, because the check records (060cd3e, b6f8137) and the attempt-6 evidence do not disagree with my probes.
PRE-EXISTING: no for all candidates (`tools/role_worktrees/` does not exist at b662c7a, as candidates.md shows).

## C1 — the VIRTUAL_ENV bin entry is compared lexically only — REAL, MINOR

The comparison is `os.path.normpath` only (runtime.py:43-45). My own repro at head:
```
C1 symlink: s(S/real/.venv/bin:/usr/bin, /roles/env, S/link/.venv) -> /roles/env/bin:S/real/.venv/bin:/usr/bin
C1 case   : s(/Users/X/.VENV/bin:/usr/bin, /role/env, /Users/x/.venv) -> /role/env/bin:/Users/X/.VENV/bin:/usr/bin
C1 //     : -> /role/env/bin://a/.venv/bin:/usr/bin       C1 relative: -> /role/env/bin:.venv/bin:/usr/bin
```
I also reached it through the documented `uv run` with a realistic shell state, not only with a hand-set VIRTUAL_ENV. I activated the project venv through a symlinked project directory (`VIRTUAL_ENV=$S/projlink/.venv`, `$S/projlink/.venv/bin` first on PATH), then ran `uv run` there and called `managed_environment(os.environ,'/roles/env')` in the child. uv canonicalized VIRTUAL_ENV to `.../proj/.venv`, so the code dropped that entry, but the activated spelling stayed:
```
VE ...scratchpad/proj/.venv
['/roles/env/bin', '/scratchpad/projlink/.venv/bin', '/opt/homebrew/bin', ...]
```
(With no prior activation, uv 0.9.10 writes VIRTUAL_ENV and PATH[0] with the same canonical string, so the plain documented case is clean.)
Constraint 40 and accepted.md H2-A8 say there is "no entry for the `bin` directory of the inherited VIRTUAL_ENV (compare after path normalization)". A symlink or case spelling names the same directory, so the requirement is not met. The impact is limited: the role bin is still first, so bare python/python3/pytest still resolve to the role's environment. Only a name that is absent from the role environment falls through to the caller's venv. MINOR.

CORRECTION INSTRUCTION (if accepted):
- Behaviour: in `search_path`, drop every PATH entry whose directory is the same directory as `<VIRTUAL_ENV>/bin`, and do the same for copies of the role bin. Compare by `os.path.realpath`, or by `os.path.samefile`/`(st_dev, st_ino)` when both exist. Keep `normpath` as the fallback for paths that do not exist.
- Resolve a relative entry against the cwd of the managed child, or, if you do not resolve it, keep it and document that. Do not resolve CONDA_PREFIX or other entries. Keep the order of the remaining entries.
- Regression test first: `tests/test_role_worktrees_evidence.py::test_A8_path_drops_virtual_env_bin_named_through_symlink`. Input: tmp `real/.venv/bin` and symlink `link -> real`; PATH=`<tmp>/real/.venv/bin:/usr/bin`, VIRTUAL_ENV=`<tmp>/link/.venv`. Expected: `<role>/bin:/usr/bin`. Add a parametrized case with the swapped spellings (PATH has the link, VIRTUAL_ENV is real). The test fails at 503f88b.
- Scope: only `search_path` and the docstring, plus a docs/development.md sentence if needed. Do not search PATH for other virtual environments. Do not change the six selection names or tools/h1/. Do not change the absent or empty PATH rule.

## C2 — a layout root that contains `:` splits the role bin — REAL, MINOR

My own repro: `s('/c/.venv/bin:/usr/bin','/tmp/a:b/venv','/c/.venv') -> /tmp/a:b/venv/bin:/usr/bin`. The child then has no PATH entry for the role bin, so a bare `python` resolves to some later interpreter and no warning is given. `model.absolute('<scratch>/a:b')` accepts the path (it prints `absolute ok`), and layout.py:45/172 derive the environment from `config.root`. A POSIX PATH cannot represent this directory, so the R140/constraint 40 invariant "role bin first" fails without a message. This is hostile or unusual input (stdlib `venv` refuses it), so MINOR.

CORRECTION INSTRUCTION (if accepted):
- Behaviour: refuse a layout root that contains `os.pathsep`, with exit 2 `invalid_input`, at layout admission. This refusal applies to the layout root. It is not a refusal of bare commands, so constraint 40's "no refusal of bare commands" still holds. Do not echo the value.
- Regression test first: `tests/test_role_worktrees.py::test_A8_layout_root_with_path_separator_is_refused`. Input: a layout.json whose root is `<tmp>/a:b`. Expected: `Refused(2,'invalid_input')` from create and status, and no state written. The test fails at 503f88b.
- Scope: the layout/model admission check and a docs/development.md sentence. Do not change `search_path` and do not add PATH quoting. Existing layouts without `:` must not change.
- If the product owner prefers to support such roots, that is a PRODUCT DECISION, because no PATH value can carry them.

## C3 — VIRTUAL_ENV=/usr removes /usr/bin — NOT REAL

The probe at head reproduces the function output: `s('/c/.venv/bin:/usr/bin:/bin','/roles/env','/usr') -> /roles/env/bin:/c/.venv/bin:/bin`. But this input is not reachable through the documented invocation. Every operator command in docs/development.md (lines 424 and 521-525) is `uv run --locked python tools/manage_role_worktrees.py ...`, and uv replaces a foreign VIRTUAL_ENV. My own probe:
```
VIRTUAL_ENV=/usr uv run ... -> warning: `VIRTUAL_ENV=/usr` does not match the project environment path `.venv` and will be ignored
VE ...proj/.venv
```
So the managed child inherits the project venv and never `/usr`. The input `VIRTUAL_ENV=/usr` names no virtual environment. Constraint 40's "no removal of ... system directories" excludes a search or removal policy. It does not cover an operator who bypasses `uv run` and sets VIRTUAL_ENV to a system prefix. If the result also fails, it fails closed (`launch_failure`).

## C4 — the A8 tests do not run bare `pytest`, a real `uv run --locked`, or the explicit interpreter for every role — REAL, MINOR (test-gap)

My own repro: `grep -n "'pytest'\|\"pytest\"" tests/test_role_worktrees_evidence.py` exits 1. The only `'run','--locked'` commands (lines 78 and 226) are stand-in scripts started through `sys.executable`, and only for the review role. `test_A8_explicit_role_interpreter_still_uses_role_environment` covers review only. It uses an absolute interpreter path, so it passes on the old code by construction.
R140 lists bare `pytest`, the explicit interpreter and `uv run --locked python -c` "for each of implementor, review and validator". Constraint 40 says "Regression is test-first". The fix summary says that bare pytest and `uv run --locked` were checked only by hand, and only for the implementor role. The code behaviour is not shown wrong: the same PATH rule serves every bare name. So this is a coverage gap, MINOR. No existing H2 test was weakened. The diff of the old tests changes only the new argument at tests/test_role_worktrees.py:565 and tests/test_role_worktrees_evidence.py:112.

CORRECTION INSTRUCTION (if accepted):
- Behaviour: no product change.
- Tests to commit:
  - `test_A8_managed_run_bare_pytest_uses_role_environment[role]`: give the test role environments a `pytest` entry point, for example by installing pytest into the fixture environment or by adding a `bin/pytest` console-script shim that runs the env interpreter. Run bare `pytest -q <one test file that prints sys.prefix and smi_ingestion.__file__>` in a managed run with the caller VIRTUAL_ENV bin first. Expected: `assert_role_selected` passes.
  - Parametrize `test_A8_explicit_role_interpreter_still_uses_role_environment` over all three roles.
  - `test_A8_uv_run_locked_python_uses_role_environment[role]`: a real `uv run --locked --offline python -c REPORT`. Skip it with a reason if uv or the locked environment is unavailable; it must not pass silently.
- Each new bare-name test must fail with the PATH line of `managed_environment` removed (show the failing log). The explicit-interpreter cases are controls and may pass on the old code.
- Scope: tests only. Do not change the existing tests or tools/h1/.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"NOT REAL","severity":"","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
