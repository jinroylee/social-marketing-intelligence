# H2 round 5 — merged candidates (review head be6db2c)

Hunters: L1 (1 finding), L2 (3), L3 (2), L4 (2) = 8 raw findings -> 6 candidates. Hunt files: `hunt-L1.md` .. `hunt-L4.md` in this directory.

**Baseline check (b662c7a).** Every file the candidates cite (`tools/role_worktrees/*`, `tools/accept_role_worktrees.py`, `tools/manage_role_worktrees.py`) is absent at b662c7a (`git cat-file -e b662c7a:<path>` fails for each; the whole H2 feature is new in `b662c7a..be6db2c`). No candidate defect is present at the baseline, so **no candidate is PRE-EXISTING** (PRE-EXISTING = no for C1–C6). Where a hunter wrote "pre-existing", it meant "present at the round-4 head a37308c", which is not the harness definition; that is recorded per candidate as "present at a37308c".

**Decided list.** No candidate is a decided finding. C1, C2, C3, C4, C6 are related to decided entries (named per candidate) and are kept because each brings new evidence, stated per candidate.

No votes are recorded in this file.

---

## C1 — credential screen lets `password=` through after an unbalanced bracket

- Lenses: L1-1, L3-2, L4-2 (merged duplicates). Class: hostile-input / doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/model.py:114-115` (`credential_token`: `re.sub(r'\[[^\[\]]*\]','',value)` strips only balanced spans; lookbehind `(?<![A-Za-z0-9_\[\]-])` still exempts a name preceded by `[` or `]`). Consumers: `cli.py` run tokens, `execution.run`, `model.absolute()`, `Config.load` input paths.
- Expected: `docs/development.md:326` (added in the round-4 correction) and `tools/role_worktrees/AGENTS.md`: "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened." Contract R101/G14, AC13/AC15, constraint 35: a credential-looking token exits 2 with the fixed diagnostic.
- Actual: `password=`, `--password=` and `PGPASSWORD=` glued to an unmatched `[`, a stray `]`, or a `]` left after the balanced-span strip are not screened; CLI `run` then fails later with exit 1 instead of exit 2.
- Reproduction (re-run by the review lead at be6db2c):
  ```
  $ uv run --locked python - <<'EOF'
  import sys;sys.path.insert(0,'.')
  from tools.role_worktrees.model import credential_token as c
  for t in ['password=x','x]password=x','[password=x','t.py::t[[1] password=2]','t.py::t[password=1]']:print(repr(t),c(t))
  EOF
  'password=x' True
  'x]password=x' False
  '[password=x' False
  't.py::t[[1] password=2]' True
  't.py::t[password=1]' False
  ```
  Hunter reproductions (literal, from the hunt files): `'x[password=1' False`, `'x]password=1' False`, `'[[x]password=secret]' False`, `'tests/t.py::t[a]]password=1' False`, `'x]PGPASSWORD=y' False`, `'a]--password=x' False`; controls `'a[b]password=1' True`, `'x[a]--password=1' True`. CLI: `manage_role_worktrees.py run --layout <missing> --role review -- cmd 'password=x'` -> exit 2 `invalid_input`; with `']password=x'` and `'[password=x'` -> exit 1 `unavailable` (L1); with a created review role, `x]password=secret` and `x[password=secret` -> exit 1 `database_unavailable`, `a[b]password=secret` -> exit 2 (L3). Path screen: `absolute('<dir>/nosuch/]password=1')` accepted, `absolute('<dir>/nosuch/password=1')` refused exit 2 (L1).
- PRE-EXISTING: no (code absent at b662c7a). Present at a37308c: yes (bracket characters were already in the lookbehind class; the doc sentence promising screening outside spans is new at be6db2c).
- Decided relation: same class as H2-R1-C16, H2-R2-C1, H2-R3-C3, H2-R4-C1. New evidence: the unbalanced-bracket residue is not covered by the round-4 correction or `tests/test_role_worktrees_round4.py`, and the round-4 doc sentence asserts it is screened.
- All instances: unmatched `[` before the name; stray `]` before the name; `]` left after balanced-span removal; nested `[[...]]` (inner span removed, outer brackets remain). One function, so the same set applies to run argv (cli, execution), `absolute()` (layout root, state/path inputs) and `inputs.required`/`optional` paths.

## C2 — nested-bracket pytest IDs followed by a separator and `password=` are still refused (single-pass span strip)

- Lens: L2-3. Class: text-unicode. Proposed severity: MINOR (over-refusal only; no credential accepted).
- Location: `tools/role_worktrees/model.py:114` (single `re.sub` removes only innermost spans).
- Expected: `docs/development.md` (round-4 text): "Literal bracketed ID/name spans preserve their contents across scripts"; R16 / constraint 14: ordinary pytest node IDs such as `tests/test_x.py::test[password=1]` stay literal safe arguments.
- Actual: after the innermost span is removed the remainder is screened as if outside a span, so some IDs with a nested bracket are refused with exit 2 `invalid_input`.
- Reproduction (L2, `credential_token`):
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
  The review lead re-ran `'t.py::t[[1] password=2]'` -> True and `'t.py::t[password=1]'` -> False at be6db2c.
- PRE-EXISTING: no (code absent at b662c7a). Present at a37308c: yes (same results; not a round-4 regression).
- Decided relation: residual of H2-R3-C3 / H2-R4-C1. New evidence: nested-bracket forms; the hunter notes the doc sentence may only need to say "innermost bracket spans".
- All instances: `credential_token` is the only screen (`cli.main` run tokens, `execution.run`, `absolute()`, `Config.load`).

## C3 — acceptance entry point validates `--base`/`--sha` syntax after layout access (R135 applied to one CLI only)

- Lens: L4-1. Class: registry-drift / doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/acceptance.py:93-99` (`main` calls `Config.load(Path(args.layout))` before `accept()` reaches `revision()` at `acceptance.py:53`, `model.py:160`). Fixed ordering at `tools/role_worktrees/cli.py:38-41`.
- Expected: constraint 35 (layout-independent argument syntax and required values validated before layout/filesystem/repository access; malformed, non-full-hex or option-looking SHA exit 2 regardless of layout availability); contract R135; `docs/development.md:326` and `tools/role_worktrees/AGENTS.md`: "Operation syntax, required SHA format and command-token checks precede layout access", in a document that also names `tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA`.
- Actual: with an unavailable layout, `accept_role_worktrees.py` exits 1 `acceptance_incomplete`/`unavailable` for a malformed SHA; `manage_role_worktrees.py create --sha HEAD` exits 2.
- Reproduction (re-run by the review lead for the first line; the rest from L4):
  ```
  $ uv run --locked python tools/accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD
  {"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}   exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef0123456      (39 hex)   -> same, exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef01234567Z    (41)       -> same, exit=1
  $ ... --base HEAD --sha 0123456789abcdef0123456789abcdef01234567   -> same, exit=1
  $ uv run --locked python tools/manage_role_worktrees.py create --layout /nonexistent/x --role review --sha HEAD
  {"origin": "tool", "status": "invalid_input", "code": 2}   exit=2
  ```
  `--sha --bad` exits 2 (argparse). `tests/test_role_worktrees_round4.py::test_invalid_operation_arguments_precede_layout_load` drives only `cli.main`.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: extends H2-R4-C3 (Answerer r4, R135) to the second CLI. New evidence: acceptance entry unchanged by the round-4 fix.
- All instances: `--base` and `--sha` in `acceptance.main`. Caveat: R135's text names "create/refresh SHA"; if R135 is limited to `manage_role_worktrees`, the doc sentence is still broader than the code.

## C4 — `Layout.status` reports `active_or_stale` for a run that completed cleanly (open-then-lock race on `active.json`)

- Lens: L3-1. Class: composition-order / behaviour-change. Proposed severity: MINOR.
- Location: `tools/role_worktrees/layout.py:115-123` (new `Layout.status`: `os.open(active.json)` then `flock(LOCK_SH|LOCK_NB)` on that descriptor, success -> `Refused(1,'active_or_stale')`), with `tools/role_worktrees/execution.py:106-125` (`ownership.unlink()` then `stable_source` release on completion).
- Expected: contract R136 / constraint 36 and `docs/development.md:372`, `AGENTS.md:31`: status uses the locked ownership marker, "never PID or age alone"; `active_or_stale` is for stale or uncertain ownership; a stable managed run keeps status ordinary.
- Actual: if the run completes between status's `open` and `flock`, status locks the already-unlinked inode, succeeds, and refuses `active_or_stale` for a run that ended with exit 0 (the descriptor's inode is never compared with the path; existence is not re-checked after locking). Window is microseconds; the probe forces it with a hook after `os.open`.
- Reproduction (L3 `test_probe_race.py`, run in a thread; `os.open` wrapped so the run completes right after status opens `review.active.json`):
  ```
  STATUS_REFUSED 1 active_or_stale
  RUN_RESULT_CODE 0 owner_exists False
  FRESH_STATUS True
  ```
  The L1 hunter's separate real 3-second managed run (status/refresh/remove/second run polled mid-run) showed no mid-run fault; it did not target the completion boundary. `test_C5_status_during_stable_managed_run` polls once mid-run only.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: H2-R4-C5 (R136) is decided; this concerns the correction's own ownership check racing run completion. New evidence: forced-interleaving probe above.
- All instances: the open-then-lock pattern exists only at `layout.py:116-123`; `leases/<role>.lock` is never unlinked.

## C5 — writer holdout-link walk is quadratic in the number of components of a long tracked symlink target

- Lens: L2-1. Class: hostile-input (very long path / very large input). Proposed severity: MINOR (stall, not a wrong decision).
- Location: `tools/role_worktrees/projection.py:124` (`candidate.is_relative_to(root)`), `:129` (`elif not candidate.is_relative_to(root)`, added in round 4), `:120` (`pending.pop(0)`).
- Expected: constraint 32 / R10 (over-long path -> exit 1 `unsupported_path`), AC15 (hostile input refused without mutation): work proportional to input size, as the reader walk in the same file.
- Actual: each component calls `Path.is_relative_to(root)` twice, each O(depth) on CPython 3.13.9, so total time is O(n²). Runs for writer `create`, `refresh`, `status` before checkout.
- Reproduction (L2, direct call of the real function with a stubbed blob read):
  ```
  p5.py inroot 2000   ->  inroot 2000 4001 25.21 s
  p5.py ext 1000      ->  ext 1000 2014 2.72 s
  p5.py ext 2000      ->  ext 2000 4014 16.41 s
  p5.py inroot 6000   ->  (killed by `timeout 55`)
  p5.py dotdot 2000   ->  dotdot 2000 6001 0.0 s      (control)
  p5.py single 4000   ->  single 4000 4000 0.0 s      (control)
  ```
  Through `Layout.create('implementor', sha)` with a tracked symlink `lnk -> a/a/.../x`:
  ```
  TARGET_BYTES 201 n 100 ('ok', 0.26)
  TARGET_BYTES 1001 n 500 ('ok', 2.47)
  TARGET_BYTES 2001 n 1000 (1, 'unavailable', 4.19)
  TARGET_BYTES 3981 n 1990 (1, 'unavailable', 24.37)
  ```
  (results above 1,024 bytes are git refusing the link on macOS before the tool returns; time is spent before git is reached.) Not re-run by the review lead.
- PRE-EXISTING: no (code absent at b662c7a). Instance at `:124` dates from round 2; `:129` is new in round 4.
- Decided relation: not on the decided list (H2-R4-C2/C4 are about host stat and `..` collapse).
- All instances: `:124`, `:129`; `pending.pop(0)` at `:120` is quadratic but cheap (0.27 s for 2,000 pops on a 1,000,000-element list).

## C6 — durable-document link regex backtracks quadratically on reader publication

- Lens: L2-2. Class: hostile-input (very large input). Proposed severity: MINOR.
- Location: `tools/role_worktrees/projection.py:185` (`re.findall(r'\]\(([^)]+)\)', text)`).
- Expected: bounded, proportional work for a tracked `docs/*.md`; AC1/AC14 refusal without mutation, no unbounded stall.
- Actual: text with many `](` and no `)` makes each `](` scan to end of text: O(n²). An 80 KB tracked document delays reader `create` ~18 s.
- Reproduction (L2 `test_probe_e.py`, real `Layout.create('review', sha)`; doc = `# t\n` + `](` × n):
  ```
  DOC_BYTES 5 ok 0.37 s
  DOC_BYTES 20005 ok 1.47 s
  DOC_BYTES 40005 ok 4.71 s
  DOC_BYTES 80005 ok 17.86 s
  ```
  Standalone: `re.findall(r'\]\(([^)]+)\)','](' * n)` takes 0.1 s, 0.4 s, 1.53 s, 5.8 s for n = 5000, 10000, 20000, 40000. Not re-run by the review lead.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: H2-R1-C13 (same regex) was REJECTED for false/missed matches. New evidence: algorithmic cost, not match correctness.
- All instances: this one site; the per-link `matches=[p for p in tree ...]` scan near `:196` is O(tree) per link and was not measured.

---

## Hunter probe lists (no candidate)

- L1: projection for all three roles at be6db2c; real 3-second managed run with concurrent status/refresh/remove/second run/create/other role (busy, ready, independent as R136 requires); `flock` EX->SH conversion stress on Darwin (0 failures in ~4 million conversions); full `a37308c..be6db2c` diff vs R135/R136, constraints 35/36, AC1/AC14/AC15; AC1–AC20 mapped to code.
- L2: credential matrix (NFD, CJK/Hangul/Kana glue, NBSP, PGPASSWORD, `--no-password`, URIs, IPv6 DSNs, full-width and long-s spellings, 1,000,000-char inputs at <= 0.18 s); ~40 CLI argument cases (SHA, flags, run-id, layout lengths, 100,000-token commands) all exit 2 or 1 as specified; writer holdout-link spellings (NFC/NFD/case/`.`/`//`/Unicode names) all refuse; lease-file types (FIFO, directory, symlink, `/dev/null`, empty) no hang; `projection.excluded`/`snapshot` Unicode behaviour vs R118–R125.
- L3: R135 ordering in `cli.main`; `Layout.status` callers incl. `acceptance.accept`; `starting_pool` merge; `stable_source` busy behaviour; host-symlink traversal timing on the real repo (44 tracked links, 0.49 s at both a37308c and be6db2c); new docs/AGENTS.md paragraphs vs code.
- L4: every `Refused(<code>, '<kind>')` emitter vs consumers; `Layout.status` lock protocol vs `stable_source` order; NUL/`unsafe_link` and errno claims vs `projection.py:75-148`; receipt text vs `execution.py:28-43`; AGENTS.md/CLAUDE.md symlink pair; version and limit labels vs `.github/workflows/checks.yml` and `model.py`; manage CLI with missing layout.
- PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md`/`CLAUDE.md` is expected and not a finding; no other guard diagnostic was reported.
