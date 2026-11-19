# Claude votes — H2-accept-r2 (review head 503f88b1d81e34e18cfbbb3ee637b07825fd5519)

Two fresh voters per candidate; each voted without seeing the other vote or the hunters' severity debate. C4 voter claude-1 was replaced once: the first instance was stopped by the lead after it hung on a `find /` shell; its vote was never delivered and is not counted.

## C1 — lexical-only comparison of the inherited VIRTUAL_ENV bin entry (runtime.py:33-45)
- claude-1: PRODUCT DECISION, MINOR, own repro. Reading A: the VIRTUAL_ENV bin must go under any spelling (symlink, case, `//`, relative). Reading B: "compare after path normalization" in constraint 40, accepted.md H2-A8, R140 and docs/development.md:472 means `os.path.normpath` (the docstring says so), and constraint 40 forbids searching for other virtual environments. Impact small: role bin is first, bare python/python3/pytest still resolve to the role; `uv run` writes VIRTUAL_ENV and PATH from one string. Repro: `s('/real/.venv/bin:/usr/bin','/roles/env','/link/.venv') -> /roles/env/bin:/real/.venv/bin:/usr/bin`; `s('//a/.venv/bin:/usr/bin','/role/env','/a/.venv') -> /role/env/bin://a/.venv/bin:/usr/bin`; `s('.venv/bin:/usr/bin','/role/env','/abs/.venv') -> /role/env/bin:.venv/bin:/usr/bin`.
- claude-2: NOT REAL (at most MINOR), own repro. The code does what the text says (lexical normalization); realpath or case folding would be a new requirement, not an A8 regression; documented flow cannot reach it. Same literal probe outputs as above; trailing-slash and `.` spellings are dropped.

## C2 — layout root containing the PATH separator splits the role bin entry (runtime.py:41-44)
- claude-1: REAL, MINOR, own repro. `s('/c/.venv/bin:/usr/bin','/tmp/a:b/venv','/c/.venv') -> /tmp/a:b/venv/bin:/usr/bin`: the role bin is two PATH entries, never an entry itself. `model.absolute` (model.py:123-128) accepts `:`; no document refuses or restricts it (R141 limits only non-ASCII). Relied on the hunter's p2.py for the end-to-end bare `python3` resolution. Not a product decision: no reading makes silent mis-resolution correct; fix (refuse `os.pathsep` at admission, or document) is open.
- claude-2: REAL, MINOR, own repro. Same function-level output; additionally `managed_environment` with PATH `/opt/homebrew/bin:/usr/bin:/bin` and role environment `$S/a:b/layout/env` gave PATH `$S/a:b/layout/env/bin:/opt/homebrew/bin:/usr/bin:/bin`, and `shutil.which('python3', path=...)` returned `/opt/homebrew/bin/python3`; control path `/tmp/ab/venv` gives `/tmp/ab/venv/bin:/usr/bin`. `model.absolute()` accepted `$S/a:b/layout` (a first attempt under `/var/folders/...` was refused for the `/var` symlink, not the colon). Did not run `uv venv a:b/venv`.

## C3 — inherited VIRTUAL_ENV that is a system prefix removes the system bin (runtime.py:43-45)
- claude-1: NOT REAL (MINOR if ruled otherwise), own repro. `VIRTUAL_ENV=/usr -> /roles/env/bin:/c/.venv/bin:/bin:/opt/homebrew/bin`; `/ -> .../usr/bin:/opt/homebrew/bin`; `/opt/homebrew -> .../usr/bin:/bin`. Dropping `normpath(VIRTUAL_ENV/bin)` is exactly constraint 40 / R140; "no removal of CONDA_PREFIX or system directories" reads as a ban on extra scrubbing heuristics next to "no search for other virtual environments"; input is unreachable via `uv run`; fails closed (`launch_failure`, same class as H2-AR1-C1); a fix needs a new rule constraint 40 excludes.
- claude-2: PRODUCT DECISION, MINOR, own repro. Same outputs (`VIRTUAL_ENV=/usr -> /roles/env/bin:/c/.venv/bin:/bin`, `/ -> ...:/usr/bin`, `/opt/homebrew -> ...:/usr/bin`). Reading (a): the "system directories" clause forbids separate scrubbing; the VIRTUAL_ENV rule wins, so operator misconfiguration. Reading (b): it is a hard guard, so the drop must not remove a system directory (MINOR gap). Text does not settle it; input contrived. Did not rerun the `git` FileNotFoundError probe.

## C4 — A8 tests lack bare `pytest`, real `uv run --locked python -c`, and explicit interpreter for two roles
- claude-1 (replacement): NOT REAL (at most a MINOR coverage observation), own repro. Ran `python3 -I -m pytest -p no:cacheprovider -q tests/test_role_worktrees_evidence.py -k A8` in a `git archive HEAD` copy: `17 passed, 10 deselected in 15.89s`. Constraint 40's test clause ("test-first, fails on the pre-correction head") holds (hunter mutation check: 14 of 17 fail without the PATH line). The accepted H2-A8 correction instruction names only the foreign-VIRTUAL_ENV bare-python test (`test_A8_managed_run_bare_python_uses_role_environment`, present), a no-VIRTUAL_ENV case and the A6 check.py-shaped child; all exist. R140's Test column is the acceptance/Validator run set, not a required suite shape; fix summary reports bare `pytest` and `uv run --locked` run by hand.
- claude-2: NOT REAL (MINOR), own repro. Same `17 passed, 10 deselected in 16.10s`. Same reasoning; adds that a bare-`pytest` test would need a console script in test environments built `with_pip=False`, extra scaffolding the spec does not request, and the PATH rule is role-independent and name-independent.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
