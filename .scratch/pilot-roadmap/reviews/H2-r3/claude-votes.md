# H2 round 3 — blind Claude votes (harness v2 section 4)

Two fresh voter subagents per candidate (claude-1, claude-2); neither saw the other's vote nor the hunters' severity discussion (they received the candidate text with severity and lens attribution removed, the inputs and `harness/templates/voter.md`). Review head d5db56d. Each voter ran its own probe in a temporary detached worktree or an extracted copy, removed afterwards; `git worktree list` shows only the control checkout.

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 writer holdout link, lexical/alias | REAL, MINOR | REAL, MINOR |
| C2 ENAMETOOLONG on derived paths | REAL, MINOR | REAL, MINOR |
| C3 credential lookbehind ASCII-only | REAL, MINOR | REAL, MINOR |
| C4 docs omit writer-link refusal | NOT REAL, MINOR | REAL, MINOR |
| C5 `base.mkdir()` failure leaves parent 0o755 | REAL, MINOR | REAL, MINOR |
| C6 non-UTF-8 hidden names refuse readers | PRODUCT DECISION, MINOR | PRODUCT DECISION, MINOR |

The merge proposed MAJOR for C1 (two hunters). Both voters rated it MINOR, citing that the decided H2-R2-C3 is MINOR and the exposure needs a committed hostile link.

## C1 — voter claude-1: REAL, MINOR
- Own probe: throwaway git repo with tracked symlinks into a synthetic `ext/holdout`; `projection.writer_holdout_links(cfg, tree, source)` with `cfg.holdout` set to the realpath.
  ```
  case-insens: True
  l_case  ACCEPT -> .../v1/ext/HOLDOUT
  l_dot   ACCEPT -> .../v1/ext/./HoLdOuT
  l_plain REFUSE excluded_revision    (control, exact spelling)
  l_slash REFUSE excluded_revision    (control, trailing slash)
  ```
  `ls l_case/` lists the holdout directory. Line 96 of `projection.py` is a pure `PurePosixPath` comparison; `model.within()` is not used. `/tmp` vs `/private/tmp` and NFC/NFD were not probed by this voter. Severity MINOR: needs a committed hostile link, and only bites on case-insensitive volumes or host aliases. `Layout.create` not run by this voter.

## C1 — voter claude-2: REAL, MINOR
- Own probe, four tracked symlinks, synthetic holdout existing, `cfg.holdout` = realpath, `writer_holdout_links` called directly:
  ```
  case-insens True
  plain REFUSE ('excluded_revision',)
  upper ACCEPT /private/tmp/.../scratchpad/v2/ext/HOLDOUT
  upperanc ACCEPT /PRIVATE/TMP/CLAUDE-501/-USERS-MAKINAROCKS-.../SCRATCHPAD/V2/ext/holdout
  tmpalias ACCEPT /tmp/claude-501/.../scratchpad/v2/ext/holdout
  ```
  Same class as H2-R2-C3 and H2-R1-C14 (identity-based containment). Not higher: the check is lexical by design, writer confinement beyond it is outside H2 scope, the tool never reads the holdout. Fix suggested: compare by identity (`within()`/`samefile`) or casefold plus realpath of existing ancestors.

## C2 — voter claude-1: REAL, MINOR
- Own probe, nonexistent layout of 1015 chars (components ≤200; `layout.json` path 1027 chars):
  ```
  1015 1027 200
  cli status    rc 1 {"origin":"tool","status":"unavailable","code":1}
  cli create    rc 2 {"origin": "tool", "status": "invalid_input", "code": 2}
  cli remove    rc 2 {"origin": "tool", "status": "invalid_input", "code": 2}
  acceptance    rc 2 {"code": 2, "status": "acceptance_incomplete", "reason": "invalid_input"}
  control: single 4097-char component, cli status -> rc 1 {"origin": "tool", "status": "unsupported_path", "code": 1}
  ```
  R132, constraint 32, `docs/development.md:310`, R10. Derived-path cases (975–985-char roots, orphan directory, `run`, `refresh`) not reproduced by this voter.

## C2 — voter claude-2: REAL, MINOR
- Own probe, same 1015-char layout:
  ```
  1015 1027
  status 1   stderr {"origin":"tool","status":"unavailable","code":1}
  create 2   stderr {"origin": "tool", "status": "invalid_input", "code": 2}
  remove 2   stderr {"origin": "tool", "status": "invalid_input", "code": 2}
  refresh 2  stderr {"origin": "tool", "status": "invalid_input", "code": 2}
  read_json(Path(layout)/'layout.json') -> Refused 2 invalid_input
  acceptance.main([...]) -> {"code": 2, "status": "acceptance_incomplete", "reason": "invalid_input"}   exit 2
  ```
  Cause: only `absolute()` maps ENAMETOOLONG; `read_json` maps every OSError to exit 2; `cli.py:38` `.exists()` falls to the generic handler. No resource created, so R132's no-mutation part holds. 975-char orphan case, `run`/`output.mkdir` and the 985-char probe not reproduced.

## C3 — voter claude-1: REAL, MINOR
- Own probe (`credential_token`, True = refused):
  ```
  'tests/test_x.py::test[a-b-password=1]' False
  'tests/test_x.py::test[한글-password=1]' True
  'tests/test_x.py::test[é-password=1]' True
  'tests/test_x.py::test[a-password=1]' False
  'tests/test_x.py::test[password=1]' False
  'tests/test_x.py::test[user=1,password=2]' True
  'docs/user-password=reset.md' True
  'docs/한글-password=reset.md' True
  ```
  Cause `model.py:88` lookbehind `(?<![A-Za-z0-9_\[\]-])` after `-{0,2}` consumes the hyphen. Docs line 322. Fail-closed (false refusal exit 2, no leak). Excludes from the finding: comma/space bracket forms (policy) and `docs/user-password=reset.md` (refused for ASCII reasons too).

## C3 — voter claude-2: REAL, MINOR
- Own probe (`git archive d5db56d tools`, `python3 -I`):
  ```
  'tests/test_x.py::test[a-b-password=1]' False
  'tests/test_x.py::test[한글-password=1]' True
  'tests/test_x.py::test[é-password=1]' True
  'docs/user-password=reset.md' True
  'docs/사용자-password=reset.md' True
  'tests/test_x.py::test[한글_password=1]' True
  'tests/test_x.py::test[한글 password=1]' True
  'tests/test_x.py::test[한글-token=1]' False
  ```
  Tests at `tests/test_role_worktrees_round1.py:267`, `round2.py:44` use only ASCII ids. Fails safe; AC13 does not itself require pytest ids be accepted; intent is stated only by docs line 322 and decided R1-C16/R2-C1.

## C4 — voter claude-1: NOT REAL (if accepted anyway, MINOR)
- Own probe `git grep -n "excluded_revision\|symlink\|tracked link" d5db56d -- docs/development.md tools/role_worktrees/AGENTS.md`: only `docs/development.md:11` and `:310` (unrelated), none in `AGENTS.md` — the omission reproduces.
- Refutation: docs lines 314–316 ("Managed writer revisions containing tracked historical holdouts refuse rather than becoming sparse"; "The holdout path is reserved …") are true; nothing is misstated, so it is not "docs that state behaviour the code no longer has". Contract AC19 lists doc topics (setup, refresh/remove, terminal paths, external outputs, credentials, concurrency boundary); AC8/Q17 require the behaviour, not a doc line per refusal sub-case; `excluded_revision` is not named anywhere in the docs. A completeness preference, not a spec requirement.

## C4 — voter claude-2: REAL, MINOR
- Own probes: `projection.py` defines `writer_holdout_links` (lexical, chains and `..`), raising `Refused(1,'excluded_revision')`; `tests/test_role_worktrees_round2.py::test_writer_holdout_links_refuse_before_checkout` (~line 82, assertion 101). `git grep -n -i "tracked link\|link.*holdout\|holdout.*link\|writer.*symlink\|symlink.*writer" -- docs/development.md tools/role_worktrees/AGENTS.md` matched only unrelated `docs/development.md` lines; none in `AGENTS.md`. Only related text is `docs/development.md:314`. The round-2 fix 97c61fb touched no docs while the same round's other fixes did. Only the doc omission was reproduced; behaviour is covered by tests this voter did not run. Residual weakness: could be judged NOT REAL if "tracked historical holdouts" is read as already covering links.

## C5 — voter claude-1: REAL, MINOR
- Own probe (create review at A, commit B, pre-create `sources/review/<ffff…>`, patch `layout.uuid.uuid4`, `refresh('review', B)`):
  ```
  mode before 0o555
  EXC FileExistsError 17
  mode after failed refresh 0o755
  status ready True True
  worker-style rename of ready generation dir succeeded: True
  ```
  `parent.chmod(0o755)` and `base.mkdir()` precede the `try`; `permissions.verify` checks only the generation directory. Contract G1/R66. MINOR: rare trigger, same-UID boundary, clears on the next lifecycle command. Fix: move `base.mkdir()` inside the `try` or re-seal on failure.

## C5 — voter claude-2: REAL, MINOR
- Own probe with injected `OSError(ENOSPC)` on `Path.mkdir` for `sources/review` only (not the uuid collision):
  ```
  mode before 0o555
  EXC OSError 28
  mode after failed refresh 0o755
  status ready True True
  rename of ready generation dir succeeded: True
  ```
  A real mkdir failure reproduces it. AC4 write checks cover files inside the tree, which stays 0o555; a later `refresh`/`remove` re-seals.

## C6 — voter claude-1: PRODUCT DECISION, MINOR
- Own probe, commit built with `git mktree` (macOS rejects non-UTF-8 names) containing `.scratch/pilot-roadmap/answers/caf\xe9.md` and `a.txt`, `projection.snapshot(repo, sha)`:
  `Refused ('unsupported_git_path',) {'code': 1, 'kind': 'unsupported_git_path', 'path': None, 'document': None, 'receipt': None}` (`projection.py:53-54`, strict decode before `excluded()`).
- Not a constraint 16 violation (tree-entry names are Git metadata). Nothing in contract/ticket/constraints/AGENTS.md mentions hidden non-UTF-8 names; `docs/development.md:310` says "Unsupported UTF-8 Git names refuse before checkout with unsupported_git_path" without distinguishing hidden from visible. Readings: (a) refuse any unsupported name anywhere (matches code and docs; only a doc clarification and a hidden-case test missing, consistent with the whole-tree collision check, contract Q2); (b) decode only names that survive exclusion, so a hidden name does not block creation (requires exclusion matching on raw bytes). The 688fe75 comparison was not re-run; no present impact (not re-checked).

## C6 — voter claude-2: PRODUCT DECISION, MINOR (no present impact)
- Same probe and literal output as above. Readings: fail closed (simple, consistent with the writer already refusing; doc line and hidden-case test missing) vs decode lazily (tolerate excluded-path names). Constraint 16/Q3 concern excluded content, not tree names. The 688fe75 comparison not re-run; the real repository's zero non-UTF-8 names not repeated.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
