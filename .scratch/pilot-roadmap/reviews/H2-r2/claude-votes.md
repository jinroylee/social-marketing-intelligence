# H2 round 2 — Claude votes (blind, two voters per candidate)

Review head 688fe75. Each voter saw only its candidate section of `candidates.md`, the inputs and `harness/templates/voter.md`; neither saw the other's vote nor the hunters' files. Evidence below is condensed from each voter's report (literal probe output preserved where short). 16 votes, 8 candidates.

Tally: C1 REAL/REAL (MAJOR,MAJOR); C2 REAL/REAL (MINOR,MINOR); C3 REAL/REAL (MINOR,MINOR); C4 NOT REAL/PRODUCT DECISION; C5 REAL/REAL (MINOR,MINOR); C6 PRODUCT DECISION/NOT REAL (contract row R10 cited by claude-2 only); C7 NOT REAL/PRODUCT DECISION; C8 NOT REAL/REAL (split).

## C1 claude-1 — REAL, MAJOR, own_repro=true
Own repro 688fe75, credential_token: 'host=db user=u password=s3cret' False; 'a=1&password=2' False; 'password=x' True; '--dsn=password=s' False; 'dbname=x password = hunter2' False; 'x;password=1' False; '--no-password' True (over-match); 'tests/test_a.py::test_password_ok' False; 'tests/test_x.py::test[password=1]' False. Cause model.py:85-92 splits only on '/', checks first key= per part. Old screen at 908266c rejected all of those -> regression. AC13, R101/G14, Q10. Fix is design choice (test_C16_safe_argument_policy wants pytest id test[password=1] accepted). Test gap: test_credential_token_spellings all start with the password key. Did not run e2e run()/CLI probes (called unconditionally before absent check). MINOR reading defensible (heuristic, operator's own argv).

Vote line: `{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}`

## C1 claude-2 — REAL, MAJOR, own_repro=true
Own repro 688fe75 (detached worktree, removed), credential_token: 'host=db user=u password=s3cret' False; 'a=1&password=2' False; 'password=x' True; '--dsn=password=s' False; 'x password = y' False; '--dsn=host=h password=x' False; 'a;password=1' False; 'tests/test_x.py::test_password=1' False; '--no-password' True; 'postgresql://u:p@h/d' True. model.py:85-92 splits only on '/', first key= per part. 908266c rejected \bpassword\s*= ; execution.run has no other screen -> regression. AC13, R101/G14, Q10 (keyword DSN is a first-class credential form); decided C16 asked to widen. Tests password-first only. A safer screen is feasible, e.g. (?:^|[\s&;?])-{0,2}\w*password\s*= keeps test[password=1] safe. Did not rerun e2e run()/CLI; relies on hunter. Tool never echoes argv -> MAJOR not BLOCKER.

Vote line: `{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}`

## C2 claude-1 — REAL, MINOR, own_repro=true
execution.py:89-98 builds child/signal result with origin, code, signal, no status; launch_failure (execution.py:73-75) and tool refusals (cli.py:53) carry status; cli.py:50 prints run result as-is. Q9 "explicit signal status. Status distinguishes tool refusal from child failure even when numeric codes coincide"; R100/G13 "status distinguishes origin"; decided H2-R1-C21 accepted, names "run child/signal results lack status". Correction commit f1a81d5 added only schema_version (execution.py +1/-1). Tests tests/test_role_worktrees.py:346-358 (test_R24_R100_child_result_origins) assert code+origin only. Own repro (scratch pytest, detached worktree removed, repo fixture, fake pool, real child processes, no DB): RESULT {'origin':'child','code':0,'signal':None} status-present=False; {'origin':'child','code':1,...} False; {'origin':'signal','code':143,'signal':15} False; existing 188 tests still pass. MINOR: origin separates child/signal/launch_failure/tool; literal status missing + test pin. If origin read as "the status" -> docs matter, but decided list ACCEPTed as written.

Vote line: `{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}`

## C2 claude-2 — REAL, MINOR, own_repro=true
execution.py child/signal result {'schema_version','role','generation','run_id','origin','code','signal','child_id',...,'lock_probe'} has no status; launch-failure result carries status:'launch_failure'; cli.py:53 refusals carry status. Correction 908266c..688fe75 added schema_version and lock_probe but no status (first half of H2-R1-C21 fixed, second half not). Own probe (detached worktree removed; print added to test_C21_execution_response_schema, -k run, 3 passed): RESULT child {'origin':'child','code':2,'signal':None} status-present=False; RESULT signal {'origin':'signal','code':143,'signal':15} False; RESULT launch {'origin':'launch_failure','code':1,'signal':None} True. Q9 / R100/G13 name status explicitly; decided C21 ACCEPT; test asserts only schema_version, origin, code. docs/development.md:310 satisfied by origin, hence MINOR. Same dict written to result.json for child exits 0..255 and signal deaths.

Vote line: `{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}`

## C3 claude-1 — REAL, MINOR, own_repro=true
AC8 not limited to reader trees; Q17 / H2-contract.md:142 only add refusal for tracked historical holdout roots in writer revisions. project() implementor branch refuses only excluded(p,'implementor'); link-resolution loop for absolute targets (R79) only on reader path. Own probe (fixture copy, detached worktree removed): abs: review REFUSED 2, validator REFUSED 2, WRITER CREATED link -> .../reserved-holdout, same as holdout: True. rel: review/validator REFUSED 2, WRITER CREATED link -> ../reserved-holdout, same: False (relative to control repo, does not resolve to holdout in writer location). refresh goes through same project(). MINOR: needs tracked symlink carrying exact configured holdout path on integration commit; coordinator controls branch; write-side isolation vs hostile same-UID actor is a stated non-goal (contract line 57); test/guard omission vs AC8 literal text. Minimal fix: reject writer symlinks whose absolute target lies under the holdout path.

Vote line: `{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}`

## C3 claude-2 — REAL, MINOR, own_repro=true
AC8 "No managed tree contains either historical holdout path or a link to the external directory"; spec Req 4; Q17 only refuses tracked historical holdout roots, no writer symlink carve-out. projection.py project() implementor branch checks only excluded(p,'implementor') (historical prefixes) then returns tree,set(tree); 120000 link resolution (unsafe_link) runs only on reader path; config.holdout not consulted; no readlink/is_symlink/120000 in tools/role_worktrees for writer. Own repro (detached worktree, removed; fixture): abs link: "WRITER CREATED abs <reserved-holdout> ... resolves to holdout: True; review refused Refused('unsafe_link')"; rel variant: WRITER CREATED (rel did not resolve to holdout - probe artefact). Reachable via any committed symlink on integration branch; tool never reads holdout content; writer can name path directly anyway -> small added exposure; literal AC8 gap + missing test. MINOR.

Vote line: `{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}`

## C4 claude-1 — NOT REAL, MINOR, own_repro=true
Own probe (scratchpad c4/test_c4.py, repo fixture, no DB): refresh on uninitialised layout raises Refused 1 absent; before {'.':0o755,'layout.json':0o644}; changed: '.'->0o555, state, leases, leases/review.lock, sources 0o555, sources/review, outputs/review, environments/review created. Behaviour confirmed: admission() layout.py:87-92 calls initialize() before refresh raises absent at layout.py:173. But R128 (H2-contract.md:289) reads "invoke run or remove"; constraint 28 names run and remove only; R34 covers status; AC1 protects existing unmanaged paths (these are tool-owned new dirs); AC14 forbids destructive cleanup; no AC/R row says a refused refresh leaves layout untouched. Follow-on create succeeds; nothing exposed. Fix would be small (check state before admission as remove does) but is a new requirement. Reads R128 strictly.

Vote line: `{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}`

## C4 claude-2 — PRODUCT DECISION, MINOR, own_repro=true
Own repro 688fe75 (detached worktree removed): added 'refresh' to parametrization of test_absent_run_and_remove_preserve_uninitialized_layout (tests/test_role_worktrees_round1.py): `6 failed, 203 deselected` (3 roles x initialized False/True). Uninitialized: root mode 16877 (0o755) -> 16749 (0o555), 15 more items (environments, environments/implementor, ...). Initialized: admission() opens leases/<role>.lock with a+b (creates file) before absent refusal. Cause: layout.py admission() calls initialize() when leases/ missing; refresh enters admission then raises Refused(1,'absent'); remove and run check state first. Constraint 28/R128 name run and remove only; AC1 protects unmanaged paths; AC14 not violated; R34 covers import/--help/status. Readings: (a) R128 exhaustive, refresh may lazily initialize like create (no defect); (b) C8's principle applies to every non-create op (MINOR gap; fix: state check before admission in refresh). Idempotent, later create does same.

Vote line: `{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}`

## C5 claude-1 — REAL (narrow), MINOR, own_repro=true
(a) own repro 688fe75 (detached worktree removed): docs/a.md=b'caf\xe9 [x](b.md)\n' + docs/b.md, Layout.create('review', sha) -> "CREATE EXC UnicodeDecodeError 'utf-8' codec can't decode byte 0xe9 in position 3"; projection.py:102 blob().decode('utf-8'); symlink branch (~:148) catches UnicodeError -> Refused(2,'unsafe_link'), doc-link branch does not. project() runs before worktree add -> no mutation. cli.py:58 catches UnicodeError -> generic {"origin":"tool","status":"unavailable","code":1}, no traceback, fail-closed, no document named. R126 covers missing/excluded targets only; AC15/Q11 about external state/terminal-map JSON -> hunter's "Expected" overstates the contract; gap is diagnostic quality + inconsistency. (b) signature() projection.py:155 .encode() on fsdecode'd (surrogateescape) paths, runs after materialize inside try at layout.py ~139-157 whose except (Refused, OSError) misses UnicodeEncodeError -> no cleanup. Voter tried git-plumbing commit of b'src/caf\xe9.txt': macOS fails earlier at checkout-index with Refused(1,'unavailable'), yet cleanup did not complete either: worktrees() still listed .../layout/sources/review/<gen>/tree and layout.state('review') was None (registered worktree with no state record persists even through the Refused path; general cleanup weakness). Hunter's UnicodeEncodeError route (Linux/CI) not reproduced exactly. Fail-closed; rare; MINOR. Fix: catch UnicodeError in doc decode -> classified Refused naming the document; widen _prepare except or encode with surrogateescape.

Vote line: `{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}`

## C5 claude-2 — REAL, MINOR, own_repro=true
Own repro 688fe75 (detached worktree, scratch repo via update-index --cacheinfo): tracked non-UTF-8 name src/caf\xe9.txt: project ok ['README.md','src/caf\udce9.txt'] then signature raises UnicodeEncodeError; docs/a.md=b'caf\xe9 [x](b.md)\n': project() raises UnicodeDecodeError. (a) doc decode projection.py:102: cli.py:58 catches UnicodeError -> {"origin":"tool","status":"unavailable","code":1}, no traceback, project() runs before any worktree added so no mutation; diagnostic-quality gap only (R126 covers missing/excluded link targets; AC15 covers layout state/terminal map, not Git content). (b) signature() projection.py:155-156 is the real defect: layout.py _prepare calls signature inside try/except (Refused, OSError) after materialize() registered worktree; UnicodeEncodeError is ValueError -> cleanup skipped, worktree stays registered with no state record, finally leaves parent.chmod(0o555). Reachable on Linux/CI; on macOS checkout-index fails first with OSError, which _prepare cleans. Did not run full create; leak follows from reading _prepare's except clause + hunter's injected-error probe. Real tree has none. MINOR; requirement is a weak fit, defect narrower than claimed.

Vote line: `{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}`

## C6 claude-1 — PRODUCT DECISION, MINOR, own_repro=true
Own repro 688fe75 (detached worktree, removed): absolute() '/tmp/'+300-char component -> Refused('invalid_input') code 1; '/tmp/x/'+5000-char component -> code 1; '/dev/null/x' -> invalid_input code 2. NAME_MAX 255, PATH_MAX 1024. model.py:109 maps ENAMETOOLONG to exit 1, else 2; only Refused(1,'invalid_input') in tools. tests/test_role_worktrees_round1.py:309 (test_C18_unicode_controls_and_long_path) asserts refused(1, absolute(root/('x'*4097))) = implementation's reading. Spec/contract/constraints silent on OS path-length in this voter's reading (AC15 "oversize inputs" is about state/terminal-map bytes and depth). Reading 1: defect, malformed input -> exit 2; status invalid_input+code 1 inconsistent with other invalid_input refusals. Reading 2: ENAMETOOLONG is a filesystem lstat error -> operational refusal exit 1; code and test written so. MINOR either way; refusal with no traceback/mutation. (NB: claude-2 cited contract R10 line 165 which names this case; this voter did not.)

Vote line: `{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}`

## C6 claude-2 — NOT REAL, MINOR, own_repro=false
Contract R10 (C3.4, contract line 165): 4,097-char component -> "exits 1 if unsupported"; tools/role_worktrees/model.py:108-110 matches; tests tests/test_role_worktrees.py:619 and tests/test_role_worktrees_round1.py:318 assert refused(1, absolute('x'*4097)). Hunter's claim that no contract row states long-path exit is wrong. Residue: status string stays invalid_input with code 1; neither R10 nor Q9 names a status. No own probe; relied on contract text/code/tests.

Vote line: `{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":false}`

## C7 claude-1 — NOT REAL, MINOR, own_repro=true
Own repro at 688fe75 (detached worktree, removed): excluded(path,'review') under .scratch/pilot-roadmap/reviews/H2/: vote-hunter.md, voter-1.md, votes-L1.md, validator-votes.md, claude-vote.md, votes.json -> False; Votes/a.md, Claude-Votes.md, claude-votes.md, validator-vote.md, votes/C1-claude-1.md, H2-r2/votes/C7-claude-1.md -> True. Requirement text names no filename shape (REVIEW.md:40 "earlier review/validation/vote files"; contract line 61 "earlier votes ... override selection"; R83 "fixed excluded private path"; only R72/constraint 6 name validator-vote.md, covered). All tracked vote artifacts (claude-votes.md, validator-vote.md, votes/<C#>-claude-<n>.md) are covered; correction widened 3 -> 4 basenames + votes/ component; reviews/ default-deny, explicit selection only; switching to substring pattern would risk excluding legit inputs = product decision, MINOR at most.

Vote line: `{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}`

## C7 claude-2 — PRODUCT DECISION, MINOR, own_repro=true
Own repro 688fe75: excluded(path,'review') under reviews/H2/: vote-hunter.md, voter-1.md, votes-L1.md, validator-votes.md, claude-vote.md, votes.json, vote-analysis-neutral.md -> False; claude-votes.md, Votes/a.md, Claude-Votes.md -> True. projection.py:20 VOTE_FILES (4 names) + votes directory component (casefolded). Spec/contract/REVIEW.md give no naming pattern ("earlier votes", contract line 61, R83); harness-produced artifacts (claude-votes.md, validator-vote.md, votes/<id>-claude-<n>.md) all covered; reviews/ default-deny. Readings: (a) closed list of harness artifact names (current); (b) pattern vote*/voter*/votes*/*-vote(s)/votes.<ext>. (b) conflicts with a current test: tests/test_role_worktrees_round1.py:348-352 expects reviews/neutral/vote-analysis-neutral.md to stay available; false positives; needs a glob decision and regression test.

Vote line: `{"candidate":"C7","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}`

## C8 claude-1 — NOT REAL, MINOR, own_repro=false
Static read at 688fe75. Code facts accurate (result.json carries lock_probe only on launch failure/normal/signal return; refusals after child start keep receipt on exception, error.receipt consumed by acceptance.py:71 into acceptance evidence). Doc sentence docs/development.md:333 does not say where; next sentence says "Acceptance keeps these receipts in its evidence, including launch/refusal outcomes", matching implementation. Constraint 30/R130 require retention only in acceptance evidence; nothing requires standalone run to persist a receipt on refusal. AGENTS.md line likewise scoped to acceptance. Loose phrasing only.

Vote line: `{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":false}`

## C8 claude-2 — REAL, MINOR, own_repro=false
docs/development.md:333 "Each managed execution retains lock_probe" and tools/role_worktrees/AGENTS.md:15 are unqualified; execution.py run() writes lock_probe to runs/<run_id>/result.json only on launch-failure and normal child/signal return; database_lease_lost and post-run drift refusals write no result.json, receipt only on exception (error.receipt); cli.py:53-56 drops it; only accept() keeps it. Next doc sentence about acceptance is accurate; R130/constraint 30 require retention only in acceptance evidence. Counter-reading: "retains" could mean exception-or-evidence -> NOT REAL. Read code, did not execute.

Vote line: `{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":false}`

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":false}
```
