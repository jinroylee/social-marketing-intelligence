# H2 round 2 — accepted findings (binding)

Tally (tools/tally.py, reviews/H2-r2/tally.txt): C1 ACCEPT MAJOR; C2 ACCEPT MINOR; C3 ACCEPT MINOR; C5 ACCEPT MINOR; C8 ACCEPT MINOR. Rejected: none. Sent to the Answerer: C4, C6, C7 (PRODUCT DECISION); their decisions are appended below before the correction runs.

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions (answers/H2-plan-gate.md, answers/H2-r0-decisions.md, answers/H2-r1-decisions.md, answers/H2-r2-decisions.md once written) are binding.

---

# C1 — MAJOR

## Finding (merged candidate)

## C1 — Credential screen narrowed: keyword-DSN / non-leading `password=` accepted
- Lens(es): L1-1, L2-1, L3-1 (all three independently). Tag: behaviour-change / hostile-input (regression vs 908266c). Proposed severity: **MAJOR**. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/model.py:85-92` (`credential_token`); callers `execution.py:43-44` (run argv), `model.py:99-110` (`absolute`: `--layout`, holdout, roles_file, external, state paths), `model.py:210` (`required`/`optional` input paths).
- Expected: AC13 "never ... accepts secret values as command arguments"; R101/G14 credential-looking token as extra argv → exit 2, no launch; decided H2-R1-C16 asked to widen, not narrow. At 908266c: `re.search(r'\bpassword\s*=', value, re.I)` (model.py:83 at 908266c) rejected any argument containing `password=`.
- Actual: the new screen splits on `/` and looks only at the first `key=` of each part, so `password=` after another key/separator passes and the child would be launched.
- Reproduction (coordinator re-ran at 688fe75, `.venv/bin/python -I`, `credential_token` imported from `tools.role_worktrees.model`):
  ```
  'host=db user=u password=s3cret' False
  'a=1&password=2' False
  'password=x' True
  '--dsn=password=s' False
  ```
  Hunter outputs (old = 908266c screen, new = head):
  ```
  'host=localhost password=s3cret'  new=False old=True
  'dbname=x user=y password=z'      new=False old=True
  '?user=a&password=s'              new=False old=True
  'x password = y'                  new=False old=True
  '--dsn=host=h password=x'         new=False old=True
  ```
  End to end, `execution.run(layout,'review',[ARG],'r1')` on an absent role (exit 2 = screen rejected; exit 1 `absent` = screen passed):
  ```
  password=hunter2                                   -> 2 invalid_input
  host=localhost dbname=x user=u password=hunter2    -> 1 absent
  dbname=x password = hunter2                        -> 1 absent
  ```
  CLI layout path: `manage_role_worktrees.py status --layout '/nonexistent/host=db password=s3cret/x' --role review` → 908266c `{"origin":"tool","status":"invalid_input","code":2}` exit 2; 688fe75 `{"present": false, "role": "review", "schema_version": 1}` exit 0.
- Test gap: `tests/test_role_worktrees_round1.py:251-268` and `tests/test_role_worktrees.py:365` only list tokens that start with the password key.
- All instances: run argv; every `absolute()` caller; `required`/`optional` input entries. Forms: keyword DSN with password after another key, `a=1&password=2`, `x;password=1`, `password = x`, `--dsn=password=...`, `--conninfo=user=u password=...`, `SMI_TEST_DATABASE_URL=host=h password=...`, tab-separated. Spelling gaps of the same class (L2): `postgresql+pg8000://u:p@h/d`, `postgresql+psycopg_async://`, `postgresql+psycopg3://`, `--passwd=x`, `--pwd=x`. Side note: `--no-password` is now refused (over-match).

## Correction instruction

** Reach exit 2, sanitized output and no admission/child for supported keyword-DSN/password assignments wherever they occur at credential boundaries. First commit `test_password_assignments_after_other_fields_refuse_before_launch`: inputs include whitespace/tab-separated keyword fields, `password = SYNTHETIC`, query/semicolon separators, nested `--dsn=`/`--conninfo=` and existing supported URI/option spellings; expect refusal before layout/database/launch mutation. Run equivalent controls through argv, absolute-path and required/optional-input callers. Preserve ordinary pytest node IDs containing `[password=1]` and benign paths. Keep recognition finite; do not scan files or arbitrary secret contents or invent new accepted DSN drivers.

---

# C2 — MINOR

## Finding (merged candidate)

## C2 — Run child/signal results still carry no `status` (decided H2-R1-C21, second half)
- Lens: L1-2. Tag: spec-intent / test-gap. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/execution.py:89-98` (child/signal result dict); `launch_failure` (execution.py:73-75) and tool refusals (`cli.py:50`) do carry `status`.
- Expected: round-0 Q9 "signal N maps to 128+N with explicit signal status. Status distinguishes tool refusal from child failure"; R100/G13 "status distinguishes origin"; decided H2-R1-C21 (ACCEPT, MINOR) names "run child/signal results lack `status`".
- Actual: child and signal results have `origin` and `code`, no `status` (`schema_version` was added by the correction).
- Reproduction (hunter L1, scratch pytest with repo fixture helpers):
  ```
  RESULT child  {'origin': 'child',  'code': 1,   'signal': None} status-present= False
  RESULT signal {'origin': 'signal', 'code': 143, 'signal': 15}   status-present= False
  ```
  Tool refusal for comparison: `{"origin":"tool","status":"absent","code":1}`.
- New evidence vs decided: the correction diff touches these dicts and adds only `schema_version`/`lock_probe`; `test_C21_execution_response_schema` asserts only `schema_version`, `origin`, `code`. Product-decision note: if `origin` is read as the required "status", this is a docs matter.
- Instances: child exit 0..255; signal exit.

## Correction instruction

** Complete the already accepted response contract with explicit fixed child/signal statuses in both returned and persisted results. First commit `test_child_and_signal_results_include_status`: controlled children exit 0/1/2/255 or SIGTERM; expect schema 1, correct origin/status, unchanged child codes and signal 143/15, and identical persisted fields. Add launch-failure/tool-refusal controls with overlapping numeric codes. Scope to response construction and interface documentation; preserve existing origin fields, lease ownership and numeric propagation. Do not redesign the accepted interface through this correction.

---

# C3 — MINOR

## Finding (merged candidate)

## C3 — Writer accepts a tracked symlink to the external holdout path
- Lens: L1-3. Tag: spec-intent (AC8 literal) / test-gap. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/projection.py:75-80` (writer branch returns `tree, set(tree)` after the historical-holdout-prefix check only).
- Expected: AC8 "No managed tree contains either historical holdout path or a link to the external directory"; spec Req 4. Readers refuse absolute links (`unsafe_link`, R79).
- Actual: a writer revision whose tree has a symlink whose target equals the configured holdout path is accepted and created.
- Reproduction (hunter L1, scratch pytest, committed `holdout-link -> <reserved-holdout>`, `create('implementor', sha)`):
  ```
  WRITER CREATED; link -> .../test_writer_link_to_holdout0/reserved-holdout holdout reserved path .../test_writer_link_to_holdout0/reserved-holdout
  ```
- Instances: absolute symlink to the holdout path (probed); relative symlink resolving to it (not separately probed).

## Correction instruction

** Refuse writer create/refresh before publication when tracked symlinks resolve to the configured holdout domain, without reading/creating it. First commit `test_writer_holdout_links_refuse_before_checkout`: absolute and relative links to the reserved root or descendants, plus link chains; expect operational refusal, no new registration/state and unchanged old ready writer on refresh. Include safe public writer links and historical-root controls. Scope to Git metadata projection and all writer admission/validation callers; preserve writer secret-file compatibility and full checkout/H1 behavior. Never traverse actual holdout contents.

---

# C5 — MINOR

## Finding (merged candidate)

## C5 — Non-UTF-8 tracked document / file name raises unclassified exception; cleanup skipped
- Lens: L2-2. Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `projection.py:102` (`blob(...).decode('utf-8')`), `projection.py:155-156` (`signature`), `layout.py:156` (`_prepare` catches only `(Refused, OSError)`).
- Expected: R126/AC15 — a candidate that cannot be published is refused with a fixed class naming the source document; parser problems never raise unclassified exceptions.
- Actual: (a) a tracked durable doc with invalid UTF-8 makes `project()` raise `UnicodeDecodeError`; CLI prints `{"origin":"tool","status":"unavailable","code":1}` with no document named (the symlink branch converts the same error to `unsafe_link`). (b) a tracked non-UTF-8 file name passes `project()`, then `signature()` raises `UnicodeEncodeError`, bypassing `_prepare` cleanup and leaving a registered worktree with no state record (injected-error probe; not reproducible by checkout on macOS).
- Reproduction:
  ```
  project(...) with docs/a.md = b'caf\xe9 [x](b.md)\n'  -> EXC UnicodeDecodeError 'utf-8' codec can't decode byte 0xe9 ...
  CLI: create --role review --sha <that commit>          -> (1, '', '{"origin":"tool","status":"unavailable","code":1}')
  project ok ['README.md', 'src/caf\udce9.txt'] then signature EXC UnicodeEncodeError
  registered worktrees besides control: 1 ; state record: False
  ```
- Instances: doc decode; `signature` encode; `Layout.validate` also calls `signature`. Real tree (1737 paths) has no such names.

## Correction instruction

** Refuse unsupported Git/document encodings deterministically before materialization, or support the bytes consistently; failed preparation must not silently leave an unowned registered tree. First commit `test_non_utf8_git_path_refuses_without_orphan`: construct the raw Git tree entry above, call real create, assert fixed refusal and registration/state unchanged; test refresh preserving prior ready generation. Add `test_non_utf8_document_refuses_cleanly` and supported Unicode filename/doc controls, covering project/signature/validate and both reader roles. Handle cleanup after partial checkout as well as signature failure. Do not globally decode arbitrary blobs, read excluded files, weaken safe-link checks, or change the JSON metadata error contract. Source-document diagnostics for unsupported document encoding should be explicitly specified if required.

---

# C8 — MINOR

## Finding (merged candidate)

## C8 — docs/development.md:333 over-states `lock_probe` retention for managed executions
- Lens: L4-1. Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no (text absent at b662c7a).
- File:line: `docs/development.md:333` ("Each managed execution retains `lock_probe` from its private database helper."); `tools/role_worktrees/AGENTS.md` "Retain lock_probe with its attempt..." (same wording); code `execution.py:73-76`, `:82`, `:86`, `:88-95`, `:98-100`, `cli.py:53-56`, `acceptance.py:71`.
- Expected: doc sentence as written; contract R130/constraint 30 require retention only in acceptance evidence.
- Actual: `lock_probe` is written to `runs/<run_id>/result.json` only on launch-failure and normal child/signal returns; when a run is refused after the child started (`database_lease_lost`, post-run drift) no `result.json` is written and the receipt stays on the exception; only `accept()` copies it.
- Reproduction (hunter L4, real `execution.run`, controlled pool reporting a lost helper):
  ```
  REFUSED database_lease_lost 1 receipt {'sentinel': 'receipt'}
  files ['bytecode', 'stdout.log']
  active lease True
  ```
- Instances: `execution.py:82`, `:86`, `:88`; AGENTS.md wording.

## Correction instruction

** Prefer accurately describing direct-run versus acceptance retention, preserving R130. First commit `test_direct_run_refusal_and_acceptance_receipt_contract`: lost helper and post-run drift retain the receipt on Refused, retain recovery ownership, and acceptance persists that observed attempt receipt even on nonzero outcome; direct-run docs must not promise a result.json on these paths. Cover normal/signal/launch-failure persistent receipts as controls. Scope to accurate docs/module guidance and meaningful behavioral controls; do not loosen matching/success requirements or clear sticky leases merely to write evidence. If universal direct-run persistence is separately selected, specify its artifact/status first and test every refusal path before implementing it; obtain exact human approval for changed protected module instructions.
