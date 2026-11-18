# H2 round 4, lens L1 (spec intent): findings

Head reviewed: a37308c (product code last changed f45de31). Probe scripts live outside the repo (scratchpad `l1/`).
Probes that found nothing are listed at the end.

## H2-R4-L1-1 (behaviour-change / hostile-input, text-unicode) MINOR
`tools/role_worktrees/model.py:113` (`credential_token`, line with `(?<![\w\[\]-])`).
- Expected: contract R101/G14 and AC13: a credential-looking token passed as extra argv or metadata exits 2 with a
  fixed diagnostic and no launch. H2-R2-C1 (accepted) required the screen not to narrow. The round-3 correction (H2-R3-C3)
  was to stop refusing bracketed pytest ids next to non-ASCII characters; the ASCII controls must keep refusing.
- Actual: the lookbehind was widened from the ASCII class to Unicode `\w`. An assignment whose key `...password` is
  directly attached to a non-ASCII letter is no longer recognised, so it is accepted as argv. At d5db56d the same inputs
  were refused. ASCII control `e-password=x` is still refused, so the screen now differs by script.
- Reproduction (probe `test_probe5.py`, fixture layout, review role absent; code 2 means screened, code 1 `absent` means the screen passed):
  ```
  RES ('e-password=<v>', 2, '{"origin": "tool", "status": "invalid_input", "code": 2}')
  RES ('日本password=<v>', 1, '{"origin": "tool", "status": "absent", "code": 1}')
  RES ('é-password=<v>', 1, '{"origin": "tool", "status": "absent", "code": 1}')
  OLD d5db56d e-password=x True / 日本password=x True / é-password=x True
  ```
  Direct call: `credential_token('日本password=x')` is False, `('Aster는password=x')` False, `('éPGPASSWORD=x')` False,
  `('日本--password=x')` False, `('日本-password=x')` False; `('日本 password=x')` True.
- Instances: same function is used by `absolute()` (layout/path arguments), `execution.run` argv, and metadata screening,
  so all three accept the attached-to-non-ASCII form. The new test `test_unicode_literal_password_ids_match_ascii_controls`
  only covers the bracketed-id context, so it does not detect this.
- New evidence versus decided H2-R2-C1/H2-R3-C3: this is a regression introduced by the round-3 fix (narrowing in the
  opposite direction), not the earlier ASCII-only lookbehind.

## H2-R4-L1-2 (spec-intent, composition-order) MINOR
`tools/role_worktrees/cli.py:34-48` (`Config.load` runs before any argument-level validation that lives in
`Layout.create/refresh` and `execution.run`).
- Expected: constraint 20 / contract Q9, Q18, R13, R100, R101, AC15: empty argv exits 2, missing `--sha` exits 2,
  option-looking or malformed revision exits 2, credential-looking argv exits 2; invalid input must not depend on layout state.
- Actual: these checks are made after `Config.load`. When `layout.json` is missing (or any operational layout refusal such as
  ENAMETOOLONG on the layout path), the same invalid arguments exit 1 `unavailable` instead of 2 `invalid_input`.
  With a valid layout they exit 2. (`--run-id` format, `--sha` on the wrong operation and stray `--` are checked before load, so
  the validation order is inconsistent within the CLI.)
- Reproduction (layout directory exists but has no layout.json; literal output):
  ```
  run --layout .../nolayout --role review --                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  run --layout .../nolayout --role review -- cmd password=x  -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  create --layout .../nolayout --role review                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1   (no --sha)
  create ... --sha HEAD                                      -> same, exit=1
  ```
  Same arguments with the fixture layout (`test_probe3.py`): every case exits 2 `invalid_input`. No state is written either way.
- Instances: empty command (`run`), credential-looking command token, missing `--sha` for create/refresh, non-hex or
  option-looking `--sha`. Documented exit meaning is unchanged in docs (`docs/development.md` states input refusals exit 2).

## H2-R4-L1-3 (spec-intent, hostile-input) MINOR
`tools/role_worktrees/projection.py:121-131` (`writer_holdout_links` resolves `..` lexically before `holdout_target`).
- Expected: AC8 / Q17 / constraint 17: no managed tree contains a link to the external holdout; H2-R3-C1 (accepted) required
  the writer holdout-link refusal not to be lexical or alias-sensitive; docs and AGENTS.md state "supported host aliases".
- Actual: `..` after a host symlink component is collapsed lexically (`prefix.parent`), but the kernel resolves it from the
  symlink target. A tracked writer link whose text is `<base>/hl/../../reserved-holdout`, where `<base>/hl` is a host symlink
  to `<base>/sub/deep`, resolves to the holdout but is accepted. The round-3 identity comparison only sees the lexical result.
- Reproduction (`test_probe.py::test_hostlink_dotdot`, synthetic fixture; holdout created empty, never read):
  ```
  CREATED .../layout/sources/implementor/d1d2c5cc91694bdaab3351eb017ec935/tree
  resolves to .../test_hostlink_dotdot0/reserved-holdout
  ```
  (`os.path.realpath` of the published tracked link equals the configured holdout directory; expected `Refused(1,'excluded_revision')`.)
- Instances: create (shown); refresh and status use the same function. Requires a host symlink on the layout side, so rarity is high;
  plain host symlink to the holdout, case alias, NFD and tracked chains are correctly refused.

## Probes run with no finding
- Real-candidate projection at HEAD (read-only `git ls-tree`, no worktree): review, validator and implementor all project OK
  (631/626/1889 visible of 1889); `.env.example` hidden from readers, ADR 0024 passes, lens and playbook allowed files visible.
- ENAMETOOLONG (path over PATH_MAX) in layout holdout, roles_file, external input and repo path, each across status, create,
  remove, refresh, run: all exit 1 `unsupported_path` (constraint 32).
- Absent-role run/refresh/remove in an uninitialised layout: no directory created (CLI and fixture probes).
- Acceptance success predicate (`tools/h1/evidence.outcomes`) enforces seven ordered stages, positive counts, zero
  failed/error/deselected/cancelled, matching AC11.
- Correction diff reviewed in full for the mkdir cleanup in `execution.run`, `_prepare` created-flag/reseal, `verify` ancestor
  checks, `path_boundary` translation and CLI/acceptance OSError mapping: no further spec deviation found.
