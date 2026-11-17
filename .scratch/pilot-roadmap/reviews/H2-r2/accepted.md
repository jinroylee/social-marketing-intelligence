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

Reach exit 2, sanitized output and no admission/child for supported keyword-DSN/password assignments wherever they occur at credential boundaries. First commit `test_password_assignments_after_other_fields_refuse_before_launch`: inputs include whitespace/tab-separated keyword fields, `password = SYNTHETIC`, query/semicolon separators, nested `--dsn=`/`--conninfo=` and existing supported URI/option spellings; expect refusal before layout/database/launch mutation. Run equivalent controls through argv, absolute-path and required/optional-input callers. Preserve ordinary pytest node IDs containing `[password=1]` and benign paths. Keep recognition finite; do not scan files or arbitrary secret contents or invent new accepted DSN drivers.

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

Complete the already accepted response contract with explicit fixed child/signal statuses in both returned and persisted results. First commit `test_child_and_signal_results_include_status`: controlled children exit 0/1/2/255 or SIGTERM; expect schema 1, correct origin/status, unchanged child codes and signal 143/15, and identical persisted fields. Add launch-failure/tool-refusal controls with overlapping numeric codes. Scope to response construction and interface documentation; preserve existing origin fields, lease ownership and numeric propagation. Do not redesign the accepted interface through this correction.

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

Refuse writer create/refresh before publication when tracked symlinks resolve to the configured holdout domain, without reading/creating it. First commit `test_writer_holdout_links_refuse_before_checkout`: absolute and relative links to the reserved root or descendants, plus link chains; expect operational refusal, no new registration/state and unchanged old ready writer on refresh. Include safe public writer links and historical-root controls. Scope to Git metadata projection and all writer admission/validation callers; preserve writer secret-file compatibility and full checkout/H1 behavior. Never traverse actual holdout contents.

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

Refuse unsupported Git/document encodings deterministically before materialization, or support the bytes consistently; failed preparation must not silently leave an unowned registered tree. First commit `test_non_utf8_git_path_refuses_without_orphan`: construct the raw Git tree entry above, call real create, assert fixed refusal and registration/state unchanged; test refresh preserving prior ready generation. Add `test_non_utf8_document_refuses_cleanly` and supported Unicode filename/doc controls, covering project/signature/validate and both reader roles. Handle cleanup after partial checkout as well as signature failure. Do not globally decode arbitrary blobs, read excluded files, weaken safe-link checks, or change the JSON metadata error contract. Source-document diagnostics for unsupported document encoding should be explicitly specified if required.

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

Prefer accurately describing direct-run versus acceptance retention, preserving R130. First commit `test_direct_run_refusal_and_acceptance_receipt_contract`: lost helper and post-run drift retain the receipt on Refused, retain recovery ownership, and acceptance persists that observed attempt receipt even on nonzero outcome; direct-run docs must not promise a result.json on these paths. Cover normal/signal/launch-failure persistent receipts as controls. Scope to accurate docs/module guidance and meaningful behavioral controls; do not loosen matching/success requirements or clear sticky leases merely to write evidence. If universal direct-run persistence is separately selected, specify its artifact/status first and test every refusal path before implementing it; obtain exact human approval for changed protected module instructions.

---

# Product-decision items (Answerer, answers/H2-r2-decisions.md; binding)

These were not accepted by vote; the Answerer decided their intent and each requires the correction or evidence stated in its decision. Treat each as an accepted MINOR finding: regression test first, then the change. Where the Validator's conditional correction instruction differs from the decision, the decision governs.

---

# C4 — MINOR (product decision)

## Finding (merged candidate)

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

## Product decision

The absent-role no-mutation rule includes refresh. With otherwise valid arguments/configuration, refresh of an absent role exits 1 `absent` without initializing the layout, changing permissions or creating artifacts, whether the layout is initialized or not. This explicitly extends round-1 R128/constraint 28 beyond run/remove; it does not authorize implicit creation by refresh.

Contract row (add):
| R131 | C4 | Refresh an absent role with valid arguments/configuration, in initialized and uninitialized layouts. | Exit 1 absent; no layout initialization, directory/lock/state/output creation, permission change or child launch. Existing resources remain unchanged. | AC1, AC14, R128 |

CONSTRAINT: Absent-role refresh must have the same no-mutation boundary as absent-role run/remove.

Rationale: Refresh requires an existing assignment. Creating directories and making the layout unwritable cannot help an absent assignment and repeats the side effect excluded in round 1. Creation remains the operation that initializes a layout.

## Validator's conditional correction instruction (subordinate to the decision)

First commit `test_absent_refresh_preserves_layout_entries_and_modes`, parameterized for all roles and initialized/uninitialized roots: valid full SHA + absent role yields exit 1 absent, identical entry/mode/byte snapshot, no lock/state/output creation. Move only the absent-role check ahead of mutating admission, retaining the locked recheck for races. Preserve create initialization and active/stale lease refusal. Update the contract to explicitly include refresh; if B is chosen, retain behavior and document its initialization effect.

---

# C6 — MINOR (product decision)

## Finding (merged candidate)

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

## Product decision

Retain R10: a syntactically valid path unsupported by the host because of ENAMETOOLONG is operational refusal, exit 1, across all absolute-path consumers including acceptance. Use the fixed non-secret reason `unsupported_path` instead of `invalid_input` for this case; acceptance may keep its outer `acceptance_incomplete` status with that reason. Malformed path syntax, traversal and forbidden symlinks remain exit 2; do not introduce a platform-independent guessed length limit or echo rejected path values.

Contract row (add):
| R132 | C6 | Otherwise-valid absolute path causes host ENAMETOOLONG when used as layout, holdout, roles file, external input or persisted path; separately supply malformed/traversing/forbidden-symlink input. | ENAMETOOLONG exits 1 with fixed reason unsupported_path, including through acceptance; malformed/unsafe inputs exit 2 invalid_input. No traceback, path-value echo or resource mutation occurs. | AC14–15, R10, R24 |

CONSTRAINT: ENAMETOOLONG for otherwise-valid path input is exit 1 unsupported_path, not exit 2; invalid-input syntax/policy failures remain exit 2.

Rationale: R10 already resolves the numeric-code question and overrides the candidate's generic reading of R24. Naming the operational refusal accurately prevents callers and operators from mistaking that explicit exception for malformed metadata; this clarifies the diagnostic without revising R10.

## Validator's conditional correction instruction (subordinate to the decision)

First revise the binding R10 expectation, then commit `test_unsupported_long_paths_follow_revised_exit_contract` across layout/holdout/roles-file/external/state-path and acceptance callers, expecting the newly agreed code without mutation or input echo. Until then add a preservation control expecting exit 1 for ENAMETOOLONG and exit 2 for traversal/symlink escape; no exit-code correction is warranted. Scope any accepted change to path-error classification/docs/tests, preserving sanitized diagnostics.

---

# C7 — MINOR (product decision)

## Finding (merged candidate)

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

## Product decision

Within `.scratch/pilot-roadmap/reviews/`, compare every relative path component using NFC plus casefold, split on ASCII hyphen, underscore and dot, and exclude the path if any resulting token is exactly `vote`, `votes`, `voter` or `voters`. This covers directories and files at any depth, all six demonstrated names, and the previously accepted C20 cases; fixed exclusion overrides explicit selection. Preserve other exclusions, default-deny review selection and public generic templates/replay; do not apply this review-artifact grammar repository-wide.

This replaces the finite basename list as the vote-name boundary, not the prohibition on exposing earlier vote content. Arbitrarily renamed/disguised content is outside automatic name detection: the coordinator must select only neutral inputs and must not copy or relabel private votes as neutral/external inputs. No content scanner, broad substring matching or semantic classifier is required.

Contract row (add):
| R133 | C7 | Explicitly select review artifacts vote-hunter.md, voter-1.md, votes-L1.md, validator-votes.md, claude-vote.md, votes.json, votes/<id>-claude-<n>.md and case variants; separately select a neutral candidate with no reserved token. | Every vote-token path is absent and selection exits 2 excluded_selection before publication, preserving the prior assignment. The neutral input remains eligible under other profile rules; public harness templates/replay are unaffected. Detection uses NFC/casefold per component, ASCII hyphen/underscore/dot tokenization and exact tokens vote/votes/voter/voters. | AC5–6, AC14, R83, R90 |

CONSTRAINT: The finite review vote-name grammar above replaces basename enumeration; it neither scans content nor permits private vote content through neutral selections or copies.

Rationale: Default-deny protects unselected siblings but does not implement exclusion precedence for explicitly selected vote paths. A small token grammar closes the named class, including accepted C20's vote-validator example, without an expanding list of provider names or arbitrary filename heuristics. Token equality avoids excluding unrelated words such as devoted; generic public voter instructions remain available outside the review-artifact root.

## Validator's conditional correction instruction (subordinate to the decision)

Define the finite filename grammar/metadata authority first. Commit `test_vote_artifact_grammar_overrides_explicit_selection`, covering all approved prefixes/suffixes/extensions, directory descendants, NFC/casefold variants, both reader roles and required/optional selection; expect exit 2 before materialization. Include neutral handoffs/candidates and near-name controls that remain selectable. Centralize the approved matcher for config/projection/document-link/symlink paths; never inspect vote contents, broadly expose review directories or invent a general privacy scanner. If B is chosen, document the permitted naming/dispatch contract and retain covered known-name regression tests.
