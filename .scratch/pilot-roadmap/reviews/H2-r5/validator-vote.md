# H2 round 5 — independent validator vote

Review head: `be6db2c2d6d599764ac934ad37f779d70df608b9`; baseline: `b662c7a`; correction range: `a37308c..be6db2c`. Execution checkout HEAD was `9ef43bb9e71df6e416f5fb355670331534b34dc8`; `git diff --exit-code be6db2c HEAD -- . ':!.scratch'` produced no output and exited 0. The reviewed product bytes therefore match the requested head.

Outcome: **4 REAL (all MINOR), 2 NOT REAL, 0 PRODUCT DECISION**. Each candidate was independently exercised. Related decided findings were not re-judged; only the new claims below were considered. NOT REAL severities are N/A, rather than accepted defects.

Read the supplied spec, contract through R136, constraints 1–36, handoff, candidates, REVIEW.md, voter brief, validator lessons and decided list. No other votes/hunts or isolated input paths were opened. The supplied check record is valid, exit 1, source unchanged, Python/Node not_run, matching the handoff's expected protected-approval stop. No full suite was run. Pending activation/provisioning/approval/paired acceptance is not a finding.

Focused existing verification: `uv run --locked pytest -q` with these exact nodes in `tests/test_role_worktrees_round4.py`: `test_C1_bracket_and_word_controls`, `test_invalid_operation_arguments_precede_layout_load`, `test_C3_resource_checks_after_valid_syntax`, `test_C5_status_holds_a_coherent_readiness_lock`, `test_C5_status_preserves_absence_and_stale_ownership`, `test_C5_status_during_stable_managed_run`. Literal result: `47 passed in 9.60s`. All fixtures/connections were controlled; no real database was contacted. Temporary repositories were removed; reserved synthetic holdout paths remained absent. Product source/tests/docs were not changed.

## C1 — REAL / MINOR / own_repro=true

Location: `tools/role_worktrees/model.py:114-115`, consumed by `cli.py:40`, `execution.py:60`, `absolute()` and Config input-path validation. Class: hostile-input / doc-drift.

Expected: docs/development.md:326 promises supported credential forms outside literal bracketed spans remain screened; R101/G14 and constraint 35 require fixed input refusal before layout access. Actual: unmatched brackets and leftover closing brackets suppress the assignment match. This is a finite detector/doc boundary defect; the probe does not claim actual secret exposure.

Independent evidence, using `uv run --locked python` importing `credential_token`, `absolute` and `cli.main` (all values synthetic):

```text
SCREEN 'password=x' True
SCREEN 'x]password=x' False
SCREEN '[password=x' False
SCREEN 'a]--password=x' False
SCREEN 'x]PGPASSWORD=y' False
SCREEN '[[x]password=x]' False
SCREEN 'tests/t.py::t[a]]password=x' False
RUN_CODE 'password=x' 2
RUN_CODE ']password=x' 1
RUN_CODE '[password=x' 1
PATH 'password=x' 2 invalid_input
PATH ']password=x' accepted
```

RUN_CODE calls were `cli.main(['run','--layout','/nonexistent/h2-validator-probe','--role','review','--','cmd',token])`; the last two emitted `{"origin": "tool", "status": "unavailable", "code": 1}` instead of the control's `invalid_input`/2. PATH calls were `absolute('/nonexistent/'+token)`. Every observed instance shares the one detector; no second independent implementation was found.

**CORRECTION INSTRUCTION, if accepted:** Commit `test_unbalanced_brackets_do_not_hide_password_assignments` first. Parameterize unmatched `[`, stray `]`, residue after a closed span, nested residue and ASCII/CJK/NFC/NFD attachment, with password/PGPASSWORD and zero/one/two hyphens. Expect detector true and cli.run/execution.run/absolute/required+optional input consumers to reject with fixed exit 2, no value echo, layout access, child or mutation. Controls: balanced simple and nested literal pytest/name spans remain safe; `--no-password`, ordinary filenames and existing URI/driver spellings retain their decisions. Correct the common boundary/span recognition only; retain the finite credential policy, URI handling and no content scanning. Coordinate with C2 so fixing one does not recreate the other.

## C2 — REAL / MINOR / own_repro=true

Location: `tools/role_worktrees/model.py:114`; same consumers as C1. Class: text-unicode / doc-drift.

Expected: docs/development.md:326's literal bracketed ID/name-span promise includes a valid pytest parameter ID containing list/index notation. Actual: the single-pass substitution leaves an outer span's password assignment exposed to screening. This is new evidence about nesting, not a re-vote on the decided Unicode cases. No intent decision is needed to accept the documented valid node ID below.

Independent evidence:

```text
SCREEN 't.py::t[[1] password=2]' True
SCREEN 't.py::t[a[0] password=1]' True
SCREEN 't.py::t[x[1],password=2]' True
SCREEN 't.py::t[日[1]password=2]' True
SCREEN 't.py::t[password=1]' False
SCREEN 't.py::t[case password=1]' False
RUN_CODE 't.py::t[[1] password=2]' 2
RUN_CODE 't.py::t[password=1]' 1
```

The same detector/CLI command as C1 produced these results. A separate temporary `test_probe.py` declared `@pytest.mark.parametrize("value", [1], ids=["a[0] password=1"])`; running `python -m pytest --collect-only -q -o cache_dir=<temporary>/cache <temporary>/test_probe.py` printed:

```text
test_probe.py::test_value[a[0] password=1]
1 test collected in 0.00s
COLLECT_EXIT 0
```

**CORRECTION INSTRUCTION, if accepted:** Commit `test_nested_literal_node_ids_preserve_password_text` first. Inputs include all four reproduced nested IDs, multiple nesting depths, commas/spaces/hyphens/CJK and NFC/NFD names. Expect detector false, exact argv retention and no credential-driven exit 2 at CLI/direct execution/path/input consumers. Prove at least one ID is actually collected by pytest. Adjacent assignments outside the complete span and C1 unmatched/residual cases must still reject; preserve existing URI and option controls. Keep the correction in common span recognition and corresponding tests/docs; do not narrow the documented promise to innermost brackets merely to fit the implementation.

## C3 — REAL / MINOR / own_repro=true

Location: `tools/role_worktrees/acceptance.py:93-99` and `:53`, versus `cli.py:38-41`. Class: registry-drift / doc-drift.

Expected: constraint 35 broadly requires layout-independent syntax/required values before layout/filesystem/repository access; docs/development.md:326 also promises required SHA format first. Although R135 examples name create/refresh, neither the constraint nor the documentation excludes the documented acceptance entry point. Actual: acceptance loads the unavailable layout first for both SHA arguments.

Independent evidence (`sha='0123456789abcdef0123456789abcdef01234567'`):

```text
acceptance.main(['--layout','/nonexistent/h2-validator-probe','--base',sha,'--sha','HEAD']) -> 1
--sha with 39 lowercase hex characters -> 1
--sha with 40 lowercase hex characters plus 'Z' -> 1
--base HEAD --sha <valid 40-hex> -> 1
Each printed: {"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}
Valid 40-hex base and sha with that missing layout -> 1 (correct resource control)
```

**CORRECTION INSTRUCTION, if accepted:** Commit `test_acceptance_revision_syntax_precedes_layout_load` first, parameterizing both base/sha with malformed, 39/41 hex, uppercase/nonhex and option-looking values against missing/unreadable/ENAMETOOLONG layout. Expect exit 2 with fixed invalid-input classification, no rejected-value echo and zero Config/filesystem/Git/connection access. Keep missing required parser arguments sanitized. Valid syntactic values must reach existing resource checks; preserve unavailable commit/incorrect object distinctions. Apply the pure syntax ordering to both public CLIs without repository lookups during syntax validation; do not run/provision real acceptance or change approval rules.

## C4 — REAL / MINOR / own_repro=true

Location: `tools/role_worktrees/layout.py:115-123`, composed with `execution.py:106-125`. Class: composition-order / behaviour-change.

Expected: constraint 36 preserves ordinary stable managed status and stale recovery refusals. Actual: a status observer holding shared admission can open the live ownership inode, let the run cleanly unlink/unlock it, then classify that disconnected inode as stale. There is no point in this clean execution at which the role actually has stale ownership. This is the correction's completion boundary, distinct from the already decided refresh contention defect.

Independent reproduction: synthetic fixture plus actual execution.run/stable_source/status locking, controlled database helper/child, an event barrier in os.open after opening the active marker. The open hook released the child and awaited run completion before returning the descriptor. Literal output:

```text
MID_RUN_READY True
RUN_RESULT_CODE 0 OWNER_EXISTS False
STATUS_REFUSED 1 active_or_stale
FRESH_READY True
```

The executable reproduction is in the appendix. A stable mid-run control passed before the forced interleaving; the immediately subsequent fresh status also passed. The only open-then-lock/unlink ownership site is this status path; persistent admission lock files are not unlinked.

**CORRECTION INSTRUCTION, if accepted:** Commit `test_status_accepts_clean_run_completion_after_owner_open` first, using deterministic events (no timing sleeps) to finish execution.run after status opens its marker and before status tries its ownership lock. Expect clean child code 0, absent marker, normal validated ready status and unchanged source/state/permissions. Cover review and validator, disappearance before open, completion before lock, normal locked live owner and genuinely stale/unlocked/replaced marker controls. Reconcile opened-inode identity with the current marker while retaining shared admission; do not blindly accept an unlocked marker. Keep status read-only, nonblocking and independent across roles; preserve lifecycle busy and actual stale recovery refusals. Do not reclaim ownership or use PID/age heuristics.

## C5 — NOT REAL / severity N/A / own_repro=true

Location: `tools/role_worktrees/projection.py:120,124,129`. The CPU cost is independently reproducible, but the proposed requirement is not established.

Independent real lifecycle experiment: in a temporary repository, track `long-link -> '/'.join(['a']*n+['x'])`, point the free integration branch at that commit and call actual `Layout.create('implementor', sha)`. Check ready/SHA/exact readlink target, then remove the role. Five alternating repetitions per size, zero errors:

```text
PERF writer 200 successes 5 median 0.545 range (0.543, 0.605)
PERF writer 400 successes 5 median 1.634 range (1.598, 1.715)
```

Seconds time create only, including preparation/validation; fixture setup/removal is outside timing. The controlled Prepared runtime creates its environment directory; it does not install dependencies. Separate profiled 400-component create: 21,068,254 calls, 4.281 s; pathlib parent membership machinery (`_collections_abc.__contains__`, pathlib `__getitem__`) dominates. Profiled elapsed is not mixed into the unprofiled samples. This verifies real path work, not failed materialization, caching or a stubbed writer function.

REVIEW.md explicitly excludes speculative performance without a measurement against a **stated budget**. No supplied AC/constraint sets a time, operation-complexity or symlink-component budget. R10/constraint 32 concern actual host ENAMETOOLONG on otherwise-valid paths; constraint 32 expressly forbids guessed portable length limits. AC15's 65,536-byte bound concerns external JSON, not tracked symlink blob traversal. These measurements therefore do not establish the claimed required proportional-time behavior or wrong refusal. No severity is accepted. Large-input responsiveness can be proposed separately with an explicit product budget; this vote does not change the decided link compatibility rules.

**CORRECTION INSTRUCTION, only if accepted under an explicit added requirement:** First commit `test_writer_link_walk_respects_adopted_work_budget`, with budget/input size supplied by that decision, asserting unchanged target/refusal semantics and a deterministic traversal-operation bound (or separately scheduled stable performance check). Cover relative/absolute targets, deep inside/outside paths, tracked/host chains, `..`, aliases, cycles and metadata-error controls across create/refresh/status. Optimize local traversal only; preserve holdout rejection, unrelated-link compatibility, no content reads and the ban on guessed portable path limits. Do not impose a new rejection merely from these timings.

## C6 — NOT REAL / severity N/A / own_repro=true

Location: `tools/role_worktrees/projection.py:185`. New algorithmic-cost claim independently exercised; the decided R1 regex match-correctness question was not reopened.

Independent real reader lifecycle experiment: temporary tracked `docs/probe.md = '# t\n' + '](' * n`; actual `Layout.create('review',sha)`, asserting ready/SHA/exact document bytes before removal. Five alternating repetitions per size, zero errors:

```text
PERF reader 10000 successes 5 median 1.580 range (1.522, 1.603)
PERF reader 20000 successes 5 median 5.056 range (4.986, 5.286)
```

Seconds time create only (20,004/40,004 document bytes), with the same controlled dependency preparation. Separate profiled larger-input create: 5.002 s total, six regex findall calls consuming 4.575 s. Thus repeated production projection during publication/validation actually performs the regex work. No external DB, provider, holdout read, failed checkout or reduced-source stub is involved.

The observed slowdown supports a performance concern, but REVIEW.md requires a measurement against a stated budget, and AC1/AC14 specify lifecycle outcomes/safety, not asymptotic document parsing cost or timeout. Every measured create succeeds with correct bytes. No supplied requirement caps tracked Markdown size or demands proportional parsing. The candidate's asserted budget is therefore unsupported, rather than an unresolved correctness intent. This is NOT REAL under the present review definition.

**CORRECTION INSTRUCTION, only if accepted under an explicit added requirement:** First commit `test_document_link_scan_respects_adopted_work_budget` for the approved bound, covering many unmatched openers, a late closer, valid/missing/excluded/URL/anchor/directory links, large non-link text and both reader roles. Assert the current required link targets, fixed exclusions, exact source bytes and failure atomicity alongside the adopted resource bound. Change only the document scan needed to meet it; preserve current matching semantics and R126 diagnostics. Do not add a Markdown dialect redesign, guessed file-size limit or reopen rejected R1-C13 semantics.

## Reproduction appendix

C1/C2 screen command:

```sh
uv run --locked python - <<'PY'
from tools.role_worktrees.model import credential_token as c
for t in ['password=x','x]password=x','[password=x','a]--password=x','x]PGPASSWORD=y','[[x]password=x]','tests/t.py::t[a]]password=x','t.py::t[[1] password=2]','t.py::t[a[0] password=1]','t.py::t[x[1],password=2]','t.py::t[日[1]password=2]','t.py::t[password=1]','t.py::t[case password=1]']:
    print(repr(t),c(t))
PY
```

C4 controlled interleaving (temporary fixture owns every resource and unlocks its trees on teardown):

```sh
uv run --locked python - <<'PY'
import sys,tempfile,threading,os
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tests')
from test_role_worktrees import fixture
from test_role_worktrees_round1 import bindings,pool
from tools.role_worktrees import execution,Refused
with tempfile.TemporaryDirectory(prefix='h2-validator-race-',dir='/private/tmp') as tmp:
    gen=fixture.__wrapped__(Path(tmp));f=next(gen)
    try:
        layout=f.load();layout.create('review',f.sha());started=threading.Event();complete=threading.Event()
        def poll():started.set();return 0 if complete.is_set() else None
        child=SimpleNamespace(pid=999997,poll=poll,wait=lambda:0)
        with patch.object(execution,'group_active',lambda group:False),ThreadPoolExecutor(max_workers=1) as jobs:
            job=jobs.submit(execution.run,layout,'review',['controlled'],'race',inherited=bindings(f),pool=pool,launch=lambda *a,**k:child)
            assert started.wait(5)
            print('MID_RUN_READY',f.load().status('review')['ready'])
            original=os.open;owner=f.root/'leases/review.active.json'
            def opened(path,*args,**kwargs):
                descriptor=original(path,*args,**kwargs)
                if Path(path)==owner:
                    complete.set();result=job.result(timeout=10);print('RUN_RESULT_CODE',result['code'],'OWNER_EXISTS',owner.exists())
                return descriptor
            with patch.object(os,'open',opened):
                try:print('RACING_STATUS',f.load().status('review')['ready'])
                except Refused as e:print('STATUS_REFUSED',e.code,e.kind)
            print('FRESH_READY',f.load().status('review')['ready'])
    finally:
        try:next(gen)
        except StopIteration:pass
PY
```

C5/C6 experiment recipe: import `fixture, add` from tests/test_role_worktrees.py via `sys.path.insert(0,'tests')`; use `fixture.__wrapped__(Path(temp))` inside `TemporaryDirectory(dir='/private/tmp')`. For writer, create the tracked symlink, commit, set the temporary free integration branch to that SHA; for reader, call `add(f, {'docs/probe.md': '# t\n'+']('*n})`. Time only `layout=f.load(); start=perf_counter(); ready=layout.create(role,sha); elapsed=perf_counter()-start` with load performed before starting the timer. Assert ready, source SHA and exact link/document bytes, remove the role, and finalize the fixture. Alternate smaller/larger sizes five times, then execute one separate cProfile run at the larger size. No candidate code is stubbed; only the existing Prepared dependency runtime is controlled.

Measurement context: CPython 3.13, macOS; 12 logical CPUs; pre-run load averages 3.39/4.43/4.59. No performance tuning comparison or production latency SLA is inferred. A focused fixture-test subprocess overlapped part of the measurement session, so these ranges are observational evidence, not a calibrated benchmark promise. The profiler independently locates the proposed costs. Sizes/outputs/errors were checked on every iteration. The stated-budget requirement is absent regardless of exact elapsed time.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
```
