# H2 round 3 — hunter L3 (composition and regression) findings

Review head d5db56d (product code at 333726c). Scope: `git diff 688fe75..d5db56d -- . ':!.scratch'` plus the accepted classes across b662c7a..d5db56d.
Three findings, all MINOR. Probes ran from throw-away pytest files in the session scratchpad
(`.../scratchpad/probe/test_l3.py`, `test_utf.py`) using the repo's own `tests/test_role_worktrees.py` fixtures; no real layout,
database, holdout directory or provider was touched. The old-behaviour comparison used a temporary detached worktree at 688fe75, removed afterwards.

## H2-R3-L3-1 — Writer holdout-link check is lexical and case/alias-sensitive (MINOR, composition-order / hostile-input)
- Location: `tools/role_worktrees/projection.py:73-97` (`writer_holdout_links`; comparison at line 96 `prefix==holdout or prefix.is_relative_to(holdout)`).
- Expected: decided H2-R2-C3 / contract R-row for C3 (accepted r2): a managed writer revision with a tracked symlink that resolves into the reserved holdout is refused `excluded_revision` before checkout/refresh and during status. Constraint 17 (external holdout placement) and the decided H2-R1-C14 class (containment must not be defeated by case or aliases; `model.within()` compares existing-ancestor `st_dev/st_ino` for exactly this reason).
- Actual: the new check compares purely textual `PurePosixPath` values, case-sensitively and without alias resolution, so a tracked link that names the same directory by another spelling is accepted and checked out into the writer tree. On this host the file system is case-insensitive (verified: `mkdir cs/Ab; ls cs/aB` succeeds on the scratchpad volume), and `/var` is an alias of `/private/var`.
- Reproduction (fixture holdout `H/reserved-holdout`, tracked `lnk` -> alias, then `Layout.create('implementor', sha)`; holdout directory never created):
  ```
  holdout /private/var/folders/.../test_writer_alias_case_0/reserved-holdout   raw /private/var/folders/.../test_writer_alias_case_0/RESERVED-HOLDOUT
  ACCEPTED case cad97331a40e8803972f18ef4c0d86bb5669f7ec
  holdout /private/var/folders/.../test_writer_alias_private_tmp_0/reserved-holdout   raw /var/folders/.../test_writer_alias_private_tmp_0/reserved-holdout
  ACCEPTED private-tmp ed0736e93583eb426d64f52aafe7f07252627e5e
  (control, identical spelling)  REFUSED unicode 1 excluded_revision
  ```
  Command: `cd tests && PYTHONPATH=<repo>:. uv run --locked --project .. pytest -q -s -p no:cacheprovider <scratchpad>/probe/test_l3.py -k writer_alias --rootdir=<scratchpad>/probe`.
- Instances: (a) case alias of the holdout path in an absolute link target; (b) `/var` vs `/private/var` alias (macOS `/tmp`, `/var`, `/etc` are symlinks; `absolute()` forbids symlink components, so an operator must spell the holdout with `/private/...` while a tracked link may use `/tmp/...`). The same lexical comparison also applies to relative targets walked through tracked links (key lookup `key in tree` is case-sensitive, so `y -> LINK` where `LINK` names a tracked link on a case-insensitive disk is not followed). I did not probe NFD/NFC aliasing.
- Test gap: `test_writer_holdout_links_refuse_before_checkout` covers absolute, relative, chain and directory-chain only with the exact holdout spelling; no alias/case control exists.
- Severity rationale: same impact class as decided C3 (MINOR); refusal is defence in depth, the tool never reads the holdout.

## H2-R3-L3-2 — Derived persisted paths that overflow PATH_MAX give `unavailable`, not `unsupported_path` (MINOR, spec-intent / registry-drift for the new code)
- Location: `tools/role_worktrees/layout.py:141,144` (`base.mkdir()` and `materialize` use paths never passed through `absolute()`); `tools/role_worktrees/model.py:105-111` (the only place ENAMETOOLONG is classified).
- Expected: contract R132 / constraint 32: an otherwise-valid absolute path that causes host ENAMETOOLONG "when used as layout, holdout, roles file, external input or persisted path" exits 1 with fixed reason `unsupported_path`. The persisted `paths.source/generation/environment/outputs` are derived from the layout root; they are classified only when a state file is read (`Layout.state`), not when they are first created.
- Actual: with a layout root of 975 characters (every component <=255, so `Config.load` accepts it) `create` exits 1 with `unavailable`, and an empty generation directory is left behind (`sources/review/<generation>`, not registered as a worktree; the cleanup branch at layout.py:157 only runs for a registered source).
- Reproduction:
  ```
  root len 975
  CLI create 1 {"origin": "tool", "status": "unavailable", "code": 1}
  RES 1 unavailable
  RES orphan ['0332455f5dd74d0eb6436151a4c7a3d7'] registered 1
  ```
  Probe: `test_l3.py -k "long_derived or long_orphan"` (same command form as above). The failing call is `git worktree add --no-checkout --detach <root>/sources/review/<gen>/tree` (git cannot create the over-long path).
- Instances: create/refresh (materialize); by reading, the same unclassified path exists for `output.mkdir(parents=True)` / `stdout.log` in `execution.run` (not reproduced; needs a ready generation at near-limit depth). Exit code is already 1, so only the fixed reason differs; the orphan empty directory pre-dates round 2.

## H2-R3-L3-3 — Non-UTF-8 Git names in excluded/hidden paths now block every reader (MINOR, behaviour-change)
- Location: `tools/role_worktrees/projection.py:53-54` (`snapshot`, strict UTF-8 decode of every tree entry before any exclusion is applied).
- Expected: the r2 correction (summary C5) classifies unsupported names that reach the visible/included set; the constraint set and documentation say excluded content is not read and exclusions are metadata-only (constraint 16, "do not scan secret contents"). Before the change a name in a hidden/private area never reached the host or signature (`signature()` only encoded visible names).
- Actual: any tracked name that is not UTF-8, even under `.scratch/pilot-roadmap/answers/` or `.../implementor/`, makes every reader create/refresh refuse `unsupported_git_path`, where reader creation previously succeeded.
- Reproduction (same fixture, one raw-byte tracked name added, `Layout.create(role, sha)`), HEAD versus 688fe75:
  ```
  == HEAD (d5db56d)
  RESULT review hidden refused 1 unsupported_git_path                (.scratch/pilot-roadmap/answers/caf\xe9.md)
  RESULT review excluded-name-only refused 1 unsupported_git_path    (.scratch/pilot-roadmap/implementor/caf\xe9.md)
  RESULT review visible refused 1 unsupported_git_path               (src/caf\xe9.txt)
  == 688fe75
  RESULT review hidden created
  RESULT review excluded-name-only created
  RESULT review visible refused 1 unavailable
  ```
  Probe: `<scratchpad>/probe/test_utf.py`. Writer was already refused at 688fe75 (`unavailable`), so no writer regression.
- Instances: `snapshot` is the only decoder; it feeds `project` for all roles, `validate` for status/run/remove (a revision that gains such a name after publication cannot arise because the sha is pinned) and `refresh`. The real repository tracks zero non-UTF-8 names at d274ab0 (checked with `git ls-tree -r -z HEAD`), so no present impact.
- Note for decision: if the Answerer intends "refuse every unsupported name, hidden or not", this is a doc-only clarification (development.md says "Unsupported UTF-8 Git names refuse before checkout", without saying hidden names count) and a test for the hidden case; if not, decode only names that survive exclusion.

## Probes that found nothing (do not re-run)
- Real-repository projection at HEAD, 688fe75 and b662c7a with a synthetic config (writer, review, validator): HEAD and 688fe75 project successfully (writer 1819/1683 paths, review 630/628 visible); b662c7a review/validator refuse `missing_document_target` for ADR 0024 as decided (R126).
- R133 grammar over every tracked path at HEAD: no path under `reviews/` that has a `vot*` substring but is not a vote artifact is newly excluded; no monitored/excluded conflict (`monitored_exclusion`) arises; all newly excluded paths are the existing vote files and `reviews/interrupted/*` (already private).
- `credential_token`: argv/path spellings listed in the tests behave as documented; `--no-password` allowed, `--no-password=1` refused; the remaining accepted forms (`1password=`, `x]password=`, bracketed ids) are the intended literal-ID exemptions, not a finding.
- Callers of changed functions (`project`, `snapshot`, `signature`, `excluded`, `absolute`, `credential_token`): `cli.py`, `execution.py`, `acceptance.py`, `layout.py`, `model.Config.load`; run results now carry `status` (`child`/`signal`) consistently with acceptance (`status` used only for tool refusals); no consumer keys on a field set that changed.
- Absent-role ordering: `refresh` checks absence after `revision()` validation and before admission; `run`/`remove` likewise; `create` still initialises (intended).
