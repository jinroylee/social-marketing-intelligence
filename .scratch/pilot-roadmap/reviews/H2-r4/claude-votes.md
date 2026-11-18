# H2 round 4 — Claude blind votes

Review head `a37308c` (repo HEAD at vote time `a5feafd`; product code unchanged since `f45de31`). Two fresh voter subagents per candidate (claude-1, claude-2), briefed with `harness/templates/voter.md`, the candidate text only from `candidates.md`, the inputs, and no other vote or hunter file. Each tried to reproduce independently; all 12 votes report their own reproduction.

Summary: C1 REAL/REAL (MINOR); C2 REAL/REAL (MINOR); C3 PRODUCT DECISION (claude-1) / REAL (claude-2), MINOR — the two votes split; C4 REAL/REAL (MINOR); C5 REAL/REAL (MINOR); C6 REAL/REAL (MINOR). No voter proposed BLOCKER or MAJOR.

### C1 — claude-1 — REAL / MINOR (own_repro=true)
Reproduced with a direct `credential_token` probe (code unchanged since a37308c at the working head):
```
'password=x' True
'e-password=x' True
'日本password=x' False
'épassword=x' False
'Xpassword=x' True
'--한password=x' False
'PGPASSWORD=x' True
'éPGPASSWORD=x' False
```
`model.py:113-115` lookbehind `(?<![\w\[\]-])` uses Unicode `\w`; the identifier group is ASCII-only, so a non-ASCII letter/digit glued to `…password=` hides the assignment, which `d5db56d` refused. Contract R101/G14, AC13; H2-R2-C1 (screen must not narrow); H2-R3-C3 asked only about bracketed pytest ids. All three callers affected (argv, `absolute()`, metadata). The end-to-end exit code was not re-run; direct probe suffices. MINOR: contrived input, finite heuristic. Suggested direction: keep the bracket/hyphen guards with an ASCII-only lookbehind class.

### C1 — claude-2 — REAL / MINOR (own_repro=true)
Reproduced at a37308c in a temporary detached worktree (removed), `python3 -I` against `credential_token`:
```
'password=x' True
'e-password=x' True
'日本password=x' False
'épassword=x' False
'Xpassword=x' True
'x,한password=x' False
'tests/t.py::t[日本-password=x]' False
'tests/t.py::t[a-password=x]' False
```
Cause: `model.py:113-115` lookbehind `(?<![\w\[\]-])` is Unicode-aware while the identifier group is ASCII-only, so a non-ASCII letter glued to `password=` blocks the match; the screen now varies by script. Contract R101/G14, AC13; shared by `execution.py:44`, `absolute()` `model.py:126`, metadata `model.py:240`. H2-R2-C1 already held non-leading `password=` must not be accepted; H2-R3-C3 asked only about bracketed pytest ids. MINOR: needs an unusual glued input; credential values come from the environment, not state.

### C2 — claude-1 — REAL / MINOR (own_repro=true)
Own probes, a temporary detached worktree per commit (removed); each commits one tracked symlink to a synthetic writer repo and calls `layout.create('implementor', sha)`:
```
d5db56d:  eacces create ok | long300 create ok | eloop create ok | ok create ok
a37308c:  eacces REFUSED 1 unavailable | long300 REFUSED 1 unsupported_path | eloop REFUSED 1 unavailable | ok create ok
```
(eacces: link -> `<tmp>/blocked/inner/x`, `blocked` chmod 000; long300: 'x'*300; eloop: `<host self-loop symlink>/x`; ok: `/synthetic/public/outside`.)
Cause: `holdout_target` / `case_aliases` `samefile` in `projection.py` catch only FileNotFoundError and NotADirectoryError around `stat()` of the target's ancestors, so EACCES/ELOOP/ENAMETOOLONG escape. Regression from the H2-R3-C1 fix; docs (r3 text: "Public and unrelated outside writer links retain their existing behavior") and test `test_C3_writer_public_links_and_status_validation` say unrelated links must not refuse; R132 does not cover a committed link's target string. Decided H2-R3-C1 accepted only alias-aware refusal of links into the holdout, so this is new evidence. Not reproduced by me: the NUL-blob ValueError and the status/refresh paths (same `project()` call). MINOR: unusual committed target; fails closed, no leak.

### C2 — claude-2 — REAL / MINOR (own_repro=true)
Reproduced at a37308c in a temporary detached worktree (removed). Probe called `writer_holdout_links` wrapped in `path_boundary` (as `project()` does), synthetic tree with one tracked 120000 link, holdout pointing at a nonexistent dir:
```
eacces  -> Refused 1 unavailable      (link -> <tmp>/blocked/inner/x, blocked chmod 000)
long300 -> Refused 1 unsupported_path (link -> 'x'*300, with root/src/tree existing)
long200 -> ok
eloop   -> Refused 1 unavailable      (link -> <host self-loop symlink>/x)
okay    -> ok                         (link -> okay)
unwrapped call, NUL target: ValueError stat: embedded null character in path
```
Cause: `holdout_target` (`projection.py:87-100`) and `case_aliases` catch only FileNotFoundError/NotADirectoryError around `stat()`/`samefile()`; other OSErrors escape to `path_boundary` → exit 1, so writer create/refresh/status refuse. NUL in the link blob raises ValueError, which `path_boundary` (OSError only) does not catch. `d5db56d` was purely lexical and accepted these. `tools/role_worktrees/AGENTS.md:25`: "Public and unrelated outside writer links retain their existing behavior"; R132 reserves `unsupported_path` for layout/holdout/roles/external-input/persisted paths, not a link target string. MINOR: real repo's tracked symlinks are relative in-tree; outcome is a safe refusal. Not run end-to-end (`layout.create`/CLI); the NUL case is shown unwrapped only.

### C3 — claude-1 — PRODUCT DECISION / MINOR if ruled real (own_repro=true)
Reproduced at a37308c (temporary detached worktree, removed); `cli.main`, layout directory exists but no `layout.json`:
```
run --layout NL --role review --                      -> {"origin":"tool","status":"unavailable","code":1} exit=1
run --layout NL --role review -- cmd password=x       -> {"origin":"tool","status":"unavailable","code":1} exit=1
create --layout NL --role review                      -> {"origin":"tool","status":"unavailable","code":1} exit=1 (no --sha)
create --layout NL --role review --sha HEAD           -> unavailable exit=1
refresh --layout NL --role review --sha abc           -> unavailable exit=1
create ... --sha --x                                  -> "H2: invalid input" exit=2 (argparse, before load)
run ... --run-id 'bad id' -- x                        -> invalid_input exit=2 (checked before load)
run ... --sha abc -- x                                -> invalid_input exit=2 (checked before load)
status --layout NL --role review                      -> {"present": false, ...} exit=0 (deliberate)
```
The observation is accurate: `cli.py` validates some arguments before `Config.load` and others (empty command, credential-looking token, missing `--sha`) only after it. Why not REAL: no requirement text sets precedence between an argument error and a layout-unavailable error. Q9 ("Empty argv: exit 2"), Q18 ("Missing SHA is exit 2"), R100, R101, R13, AC15 describe argument rules without saying what happens when the layout is also unavailable; docs say only "Input refusals exit 2; operational refusals exit 1". "Invalid input must not depend on layout state" is an inference.
Two readings: (a) argument syntax validated first regardless of layout state (consistent with the early `--run-id`/`--sha`-on-wrong-operation/stray-`--` checks; favoured by the unconditional wording of Q9/Q18); (b) layout/environment availability reported first (operational-first; fits `status` returning `present:false` for a missing layout). Why not NOT REAL: the in-CLI ordering is inconsistent; no mutation either way; every case exits 2 once a valid layout exists.

### C3 — claude-2 — REAL / MINOR (own_repro=true)
Own reproduction at a37308c (temporary detached worktree, removed); `tools.role_worktrees.cli.main`, layout directory exists but no `layout.json`:
```
run --layout <nolayout> --role review --                        -> {"origin":"tool","status":"unavailable","code":1}  exit=1
run --layout <nolayout> --role review -- cmd password=x         -> {"origin":"tool","status":"unavailable","code":1}  exit=1
create --layout <nolayout> --role review            (no --sha)  -> {"origin":"tool","status":"unavailable","code":1}  exit=1
create --layout <nolayout> --role review --sha HEAD             -> {"origin":"tool","status":"unavailable","code":1}  exit=1
refresh ... --sha --x                                           -> "H2: invalid input"  exit=2  (argparse, before load)
run ... --run-id 'bad id' -- x                                  -> invalid_input  exit=2  (checked before load)
run ... --sha abc -- x                                          -> invalid_input  exit=2  (checked before load)
```
Cause: `cli.py` runs `Config.load(location)` before the empty-command check, the credential-token screen and the `--sha` revision check (in `execution.run` and `Layout.create`/`refresh`), so some invalid input is checked before load and some after. Contract AC1 ("Unknown arguments/invalid input exit 2; an operational refusal exits 1"), Q18 ("Missing SHA is exit 2"), Q9 ("Empty argv: exit 2"), R100/R101 give exit 2 without depending on layout state. Limits: cited rows pass under a valid layout; contract states no precedence rule between the two refusal kinds, so the claim rests on the unconditional wording of AC1/Q9/Q18; no state written either way; the in-CLI ordering inconsistency is real.

### C4 — claude-1 — REAL / MINOR (own_repro=true)
Own probe at a37308c in a temporary detached worktree (removed); synthetic fixture. `<base>/hl` is a host symlink to `<base>/sub/deep`; holdout `<base>/reserved-holdout` (created empty, never read); tracked writer link text `<base>/hl/../../reserved-holdout`; `layout.create('implementor', sha)`:
```
RAW .../hostbase/hl/../../reserved-holdout resolves .../hostbase/reserved-holdout
ACCEPTED dotdot-after-hostlink
PUBLISHED .../hostbase/reserved-holdout     (realpath of the published tracked link == configured holdout)
```
Expected `Refused(1,'excluded_revision')` (AC8 / constraint 17 / accepted H2-R3-C1). Cause: `projection.py:121-131` collapses `..` via `prefix=prefix.parent`, so the host symlink is never resolved. Control: a plain host-symlink link straight to the holdout → `REFUSED plain-hostlink 1 excluded_revision`; a mirrored variant where lexical collapse and kernel disagree the other way gets `excluded_revision` by lexical coincidence. Reached via create; refresh/status not probed (same function). MINOR: needs a host symlink on the layout side plus a crafted tracked link; no holdout content read.

### C4 — claude-2 — REAL / MINOR (own_repro=true)
Own probe at a37308c in a temporary detached worktree (removed); synthetic tmp dir, holdout created empty and never read. Calls `projection.writer_holdout_links` with a tracked mode-120000 link whose text is absolute `<b>/hl/../../reserved-holdout`; `<b>/hl` is a host symlink to `<b>/sub/deep`; configured holdout is `<b>/reserved-holdout`.
```
kernel: /private/var/folders/.../tmpgnxqlwme/reserved-holdout   holdout /private/var/folders/.../tmpgnxqlwme/reserved-holdout
ACCEPTED (no refusal)
control2 REFUSED ('excluded_revision',)
```
The kernel resolves the link text to exactly the holdout, yet the check accepts it; expected `Refused(1,'excluded_revision')` (AC8, constraint 17, accepted H2-R3-C1: not lexical). Cause: `projection.py:121-131` collapses `..` with `prefix=prefix.parent` after a non-tracked host symlink component. Control `<b>/hl/../reserved-holdout` (kernel: `<b>/sub/reserved-holdout`, not the holdout) is refused: the lexical walk over-refuses one form and under-refuses the other. create/refresh/status share the function. MINOR: needs a host symlink in the layout path; round-3 fix leaves this variant open.

### C5 — claude-1 — REAL / MINOR (own_repro=true)
Reproduced at a37308c in a temporary detached worktree (removed). Test with repo `fixture`: create `review` at A, `layout.refresh('review', B)`, with a wrapper around `runtime.prepare` that records the `sources/review` mode and calls `layout.status('review')` while `_prepare` is in flight:
```
SEEN [('parent_mode', '0o755'), ('refused', 1, 'drift')]
AFTER True      (status ready at B after the refresh)
```
Cause: `layout.py` `_prepare` does `parent.chmod(0o755)` and keeps it through `materialize` and `runtime.prepare` (uv sync, npm ci); `permissions.verify` gained a loop over `source.parent`, `sources/<role>`, `sources` and the layout root (`permissions.py` ~113-115); `status` calls `validate` without admission. At d5db56d the check covered only `source.parent`, which stays sealed, so status returned ok. Contract Q5/R96 (drift = actual source/index/profile/permission drift of the ready record after an ordinary Git operation), N6 (A stays ready until B is published), docs/development.md ~line 312 (drift → restore or retire/recreate). Not BLOCKER/MAJOR: transient, no mutation, refresh result correct, `run` gets `busy`. Counterpoint: A's `sources/<role>` really is writable in the window (R3-C5 concern); voter counts the window as lifecycle-owned, not a product decision. Fix directions: status refuses `busy` under admission, or `validate` ignores a lifecycle-owned unsealed parent.

### C5 — claude-2 — REAL / MINOR (own_repro=true)
Probe `tests/test_probe_c5.py::test_probe` (scratch), run against `git archive` extracts of each head. Creates `review` at A, commits B; a controlled runtime whose `prepare()` calls `layout.status('review')`, then `layout.refresh('review', B)`:
```
d5db56d: STATUS_DURING_REFRESH [('ok', True)]
a37308c: STATUS_DURING_REFRESH [('refused', 1, 'drift')]   then AFTER_SHA_IS_B True
```
Cause at a37308c: `layout.py` `_prepare` does `parent.chmod(0o755)` on `sources/<role>`; the reseal `parent.chmod(0o555)` comes only after `materialize` and `runtime.prepare` (uv sync, npm ci). `permissions.py:113-115` now requires `source.parent`, `sources/<role>`, `sources` and the layout root to have no write bits, so the check raises `Refused(1,'drift')`. `status` does not take `admission`, so it runs while the refresh holds the lock; a second `manage_role_worktrees status` process during a multi-minute refresh gets exit 1 `drift` for a ready A.
Defect: Q5/R96 define drift as actual source/index/profile/permission drift of the ready record; the record is still A until `write_json`. N6/R134: status/run of A validate A. Q5 says drift prompts restore or retire/recreate, so false drift can prompt the wrong recovery. `run` is unaffected (`busy`). MINOR: needs a concurrent `status`, nothing corrupted, clears when the refresh ends; round-3 regression. A `busy` verdict would fit; `drift` does not.

### C6 — claude-1 — REAL / MINOR (own_repro=true)
Own reproduction at a37308c. In `execution.py` `run()`, the `output.mkdir(parents=True)` failure branch ends in `raise path_refusal(error) from None`, outside the later `try/except (Refused,OSError)` that sets `error.receipt=getattr(handle,'lock_probe',None)`. The pool handle is already entered (`database.lease` sets `process.lock_probe=receipt` before yielding), so the observed receipt is dropped. `acceptance.py:72` records `'lock_probe':error.receipt`, so the role's `lock_probe` becomes None, contradicting docs/AGENTS.md ("retains observed refusal receipts even for nonzero outcomes"), contract R130 and constraint 30.
Probe (scratchpad `c6/test_c6probe.py`, run through `dbtest_lock.sh`): repo `fixture`, review role created, fake pool handle with `lock_probe=controlled_receipt(config,role,run_id)`, `Path.mkdir` of the run output patched to raise OSError:
```
RESULT 13 1 unavailable receipt_present= False      (EACCES)
RESULT 63 1 unsupported_path receipt_present= False (ENAMETOOLONG)
2 passed
```
Reachable with an unwritable `outputs/<role>/<gen>/runs` parent or any host mkdir errno. MINOR: outcome is already nonzero and acceptance incomplete; only the observed lock-probe evidence is lost; the loss predates round 3.

### C6 — claude-2 — REAL / MINOR (own_repro=true)
Own reproduction at a37308c in a temporary detached worktree (removed). `execution.py` `run()`: the `output.mkdir(parents=True)` failure branch does `raise path_refusal(error) from None` with no receipt; only the later `except (Refused,OSError)` (~`:111-113`) sets `error.receipt = getattr(handle,'lock_probe',None)`. The `lock_probe` already published by `database.lease` is dropped; `acceptance.py:72` records `'lock_probe':error.receipt`, so acceptance records `lock_probe: None`.
Probe: stub pool handle with `lock_probe={'marker':'R'}`, `Path.mkdir` of the run output raising OSError, then `execution.run(...)`:
```
RESULT 13 unavailable receipt_present= False        (EACCES)
RESULT 63 unsupported_path receipt_present= False   (ENAMETOOLONG)
```
Conflicts with docs/development.md and tools/role_worktrees/AGENTS.md ("retains observed refusal receipts even for nonzero outcomes") and contract R130. Round 3 classified this failure but did not attach the receipt; H2-R1-C12 / H2-R2-C8 cover other paths. Reachable on any run-output mkdir OSError after the lease is held. MINOR: evidence completeness only; acceptance already incomplete on nonzero outcome.

## Votes (jsonl)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
