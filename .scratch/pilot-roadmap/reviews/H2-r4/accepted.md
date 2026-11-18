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

---

# Product-decision items (Answerer, answers/H2-r4-decisions.md; binding)

These were not accepted by vote; the Answerer decided their intent and each requires the correction or evidence stated in its decision. Treat each as an accepted MINOR finding: regression test first, then the change. Where the Validator's conditional correction instruction differs from the decision, the decision governs.

---

# C3 — MINOR (product decision)

## Finding (merged candidate)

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

## Product decision

Validate the supplied operation/argument combination before accessing the layout or resolving repository objects. Empty run commands, credential-looking command tokens under the existing finite detector, missing create/refresh SHA, and non-full-hex or option-looking SHA must exit 2 with a fixed invalid-input diagnostic even when the layout is absent, unreadable or has a host-unsupported path. Preserve existing checks for misplaced flags/separators and invalid run IDs; do not echo argument values.

Only syntax and presence checks receive this precedence. With syntactically valid arguments, checking commit existence/type, branch state, role readiness and layout availability still requires the relevant resources and keeps existing operational/invalid-object outcomes. No global ordering among multiple independent syntax errors or new credential-detection grammar is required.

Contract row (add):
| R135 | C3 | Pair empty run command, credential-looking command token, missing create/refresh SHA, malformed/non-full-hex/option-looking SHA with missing, unreadable or ENAMETOOLONG layout; separately use valid argument syntax. | Each layout-independent argument error exits 2 with fixed invalid-input diagnostic before layout/filesystem/repository access, without argument echo, mutation or child launch. Valid syntax proceeds to existing resource checks; unavailable layout or unsupported path remains operational exit 1. Existing wrong-object and unavailable-commit distinctions remain unchanged. | AC1, AC15, Q9, Q18, R13, R100–101, R132 |

CONSTRAINT: Perform pure operation/argument validation before layout access; resource availability must not change its exit-2 outcome.

Rationale: A missing command or malformed SHA is already decidable from the invocation. Making its result depend on unrelated setup obscures the documented interface and yields inconsistent outcomes across equivalent invalid calls. This does not require speculative object resolution or replacing the boundary checks in the underlying module.

## Validator's conditional correction instruction (subordinate to the decision)

Perform operation syntax, finite credential-token and full-SHA-format validation before operational configuration loading. Commit `test_invalid_operation_arguments_precede_layout_load` first: the five cases above plus refresh without SHA, option-looking revision, NUL command token and invalid run ID, across missing/invalid/operationally unavailable and valid layouts. Expected: sanitized exit 2 and no filesystem/connection/child changes. Controls: valid arguments with unavailable layout retain exit 1; nonexistent well-formed commit remains operational; valid wrong object type retains its specified classification; help/status absence and parser flag behavior remain unchanged. Keep Git object existence/type checks at the repository boundary and preserve module entry-point validation.

---

# C5 — MINOR (product decision)

## Finding (merged candidate)

## C5 — `status` of a ready reader reports `drift` during a `refresh` of that role
- Lens: L3 (H2-R4-L3-2). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no (round-3 regression; at `d5db56d` status returned ok).
- File:line: `tools/role_worktrees/permissions.py:113-115` (new loop requiring `source.parent`, `sources/<role>`, `sources` and the layout root to have no write bits) with `tools/role_worktrees/layout.py:159` (`parent.chmod(0o755)` in `_prepare`, held open across `materialize`, `uv sync`, `npm ci` until the reseal at `:171`). `status` does not take `admission`.
- Expected: contract Q5/R96: drift means actual source/index/profile/permission drift of the ready record; N6 and docs: "failed refresh preserves A", "status/run of A validate A". A refresh in progress is not drift of A; the recorded assignment is still A until `write_json`. Relates to decided H2-R3-C5 (unsealed `sources/<role>` while previous generation reports ready) — that finding concerned the failure path; this is the in-progress window.
- Actual: while `_prepare` has the role's source parent unsealed, any `status` returns `Refused(1,'drift')` for the still-ready generation A. A coordinator polling status during a multi-minute refresh sees false drift (docs treat drift as restore/retire-recreate territory). `run` takes admission first and gets `busy`, so only `status` / callers of `validate` outside admission are affected.
- New evidence vs H2-R3-C5: the in-progress window and false `drift` verdict, produced by the C5 fix's added ancestor-permission check; C5 was about failure leaving the path writable.
- Reproduction (`p/test_probe2.py`: controlled runtime whose `prepare` calls `layout.status('review')` during `layout.refresh('review', b)`): `d5db56d` → `STATUS_DURING_REFRESH [('ok', True)]`; `a37308c` → `STATUS_DURING_REFRESH [('refused', 1, 'drift')]`.
- All instances: refresh of a role with an older record (create of an absent role has no older ready record).

## Product decision

For otherwise-valid input, an external status request that overlaps the same role's active lifecycle admission must fail fast with exit 1 `busy`, without reporting `drift` or `ready: true`. Acquire a coherent status view through the existing admission coordination before inspecting mutable readiness invariants; do not merely sample a lock and then validate after releasing protection. Status must remain read-only and must not initialize an absent layout or create lock/state/output artifacts.

This applies while refresh prepares B and while publication/old-generation cleanup is in progress. After successful completion status validates B normally; after failed preparation and completed rollback it validates preserved A normally. Actual permission/profile/HEAD drift outside active lifecycle ownership remains drift; stale/uncertain ownership keeps its existing recovery refusal and is not reclassified as harmless progress. An already admitted read-only managed run does not by itself make the otherwise-stable generation drift or require status to refuse for its entire duration.

Contract row (add):
| R136 | C5 | Poll status during same-role refresh A to B, including an unsealed parent and publication/cleanup; then finish successfully or fail with completed rollback; separately introduce real idle permission drift. | During lifecycle contention status fails fast with exit 1 busy, without ready=true or drift and without filesystem mutation. After success it reports validated B; after completed rollback it reports validated A. Genuine idle drift still refuses as drift; stale/uncertain ownership requires recovery. Other roles remain independently queryable. Status cannot race validation across lifecycle mutation. | AC3–4, AC12, AC14, Q5–6, R96–97, R134 |

CONSTRAINT: Status distinguishes active lifecycle contention from drift using a coherent, read-only admission-coordinated observation; it must not advertise readiness while readiness invariants are temporarily unsealed.

Rationale: The previous generation remains the retained assignment, but the ancestor permission invariant is temporarily not enforced while its lifecycle owner prepares a replacement. Returning ready would hide that fact; returning drift incorrectly directs the operator toward manual repair. The existing busy result accurately communicates temporary unavailability and keeps the finite fail-fast concurrency policy. No new refreshing-state schema, wait queue or permission exemption is needed; internal lifecycle response construction must not deadlock by reacquiring its own admission lock.

## Validator's conditional correction instruction (subordinate to the decision)

Commit `test_status_during_reader_refresh_has_transient_semantics` first for both reader roles: inspect in controlled runtime preparation with A recorded/B unpublished, then on successful and failed completion. Expected under the recommended policy: exit 1 busy during contention, B ready after success, A ready after failure; actual idle permission drift still returns drift and is never repaired. If product instead requires A-ready throughout, the test must also prove the old published domain's ordinary-write controls remain enforced. Limit the correction to explicit concurrent inspection/lifecycle policy; never disable permission checks, relax reader permissions for runs or change active/stale lease ownership.
