# H2 round 4, lens L2 (hostile input) findings

Review head a37308c. Probes live outside the repository in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/74b648af-182a-499e-b375-bd268ff435ad/scratchpad/l2/`
(`p1.py`, `p3.py`, `p5.py`, `test_probe_a.py`). No repository file was modified; the temporary `git worktree` used for the baseline
comparison was removed.

## H2-R4-L2-1 (text-unicode) MINOR: the round-3 "Unicode word boundary" lets a non-ASCII letter hide a `password=` assignment

- Location: `tools/role_worktrees/model.py:113-115` (`credential_token`, lookbehind `(?<![\w\[\]-])` plus NFC).
- Expected: AC13 / R103: managed argv, layout paths and input metadata must not accept secret-looking `password=` assignments
  (decided H2-R2-C1 and H2-R1-C16 keep that screen). Decided H2-R3-C3 asked only that the bracketed pytest-id exemption
  (`test[한글-password=1]`) behave the same next to non-ASCII characters as it does next to ASCII ones. It did not ask to stop
  flagging a bare assignment.
- Actual: switching the lookbehind from an ASCII class to `\w` means a non-ASCII letter directly before `password=` now
  suppresses the match. The identifier group is ASCII-only, so the regex cannot start inside the token either. The ASCII
  equivalent (`Xpassword=`) is still caught because the whole identifier is captured. At d5db56d every spelling below was refused.
- This is new evidence relative to H2-R3-C3: a regression introduced by its fix, in the opposite direction (a missed match, not a
  false match). The round-3 test (`tests/test_role_worktrees_round3.py:210`) only covers the `[<prefix>-password=1]` shape, so it
  cannot see it.
- Reproduction: `python3 -I p1.py` (calls `tools.role_worktrees.model.credential_token`), literal output:
  ```
  'password=x' True
  '비밀password=x' False        (d5db56d regex: True)
  'épassword=x' False           (d5db56d regex: True)
  'épassword=x' False           (NFD input, composes under NFC; old: True)
  '密码PASSWORD=x' False
  'x,한password=x' False        (old: True)
  '--한password=x' False        (old: True)
  'é password=x' True
  ```
  Old regex result was computed with the d5db56d pattern `(?<![A-Za-z0-9_\[\]-])...` over the same strings
  (`'비밀password=x' old True`, `'épassword=x' old True`, `'x,한password=x' old True`, `'--한password=x' old True`).
  Probed through the public helper: `absolute('/safe/비밀password=x')` returns the path, while `absolute('/safe/Xpassword=x')`
  raises `Refused` code 2. The argv check (`execution.py:44`) and the input-metadata check (`model.py:240`) call the same
  function but were not run end to end.
- Instances: all three consumers of `credential_token`: argv check `execution.py:44`, `absolute()` `model.py:126`, and input metadata
  `model.py:240`. Digit-prefixed `1password=x` was already unflagged at d5db56d and is not part of the regression.
- Severity note: the missed forms are not valid libpq keyword spellings, so this is a rare reachable input (MINOR).

## H2-R4-L2-2 (hostile-input, behaviour-change) MINOR: writer holdout-link check now stats arbitrary tracked-link targets, so unrelated links refuse create/status

- Location: `tools/role_worktrees/projection.py:87-100` (`holdout_target`, called from `writer_holdout_links` at `projection.py:128`);
  `case_aliases` (`projection.py:73-80`) is the same shape. Only `FileNotFoundError` and `NotADirectoryError` are caught around
  `Path.stat()` on every ancestor of the resolved link target.
- Expected: `docs/development.md` (new paragraph) and `tools/role_worktrees/AGENTS.md` state "Public and unrelated outside writer
  links retain their existing behavior"; the spec/contract refuse only links into the external holdout. R132 reserves
  `unsupported_path` for layout, holdout, roles, external input or persisted paths, not for a committed link's target string.
  At d5db56d the comparison was purely lexical and these revisions were accepted.
- Actual: a tracked symlink in the writer revision whose lexical target passes through a non-searchable directory (EACCES), a host
  symlink loop (ELOOP), or a component over the host limit makes `create` and `status` refuse. Other `OSError`s are reported as
  `unavailable`; ENAMETOOLONG as `unsupported_path`. A symlink blob containing NUL raises `ValueError`, which is not a `Refused` at all.
- Reproduction (`test_probe_a.py`, synthetic fixture from `tests/test_role_worktrees.py`, one tracked symlink `lnk` committed, branch
  moved to it; run `PYTHONPATH=tests:. uv run --locked pytest -q -p no:cacheprovider --rootdir=. -s <probe>`), literal output
  at a37308c:
  ```
  PROBE eacces create: ['REFUSED code=1 kind=unavailable']        (lnk -> /private/var/root/secret)
  PROBE ok create: ['create ok']                                   (lnk -> okay-target)
  PROBE long300 create: ['REFUSED code=1 kind=unsupported_path']   (lnk -> 'x'*300)
  PROBE long200 create: ['create ok']
  PROBE eloop create: ['REFUSED code=1 kind=unavailable']          (lnk -> <host self-loop symlink>/x)
  PROBE eacces status: ['REFUSED code=1 kind=unavailable']
  PROBE ok status: ['create ok', 'status ok']
  PROBE long300 status: ['REFUSED code=1 kind=unsupported_path']
  PROBE eloop status: ['REFUSED code=1 kind=unavailable']
  ```
  The same probe in a detached worktree at d5db56d: every case prints `create ok` and, for `status`, `status ok`.
  Function-level (`p5.py`, symlink blob `a\0b` built with `git hash-object` / `update-index --cacheinfo 120000`):
  `ValueError stat: embedded null character in path` escapes `writer_holdout_links`; through the CLI this becomes
  exit 1 `unavailable`, not a documented `Refused`.
- Instances: `holdout_target` ancestor `stat()` loop and its anchor `stat()` loop; `case_aliases` `samefile()`; all three operations
  (create, refresh, status) call it through `project()`. The real repository's 44 tracked symlinks are relative in-tree links
  (`AGENTS.md`, one `../../.agents/skills/...`), so none trips it today; reachable for any writer revision with an absolute or
  deep link into an unreadable directory.
- Severity note: rare input, but the docs now claim unchanged behavior for exactly these links.

## Probes that found nothing (for the record)

- `credential_token` on 200k-character inputs (`a`*N, `a`+spaces, `a.`*N, `-`*N, `a=`*N, `/`-joined `--a`): all linear, under 0.1 s.
- Full-width `ｐａｓｓｗｏｒｄ=`, zero-width-space inside the key, ideographic-space and NBSP separators (`host=h<U+3000>password=s`:
  refused as ASCII), `postgresql:` with a zero-width character: behave as the ASCII controls or as non-libpq spellings.
- `case_aliases` on existing directories whose names expand under `swapcase` (U+0390, U+01F0 repeated 100 times): no ENAMETOOLONG
  on this host (APFS), so no finding.
- CLI: `allow_abbrev=False`, empty/invalid `--run-id`, `--` splitting; `snapshot` strict UTF-8 refusal order; vote-token grammar
  against `ſ`/`İ`/full-width forms (matches R133 and Q2: NFC plus casefold, no NFKC).
