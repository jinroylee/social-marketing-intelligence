# H2 round 3 — hunter L1 (spec intent) findings

Head reviewed: d5db56d (temporary detached worktree, removed afterwards). Probes ran as temporary pytest files and inline Python inside that worktree using the repository's own fixtures (`tests/test_role_worktrees.py::fixture`). No real layout, database, holdout directory or `.env` was touched. Check record used for the suite state; full suite not rerun.

Checked and found conforming (no finding): R133 vote-token grammar (`excluded()` against vote-hunter/voter-1/votes-L1/validator-votes/claude-vote/votes.json/votes/<id>-claude-<n>.md and case variants; neutral names, public templates and replay stay eligible; the real candidate d5db56d still projects for writer/review/validator with 1792/627/622 visible paths, so ADR 0024 / R126 holds); run child/signal/launch `status` (H2-R2-C2); absent `refresh` ordering (H2-R2-C4); non-UTF-8 name/document refusals (H2-R2-C5); credential screen (H2-R2-C1) on 50 spellings, no new misses beyond finite spellings already decided. Three findings below.

## H2-R3-L1-1 — ENAMETOOLONG on a path composed below an otherwise-valid root is not `unsupported_path`

- Class: spec-intent, hostile-input, doc-drift. Severity: MINOR.
- Location: `tools/role_worktrees/model.py:96-115` (`absolute`, the only ENAMETOOLONG mapping), `tools/role_worktrees/model.py:44-69` (`read_json` maps every `OSError` to exit 2 `invalid_input`), `tools/role_worktrees/cli.py:38` (`(location/'layout.json').exists()` raises the OS error into the generic handler), `tools/role_worktrees/layout.py:144-146` (`parent.chmod(0o755); base.mkdir()` raises a raw `OSError`).
- Expected: contract R132 / constraint 32 / `docs/development.md:310`: "Otherwise-valid absolute path causes host ENAMETOOLONG when used as layout, holdout, roles file, external input or persisted path -> exits 1 with fixed reason unsupported_path ... malformed/unsafe inputs exit 2 invalid_input." Constraint 32: preserve exit 1 "across all consumers".
- Actual: only a single over-long component caught by `lstat` in `absolute()` gets `unsupported_path`. The accepted round-2 test (`test_unsupported_long_paths_follow_revised_exit_contract`) uses `root/('x'*4097)` only. A valid absolute layout root that passes `absolute()` but whose composed child path (`layout.json`, or `sources/<role>/<gen>/tree`) exceeds the host path limit is classified differently:
  - layout root of 1016 characters (macOS PATH_MAX 1024; `layout.json` cannot exist): `create`/`refresh`/`remove` exit **2 `invalid_input`**, and `status` exits 1 with `unavailable` (not `unsupported_path`).
  - layout root of 985 characters with a valid `layout.json` (all `Config.load` derived-path checks pass, but `sources/review/<32 hex>/tree` is too long): `create` raises a raw `OSError` errno 63 and the CLI prints `unavailable`, exit 1 (not `unsupported_path`).
- Reproduction (CLI, layout dir of nested 'b' components, total length 1016, no layout.json possible):

  ```
  status   -> {"origin":"tool","status":"unavailable","code":1}            exit 1
  create   -> {"origin": "tool", "status": "invalid_input", "code": 2}      exit 2
  refresh  -> {"origin": "tool", "status": "invalid_input", "code": 2}      exit 2
  remove   -> {"origin": "tool", "status": "invalid_input", "code": 2}      exit 2
  ```
  Derived-path case (probe `tests/test_probe_L1.py`, `deep(tmp_path/'x',985)` with the fixture `layout.json` copied in):
  ```
  rootlen 985
  EXC OSError None None 63
  rc 1   {"origin":"tool","status":"unavailable","code":1}
  ```
- Instances of the class: (a) `read_json` of `<root>/layout.json`; (b) the CLI `status` pre-check `.exists()`; (c) persisted/derived generation paths created by `_prepare` (`base.mkdir`, `materialize`); (d) acceptance (`acceptance.main`) inherits (a). Same class as decided H2-R2-C6; new evidence is that the revised mapping covers only the `absolute()` lstat route, not the composed-path routes the contract names ("persisted path", "layout"), while docs line 310 states the broader behavior.

## H2-R3-L1-2 — Failed reader preparation at `base.mkdir()` leaves `sources/<role>` unsealed while the previous generation stays "ready"

- Class: spec-intent, behaviour-change. Severity: MINOR.
- Location: `tools/role_worktrees/layout.py:144-146`. `parent.chmod(0o755)` and `base.mkdir()` run before the `try/finally` whose `finally` re-seals `parent.chmod(0o555)`; an `OSError` from `mkdir` skips the re-seal. `permissions.verify` checks only `source.parent` (the generation directory), never `sources/<role>`, so status keeps reporting ready.
- Expected: contract G1 / AC14 / R66: "Prepare a new reader generation before exposing it as ready; failed preparation leaves the previous ready source and assignment unchanged"; "Source-root replacement/removal is controlled by lifecycle ownership"; AC4 rename/unlink failure. The module's own comment: "Source parents stay sealed."
- Actual: after a failed refresh the role's source parent is writable (0o755) and the old ready generation can be renamed away while `status` says ready at A.
- Reproduction (probe: create review at A, commit B, pre-create `sources/review/<ffff...>` and force `uuid4` to that value so `base.mkdir()` raises; refresh to B):
  ```
  mode before 0o555
  EXC FileExistsError 17
  mode after failed refresh 0o755
  status ready True True
  worker-style rename of ready generation dir succeeded: True
  ```
- Instances: the same unguarded window is reached by any `OSError` at `base.mkdir()` (ENOSPC, EDQUOT, EIO, and ENAMETOOLONG from L1-1 case (c): first repro in L1-1 also leaves `sources/review` at 0o755 — printed `sources/review mode 0o755` after the failed create). Only `mkdir` sits outside the `try`; `materialize`/`prepare` failures are covered by the `finally`.

## H2-R3-L1-3 — Writer holdout-link check is lexical and case-sensitive; alias spellings of the reserved holdout pass and read through to it

- Class: spec-intent, hostile-input (same containment class as decided H2-R1-C14, and the same requirement as H2-R2-C3). Severity: MAJOR.
- Location: `tools/role_worktrees/projection.py:73-97` (`writer_holdout_links`: `prefix==holdout or prefix.is_relative_to(holdout)` on pure-posix strings, no host identity, no case/alias resolution), called for create at `layout.py:130` and refresh/status at `layout.py:67`, `layout.py:170`.
- Expected: AC8 / contract: "No managed tree contains either historical holdout path or a link to the external directory"; decided H2-R2-C3 (writer links into the reserved holdout refused before checkout/refresh and during status); decided H2-R1-C14 (containment must not be lexical/case-sensitive; `within()` compares existing-ancestor identities). Requirement 4 of the spec: the Implementor worktree must not give access to the holdout.
- Actual: a tracked writer symlink whose target spells the reserved holdout differently — through the macOS `/var` -> `/private/var` alias, or with different letter case on the default case-insensitive APFS volume, or `./` segments plus case — is accepted by `create('implementor', ...)`, and after the holdout directory later exists the link reads it. The holdout is `Config.holdout` (validated without symlink components, hence spelled `/private/var/...`; any writer commit may spell `/var/...`).
- Reproduction (probe over the fixture: holdout `.../reserved-holdout`, commit `link -> <alias spelling>`, set branch tip, `create('implementor', sha)`, then `mkdir holdout; write holdout/x`):
  ```
  CREATED private-strip /var/folders/.../test_writer_link_alias_private0/reserved-holdout
  reads through link: secret
  CREATED case /private/var/folders/.../test_writer_link_alias_case_0/RESERVED-HOLDOUT
  reads through link: secret
  CREATED dotted-case /private/var/folders/.../test_writer_link_alias_dotted_0/./RESERVED-HOLDOUT
  reads through link: secret
  3 passed
  ```
  (host check: `ls /USERS` succeeds, so the volume is case-insensitive.) Control: the exact `str(holdout)` spelling is refused with `excluded_revision` (existing `test_writer_holdout_links_refuse_before_checkout`, all 16 variants lexical only).
- Instances: create, refresh (`layout.py:170`), and status validation (`layout.py:67`) all use the same function; relative-link chains resolve to the same lexical prefix and share the gap. Not raised: links to an ancestor of the holdout directory (the contract names the directory itself). New evidence versus decided H2-R2-C3 / H2-R1-C14: the round-2 correction implemented the link rule with a lexical comparison only, and the round-1 containment fix (identity-based `within`) was not applied to it; the round-2 test matrix contains no alias spelling.
