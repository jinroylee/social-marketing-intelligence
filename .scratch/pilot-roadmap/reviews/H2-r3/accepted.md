# H2 round 3 — accepted findings (binding)

Tally (tools/tally.py, reviews/H2-r3/tally.txt): C1 ACCEPT MINOR; C2 ACCEPT MINOR; C3 ACCEPT MINOR; C4 ACCEPT MINOR; C5 ACCEPT MINOR. Rejected: none. Sent to the Answerer: C6 (PRODUCT DECISION); their decisions are appended below before the correction runs.

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions (answers/H2-plan-gate.md, answers/H2-r0-decisions.md, answers/H2-r1-decisions.md, answers/H2-r2-decisions.md, answers/H2-r3-decisions.md once written) are binding.

---

# C1 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Reject tracked writer symlinks resolving to the configured external holdout or descendants under supported host aliases, while never opening holdout contents. Commit regression `test_writer_holdout_aliases_refuse_before_publication` first: temporary repo, reserved empty synthetic target, exact spelling, case alias on a case-insensitive host, existing-ancestor alias and `/var` alias where supported; create and refresh must refuse `(1, excluded_revision)` without changing source/state/registration. Add a status control using a committed writer link and controls for absolute/relative targets, descendants, tracked directory/link chains, dot segments and Unicode normalization supported by the host. Public and unrelated outside links retain their existing behavior. Scope: writer link resolution and its three consumers, tests and matching docs; do not change reader visibility, real holdout contents or the threat boundary.

---

# C2 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Preserve host ENAMETOOLONG as `(1, unsupported_path)` from every relevant path operation, with acceptance wrapping that reason, without guessed portable limits, traceback, value echo or resource mutation. Commit `test_composed_and_derived_long_paths_keep_unsupported_path` first: a host-derived multi-component valid root accepted by `absolute()` whose metadata/generation child causes ENAMETOOLONG; exercise status/create/refresh/remove/run/acceptance and layout/roles/external/persisted metadata consumers. Expected fixed code/reason and unchanged prior resources/modes/registrations. Add deterministic errno-injection controls for derived generation and output operations, plus malformed/traversing/symlink cases remaining exit 2. Scope: error classification and transactional cleanup at these existing boundaries; preserve all other refusal classes and do not change the shared checker.

---

# C3 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Make the existing literal-ID/name exemption independent of ASCII versus CJK/accented adjacency while retaining the finite credential grammar. Commit `test_unicode_literal_password_ids_match_ascii_controls` first: ASCII/CJK/accented/NFC/NFD/full-width ordinary node IDs with the same hyphen/bracket structure reach the normal admission boundary (absent role => 1 absent), and literal profile paths remain eligible. Real keyword DSNs, leading/non-leading password assignments, supported URI/driver spellings and password flags must still refuse before launch across argv/path/profile consumers; preserve --no-password and existing ASCII controls. Scope: the shared token classifier and focused boundary tests. Do not broaden accepted credentials or invent a general secret-content classifier.

---

# C4 — MINOR

## Finding (merged candidate)

## C4 — Docs and AGENTS.md omit the round-2 writer-link refusal
- Lens(es): L4 (H2-R3-L4-2). Tags: doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/projection.py:73-97`, `layout.py:64-67,129-134,178-181` (behaviour); `docs/development.md:316` and `tools/role_worktrees/AGENTS.md` (omission).
- Expected: AC8 and catalog C4 row 1 (every changed public behaviour is stated in the doc); `docs/development.md:316` states only "Managed writer revisions containing tracked historical holdouts refuse rather than becoming sparse" and that the holdout path is reserved.
- Actual: no doc text says that a tracked writer symlink resolving into the external holdout refuses the revision with exit 1 `excluded_revision` at create, refresh and status, nor how it is evaluated.
- Reproduction: `git grep -n "excluded_revision\|symlink\|tracked link" -- docs/development.md tools/role_worktrees/AGENTS.md` shows no line about writer links (hits are unrelated lines 11 and 310); behaviour is covered only by `tests/test_role_worktrees_round2.py` lines 100 and 120.
- Instances: `docs/development.md` and `tools/role_worktrees/AGENTS.md`; no other doc.
- New evidence vs decided H2-R1-C10 (docs omit contract-required interfaces) / H2-R2-C3 (fix 97c61fb): the r2 fix added behaviour without the doc line.
- PRE-EXISTING: no.

## Correction instruction

State in development docs and module instructions that writer create/refresh/status reject tracked links into the external reserved holdout with exit 1 excluded_revision, how supported aliases/chains are evaluated, and that holdout content is never read. Commit a behavior-first documentation regression `test_documented_writer_holdout_link_refusal` using an exact synthetic link and all three consumers, plus a semantic docs assertion for this policy. Expected refusal with unchanged state and accurate docs; avoid an exact sentence/keyword-only proxy. Scope: these two instruction/document sources and their relative CLAUDE symlink relationship; obtain applicable exact protected approval through the existing process, without editing the real trust store or weakening H1.

---

# C5 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Reseal source parents on every failed preparation path, including failures at generation-directory creation, and ensure readiness validation catches compromised parent placement protection. Commit `test_generation_mkdir_failure_preserves_ready_parent` first: review and validator A, request B, inject ENOSPC/EDQUOT/EIO/ENAMETOOLONG/FileExistsError at base.mkdir; state/SHA/source/registration and ancestor modes remain unchanged, ordinary old-generation rename fails, status is accurate and retry succeeds after removing the injection. Include absent-role creation and downstream preparation controls; preserve existing exception sanitation/classification. Scope: lifecycle preparation cleanup and relevant permission validation, without broad permission changes, force cleanup of unmanaged paths or discarded evidence.

---

# Product-decision items (Answerer, answers/H2-r3-decisions.md; binding)

These were not accepted by vote; the Answerer decided their intent and each requires the correction or evidence stated in its decision. Treat each as an accepted MINOR finding: regression test first, then the change. Where the Validator's conditional correction instruction differs from the decision, the decision governs.

---

# C6 — MINOR (product decision)

## Finding (merged candidate)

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

## Product decision

A candidate revision is supported only when every tracked Git pathname decodes as strict UTF-8, including names beneath default-hidden or fixed-excluded directories. Encountering any unsupported pathname during snapshot validation must refuse with exit 1 `unsupported_git_path` before checkout/publication, for every role; no replacement decoding, omission or visible-only exception is required. Document this whole-tree boundary and add synthetic hidden/excluded cases alongside the visible-name case.

This clarifies the scope of the round-2 C5 correction. It does not revise the prohibition on reading excluded file contents: Git tree path/mode/object metadata may be examined for snapshot validation, but excluded blobs remain unread and unpublished. A failed refresh preserves the old ready generation and assignment; validation of that old supported revision must not be blocked merely because a newer requested revision is unsupported.

### Contract row (ready to paste)

| R134 | C6 | Candidate Git tree has a non-UTF-8 pathname under src/, an unselected default-hidden review directory, answers/, or implementor/; separately refresh a supported ready A to such a B. | Each unsupported candidate refuses with exit 1 unsupported_git_path before checkout/publication for every role, without pathname-byte echo, replacement decoding, excluded-blob reads or publication. Failed refresh leaves A ready and unchanged; status/run of A validate A rather than unsupported B. Documentation states that the UTF-8 pathname requirement covers the entire tracked tree, including hidden/excluded entries. Synthetic regression evidence covers visible, hidden and fixed-excluded cases. | AC3, AC5–6, AC14–15 |

### CONSTRAINT (neutral)

Every candidate tracked pathname must decode as strict UTF-8 before role projection; unsupported names anywhere in the tree cause exit 1 unsupported_git_path. Tree metadata inspection does not authorize excluded blob reads. Preserve the previous ready generation on refusal and do not echo unsupported pathname bytes.

### Rationale

H2 already validates whole-tree metadata for normalization collisions and supported Git entry shapes before projection. A single explicit pathname-encoding boundary keeps that validation deterministic without introducing a second byte-level exclusion and collision system for private paths. Inspecting a path in Git tree metadata is distinct from reading its file contents, so this does not weaken isolation. The real repository has no affected names according to the supplied finding; support for arbitrary Git byte names is not necessary for the local workflow.

The correction should make the restriction explicit rather than imply hidden names are portable. Existing ready assignments remain usable after a rejected new candidate, as required by the lifecycle contract.

## Validator's conditional correction instruction (subordinate to the decision)

No correction is required under the current interface. If the product owner accepts a change to allow unsupported names only when fixed-excluded, first specify whether collision/unsupported metadata validation still spans hidden entries. Then commit `test_hidden_raw_git_names_follow_approved_policy`: hidden name omitted with zero excluded-blob reads and visible name still refuses `(1, unsupported_git_path)`, through create/refresh/status with unchanged failed-refresh assignment. Scope: explicit metadata policy, projection/tests and accurate docs; do not decode lossily, publish private bytes or silently reinterpret the existing global refusal.
