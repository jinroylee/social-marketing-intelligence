# H2 round 5 — hunter L3 (composition and regression)

Review head be6db2c (product code equals the working tree). Scope: correction diff a37308c..be6db2c plus accepted classes over b662c7a..be6db2c. Two candidates; both have literal reproductions. Probe files are outside the repo, in the L3 scratchpad (`test_probe_race.py`, `test_probe_cred.py`, `cred.py`), run as `PYTHONPATH=.:tests uv run --locked pytest -q -s -p no:cacheprovider --rootdir=/private/tmp -c /dev/null <file>`. They touch no database.

## H2-R5-L3-1 — status reports `active_or_stale` for a run that completed normally (inode checked, not liveness)

- Class: composition-order (status observation vs. run completion), behaviour-change. Severity: MINOR.
- Location: `tools/role_worktrees/layout.py:115-123` (new `Layout.status`), with `tools/role_worktrees/execution.py:106-125` (`stable_source` and `ownership.unlink()` on completion).
- Expected: contract R136 and constraint 36: stable managed runs keep status ordinary (ready); `active_or_stale` / recovery is for "stale or uncertain ownership" (docs/development.md line 372, AGENTS.md line 31: status "uses that locked ownership marker, never PID or age alone"). A run that finishes cleanly must never make status demand coordinator recovery.
- Actual: `status` does `os.open(active.json)` and later `flock(LOCK_SH|LOCK_NB)` on that descriptor, and treats a successful lock as "no live owner". If the run finishes between those two calls (the run does `ownership.unlink()`, then leaves `stable_source`, which closes the locked descriptor), status locks the already-unlinked inode, succeeds, and raises `Refused(1,'active_or_stale')`. Nothing is stale: the run succeeded and the path no longer exists. The descriptor's inode is never compared with the path (`os.fstat`/`os.stat` identity), and the existence check is not repeated after the lock. The coordinator is told to start the documented stale-recovery procedure for a clean run.
- The window is microseconds; the probe forces it with a hook after `os.open` (the same thing a coordinator poll landing at run completion would produce).
- Reproduction (`.../scratchpad/L3/test_probe_race.py`: the run executes in a thread with a controlled pool and child; `os.open` is wrapped so the run completes right after status opens `review.active.json`):
  ```
  STATUS_REFUSED 1 active_or_stale
  RUN_RESULT_CODE 0 owner_exists False
  FRESH_STATUS True
  ```
  The run exited 0, the ownership file is gone, a fresh status is ready, yet the in-flight status refused as stale.
- Decided-list relation: H2-R4-C5 (status during lifecycle) is decided and accepted as a correction. New evidence: the correction's own ownership check on the active marker races run completion (nothing in tests/test_role_worktrees_round4.py covers it; `test_C5_status_during_stable_managed_run` only polls once mid-run).
- Other instances: the same open-then-lock pattern exists only here (`layout.py:116-123`). The `leases/<role>.lock` file is never unlinked, so it has no equivalent.

## H2-R5-L3-2 — correction's bracket handling leaves a password assignment glued to a stray `]` or `[` unscreened

- Class: hostile-input (credential screen), registry/doc claim drift. Severity: MINOR.
- Location: `tools/role_worktrees/model.py:114-115` (`credential_token`). The lookbehind `(?<![A-Za-z0-9_\[\]-])` still exempts any name preceded by a bracket character, and the new `re.sub(r'\[[^\[\]]*\]','',value)` only deletes balanced innermost pairs.
- Expected: docs/development.md (text added in this correction): "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened." A `password=` assignment that is not inside a balanced `[...]` span is outside any literal span. Round-4 C1 (decided, accepted) treated glued forms as credentials.
- Actual: an unbalanced `]` or `[` directly before the key name hides it, and the command is accepted by the CLI and by `execution.run`.
- Reproduction (`.../scratchpad/L3/cred.py`, `test_probe_cred.py`):
  ```
  'x]password=secret' False
  'x[password=secret' False
  '[[x]password=secret]' False
  'a[b]password=secret' True
  '--password=[s]' True
  'tests/t.py::t[password=1]' False        (intended literal id; correct)
  ```
  CLI `run ... -- cmd <token>` (review role created, no DB env):
  ```
  TOKEN 'x]password=secret' EXIT 1 {"origin": "tool", "status": "database_unavailable", "code": 1}
  TOKEN 'x[password=secret' EXIT 1 {"origin": "tool", "status": "database_unavailable", "code": 1}
  TOKEN 'x password=secret' EXIT 2 {"origin": "tool", "status": "invalid_input", "code": 2}
  TOKEN '--password=secret' EXIT 2 {"origin": "tool", "status": "invalid_input", "code": 2}
  TOKEN 'a[b]password=secret' EXIT 2 {"origin": "tool", "status": "invalid_input", "code": 2}
  ```
  The stray-bracket tokens pass the screen (the exit 1 comes later, from the missing database binding) while the balanced and unbracketed forms exit 2.
- Pre-existing note: the same strings are accepted at a37308c (bracket characters were already in the old lookbehind class), so this is not a regression of the correction; it is a gap the correction's doc claim and its bracket logic leave open. Same class instances: the identical `credential_token` also guards `absolute()` (layout, holdout, roles file, external inputs and persisted paths), so `/abs/x]password=secret/layout` is screened no better.

## Probes that found nothing (composition/regression)

- `cli.main` syntax-before-layout ordering (R135): SHA grammar uses the same `[0-9a-f]{40}` as `revision()`, so uppercase and short SHAs keep exit 2 as before; wrong-object and absent-commit outcomes unchanged; `status` of a missing layout still exits 0 present=false.
- `Layout.status` callers: `acceptance.accept` (pre-check and post-check): the post-check `status` is evaluated only after `result['code']==0`, so refused/recovery runs still skip it exactly as before; `create`/`refresh` return `_status` under their existing admission; `Layout.admission` now yields the stream and all callers use it as a plain context manager.
- `starting_pool` merge of the old inner `except (Refused,OSError)`: pre-observation failures keep `receipt=None` and unlink ownership, pre-child sibling failures keep the observed receipt, and ownership stays recovery_required; no changed result for existing paths.
- `stable_source` EX->SH conversion: concurrent `run`, `refresh`, `remove` on the same role still exit 1 `busy` during a run; other roles unaffected; the `finally` rewrite makes the ownership file an unlocked inode, so status reports `active_or_stale` after a lost-lease refusal.
- `writer_holdout_links` host-symlink traversal: `project(...,'implementor',be6db2c)` on the real repository (44 tracked symlinks) returns OK with the same runtime at a37308c and be6db2c (0.49 s each); unrelated missing/blocked/looping/overlong targets keep their compatibility, NUL targets refuse unsafe_link before checkout.
- Documentation vs code for the new `docs/development.md` and `tools/role_worktrees/AGENTS.md` paragraphs (status busy during preparation/publication/cleanup, no artifacts created by status, host traversal, NUL refusal): consistent with the code read.
- PROTECTED_CHANGE guard diagnostics on `tools/role_worktrees/AGENTS.md` and `CLAUDE.md` are expected; no other guard diagnostic was observed in the check record handoff.
- Temporary detached worktrees used for old/new comparison were removed; the control checkout was untouched.
