# H2 round 3 — hunter L4 (contracts and drift) findings

Head reviewed: d5db56d (product code at 333726c). Scope: correction diff 688fe75..d5db56d plus accepted classes over b662c7a..d5db56d.

## H2-R3-L4-1 — unsupported_path is emitted only for the layout path itself; derived paths still give unavailable/exit 1 or invalid_input/exit 2
- Class tag: registry-drift (reason code emitted by one module, not by the other emitters of the same condition); also doc-drift. Related decided finding: H2-R2-C6 (accepted: R132). NEW EVIDENCE: the round-2 correction maps ENAMETOOLONG only inside `absolute()`; a valid absolute layout path that passes `absolute()` but whose derived path (`<layout>/layout.json`) is too long still gets the old classification. The correction test uses only a single 4097-char component, so it never reaches this.
- Severity: MINOR (reachable, rare input: layout path of roughly 1004-1023 chars on this host).
- Location: `tools/role_worktrees/model.py:109-112` (only mapping), `tools/role_worktrees/model.py:36-84` (`read_json` maps every OSError, including ENAMETOOLONG, to `Refused(2,'invalid_input')` at line 82-83), `tools/role_worktrees/cli.py:39` (`(location/'layout.json').exists()` then generic `except OSError` at cli.py:56-58 gives status `unavailable`), `tools/role_worktrees/layout.py:31` and `layout.py:33` (`state()` path.exists()/read_json), `tools/role_worktrees/execution.py:55` (`output.exists()`), `tools/role_worktrees/acceptance.py:23-28`.
- Expected: contract R132 / constraint 32 / `docs/development.md:310`: "Host ENAMETOOLONG on an otherwise-valid absolute path exits 1 unsupported_path, including acceptance_incomplete with that reason ... across all consumers (layout, holdout, roles file, external input, persisted path)"; syntax/policy paths only remain exit 2 invalid_input.
- Actual: a syntactically valid, non-symlink, non-traversing absolute layout path (1015 chars, components 200 chars, macOS PATH_MAX 1024) passes `absolute()`, then `layout.json` lookup hits ENAMETOOLONG:
  - `status` exits 1 with reason `unavailable` (not unsupported_path);
  - `create`, `remove`, `refresh`, `run` exit 2 `invalid_input` (the exit-2 class reserved for malformed input, and an exit class that contradicts R132's exit 1);
  - acceptance returns exit 2 `acceptance_incomplete` reason `invalid_input` (R132 requires exit 1, reason unsupported_path).
- Reproduction (read-only probe, nonexistent path under the scratchpad, no files created):
```
layout = <scratchpad>/l4/ + 200-char components, total len 1015 (len(layout+'/layout.json') == 1027)
cli.main(['status','--layout',layout,'--role','review'])  -> stderr {"origin":"tool","status":"unavailable","code":1}   exit 1
cli.main(['create',...,'--sha','0'*40])                    -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
cli.main(['remove',...])                                   -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
cli.main(['refresh',...,'--sha','0'*40])                   -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
cli.main(['run',...,'--','true'])                          -> {"origin": "tool", "status": "invalid_input", "code": 2}  exit 2
read_json(Path(layout)/'layout.json')                      -> Refused 2 invalid_input
acceptance.main(['--layout',layout,'--base','0'*40,'--sha','0'*40]) -> {"code": 2, "status": "acceptance_incomplete", "reason": "invalid_input"}
```
- All instances of the class found: (a) `read_json` OSError mapping (model.py:82-83) for layout.json, roles file, state files, active lease files; (b) the CLI/acceptance generic `except OSError` (cli.py:56-58, acceptance.py:96-98) emitting `unavailable`; (c) existence probes with no ENAMETOOLONG classification: cli.py:39, layout.py:31, layout.py:91/96/116, execution.py:55, acceptance.py:23/28, permissions.py:16/53/90. Only `absolute()` classifies. The docs sentence at development.md:310 therefore states a broader behaviour than the code has for derived persisted paths.

## H2-R3-L4-2 — docs do not state the new writer-link refusal (links resolving into the reserved holdout)
- Class tag: doc-drift (omitted changed behaviour, catalog C4 row 1). Related decided: H2-R2-C3 (accepted, fixed in 97c61fb) and H2-R1-C10 (docs omit contract-required policies). NEW EVIDENCE: the round-2 fix added a behaviour (`projection.py:73-97` `writer_holdout_links`, raised as `Refused(1,'excluded_revision')` at create, refresh and status validation, `layout.py:64-67`, `layout.py:129-134`, `layout.py:178-181`) but neither `docs/development.md` nor `tools/role_worktrees/AGENTS.md` mention it.
- Severity: MINOR.
- Expected: AC8 ("No managed tree contains ... a link to the external directory") and C4 row 1 (each changed public behaviour is stated in the doc). `docs/development.md:316` states only "Managed writer revisions containing tracked historical holdouts refuse rather than becoming sparse" and that the holdout path is reserved.
- Actual: no doc text says a tracked writer symlink that resolves into the external holdout makes the revision refuse with exit 1 excluded_revision, nor that this is evaluated lexically against the proposed or existing source path.
- Reproduction: `git grep -n "excluded_revision\|symlink\|tracked link" -- docs/development.md tools/role_worktrees/AGENTS.md` shows no line about writer links (hits are only the unrelated line 11 and 310 text); behaviour is covered only by `tests/test_role_worktrees_round2.py` lines 100 and 120.
- All instances: AGENTS.md (the module contract) and development.md both omit it; no other doc is affected.

## Probes run with no finding
- Reason-code registry: enumerated every `Refused(...)` literal in tools/role_worktrees (`unsupported_path`, `unsupported_git_path`, `unsupported_git_encoding`, `unsupported_document_encoding`, `excluded_revision`, `excluded_selection`, `missing_document_target`, `unsafe_link`, `absent`, etc.); CLI (`cli.py:49-55`) and acceptance (`acceptance.py:94-100`) pass `kind`, `path`, `document` through unchanged; every new code is documented at development.md:310; docs' statements about `unsupported_git_path` (before checkout, `projection.py:54,187`), `unsupported_document_encoding` with repository-relative document and no content (`projection.py:132`), and `unsupported_git_encoding` with owned-generation-only cleanup (`layout.py:160-169`) match the code.
- Status values: `status` `child`/`signal` in returned and persisted results (`execution.py:89-92`), `launch_failure` (`execution.py:73`), tool refusals `status=<reason>` (`cli.py:50`), acceptance synthesized refusal results (`acceptance.py:54`): consistent with development.md:310; no collision between child/signal and reason names.
- R131: `refresh` absent check precedes admission (`layout.py:155-156`); docs line 312 matches (run/refresh exit 1 absent, remove exit 0 absent, no layout artifacts).
- R133 vote grammar: `projection.py:39` vs docs line 320 and contract: NFC/casefold per component, split on `[-_.]`, exact tokens, root-qualified to `.scratch/pilot-roadmap/reviews/`, writer unaffected (`excluded()` for implementor checks holdout only); public harness templates unaffected. The one-line round-1 test rename (`vote-analysis-neutral.md` to `candidate-analysis-neutral.md`) is the intended R133 consequence, not drift.
- lock_probe retention text (development.md:334 and AGENTS.md:15) against `execution.py:71-99` and `acceptance.py:51-54`: matches (normal/signal/launch-failure persisted; Refused carries `receipt`; acceptance copies observed receipts).
- AGENTS.md/CLAUDE.md pair: `tools/role_worktrees/CLAUDE.md -> AGENTS.md` relative symlink present. PROTECTED_CHANGE on both is expected and not reported. Credential-token screen (`model.py:85-95`) matches documented behaviour (URI spellings, non-leading `password=`, bracketed test IDs literal, `--no-password` allowed).
