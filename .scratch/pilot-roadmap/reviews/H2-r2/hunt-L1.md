# H2 round 2 — Lens L1 (spec intent) hunt

Review head 688fe75 (product code f196ac0); worked read-only from the control checkout, probes in the scratchpad (no worktree created, no database touched, no real holdout/secret opened).

Disclosure: while looking for the C21 wording I ran one `grep` over `reviews/H2-r1/accepted.md` (a skip-list path). I read only the matched lines (C1/C5/C6/C10 text) and did not use them for any finding below.

Probes run: `credential_token`/`run` argv screen; `Config`-free `projection.project` over the real repo at HEAD for review and validator (both publish, no private path visible, ADR 0024 conflict gone); execution result keys for child/signal exits via the repo's own `fixture`/`bindings`/`pool` helpers (scratch pytest file outside the repo); writer create with a tracked symlink to the reserved holdout path; walk of AC1-AC20 and R100-R130 against the code for the correction diff.

---

## H2-R2-L1-1 — MAJOR — spec-intent / behaviour-change / hostile-input

Round-1 fix for C16 narrowed the argv credential screen so that a keyword-DSN or spaced password assignment is no longer refused.

- Location: `tools/role_worktrees/model.py:85-92` (`credential_token`), called from `tools/role_worktrees/execution.py:43` (run argv), `model.py:105` (`absolute`) and `model.py:210` (`required`/`optional` inputs).
- Expected: AC13 "never ... accepts secret values as command arguments"; R101 "Credential-looking token passed as metadata/extra argv: exit 2, fixed sanitized diagnostic; token absent; no launch"; Q10 accepts the *keyword DSN* form as a binding value, so `host=... password=...` is the most direct credential-looking argv. Decided C16 (accepted) asked for missed spellings to be caught while pytest ids such as `test[password=1]` stay safe.
- Actual: the new screen only looks at an assignment at the start of a `/`-separated component. Any `password=` that is not at a component start is accepted, including a whole keyword DSN. At 908266c the same strings were refused by `re.search(r'\bpassword\s*=', a, re.I)`; the fix removed that and the new tests (`test_credential_token_spellings`, `test_C16_safe_argument_policy`) only cover component-leading forms, so nothing asserts the keyword-DSN case.
- Reproduction (literal output, `.venv/bin/python -I scratch/p4.py` and `p2.py`):
  ```
  'dbname=x user=u password=hunter2'  old(908266c)= True new= False
  '--dsn=host=h password=x'           old(908266c)= True new= False
  'export PGPASSWORD=hunter2; pytest' old(908266c)= False new= False
  absolute accepted        # absolute('/safe/dbname=x password=hunter2')
  ```
  and through the real entry point `execution.run(layout,'review',[ARG],'r1')` against a layout whose role is absent:
  ```
  password=hunter2 -> 2 invalid_input
  host=localhost dbname=x user=u password=hunter2 -> 1 absent      (screen passed; would launch)
  dbname=x password = hunter2 -> 1 absent                          (screen passed; would launch)
  ```
- All instances: (a) `run -- COMMAND` argv; (b) `--layout`/repo/holdout/roles_file/external paths via `absolute()`; (c) `required`/`optional` input entries. Missed spellings: keyword DSN in one argument, `password = x` with spaces, `user=u&password=x`, `-c "export PGPASSWORD=x; ..."` (shell-embedded), quoted `"password=x"`. Minor over-match in the same class: `--no-password` is refused because it ends in `password`.
- Suggested direction (not a style point): keep the pytest-id carve-out but also reject `password\s*=` when preceded by a non-identifier boundary other than `[`/`::` test-id context, or when the whole argument parses as a libpq keyword DSN.

## H2-R2-L1-2 — MINOR — spec-intent / test-gap (incomplete fix of decided H2-R1-C21)

Run child and signal results still carry no `status` field.

- Location: `tools/role_worktrees/execution.py:90-98` (child/signal result dict); only `launch_failure` (line 73-75) and tool refusals (`cli.py:50`) carry `status`.
- Expected: round-0 Q9 "signal N maps to 128+N with explicit signal status. Status distinguishes tool refusal from child failure even when numeric codes coincide"; R100/G13 "status distinguishes origin without argv echo"; decided H2-R1-C21 (ACCEPT, MINOR) names "run child/signal results lack `status`" as the defect. The correction added `schema_version` to lifecycle and run results but nothing for `status` on child/signal results.
- Actual: `origin` is present, `status` is absent for exit-0, exit-N and signal results; the test `test_C21_execution_response_schema` asserts only `schema_version`, `origin` and `code`, so the second half of the accepted claim is unasserted.
- Reproduction (scratch pytest, repo fixture helpers; output literal):
  ```
  RESULT child  {'origin': 'child',  'code': 1,   'signal': None} status-present= False
  RESULT signal {'origin': 'signal', 'code': 143, 'signal': 15}   status-present= False
  ```
  Compare tool refusal: `{"origin":"tool","status":"absent","code":1}` and launch failure `{"origin":"launch_failure","status":"launch_failure",...}`.
- New evidence versus the decided entry: the correction diff 908266c..688fe75 touches these dicts and adds only `schema_version`/`lock_probe`; `status` is still missing. If the decision-maker reads `origin` as the required "status", say so and downgrade to documentation (docs/development.md says results "distinguish child results from tool/launch failures", which is true via `origin` only).
- All instances: child exit 0..255, signal exit.

## H2-R2-L1-3 — MINOR — spec-intent (AC8 literal) / test-gap

A managed writer can be published with a tracked symlink to the external holdout directory.

- Location: `tools/role_worktrees/projection.py:75-80` (writer path returns `tree, set(tree)` after only the historical-holdout-prefix check); no link resolution for the writer.
- Expected: AC8 "No managed tree contains either historical holdout path or a link to the external directory"; spec Req 4 "The Implementor worktree does not contain the holdout directory". For readers every absolute link is refused (`unsafe_link`, R79), so only the writer is open.
- Actual: a writer revision whose tree contains a symlink whose target equals the configured holdout path (or a relative link escaping to it) is accepted; the link appears in the writer tree.
- Reproduction (scratch pytest, `fixture` with a committed `holdout-link -> <reserved-holdout>`, branch tip = sha, `create('implementor', sha)`):
  ```
  WRITER CREATED; link -> .../test_writer_link_to_holdout0/reserved-holdout holdout reserved path .../test_writer_link_to_holdout0/reserved-holdout
  ```
- Severity is MINOR: only a committed link by the writer's own side, and the tool still never reads or copies holdout content. Reported because the criterion text is literal and no test covers writer links.
- All instances: tracked absolute symlink to the holdout path; tracked relative symlink resolving to it (not separately probed).

---

## Checked and found satisfying (no candidate)
- R126/R127/R128/R129/R130 paths: ADR 0024 conflict gone, real projection of HEAD passes for review and validator (627/622 visible paths, no `.env*`, no private pilot roots, only the selected handoff under `reviews/`); document-conflict diagnostics carry source document and target; absent-role `run`/`remove` return before any layout initialisation; dispatch/run namespaces consistent across `routing.py`, `execution.py`, `acceptance.py`; acceptance requires a matching receipt per role (`receipt_matches`) and writes evidence below the 65,536-byte cap for realistic frame sizes.
- Writer no longer refused for tracked `.env.example` (real repo projection for `implementor` succeeds, 1737 paths).
- Acceptance completeness reuses `tools.h1.evidence.outcomes` (seven ordered stages, zero failed/errors/deselected/cancelled, positive counts), so AC11 count requirements are met by the evaluator.
