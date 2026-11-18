# H2 round 5 — hunter L2 (hostile input)

Review head be6db2c (product code equals the working tree; only `.scratch` differs). Probes live outside the repository in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/3aea4c7b-5a77-4e80-8874-47bccbf49bce/scratchpad/L2/`
(`p1.py` credential matrix, `p2.py`/`p3.py` CLI argument matrix, `p5.py`/`test_probe_c.py` writer-link timing, `test_probe_e.py` doc-link timing,
`test_probe_a.py` holdout spellings, `test_probe_f.py` lease file types). No database, no live provider, no repository write.
No PROTECTED_CHANGE guard run was needed (check record used as given).

Three candidates, all MINOR. None is a regression of the round-4 correction's stated behaviour; H2-R5-L2-1 and -2 are
algorithmic-cost (very large input, catalog C3.4/C3.6) holes in code inside the accepted hostile-input class, H2-R5-L2-3 is a residual of
the accepted R3-C3/R4-C1 Unicode/bracket screen.

## H2-R5-L2-1 — hostile-input — MINOR — quadratic time in the writer holdout-link walk (long tracked link targets)

- Location: `tools/role_worktrees/projection.py:124` (`key=candidate.relative_to(root).as_posix() if candidate.is_relative_to(root) else None`),
  `:129` (`elif not candidate.is_relative_to(root)`, added by the round-4 C2/C4 correction), `:120` (`pending.pop(0)`).
- Expected: C3.4 "very long paths" / R10 and constraint 32 (`unsupported_path` exit 1 for an unsupported long path) and AC15 "no filesystem/database
  mutation" for hostile input; a hostile tracked link must refuse (or pass) in time proportional to its size, as the reader walk in the same file does.
- Actual: for every path component of a tracked symlink target the loop calls `Path.is_relative_to(root)` twice. In CPython 3.13 (the `uv run --locked`
  interpreter, 3.13.9) `is_relative_to` rebuilds the parents of the candidate, so each call is O(depth) with object creation. Total cost is quadratic in the
  number of components. A 4,001-byte in-tree target (below the Linux 4,095-byte symlink limit) costs 25 s per call of the check; a target of a few tens of KB
  would take tens of minutes, and Git accepts any blob size. The check runs for writer `create`, `refresh` and `status`, before checkout.
- Reproduction (direct call of the real function with a stubbed blob read; times are wall clock):
  ```
  uv run --locked python $S/p5.py inroot 2000   ->  inroot 2000 4001 25.21 s
  uv run --locked python $S/p5.py ext 1000      ->  ext 1000 2014 2.72 s
  uv run --locked python $S/p5.py ext 2000      ->  ext 2000 4014 16.41 s
  uv run --locked python $S/p5.py inroot 6000   ->  (killed by `timeout 55`)
  uv run --locked python $S/p5.py dotdot 2000   ->  dotdot 2000 6001 0.0 s      (control: `..` components are cheap)
  uv run --locked python $S/p5.py single 4000   ->  single 4000 4000 0.0 s      (control: one long component is cheap)
  ```
  Through the real API (`Layout.create('implementor', sha)` on the test fixture, tracked symlink `lnk -> a/a/.../x`; output of
  `pytest -s test_probe_c.py`):
  ```
  TARGET_BYTES 201 n 100 ('ok', 0.26)
  TARGET_BYTES 1001 n 500 ('ok', 2.47)
  TARGET_BYTES 2001 n 1000 (1, 'unavailable', 4.19)
  TARGET_BYTES 3981 n 1990 (1, 'unavailable', 24.37)
  ```
  (The `unavailable` results above 1,024 bytes are git itself refusing to check the link out on macOS, whose PATH_MAX is 1,024; the point is that the tool
  spends 4 s to 24 s before git is reached. cProfile at 500 components: 1.476 s of 1.575 s inside `is_relative_to`.)
- Instances of the class: `:124` (pre-existing since round 2), `:129` (new in round 4, doubles the cost). `pending.pop(0)` at `:120` is quadratic in the
  same input but is cheap in comparison (0.27 s for 2,000 pops on a 1,000,000-element list).
- Severity note: requires a hostile or accidental tracked symlink target with thousands of components in a revision handed to the coordinator; the result
  is a stall rather than a wrong decision, so MINOR.

## H2-R5-L2-2 — hostile-input — MINOR — quadratic backtracking in the durable-document link regex on reader publication

- Location: `tools/role_worktrees/projection.py:185` (`re.findall(r'\]\(([^)]+)\)', text)`).
- Expected: C3.6 very large input is handled in bounded, proportional work; a tracked `docs/*.md` file must produce an accepted or refused reader
  publication, not an unbounded stall (AC1/AC14: refusal without mutation).
- Actual: for text containing many `](` and no closing `)`, every `](` scans to the end of the text (`[^)]+` then fails at `\)` and backtracks), so cost is O(n²)
  in the document size. An 80 KB tracked document delays reader `create` by about 18 s.
- Reproduction (`pytest -s test_probe_e.py`, real `Layout.create('review', sha)` on the fixture; doc is `# t\n` + `](` repeated n times):
  ```
  DOC_BYTES 5 ok 0.37 s
  DOC_BYTES 20005 ok 1.47 s
  DOC_BYTES 40005 ok 4.71 s
  DOC_BYTES 80005 ok 17.86 s
  ```
  Standalone regex timing: `re.findall(r'\]\(([^)]+)\)','](' * n)` takes 0.1 s, 0.4 s, 1.53 s, 5.8 s for n = 5000, 10000, 20000, 40000.
- Instances: this one site (the same regex family in the decided R1-C13 was rejected for false/missed matches, not for cost; the cost is new evidence).
  The per-link `matches=[p for p in tree ...]` scan at `:196` is O(tree) per link and was not measured.
- Severity note: needs a hostile or pathological tracked document, so MINOR.

## H2-R5-L2-3 — text-unicode — MINOR — literal-bracket exemption removes only innermost spans, so nested-bracket pytest IDs are still refused

- Location: `tools/role_worktrees/model.py:114` (`value=re.sub(r'\[[^\[\]]*\]','',value)` — a single pass that strips only bracket spans without inner brackets).
- Expected: docs/development.md (changed in round 4): "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms
  outside those spans remain screened", and the R16/constraint-14 requirement that ordinary pytest node IDs such as `tests/test_x.py::test[password=1]`
  remain literal safe arguments.
- Actual: a node ID whose bracket span contains an inner bracket is only partly stripped; the remainder is screened as if it were outside any span, so an ID
  with a nested bracket followed by a space, comma or non-ASCII character and then `password=` is refused with exit 2 `invalid_input`.
- Reproduction (`uv run --locked python` calling `credential_token`):
  ```
  't.py::t[[1] password=2]'            True    (refused)
  't.py::t[a[0] password=1]'           True    (refused)
  't.py::t[x[1],password=2]'           True    (refused)
  't.py::t[[1]-user=1,password=2]'     True    (refused)
  't.py::t[日[1]password=2]'           True    (refused)
  't.py::t[[1, 2]-password=3]'         False
  't.py::t[a[1]password=2]'            False
  't.py::t[password=1]'                False
  ```
  The same pattern with only one bracket level (`t[x password=1]`, `t[日-password=1]`) is accepted, so the inconsistency is the nesting.
- Instances: `credential_token` is the only screen (used by `cli.main` run tokens, `execution.run`, `absolute()`, selection metadata at `model.py` Config.load).
- New or old: the commit before the correction (a37308c) also returned True for these nested forms (the lookbehind there saw the same space/comma), so
  this is not a regression of round 4; it is a residual of the accepted R3-C3/R4-C1 fix. The direction is the safe one (over-refusal, no credential accepted),
  hence MINOR and arguably documentation-only ("innermost bracket spans").

## Probes run with no finding (record)

- Credential screen matrix (`p1.py`): NFD `é`, CJK-glued, Hangul/Kana-glued, NBSP before `=`, `PGPASSWORD`, `--db-password=`, `--password` and
  `--no-password` as path segments, driver-qualified URIs glued to CJK, keyword DSNs beside an IPv6 bracket; full-width `ｐａｓｓｗｏｒｄ=` / `＝` and
  `paſſword=` / zero-width-joined spellings are not treated as credentials (not libpq spellings, contract excludes NFKC). Time on 1,000,000-character inputs
  (`a`*n, `[`*n, `[a`*n, `a=`*n, `/`*n, space runs): 0.02 to 0.18 s, no backtracking blow-up.
- CLI (`p2.py`, `p3.py`): upper-case, newline-suffixed, full-width-digit, Arabic-digit, empty, 39-char, 4,300-char and 1,000,000-char `--sha`; `--sha -x…`;
  `--rol`, `--lay`, `--layout=` forms; NUL in `--layout`; relative and `..` layouts; 100,000-token and 1,000,000-character run commands; lone-surrogate token;
  `--run-id` with `é`, newline, 65 chars, empty. All exit 2 `invalid_input` or argparse exit 2 as R135 requires, with a missing layout, and no argument is echoed.
  Layout of 5,147 / 403 / 447 characters (component over 255) gives exit 1 `unsupported_path`; 비*200 and a*255 components are accepted by the host.
- Writer holdout links (`test_probe_a.py`): plain, upper-case, NFD, descendant, `./`, `//`, trailing-slash and Unicode holdout names
  (`홀드아웃`, `Café`, `ß`, `İx`, full-width) with NFC, NFD, upper, lower, casefold and swapcase spellings all refuse with exit 1 `excluded_revision` on this
  case-insensitive, normalization-insensitive APFS volume; holdout path never created. (On this host the reserved-but-absent holdout is treated as
  case/NFC-folded, so a link to `…/SS` is refused for a holdout named `ß`; conservative over-refusal, not reported.)
- Lease file types (`test_probe_f.py`): FIFO, directory, symlink, `/dev/null` symlink, empty file at `leases/review.lock` and `leases/review.active.json`
  for `status` and `remove`: no hang, exit 1 or 2 with fixed classes; unix-socket variant could not be created (path too long), not pursued.
- `projection.excluded`/`snapshot` unicode behaviour read against R118–R125 and Q2: NFC+casefold applied to components; `ſ` folds to `s` (over-exclusion only);
  no NFKC; no hole found for `.env*`, secret names or vote tokens.
