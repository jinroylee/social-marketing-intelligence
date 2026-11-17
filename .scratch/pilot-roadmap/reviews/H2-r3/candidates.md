# H2 round 3 — merged candidates (review lead)

Head: d5db56d (product code last changed at 333726c). Hunters: L1, L2, L3, L4 (files `hunt-L1.md` … `hunt-L4.md` in this directory). Six candidates, no votes in this file.

Baseline check (b662c7a): `git ls-tree -r --name-only b662c7a | grep -i role_worktree` is empty. `tools/role_worktrees/` (all 13 files) first appears inside b662c7a..d5db56d (26 commits touch it), so none of the defects below can exist at the baseline. Every candidate is tagged PRE-EXISTING: no. Where a candidate touches a decided finding, the new evidence is stated; none is dropped for being decided.

Summary: 6 candidates — proposed MAJOR 1 (C1), MINOR 5 (C2–C6); PRE-EXISTING 0.

---

## C1 — Writer holdout-link refusal is lexical and case/alias-sensitive
- Lens(es): L1 (H2-R3-L1-3), L2 (H2-R3-L2-1), L3 (H2-R3-L3-1). Tags: spec-intent, hostile-input, composition-order. Proposed severity: MAJOR (L1, L2: MAJOR; L3: MINOR as defence in depth).
- Location: `tools/role_worktrees/projection.py:73-97` (`writer_holdout_links`, comparison at line 96 `prefix==holdout or prefix.is_relative_to(holdout)`); called from `layout.py:130` (create), `layout.py:67` (status/validate), `layout.py:170` (refresh).
- Expected: AC8 / contract: "No managed tree contains either historical holdout path or a link to the external directory"; decided H2-R2-C3 (tracked writer links into the reserved holdout refuse `excluded_revision` before checkout/refresh and during status); decided H2-R1-C14 (containment is not lexical/case-sensitive; `model.within()` compares existing-ancestor `st_dev/st_ino`).
- Actual: a tracked symlink naming the holdout by another spelling is accepted by `create('implementor', sha)` and, once the holdout directory exists, reads it. Alias spellings accepted: case variants (APFS is case-insensitive on the probe host), `./` segments plus case, `/var` vs `/private/var` and `/tmp` vs `/private/tmp` host aliases, upper-cased existing ancestors; NFC/NFD (L2, reasoned, not probed by L3).
- New evidence vs decided H2-R2-C3 / H2-R1-C14: the round-2 check compares pure strings; the identity-based `within()` from the round-1 fix is not used; the round-2 tests (`tests/test_role_worktrees_round2.py:82-101`, 16 variants) use only the exact `str(holdout)` spelling.
- Reproduction (L1, over the repo fixture; holdout later created and read through the link):
  ```
  CREATED private-strip /var/folders/.../test_writer_link_alias_private0/reserved-holdout
  reads through link: secret
  CREATED case /private/var/folders/.../test_writer_link_alias_case_0/RESERVED-HOLDOUT
  reads through link: secret
  CREATED dotted-case /private/var/folders/.../test_writer_link_alias_dotted_0/./RESERVED-HOLDOUT
  reads through link: secret
  3 passed
  ```
  (host check: `ls /USERS` succeeds, so the volume is case-insensitive.) Control, exact spelling: refused `excluded_revision`.
- Reproduction (L2, `link2.py`, synthetic holdout `ext/holdout`, `cfg.holdout` = its realpath):
  ```
  fs case-insensitive: True
  plain            REFUSE ('excluded_revision',)
  upper            ACCEPT      # target  <realpath>/ext/HOLDOUT
  upper-ancestor   ACCEPT      # target  <REALPATH-UPPERCASED>/ext/holdout   (ancestor exists)
  tmp-alias        ACCEPT      # target  /tmp/.../ext/holdout   (os.path.samefile(alias, holdout) == True)
  ```
- Reproduction (L3, `Layout.create('implementor', sha)`, holdout never created):
  ```
  holdout /private/var/folders/.../test_writer_alias_case_0/reserved-holdout   raw /private/var/folders/.../test_writer_alias_case_0/RESERVED-HOLDOUT
  ACCEPTED case cad97331a40e8803972f18ef4c0d86bb5669f7ec
  holdout /private/var/folders/.../test_writer_alias_private_tmp_0/reserved-holdout   raw /var/folders/.../test_writer_alias_private_tmp_0/reserved-holdout
  ACCEPTED private-tmp ed0736e93583eb426d64f52aafe7f07252627e5e
  (control, identical spelling)  REFUSED unicode 1 excluded_revision
  ```
  Command form (L3): `cd tests && PYTHONPATH=<repo>:. uv run --locked --project .. pytest -q -s -p no:cacheprovider <scratchpad>/probe/test_l3.py -k writer_alias --rootdir=<scratchpad>/probe`.
- Instances: create, refresh and status validation share `writer_holdout_links`; relative-link chains walked through tracked links use the same lexical prefix and a case-sensitive `key in tree` lookup. Links to an ancestor of the holdout are not raised (contract names the directory itself).
- PRE-EXISTING: no (module and check absent at b662c7a).

## C2 — ENAMETOOLONG on composed/derived paths is not `unsupported_path`
- Lens(es): L4 (H2-R3-L4-1), L1 (H2-R3-L1-1), L3 (H2-R3-L3-2). Tags: registry-drift, doc-drift, spec-intent, hostile-input. Proposed severity: MINOR.
- Location: `tools/role_worktrees/model.py:109-112` (only ENAMETOOLONG mapping, inside `absolute()`), `model.py:82-83` (`read_json` maps every OSError to exit 2 `invalid_input`), `cli.py:38-39` (`(location/'layout.json').exists()`), generic `except OSError` at `cli.py:56-58` and `acceptance.py:96-98` (status `unavailable`), `layout.py:31,33,91,96,116,141,144-146`, `execution.py:55`, `acceptance.py:23-28`, `permissions.py:16,53,90`.
- Expected: contract R132 / constraint 32 / `docs/development.md:310`: an otherwise-valid absolute path causing host ENAMETOOLONG "when used as layout, holdout, roles file, external input or persisted path" exits 1 with reason `unsupported_path`, including `acceptance_incomplete` with that reason, across all consumers; exit 2 `invalid_input` stays for malformed/unsafe input.
- Actual: only a single over-long component caught in `absolute()` is `unsupported_path`. A valid layout path that passes `absolute()` but whose composed child (`layout.json`, `sources/<role>/<gen>/tree`) is too long:
  - `status` exit 1 `unavailable`; `create`/`remove`/`refresh`/`run` exit 2 `invalid_input`; acceptance exit 2 `acceptance_incomplete`/`invalid_input` (path ~1015 chars, macOS PATH_MAX 1024).
  - A 975–985-char layout root with a valid `layout.json`: `create` exit 1 `unavailable` (raw `OSError` errno 63 from `git worktree add` / `base.mkdir`), leaving an empty `sources/review/<gen>` directory (L3: "orphan, registered 1").
- New evidence vs decided H2-R2-C6 (Answerer: exit 1, reason `unsupported_path`, R132): the round-2 test uses only `root/('x'*4097)` (one component) so it never reaches composed or derived paths; docs line 310 states the broader behaviour.
- Reproduction (L4, nonexistent path in scratchpad, 200-char components, total 1015, `len(layout+'/layout.json') == 1027`):
  ```
  cli.main(['status','--layout',layout,'--role','review'])  -> stderr {"origin":"tool","status":"unavailable","code":1}   exit 1
  cli.main(['create',...,'--sha','0'*40])                    -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
  cli.main(['remove',...])                                   -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
  cli.main(['refresh',...,'--sha','0'*40])                   -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
  cli.main(['run',...,'--','true'])                          -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
  read_json(Path(layout)/'layout.json')                      -> Refused 2 invalid_input
  acceptance.main(['--layout',layout,'--base','0'*40,'--sha','0'*40]) -> {"code": 2, "status": "acceptance_incomplete", "reason": "invalid_input"}
  ```
- Reproduction (L1, derived-path case, fixture `layout.json` copied under `deep(tmp_path/'x',985)`):
  ```
  rootlen 985
  EXC OSError None None 63
  rc 1   {"origin":"tool","status":"unavailable","code":1}
  ```
- Reproduction (L3, root length 975, every component <=255):
  ```
  root len 975
  CLI create 1 {"origin": "tool", "status": "unavailable", "code": 1}
  RES 1 unavailable
  RES orphan ['0332455f5dd74d0eb6436151a4c7a3d7'] registered 1
  ```
  Probe: `test_l3.py -k "long_derived or long_orphan"`.
- Instances: (a) `read_json` of layout.json, roles file, state and lease files; (b) CLI/acceptance `except OSError` → `unavailable`; (c) existence probes without classification (listed above); (d) `base.mkdir`/`materialize` for derived generation paths; (e) by reading only, `output.mkdir(parents=True)`/`stdout.log` in `execution.run` (not reproduced).
- PRE-EXISTING: no.

## C3 — `credential_token` lookbehind is ASCII-only: bracketed pytest ids refused next to non-ASCII characters
- Lens(es): L2 (H2-R3-L2-2). Tags: text-unicode. Proposed severity: MINOR.
- Location: `tools/role_worktrees/model.py:88` (`(?<![A-Za-z0-9_\[\]-])`); consumers `execution.py:43`, `model.py:100,212`.
- Expected: decided H2-R2-C1 / docs: ordinary pytest node ids such as `tests/test_x.py::test[password=1]` remain literal safe arguments; behaviour must not depend on adjacent script (catalog C1 CJK/Latin adjacency).
- Actual (`cred.py`, True = refused):
  ```
  'tests/test_x.py::test[a-b-password=1]'      False   (accepted)
  'tests/test_x.py::test[한글-password=1]'      True    (refused)
  'tests/test_x.py::test[user=1,password=2]'   True
  'tests/test_x.py::test[case password=1]'     True
  ```
  The `-` is consumed by `-{0,2}`; the lookbehind then sees `글`, outside the ASCII class, and matches. Same for accented and full-width neighbours (`é-password=1`).
- Instances: non-ASCII-adjacent hyphen form (clear inconsistency); comma/space-separated bracket contents (arguably policy); the same regex screens layout/state paths and profile input paths, so `docs/user-password=reset.md` is refused as a profile input.
- New evidence vs decided H2-R2-C1 (accepted, MAJOR, keyword-DSN/non-leading `password=`) and H2-R1-C16: the r2 fix's character class is the cause, not the finite-spelling question.
- Note from L3: remaining accepted forms (`1password=`, `x]password=`, ASCII bracketed ids) are the intended literal-id exemptions.
- PRE-EXISTING: no.

## C4 — Docs and AGENTS.md omit the round-2 writer-link refusal
- Lens(es): L4 (H2-R3-L4-2). Tags: doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/projection.py:73-97`, `layout.py:64-67,129-134,178-181` (behaviour); `docs/development.md:316` and `tools/role_worktrees/AGENTS.md` (omission).
- Expected: AC8 and catalog C4 row 1 (every changed public behaviour is stated in the doc); `docs/development.md:316` states only "Managed writer revisions containing tracked historical holdouts refuse rather than becoming sparse" and that the holdout path is reserved.
- Actual: no doc text says that a tracked writer symlink resolving into the external holdout refuses the revision with exit 1 `excluded_revision` at create, refresh and status, nor how it is evaluated.
- Reproduction: `git grep -n "excluded_revision\|symlink\|tracked link" -- docs/development.md tools/role_worktrees/AGENTS.md` shows no line about writer links (hits are unrelated lines 11 and 310); behaviour is covered only by `tests/test_role_worktrees_round2.py` lines 100 and 120.
- Instances: `docs/development.md` and `tools/role_worktrees/AGENTS.md`; no other doc.
- New evidence vs decided H2-R1-C10 (docs omit contract-required interfaces) / H2-R2-C3 (fix 97c61fb): the r2 fix added behaviour without the doc line.
- PRE-EXISTING: no.

## C5 — A failed reader preparation at `base.mkdir()` leaves `sources/<role>` writable while the previous generation reports ready
- Lens(es): L1 (H2-R3-L1-2). Tags: spec-intent, behaviour-change. Proposed severity: MINOR.
- Location: `tools/role_worktrees/layout.py:144-146` (`parent.chmod(0o755)` and `base.mkdir()` run before the `try`/`except` whose cleanup re-seals); `permissions.verify` checks only the generation directory, not `sources/<role>`.
- Expected: contract G1 / AC14 / R66: "failed preparation leaves the previous ready source and assignment unchanged"; source-root replacement/removal is controlled by lifecycle ownership; module comment "Source parents stay sealed."
- Actual: an `OSError` from `mkdir` skips the re-seal; `sources/<role>` stays 0o755 and the old ready generation can be renamed away while `status` says ready.
- Reproduction (create review at A, commit B, pre-create `sources/review/<ffff...>`, force `uuid4` to that value, refresh to B):
  ```
  mode before 0o555
  EXC FileExistsError 17
  mode after failed refresh 0o755
  status ready True True
  worker-style rename of ready generation dir succeeded: True
  ```
- Instances: any `OSError` at `base.mkdir()` (ENOSPC, EDQUOT, EIO, and ENAMETOOLONG from C2 — L1's first C2 repro also printed `sources/review mode 0o755` after the failed create). `materialize`/`prepare` failures are inside the `try` and are covered.
- PRE-EXISTING: no.

## C6 — Non-UTF-8 Git names under hidden or excluded paths now refuse every reader create/refresh
- Lens(es): L3 (H2-R3-L3-3). Tags: behaviour-change. Proposed severity: MINOR. (L1 recorded the non-UTF-8 refusals as conforming; L3 raises the hidden/excluded case.)
- Location: `tools/role_worktrees/projection.py:53-54` (`snapshot`, strict UTF-8 decode of every tree entry before exclusion).
- Expected: constraint 16 / docs: excluded content is not read and exclusions are metadata-only; decided H2-R2-C5 (accepted MINOR) concerns names reaching the visible/included set. `docs/development.md` says "Unsupported UTF-8 Git names refuse before checkout" without saying hidden names count.
- Actual: any tracked non-UTF-8 name, including under `.scratch/pilot-roadmap/answers/` or `.../implementor/`, makes reader create/refresh refuse `unsupported_git_path`. Versus 688fe75 (same fixture):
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
  Probe: `<scratchpad>/probe/test_utf.py`. The writer was already refused at 688fe75 (`unavailable`).
- Instances: `snapshot` is the only decoder; it feeds `project` (all roles), `validate` (status/run/remove) and `refresh`. The real repository tracks zero non-UTF-8 names (`git ls-tree -r -z HEAD`), so there is no present impact.
- Product-intent note: if "refuse every unsupported name, hidden or not" is intended, only a doc line and a hidden-case test are missing; otherwise decode only names that survive exclusion.
- PRE-EXISTING: no (the module is absent at b662c7a).

---

## Dropped or not raised
- Hunter probes with no finding (L1–L4): R133 vote-token grammar (all case/NFC/NFD/`ſ`/dotted-I/separator forms), run `status` field (R2-C2), absent `refresh` ordering (R131), reason-code/status registries across emitters, CLI and acceptance, `lock_probe` retention text, credential screen timing, 3000-link chains and cycles, AGENTS.md/CLAUDE.md symlink, real d5db56d projection for writer/review/validator. PROTECTED_CHANGE on the two AGENTS/CLAUDE files is expected and not a candidate.
- L2: Postgres URI driver spellings outside the contract list (decided H2-R1-C16) and non-ASCII digits in `port.isdigit()` (still exit 1) were not raised.
