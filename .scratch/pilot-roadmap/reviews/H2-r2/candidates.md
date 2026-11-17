# H2 round 2 — merged candidates (no votes)

Review head 688fe75 (product code last changed at f196ac0). Hunt files: `hunt-L1.md`..`hunt-L4.md` in this directory (full probe lists and literal outputs).
Baseline check: every `tools/role_worktrees/*`, `tools/manage_role_worktrees.py`, `tools/accept_role_worktrees.py` file is **new since b662c7a** (`git ls-tree -r b662c7a` lists none), and the `lock_probe` text in `docs/development.md` is absent at b662c7a. No candidate defect can be present at the baseline, so **PRE-EXISTING = no for all eight**. "Regression" below is relative to the round-1 head 908266c.
Decided-list handling: C2, C7 touch decided entries (H2-R1-C21, H2-R1-C20) and are kept only because of the stated new evidence; C1 touches H2-R1-C16 (new evidence: regression). Dropped without candidate: doc-link regex (decided C13 REJECT), dangling `layout.json` symlink status, quadratic symlink walk (below bar).

Summary: 8 candidates — MAJOR 1, MINOR 7; PRE-EXISTING 0.

---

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

## C4 — `refresh` of an absent role initialises and chmods the layout before refusing
- Lens: L3-2. Tag: composition-order / behaviour-change (same class as decided H2-R1-C8, instance not covered by R128). Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/layout.py:89-92` (`admission` calls `initialize()` when `leases/` is missing) via `refresh` at `layout.py:169-173`; the `absent` refusal comes afterwards.
- Expected: decided C8/R128/constraint 28 class (no initialisation, permission change or artifact creation before an absent-role refusal); R128 names run and remove only. If R128 is read strictly as limited to run/remove this is a note.
- Actual: `refresh` on an absent role in an uninitialised layout creates `state/ leases/ sources/ outputs/ environments/`, per-role directories and `leases/review.lock`, chmods root and `sources/` to 0o555, then exits 1 `absent`.
- Reproduction (hunter L3, mode snapshot before/after, uninitialised layout):
  ```
  status -> {'schema_version': 1, 'role': 'review', 'present': False}   status changed: {}
  remove -> {'schema_version': 1, 'role': 'review', 'present': False}   remove changed: {}
  refresh -> Refused 1 absent
  refresh changed: {'state': (None, 493), 'leases': (None, 493), 'leases/review.lock': (None, 420), 'sources': (None, 365), 'outputs': (None, 493), 'environments': (None, 493), '.': (493, 365), ...}
  ```
- Instances: `refresh` only.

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

## C6 — Over-long path gives `invalid_input` with exit 1
- Lens: L2-3. Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/model.py:108-110` (`absolute`: `Refused(1 if error.errno==errno.ENAMETOOLONG else 2, 'invalid_input')`).
- Expected: R24/AC15 — invalid input exits 2, operational refusal exits 1. No contract row, test or doc states a long-path exit (hunter searched).
- Actual: status `invalid_input` with code 1.
- Reproduction:
  ```
  holdout = <base>/<300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
  external input = <300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
  accept_role_worktrees.py --layout /d/d/... (3000)  -> {"code": 1, "status": "acceptance_incomplete", "reason": "invalid_input"}  exit 1
  (compare: holdout under a regular file             -> 2  invalid_input)
  ```
- Instances: every `absolute()` caller (`--layout`, holdout, roles_file, external entries, `state['paths']`).

## C7 — Vote-file exclusion still a finite basename list (decided H2-R1-C20, widened fix)
- Lens: L2-4. Tag: hostile-input / text-unicode. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/projection.py:20,39` (`VOTE_FILES`, `reviews/` rule).
- Expected: "earlier votes" excluded from every reader; R83 forbidden selection exits 2; decided C20.
- Actual: four basenames plus a `votes/` directory component are excluded; other vote-artifact shapes are selectable and published.
- Reproduction (selecting the path as a required input):
  ```
  reviews/H2/vote-hunter.md        OK  (selected, visible)
  reviews/H2/voter-1.md            OK
  reviews/H2/votes-L1.md           OK
  reviews/H2/validator-votes.md    OK
  reviews/H2/claude-vote.md        OK
  reviews/H2/votes.json            OK
  reviews/H2/Votes/a.md            REFUSED (2, 'excluded_selection')
  reviews/H2/Claude-Votes.md       REFUSED (2, 'excluded_selection')
  ```
- New evidence vs decided: the fix still leaves five shapes open; real tracked names today (`claude-votes.md`, `validator-vote.md`, `votes/<id>-claude-<n>.md`) are all covered, and `reviews/` is default-deny (explicit selection only), so exposure depends on future naming. Possible PRODUCT DECISION whether the decided fix intended a pattern or the named list.
- Instances: `vote-*`, `voter-*`, `votes-*`, `*-votes`, `claude-vote*`, `votes.<ext>`.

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

---

## Lens probe lists (areas checked with no candidate)
Recorded in each `hunt-L*.md` ("Probes that found nothing"/"Checked and found satisfying"): read_json hostile inputs, CLI flags and run-id, absent-role run/remove no side effects, containment aliasing, reader projection Unicode/case, symlink walk, real repository projection for all three roles at HEAD, ADR 0024 link fix, `check_docs.py` in a materialised reader projection, runs/dispatches namespaces, schema_version, CLI vs docs, ROLES/TERMINALS vs roles.json, receipt/ownership/acceptance-count key sets, documented limits, writer refresh ordering, `excluded()` reorder.
Disclosure: hunter L1 ran one grep that touched `reviews/H2-r1/accepted.md` (a skip-list path); it read only matched lines about decided C1/C5/C6/C10 and used none for a finding.
