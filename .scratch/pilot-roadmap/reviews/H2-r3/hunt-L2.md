# H2 round 3 - hunter L2 (hostile input) findings

Head: d5db56d (product code unchanged since 333726c). Probes live outside the repo
(scratchpad `p/`: `cred.py`, `vote.py`, `link2.py`, `abs2.py`, `mon.py`); they import the real modules
and run on a macOS host (case-insensitive APFS, `/tmp -> /private/tmp`). No database, no real layout, no holdout read.

## H2-R3-L2-1  [hostile-input / text-unicode]  MAJOR
Writer holdout-link refusal is a case-sensitive, lexical string comparison; aliases of the reserved holdout path pass.

- Where: `tools/role_worktrees/projection.py:73-97` (`writer_holdout_links`, comparison at line 96,
  `prefix==holdout or prefix.is_relative_to(holdout)`), added by the round-2 correction for H2-R2-C3.
- Expected: AC8 / R-Q13 / Q17: "No managed tree contains ... a link to the external directory"; H2-R1-C14 (accepted, BLOCKER) is
  the same class: containment must not be defeated by case aliases. The rest of the module uses `within()` (identity of the
  existing ancestor via `stat`) for containment, which handles these aliases. The correction's tests
  (`tests/test_role_worktrees_round2.py:82-101`) only use the exact spelling of `f.value['holdout']`.
- Actual: a tracked symlink whose target names the holdout with a different case, a differently normalized ancestor, or a
  host-symlinked spelling of an existing ancestor is accepted. On this host each of them resolves to the holdout.
- Repro (`link2.py`, synthetic holdout dir `ext/holdout` in my scratch; `cfg.holdout` = its realpath):
  ```
  fs case-insensitive: True
  plain            REFUSE ('excluded_revision',)
  upper            ACCEPT      # target  <realpath>/ext/HOLDOUT
  upper-ancestor   ACCEPT      # target  <REALPATH-UPPERCASED>/ext/holdout   (ancestor exists)
  tmp-alias        ACCEPT      # target  /tmp/.../ext/holdout   (os.path.samefile(alias, holdout) == True)
  ```
  `os.path.samefile(base+'/HOLDOUT', holdout)` prints `True`.
- Instances of the class in range: (a) case variants of any component, (b) NFD/NFC spelling of non-ASCII ancestors
  (APFS is normalization-insensitive; the lexical compare is exact), (c) host symlink aliases of existing ancestors such as
  `/tmp`, `/var`. The lexical resolver also never consults existing ancestors, so a holdout that does not yet exist (allowed
  by Q13) is still reachable by these spellings once created. All three go through the same `prefix==holdout` compare.
- Not on the decided list as such: H2-R2-C3 decided that tracked writer links into the holdout refuse; this is new evidence
  that the shipped check does not cover alias spellings of that same path.

## H2-R3-L2-2  [text-unicode]  MINOR
`credential_token` lookbehind is ASCII-only, so a literal bracketed pytest id is refused when the previous character is
non-ASCII, but accepted for the equivalent ASCII id.

- Where: `tools/role_worktrees/model.py:88` (`(?<![A-Za-z0-9_\[\]-])`); consumers `execution.py:43`, `model.py:100,212`.
- Expected: contract R-credential row / decided H2-R2-C1 and `docs/development.md`: ordinary pytest node IDs such as
  `tests/test_x.py::test[password=1]` "remain literal safe arguments"; behaviour must not depend on the neighbouring script
  (C1.1 CJK/Latin adjacency).
- Actual (`cred.py`):
  ```
  'tests/test_x.py::test[a-b-password=1]'      False   (accepted)
  'tests/test_x.py::test[한글-password=1]'      True    (refused)
  'tests/test_x.py::test[user=1,password=2]'   True
  'tests/test_x.py::test[case password=1]'     True
  ```
  The `-` before `password` is consumed by `-{0,2}`; the lookbehind then sees `글` (not in the ASCII class) and matches.
  Same for accented or full-width neighbours (`é-password=1`).
- Instances: non-ASCII-adjacent hyphen form (clear inconsistency); comma- and space-separated bracket contents are refused
  too (arguably a policy edge, listed for completeness). The same regex is applied to layout/state paths and profile input
  paths, so `docs/user-password=reset.md` is refused as a profile input (True in probe).

## Probed, no candidate
- Vote-token grammar (`excluded`, R133): case variants, NFC/NFD, `ſ`, Turkish dotted I, hyphen/underscore/dot, dir components,
  prefix case (`Reviews/`, `.SCRATCH`): all behave per R133. Non-token forms (`vote1.md`, `claudeVote.md`, `tally.txt`,
  full-width `ｖｏｔｅ`) are eligible by the binding grammar (R133, decided H2-R2-C7). No tracked path at HEAD becomes
  monitored-and-excluded (`mon.py`: empty list for review and validator), so no reader refusal is introduced.
- `absolute()` ENAMETOOLONG matrix (component 256, 4097, total >PATH_MAX, 5 MB string): exit 1 `unsupported_path`; with `..`,
  NUL, newline, surrogate, credential token present: exit 2 `invalid_input` (the credential/`..` screens run first). 0x7f DEL
  is accepted (only `<32` rejected); no consequence found.
- `credential_token` timing on 100k-character inputs: <15 ms (no catastrophic backtracking).
- `writer_holdout_links`: cycles, self links, empty/NUL/non-UTF-8 targets, dir-link chains, `..` chains, 3000-link chain (0.4 s),
  20000-link cycle fan (1.2 s) terminate without exception. Step cap 64 is above OS symlink limits, no bypass found.
- Database `port.isdigit()` accepts non-ASCII digits (`parameters`, `database.py:42`), but libpq then fails and the result is
  still exit 1; not reportable.
- Postgres URI driver spellings outside the contract list (`+pg8000`, `+psycopg_async`) are not flagged; contract names a finite
  list and H2-R1-C16 is decided, so not re-raised.
