# H2 round 4 — merged candidates

Review head `a37308c` (product code last changed `f45de31`). Hunters: L1 (3 findings), L2 (2), L3 (3), L4 (`NO CANDIDATES`). Raw findings: `hunt-L1.md` … `hunt-L4.md` in this directory. Merged 8 raw findings into 6 candidates; none was dropped as decided without new evidence (each has new evidence, noted per candidate).

**Baseline check (`b662c7a`).** `git ls-tree -r b662c7a -- tools/role_worktrees` is empty and `git diff --stat b662c7a a37308c -- . ':!.scratch'` shows every `tools/role_worktrees/*` file as new (25 files, +3702/−3). The H2 module, its docs section and its tests do not exist at the baseline, so no candidate defect can be present at `b662c7a`: **PRE-EXISTING = no for all six**. Where a defect predates round 3, that is said under the candidate.

Tag counts: spec-intent 1 (C3), behaviour-change 4 (C1, C2, C5, C6), hostile-input/text-unicode shared with C1/C2/C4; severities: 6 MINOR, 0 MAJOR, 0 BLOCKER (proposed).

---

## C1 — `credential_token` stops recognising `password=` attached to a non-ASCII letter
- Lens(es): L1 (H2-R4-L1-1), L2 (H2-R4-L2-1). Tag: text-unicode / behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no (round-3 regression).
- File:line: `tools/role_worktrees/model.py:113-115` (`credential_token`, lookbehind `(?<![\w\[\]-])` + NFC).
- Expected: contract R101/G14, AC13: a credential-looking token in extra argv, layout paths or input metadata is refused (exit 2). Decided H2-R2-C1 / H2-R1-C16 require the screen not to narrow; decided H2-R3-C3 asked only that bracketed pytest ids not be refused next to non-ASCII characters. ASCII controls must keep refusing.
- Actual: widening the lookbehind to Unicode `\w` means a non-ASCII letter/digit directly before `…password=` hides the assignment (the identifier group is ASCII-only so the regex cannot start inside the token). `Xpassword=x` is still refused, so the screen now differs by script. At `d5db56d` every spelling below was refused.
- New evidence vs decided H2-R2-C1 / H2-R3-C3: regression introduced by the R3-C3 fix, in the opposite direction (missed match); the R3 test (`tests/test_role_worktrees_round3.py:210`) covers only the bracketed-id shape.
- Reproduction (lead re-ran at head):
  ```
  uv run --locked python -I -c "import sys;sys.path.insert(0,'.')
  from tools.role_worktrees.model import credential_token as c
  for s in ['password=x','e-password=x','日本password=x','épassword=x','Xpassword=x']:print(repr(s),c(s))"
  'password=x' True
  'e-password=x' True
  '日本password=x' False
  'épassword=x' False
  'Xpassword=x' True
  ```
  L1 end-to-end (`run --role review -- cmd <token>`, review role absent): `e-password=<v>` → exit 2 `invalid_input`; `日本password=<v>` → exit 1 `absent`; `é-password=<v>` → exit 1 `absent`. L1 direct: `('Aster는password=x')`, `('éPGPASSWORD=x')`, `('日本--password=x')`, `('日本-password=x')` all False; `('日本 password=x')` True. L2: `'비밀password=x'`, `'x,한password=x'`, `'--한password=x'`, `'密码PASSWORD=x'` False (old regex `(?<![A-Za-z0-9_\[\]-])` True); `absolute('/safe/비밀password=x')` returns the path, `absolute('/safe/Xpassword=x')` raises `Refused` code 2.
- All instances: every caller of `credential_token` — argv check `execution.py:44`, `absolute()` `model.py:126`, input metadata `model.py:240`. L3 probed U+0080..U+2FFFF: only categories Ll, Lm, Lo, Lt, Lu, Nd, Nl, No change (old True, new False); no punctuation, format, mark or space character changes.

## C2 — writer holdout-link check stats arbitrary host paths; unrelated tracked links now refuse create/refresh/status
- Lens(es): L2 (H2-R4-L2-2), L3 (H2-R4-L3-1). Tag: behaviour-change / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no (round-3 regression of the H2-R3-C1 fix; the writer-link check itself is round 2).
- File:line: `tools/role_worktrees/projection.py:87-100` (`holdout_target`, `ancestor.stat()` at ~`:94`, anchor `stat()` ~`:86`), `case_aliases` `samefile` (`:73-80`), reached from `writer_holdout_links` (`:121-131`, call at `:128`) from `project()`.
- Expected: `tools/role_worktrees/AGENTS.md` and `docs/development.md` (r3 text): "Public and unrelated outside writer links retain their existing behavior"; test `test_C3_writer_public_links_and_status_validation` shows an unrelated absolute outside link creates a ready writer. R132 reserves `unsupported_path` for layout/holdout/roles/external-input/persisted paths, not a committed link's target string.
- Actual: only `FileNotFoundError` and `NotADirectoryError` are caught around `stat()` of every ancestor of a tracked link's resolved target. A tracked writer symlink whose lexical target passes below an unsearchable directory (EACCES), through a host symlink loop (ELOOP) or a component over the host limit refuses with exit 1 `unavailable` / `unsupported_path`; a symlink blob containing NUL raises `ValueError` (not a `Refused`), surfaced by the CLI as exit 1 `unavailable`.
- New evidence vs decided H2-R3-C1: a new defect introduced by that fix; the decision accepted alias-aware refusal of links into the holdout, not refusal of unrelated links.
- Reproduction: L3 `p/test_probe1.py` (tracked `unrelated-outside-link -> <tmp>/blocked/inner/x`, `blocked` chmod 000, `layout.create('implementor', sha)`): `d5db56d` → `RESULT ok True`; `a37308c` → `RESULT refused 1 unavailable`. L2 `l2/test_probe_a.py` (`PYTHONPATH=tests:. uv run --locked pytest -q -p no:cacheprovider --rootdir=. -s <probe>`), at `a37308c`:
  ```
  PROBE eacces create: ['REFUSED code=1 kind=unavailable']        (lnk -> /private/var/root/secret)
  PROBE ok create: ['create ok']                                   (lnk -> okay-target)
  PROBE long300 create: ['REFUSED code=1 kind=unsupported_path']   (lnk -> 'x'*300)
  PROBE long200 create: ['create ok']
  PROBE eloop create: ['REFUSED code=1 kind=unavailable']          (lnk -> <host self-loop symlink>/x)
  PROBE eacces status: ['REFUSED code=1 kind=unavailable']
  PROBE long300 status: ['REFUSED code=1 kind=unsupported_path']
  PROBE eloop status: ['REFUSED code=1 kind=unavailable']
  ```
  Same probe at `d5db56d`: every case `create ok` / `status ok`. NUL blob (`p5.py`, `git hash-object` + `update-index --cacheinfo 120000`): `ValueError stat: embedded null character in path` escapes `writer_holdout_links`.
- All instances: writer create, refresh, status/`Layout.validate` (implementor branch) via `project()`; the `holdout_target` ancestor and anchor stat loops; `case_aliases` `samefile`. The real repo's 44 tracked symlinks are relative in-tree links, so none trips it today.

## C3 — argument validation runs after `Config.load`, so invalid input exits 1 when the layout is unavailable
- Lens: L1 (H2-R4-L1-2). Tag: spec-intent / composition-order. Proposed severity: MINOR. PRE-EXISTING: no (module new since baseline; behaviour present since the original CLI, not a round-3 change — L1 did not test `d5db56d`).
- File:line: `tools/role_worktrees/cli.py:34-48` (`Config.load` before the checks in `Layout.create/refresh` and `execution.run`).
- Expected: constraint 20 / contract Q9, Q18, R13, R100, R101, AC15: empty argv, missing `--sha`, option-looking or malformed revision, credential-looking argv exit 2; invalid input must not depend on layout state. `docs/development.md` states input refusals exit 2.
- Actual: with no `layout.json` (or any layout-level operational refusal such as ENAMETOOLONG on the layout path) these exit 1 `unavailable`; with a valid layout they exit 2 `invalid_input`. `--run-id` format, `--sha` on the wrong operation and stray `--` are checked before load, so the order is inconsistent within the CLI.
- New evidence vs decided list: none of H2-R1-C17/C18, H2-R2-C4/C6 or H2-R3-C2 covers argument-vs-layout precedence.
- Reproduction (layout directory exists, no `layout.json`):
  ```
  run --layout .../nolayout --role review --                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  run --layout .../nolayout --role review -- cmd password=x  -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  create --layout .../nolayout --role review                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1   (no --sha)
  create ... --sha HEAD                                      -> same, exit=1
  ```
  Same arguments with the fixture layout (`test_probe3.py`): every case exits 2 `invalid_input`. No state is written either way.
- All instances: empty command (`run`), credential-looking command token, missing `--sha` for create/refresh, non-hex or option-looking `--sha`.

## C4 — writer holdout-link check collapses `..` lexically after a host symlink component
- Lens: L1 (H2-R4-L1-3). Tag: spec-intent / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no (round-2 check; lexical collapse remains after the round-3 fix).
- File:line: `tools/role_worktrees/projection.py:121-131` (`writer_holdout_links` resolves `..` lexically via `prefix.parent` before `holdout_target`).
- Expected: AC8 / Q17 / constraint 17: no managed tree contains a link to the external holdout; decided H2-R3-C1 (accepted) required the refusal not to be lexical or alias-sensitive; docs/AGENTS.md say "supported host aliases".
- Actual: a tracked writer link whose text is `<base>/hl/../../reserved-holdout`, with `<base>/hl` a host symlink to `<base>/sub/deep`, resolves in the kernel to the holdout but is accepted; the identity comparison sees only the lexical result.
- Relation to decided list: same class as H2-R3-C1; raised because the accepted fix leaves this form open (new variant: `..` after a host symlink). Rarity is high (needs a host symlink on the layout side). Plain host symlink to the holdout, case alias, NFD and tracked chains are correctly refused (L1).
- Reproduction (`test_probe.py::test_hostlink_dotdot`, synthetic fixture; holdout created empty, never read):
  ```
  CREATED .../layout/sources/implementor/d1d2c5cc91694bdaab3351eb017ec935/tree
  resolves to .../test_hostlink_dotdot0/reserved-holdout
  ```
  (`os.path.realpath` of the published tracked link equals the configured holdout directory; expected `Refused(1,'excluded_revision')`.)
- All instances: create (shown); refresh and status use the same function.

## C5 — `status` of a ready reader reports `drift` during a `refresh` of that role
- Lens: L3 (H2-R4-L3-2). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no (round-3 regression; at `d5db56d` status returned ok).
- File:line: `tools/role_worktrees/permissions.py:113-115` (new loop requiring `source.parent`, `sources/<role>`, `sources` and the layout root to have no write bits) with `tools/role_worktrees/layout.py:159` (`parent.chmod(0o755)` in `_prepare`, held open across `materialize`, `uv sync`, `npm ci` until the reseal at `:171`). `status` does not take `admission`.
- Expected: contract Q5/R96: drift means actual source/index/profile/permission drift of the ready record; N6 and docs: "failed refresh preserves A", "status/run of A validate A". A refresh in progress is not drift of A; the recorded assignment is still A until `write_json`. Relates to decided H2-R3-C5 (unsealed `sources/<role>` while previous generation reports ready) — that finding concerned the failure path; this is the in-progress window.
- Actual: while `_prepare` has the role's source parent unsealed, any `status` returns `Refused(1,'drift')` for the still-ready generation A. A coordinator polling status during a multi-minute refresh sees false drift (docs treat drift as restore/retire-recreate territory). `run` takes admission first and gets `busy`, so only `status` / callers of `validate` outside admission are affected.
- New evidence vs H2-R3-C5: the in-progress window and false `drift` verdict, produced by the C5 fix's added ancestor-permission check; C5 was about failure leaving the path writable.
- Reproduction (`p/test_probe2.py`: controlled runtime whose `prepare` calls `layout.status('review')` during `layout.refresh('review', b)`): `d5db56d` → `STATUS_DURING_REFRESH [('ok', True)]`; `a37308c` → `STATUS_DURING_REFRESH [('refused', 1, 'drift')]`.
- All instances: refresh of a role with an older record (create of an absent role has no older ready record).

## C6 — pre-child run-output `mkdir` failure drops the already-observed `lock_probe` receipt
- Lens: L3 (H2-R4-L3-3). Tag: behaviour-change (incomplete correction). Proposed severity: MINOR. PRE-EXISTING: no (module absent at baseline); the loss predates round 3 — at `d5db56d` the same failure was an unclassified `OSError` that also carried no receipt, so the round-3 correction classified the refusal but did not attach the receipt.
- File:line: `tools/role_worktrees/execution.py:66-75` (`output.mkdir` failure branch raises `path_refusal(error)` outside the later `except (Refused, OSError)` that attaches `handle.lock_probe`; receipts are attached on the other paths at `:111-113`).
- Expected: `docs/development.md` ("Acceptance copies observed receipts into its evidence even for nonzero refusal or launch outcomes") and `tools/role_worktrees/AGENTS.md` ("Acceptance retains observed refusal receipts even for nonzero outcomes"); contract R130 attempt-bound receipt; `accept()` reads `error.receipt`. Relates to decided H2-R1-C12 / H2-R2-C8 (receipt evidence); the mkdir path is not covered by those.
- Actual: the lease helper has already published `handle.lock_probe` when `mkdir` fails, but the resulting `Refused` has `receipt=None`, so acceptance records `lock_probe: None` for that role.
- Reproduction (`p/test_probe3.py`: pool handle with `lock_probe=controlled_receipt(...)`, `Path.mkdir` of the run output raises EACCES): `a37308c` → `RECEIPT 1 unavailable receipt_present= False`.
- All instances: same `Refused` for ENAMETOOLONG (`unsupported_path`) at the same site. Impact limited: acceptance is incomplete on any nonzero outcome anyway.

---

## L4
`NO CANDIDATES` (docs, code lists, CLI options, check stages and real-candidate projection agree at the head). Not raised by L4: `events.jsonl` listed among run artifacts though a plain direct run produces it only if the command writes it; minor unquote-versus-scheme order difference between `check_docs` and `projection` with no real-link effect.
