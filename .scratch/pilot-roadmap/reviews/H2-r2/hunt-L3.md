# H2 round 2, lens L3 (composition and regression), review head 688fe75

Scope: `git diff 908266c..688fe75 -- . ':!.scratch'` plus accepted classes over `b662c7a..688fe75`.
Pre-existing code outside `tools/role_worktrees/` changed in the range only in `docs/development.md` and
`docs/adr/0024-governed-literal-retrieval.md`; no pre-existing Python caller or consumer exists
(`git grep role_worktrees -- tools` shows only the two entry scripts). Probes ran from the control checkout
read-only plus temporary detached worktrees (removed). No database was touched.

## H2-R2-L3-1 — keyword-DSN password after another key is no longer screened (behaviour-change, hostile-input)

- Severity: MAJOR (credential-looking argv/path accepted on a reachable input the contract covers).
- Location: `tools/role_worktrees/model.py:85-92` (`credential_token`); callers `tools/role_worktrees/execution.py:43`
  (run argv), `tools/role_worktrees/model.py:99` (`absolute`, so `--layout` and external inputs),
  `tools/role_worktrees/model.py:210` (layout `required`/`optional` input paths).
- Expected: AC13 ("never ... accepts secret values as command arguments") and R101 ("Credential-looking token passed
  as metadata/extra argv: exit 2 fixed sanitized diagnostic; no launch"), constraint 20. At 908266c the screen
  `\bpassword\s*=` refused any argument containing `password=`; the round-1 correction (accepted C16) was meant to
  widen the screen (`PGPASSWORD=`, `--password`), not to narrow it.
- Actual: the new screen splits on `/` and only looks at the first `key=` of each part
  (`re.match(r'^-{0,2}([A-Za-z_]...)\s*=', part)`), then requires that one key to end in `password`. A libpq keyword
  string such as `host=db user=u password=s3cret` (the same form the binding env values use, tests/test_role_worktrees.py:267)
  starts with `host=`, so it is not recognised. Anything where `password=` follows another token also passes
  (`a=1&password=2`, `x;password=1`, `a b password = c`).
- Reproduction (probe `scratchpad/p2.py`, old = 908266c regex, new = head `credential_token`):
  ```
  'host=db password=secret'     old True  new False
  'dbname=x user=y password=s'  old True  new False
  '--dsn=host=a password=b'     old True  new False
  'x;password=1'                old True  new False
  'a b password = c'            old True  new False
  'a=1&password=2'              old True  new False
  'user=bob\tpassword=s'        old True  new False
  ```
  End-to-end through `execution.run` (probe `scratchpad/p3.py`, layout stub `None`, so an argument that passes the
  screen reaches `layout.state` and raises `AttributeError`):
  ```
  908266c: ['echo','host=db password=secret']        -> Refused 2 invalid_input
  908266c: ['echo','--dsn=host=a user=b password=c'] -> Refused 2 invalid_input
  688fe75: ['echo','host=db password=secret']        -> passed screen (reached layout): AttributeError
  688fe75: ['echo','--dsn=host=a user=b password=c'] -> passed screen (reached layout): AttributeError
  ```
  CLI, layout path (absent layout, so `status` returns without further checks):
  ```
  908266c: manage_role_worktrees.py status --layout '/nonexistent/host=db password=s3cret/x' --role review
           {"origin": "tool", "status": "invalid_input", "code": 2}   exit=2
  688fe75: same command
           {"present": false, "role": "review", "schema_version": 1}   exit=0
  ```
- Instances of the class (every place `credential_token` is the only screen): run argv (execution.py:43), the `--layout`
  path and every other `absolute()` caller (state paths, external inputs, `repo`/`holdout`/`roles_file` in layout.json),
  and `inputs.*.required/optional` repo-relative paths (model.py:210). Metadata labels/env names use fixed regexes and are
  unaffected.
- Test gap that let it through: `tests/test_role_worktrees_round1.py:251-268` and `tests/test_role_worktrees.py:365`
  only parametrise tokens that start with the password key (`password=`, `--password=`, `DB_PASSWORD=` ...); no row
  has `password=` after another key, although the project's own binding value form is `host=... password=...`.
- Side note (same function, minor): `--no-password` (and any `--...password` flag without a value) is now refused
  because the bare-option branch (`fullmatch('--...')` plus `endswith('password')`) has no secret to protect; the old
  screen accepted it. Not a separate finding.
- Class tags: behaviour-change (narrower screen than the previous round), hostile-input.

## H2-R2-L3-2 — `refresh` of an absent role initialises and chmods the layout before refusing (composition-order, behaviour-change)

- Severity: MINOR.
- Location: `tools/role_worktrees/layout.py:89-92` (`admission` calls `initialize()` when `leases/` is missing) reached
  from `refresh` at `layout.py:169-173`, where the `absent` refusal follows the admission.
- Expected: round 1 accepted the class "lifecycle operation initialises the layout and chmods it before refusing an
  absent role" (decided C8 / R128 / constraint 28: neither run nor remove "initializes layout directories, changes
  permissions, nor creates ... state or output artifacts"), and R34 says status writes nothing. The correction moved
  the absence test ahead of the admission for `run` (execution.py:49) and `remove` (layout.py:195-197) only.
- Actual: `refresh` on an absent role in an uninitialised layout still creates `state/ leases/ sources/ outputs/
  environments/` plus per-role directories and `leases/review.lock`, and chmods the layout root and `sources/` to
  0o555, then exits 1 `absent`. R128 itself names run and remove only, so this is a same-class instance the contract
  does not list; it is a new-looking side effect only in the sense that run/remove no longer have it.
- Reproduction (probe `scratchpad/test_probe_a.py`, fixture from tests/test_role_worktrees.py, mode snapshot before and
  after each call on an uninitialised layout):
  ```
  status -> {'schema_version': 1, 'role': 'review', 'present': False}
  status changed: {}
  remove -> {'schema_version': 1, 'role': 'review', 'present': False}
  remove changed: {}
  refresh -> Refused 1 absent
  refresh changed: {'state': (None, 493), 'leases': (None, 493), 'leases/review.lock': (None, 420),
    'sources': (None, 365), 'outputs': (None, 493), 'environments': (None, 493), '.': (493, 365), ...}
  ```
  (493 = 0o755, 365 = 0o555.)
- Instances: `refresh` only; `create` initialises by design, `status`, `remove` and `run` are now clean.
- If the product owner reads R128 as limited to run/remove, downgrade to a note.

## Probed and found composing correctly (no finding)

- Run-ID: `--run-id ''`, over-length and lone-surrogate values exit 2 for every operation; generated id only when the
  flag is absent (`cli.py:30-31,49`).
- Writer refresh order: `project()` (exclusion check on the target revision) now runs before `writer_clean`, the
  ancestor check and the fast-forward (`layout.py:176-180`); a refused revision leaves record and worktree untouched.
- `excluded()` reorder: the writer no longer refuses secret-named tracked files; readers still do. Real repo at 688fe75
  (`git ls-files` tracks only `.env.example`): `project()` for implementor returns 1683/1683 paths; review 626 visible
  and validator 621 visible, `.env.example` absent from both (probe `scratchpad/p1.py`).
- Vote exclusion now covers the four real basenames and any `votes/` directory under `reviews/`; every tracked vote
  file in `.scratch/pilot-roadmap/reviews` (H1-r1..r6, H2-r1, H1-r4/votes/*) is matched.
- Dispatch/run namespaces: acceptance, `python_witness`, execution, routing, runtime cache paths and docs all use
  `runs/<run_id>` or `dispatches/<dispatch_id>`; `reader_environment` caches derive from the run directory, not its
  parent, so the new `runs/` level does not leak into the run-ID namespace.
- Lock-probe receipt: `lease(...attempt)` default `None` can never validate, but the only caller (`execution.starting_pool`)
  passes `run_id`; `receipt_shape` field regexes match the `Config.load` metadata rules (env name, 1-64 char label), so
  every valid configuration yields a valid receipt; receipt line size is far below `LIMIT`.
- `within()`/`overlap()` identity checks: `absolute()` already rejects symlink and non-directory ancestors with exit 2,
  so the `NotADirectoryError` that `within()` would raise on its own is not reachable from the CLI.
- Symlink resolution rewrite (`projection.py:118-148`): chains, loops, `..` above root, links into excluded, non-visible or
  file-as-directory components all refuse with `unsafe_link`; links into visible directories resolve.
- Check-record guard: only the expected PROTECTED_CHANGE diagnostics are cited in the handoff; no other guard output
  examined here.

Reminder: one pytest session (181 tests of `tests/test_role_worktrees.py`, pulled in by a star import in an early
probe, no PostgreSQL) had five `test_R70_R116...` cases fail on a missing `events.jsonl` under my ad hoc
`PYTHONPATH`/`-c /dev/null` invocation; the same test passes in the repo's normal invocation
(`uv run --locked pytest -q tests/test_role_worktrees.py -k R70_R116`: 5 passed). Environment artefact of my probe,
not reported as a finding.
