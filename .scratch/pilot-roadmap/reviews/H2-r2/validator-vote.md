# H2 round 2 — independent validator vote

Review head: `688fe751f2f49de4fe8ab0b4a47d71a4afc09fc9`.
Execution checkout HEAD: `bb24008be3e623160b32c9d256a577df0d7b33e7`; `git diff --quiet 688fe75 HEAD -- . ':!.scratch'` exited 0. Thus all inspected/executed product bytes match the review head. No other votes or hunter files were opened.

Outcome: **5 REAL (1 MAJOR, 4 MINOR), 1 NOT REAL, 2 PRODUCT DECISION**. Every candidate's claimed behavior was independently exercised. No full suite was run: the supplied valid check record stopped at the expected protected-file guard, and the ticket explicitly directs focused probes only. All probes used temporary synthetic repositories, Prepared runtime and controlled database helper ports; no real PostgreSQL connection, external operational layout, holdout directory or trust-store write occurred. Existing test files were imported as fixture support, without loading conftest or running pytest.

## Reproduction setup

Commands ran with `.venv/bin/python -B -` from the repository root. Common setup below makes the candidate snippets independently repeatable; use a fresh `with case() as f:` for each. Fixture finalization restores temporary permissions; TemporaryDirectory deletes all synthetic worktrees with their owning repository. Resolving the temporary base avoids macOS's `/var` symlink input refusal.

```python
import sys, tempfile, json
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
sys.path.insert(0, str(Path.cwd() / 'tests'))
import test_role_worktrees as t
from tools.role_worktrees import execution as e, projection as p, cli
from tools.role_worktrees.model import credential_token, absolute, Refused, git
@contextmanager
def case():
    with tempfile.TemporaryDirectory(prefix='h2-validator-') as d:
        gen = t.fixture.__wrapped__(Path(d).resolve()); f = next(gen)
        try: yield f
        finally:
            try: next(gen)
            except StopIteration: pass
def refusal(fn):
    try: fn(); return 'accepted'
    except Refused as x: return (x.code, x.kind)
```

## C1 — REAL / MAJOR / own_repro=true

`tools/role_worktrees/model.py:85–92`; callers `execution.py:43–44`, `model.py:99–110,210`.
AC13 and R101 require credential-looking extra argv to refuse before launch. The widened screen regresses the formerly recognized non-leading keyword-DSN assignment. Only the main keyword-DSN claim is needed for this vote; additional driver aliases are not assumed contractually required.

Evidence: in `with case() as f`, set `layout=f.load()`; for each literal below print `credential_token(arg), refusal(lambda:e.run(layout,'review',[arg],'probe'))`:
```text
'password=SYNTHETIC'                              True  (2, 'invalid_input')
'host=localhost user=u password=SYNTHETIC'         False (1, 'absent')
'a=1&password=SYNTHETIC'                           False (1, 'absent')
'--dsn=password=SYNTHETIC'                        False (1, 'absent')
'tests/test_x.py::test[password=1]'                False (1, 'absent')
```
The absent-role result proves those tokens passed the actual run screen, with no real launch needed. Diff against 908266c confirms the previous anywhere-keyword password check was replaced.

**CORRECTION INSTRUCTION:** Reach exit 2, sanitized output and no admission/child for supported keyword-DSN/password assignments wherever they occur at credential boundaries. First commit `test_password_assignments_after_other_fields_refuse_before_launch`: inputs include whitespace/tab-separated keyword fields, `password = SYNTHETIC`, query/semicolon separators, nested `--dsn=`/`--conninfo=` and existing supported URI/option spellings; expect refusal before layout/database/launch mutation. Run equivalent controls through argv, absolute-path and required/optional-input callers. Preserve ordinary pytest node IDs containing `[password=1]` and benign paths. Keep recognition finite; do not scan files or arbitrary secret contents or invent new accepted DSN drivers.

## C2 — REAL / MINOR / own_repro=true

`tools/role_worktrees/execution.py:89–98`.
This votes only on incomplete correction of decided H2-R1-C21, whose accepted claim explicitly includes missing run child/signal `status`; it does not reopen that decision. Q9/R100 also require explicit signal status and origin distinction. Adding schema_version and retaining origin did not add the accepted missing field.

Evidence: create a review fixture, supply synthetic local role DSNs through `inherited`, and use a contextmanager pool yielding `SimpleNamespace(pid=999998,poll=lambda:None,lock_probe={'sentinel':'receipt'})`. Run real Python children exiting 0/1/2/255 and a child killing itself with SIGTERM; print selected result fields and membership of `status`:
```text
{'origin': 'child', 'code': 0, 'signal': None} status-present= False
{'origin': 'child', 'code': 1, 'signal': None} status-present= False
{'origin': 'child', 'code': 2, 'signal': None} status-present= False
{'origin': 'child', 'code': 255, 'signal': None} status-present= False
{'origin': 'signal', 'code': 143, 'signal': 15} status-present= False
```

**CORRECTION INSTRUCTION:** Complete the already accepted response contract with explicit fixed child/signal statuses in both returned and persisted results. First commit `test_child_and_signal_results_include_status`: controlled children exit 0/1/2/255 or SIGTERM; expect schema 1, correct origin/status, unchanged child codes and signal 143/15, and identical persisted fields. Add launch-failure/tool-refusal controls with overlapping numeric codes. Scope to response construction and interface documentation; preserve existing origin fields, lease ownership and numeric propagation. Do not redesign the accepted interface through this correction.

## C3 — REAL / MINOR / own_repro=true

`tools/role_worktrees/projection.py:75–80`.
AC8 explicitly says no managed tree contains a link to the configured external holdout directory; that includes the writer. The historical-prefix-only writer branch admits one. Rare synthetic revision; no actual holdout data existed or was accessed.

Evidence: in a fresh fixture, `(f.repo.path/'holdout-link').symlink_to(f.value['holdout'])`; commit; move the free synthetic integration branch to that SHA; `r=f.load().create('implementor',sha)`:
```text
writer_created= True link_matches_reserved= True holdout_exists= False
```
The published link's target equalled the reserved absolute path. The writer was then removed normally. Relative targets/chains were not independently exercised.

**CORRECTION INSTRUCTION:** Refuse writer create/refresh before publication when tracked symlinks resolve to the configured holdout domain, without reading/creating it. First commit `test_writer_holdout_links_refuse_before_checkout`: absolute and relative links to the reserved root or descendants, plus link chains; expect operational refusal, no new registration/state and unchanged old ready writer on refresh. Include safe public writer links and historical-root controls. Scope to Git metadata projection and all writer admission/validation callers; preserve writer secret-file compatibility and full checkout/H1 behavior. Never traverse actual holdout contents.

## C4 — PRODUCT DECISION / MINOR if accepted / own_repro=true

`tools/role_worktrees/layout.py:89–92,169–173`.
The side effect is real, but R128 and constraint 28 deliberately name **run and remove**, not refresh. R63–64 address removal, and AC14 does not explicitly forbid all initialization on every operational refusal. A categorical correctness vote would extend the decided scope.

Evidence: snapshot every entry/mode under a fresh fixture layout, then call `f.load().refresh('review',f.sha())`:
```text
refresh= (1, 'absent')
root_mode= 0o755 0o555
created= ['environments', 'environments/implementor', 'environments/review', 'environments/validator', 'leases', 'leases/review.lock', 'outputs', 'outputs/implementor', 'outputs/review', 'outputs/validator', 'sources', 'sources/implementor', 'sources/review', 'sources/validator', 'state']
```
Two readings: (A) absent-role refusals should be mutation-free consistently across lifecycle commands; (B) only R128's run/remove carry that guarantee, and refresh may initialize tool-owned layout structure before refusing. Product owner must select the boundary.

**CORRECTION INSTRUCTION (if A accepted):** First commit `test_absent_refresh_preserves_layout_entries_and_modes`, parameterized for all roles and initialized/uninitialized roots: valid full SHA + absent role yields exit 1 absent, identical entry/mode/byte snapshot, no lock/state/output creation. Move only the absent-role check ahead of mutating admission, retaining the locked recheck for races. Preserve create initialization and active/stale lease refusal. Update the contract to explicitly include refresh; if B is chosen, retain behavior and document its initialization effect.

## C5 — REAL / MINOR / own_repro=true

`tools/role_worktrees/projection.py:102,155–156`; `layout.py:156–164`.
The invalid-document diagnostic alone is weaker than claimed: R126 specifically describes missing/excluded local targets and does not explicitly define an invalid-UTF-8 document class. The reachable failed-preparation cleanup defect independently supports REAL under AC14/G1/R66. On this macOS host, a native non-UTF-8 checkout fails before signature; cleanup still leaves an unowned Git registration. No injected exception was needed.

Evidence, two independent fresh fixtures:
```text
# docs/bad.md bytes b'caf\xe9 [x](b.md)\n'; commit and project/create
project_exception= UnicodeDecodeError
CLI stderr: {"origin":"tool","status":"unavailable","code":1}
cli_code= 1
# hash public blob; git mktree -z entry b'100644 blob '+oid+b'\tcaf\xe9.txt\0'; commit-tree
# required review inputs=[]; project then signature; then actual Layout.create
project_paths= ['caf\udce9.txt']
signature_exception= UnicodeEncodeError
create_exception= Refused kind= unavailable
extra_registered_worktrees= 1 state_exists= False
```
The registration count was derived from synthetic `git worktree list --porcelain` before temporary repository deletion. The actual lifecycle orphan is reproduced; a signature-stage orphan on a filesystem accepting those bytes remains platform-dependent.

**CORRECTION INSTRUCTION:** Refuse unsupported Git/document encodings deterministically before materialization, or support the bytes consistently; failed preparation must not silently leave an unowned registered tree. First commit `test_non_utf8_git_path_refuses_without_orphan`: construct the raw Git tree entry above, call real create, assert fixed refusal and registration/state unchanged; test refresh preserving prior ready generation. Add `test_non_utf8_document_refuses_cleanly` and supported Unicode filename/doc controls, covering project/signature/validate and both reader roles. Handle cleanup after partial checkout as well as signature failure. Do not globally decode arbitrary blobs, read excluded files, weaken safe-link checks, or change the JSON metadata error contract. Source-document diagnostics for unsupported document encoding should be explicitly specified if required.

## C6 — NOT REAL / severity N/A / own_repro=true

`tools/role_worktrees/model.py:108–110`.
Contract **R10 explicitly says**: “Long validly spelled path exits 1 if unsupported; traversal/symlink escape exits 2”. The candidate's claim that no row states a long-path exit is false. This specific row resolves the generic AC15/R24 wording.

Evidence: in a fresh fixture, `absolute(str(f.root/('x'*4097)))`, then CLI status with the same layout argument:
```text
long_path= (1, 'invalid_input')
CLI stderr: {"origin": "tool", "status": "invalid_input", "code": 1}
cli_code= 1
```
Exit 1 on ENAMETOOLONG is the stipulated behavior. The fixed class name does not override R10's explicit numeric requirement.

**CORRECTION INSTRUCTION (only if product changes R10):** First revise the binding R10 expectation, then commit `test_unsupported_long_paths_follow_revised_exit_contract` across layout/holdout/roles-file/external/state-path and acceptance callers, expecting the newly agreed code without mutation or input echo. Until then add a preservation control expecting exit 1 for ENAMETOOLONG and exit 2 for traversal/symlink escape; no exit-code correction is warranted. Scope any accepted change to path-error classification/docs/tests, preserving sanitized diagnostics.

## C7 — PRODUCT DECISION / MINOR if accepted / own_repro=true

`tools/role_worktrees/projection.py:20,39`.
The widened exclusion still admits the proposed alternative names. G2/R83 forbid earlier votes, but constraint 16 requires fixed normalized name/path rules and says not to infer arbitrary private-file categories. The decided C20 summary supplies no complete future filename grammar. Real existing vote forms are covered; the new claim depends on how future artifacts are designated, not a reopened vote on the accepted original defect.

Evidence: commit synthetic earlier-vote sentinels under `.scratch/pilot-roadmap/reviews/probe/`, select each as the sole required review input, then call Config.load/project:
```text
vote-hunter.md visible= True
voter-1.md visible= True
votes-L1.md visible= True
validator-votes.md visible= True
claude-vote.md visible= True
votes.json visible= True
Votes/a.md 2 excluded_selection
Claude-Votes.md 2 excluded_selection
```
Two readings: (A) recognizable vote-shaped names must be rejected even when explicitly selected; (B) coordinator uses the fixed known vote names/directory, while other exact names can be selected as neutral inputs. There is no authorization to infer arbitrary file privacy from content.

**CORRECTION INSTRUCTION (if A accepted):** Define the finite filename grammar/metadata authority first. Commit `test_vote_artifact_grammar_overrides_explicit_selection`, covering all approved prefixes/suffixes/extensions, directory descendants, NFC/casefold variants, both reader roles and required/optional selection; expect exit 2 before materialization. Include neutral handoffs/candidates and near-name controls that remain selectable. Centralize the approved matcher for config/projection/document-link/symlink paths; never inspect vote contents, broadly expose review directories or invent a general privacy scanner. If B is chosen, document the permitted naming/dispatch contract and retain covered known-name regression tests.

## C8 — REAL / MINOR / own_repro=true

`docs/development.md:333`; `tools/role_worktrees/AGENTS.md:19`; `execution.py:82,86,88–100`.
“Each managed execution retains lock_probe” overstates persistent evidence. R130/constraint 30 only require acceptance retention, which acceptance.py:71 does supply; this vote is documentation drift, not a claim that acceptance loses receipts.

Evidence: create a review fixture with synthetic inherited local role DSNs; a controlled pool yields `SimpleNamespace(pid=999998,poll=lambda:1,lock_probe={'sentinel':'receipt'})`; controlled launch returns `SimpleNamespace(pid=999997,poll=lambda:None)`. Call real `execution.run(...,'lost',pool=lost_pool,launch=child)`:
```text
refused= 1 database_lease_lost receipt= {'sentinel': 'receipt'}
output_files= ['stdout.log'] active_lease= True
```
There is no result.json; direct CLI refusal also omits the receipt. This is expected sticky ownership recovery, but contradicts the unconditional persistence sentence. AGENTS wording is broader/less explicit and should be aligned when the documentation is corrected.

**CORRECTION INSTRUCTION:** Prefer accurately describing direct-run versus acceptance retention, preserving R130. First commit `test_direct_run_refusal_and_acceptance_receipt_contract`: lost helper and post-run drift retain the receipt on Refused, retain recovery ownership, and acceptance persists that observed attempt receipt even on nonzero outcome; direct-run docs must not promise a result.json on these paths. Cover normal/signal/launch-failure persistent receipts as controls. Scope to accurate docs/module guidance and meaningful behavioral controls; do not loosen matching/success requirements or clear sticky leases merely to write evidence. If universal direct-run persistence is separately selected, specify its artifact/status first and test every refusal path before implementing it; obtain exact human approval for changed protected module instructions.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
