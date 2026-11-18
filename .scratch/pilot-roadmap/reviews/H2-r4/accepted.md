# H2 round 4 — accepted findings (binding)

Tally (tools/tally.py, reviews/H2-r4/tally.txt): C1 ACCEPT MINOR; C2 ACCEPT MINOR; C4 ACCEPT MINOR; C6 ACCEPT MINOR. Rejected: none. Sent to the Answerer: C3, C5 (PRODUCT DECISION); their decisions are appended below before the correction runs.

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions (answers/H2-plan-gate.md, answers/H2-r0-decisions.md, answers/H2-r1-decisions.md, answers/H2-r2-decisions.md, answers/H2-r3-decisions.md, answers/H2-r4-decisions.md once written) are binding.

---

# C1 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Restore recognition of finite password assignment spellings attached to Unicode text while retaining legitimate bracketed pytest IDs. Commit `test_unicode_attached_password_assignments_refused` first: parameterize CJK/Hangul, NFC/NFD accents, Unicode digits, ASCII prefixes, zero/one/two leading hyphens, case variants and PGPASSWORD; use synthetic `x`. Expected: the helper recognizes assignments and CLI argv, absolute-path and input-metadata consumers exit 2 without values, mutation or child launch. Include bracketed pytest IDs next to the same Unicode prefixes, `--no-password`, URI/keyword-DSN and ordinary-word controls. Limit changes to the shared finite screen and its callers' regression coverage; do not add a general secret scanner or regress H2-R3-C3.

---

# C2 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Preserve unrelated writer links while still rejecting links into the reserved holdout through supported aliases. Commit `test_unrelated_writer_link_metadata_errors_preserve_lifecycle` first: temporary targets with EACCES, ELOOP, long components, missing targets and normal public links; exercise create, refresh and status. Expected: unrelated links retain their exact committed target bytes and lifecycle succeeds; direct/descendant/host-alias/tracked-chain holdout controls still refuse before publication. Add a synthetic NUL Git-link-blob case to settle its supported behavior without an uncaught exception. Cover errors in both `case_aliases` and `holdout_target`; do not swallow all failures globally, read target contents or weaken configured layout-path validation/R132.

---

# C4 — MINOR

## Finding (merged candidate)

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

## Correction instruction

Resolve supported host-symlink traversal in filesystem order before consuming subsequent `..`, while retaining tracked-link resolution and absent reserved suffix handling. Commit `test_writer_host_alias_dotdot_holdout_refused` first: the fixture above, absolute/relative tracked targets, tracked directory-chain variants and reserved descendants; expected create/refresh exit 1 excluded_revision before publication, preserving old state on refresh, and status refuses an equivalent invalid writer. Controls: plain aliases, case/NFC-NFD variants supported by the host, nonexistent reserved roots, harmless `..` and unrelated outside links (including C2 errors). Do not create/read holdout contents, normalize away commit bytes or broaden the reader permission model.

---

# C6 — MINOR

## Finding (merged candidate)

## C6 — pre-child run-output `mkdir` failure drops the already-observed `lock_probe` receipt
- Lens: L3 (H2-R4-L3-3). Tag: behaviour-change (incomplete correction). Proposed severity: MINOR. PRE-EXISTING: no (module absent at baseline); the loss predates round 3 — at `d5db56d` the same failure was an unclassified `OSError` that also carried no receipt, so the round-3 correction classified the refusal but did not attach the receipt.
- File:line: `tools/role_worktrees/execution.py:66-75` (`output.mkdir` failure branch raises `path_refusal(error)` outside the later `except (Refused, OSError)` that attaches `handle.lock_probe`; receipts are attached on the other paths at `:111-113`).
- Expected: `docs/development.md` ("Acceptance copies observed receipts into its evidence even for nonzero refusal or launch outcomes") and `tools/role_worktrees/AGENTS.md` ("Acceptance retains observed refusal receipts even for nonzero outcomes"); contract R130 attempt-bound receipt; `accept()` reads `error.receipt`. Relates to decided H2-R1-C12 / H2-R2-C8 (receipt evidence); the mkdir path is not covered by those.
- Actual: the lease helper has already published `handle.lock_probe` when `mkdir` fails, but the resulting `Refused` has `receipt=None`, so acceptance records `lock_probe: None` for that role.
- Reproduction (`p/test_probe3.py`: pool handle with `lock_probe=controlled_receipt(...)`, `Path.mkdir` of the run output raises EACCES): `a37308c` → `RECEIPT 1 unavailable receipt_present= False`.
- All instances: same `Refused` for ENAMETOOLONG (`unsupported_path`) at the same site. Impact limited: acceptance is incomplete on any nonzero outcome anyway.

## Correction instruction

Preserve every already-observed attempt-bound receipt on pre-child refusals after helper readiness. Commit `test_output_mkdir_refusal_retains_observed_receipt` first: controlled valid receipt; inject EACCES and ENAMETOOLONG at run output creation, including partial ancestor creation; assert exact receipt on Refused, correct sanitized status/code, no child, safe lease release/cleanup. Add acceptance-consumer coverage showing the same receipt in nonzero evidence; controls for existing receipt retention, helper loss, post-run drift, normal/signal/launch failure and failures before any observation (None remains valid). Audit sibling pre-child exception sites after helper readiness, without fabricating receipts or changing acceptance completeness/lease recovery rules.
