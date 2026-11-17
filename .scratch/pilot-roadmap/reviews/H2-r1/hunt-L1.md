# H2 round 1 - hunt L1 (spec intent)

Range reviewed: `git diff b662c7a..908266c -- . ':!.scratch'`. Probes ran against a scratch clone of the repository
(scratchpad `hunt-L1/clone`, checked out at 908266c, extra probe commits only inside that clone), never against a real layout.
Nothing in the control checkout was changed. The H2 product code at HEAD d32da9c equals 908266c.
Environment: npm 11.6.2, node v25.2.1.

Common root cause of H2-R1-L1-1 to H2-R1-L1-5: every controlled test builds a small synthetic repository and a stubbed
`Prepared` runtime, so no test ever runs the real `Runtime.prepare`, the real tracked tree, or the shared check inside a
projected reader. The tool cannot create any role at the real repository head.

---

## H2-R1-L1-1  BLOCKER  spec-intent / test-gap
`tools/role_worktrees/runtime.py:45-47`
Expected: AC18 / Req 5-6: locked Node dependencies are prepared before freezing a reader; create succeeds for the three roles
(AC1, AC2, AC3).
Actual: `Runtime.prepare` runs `npm ci --prefix <gen> --ignore-scripts --userconfig=/dev/null --globalconfig=/dev/null`. npm refuses the
same file loaded twice ("double-loading config /dev/null as global, previously loaded as user"), so prepare always raises
`Refused(1,'dependency_setup')` and every `create` (writer included, `_prepare` calls `runtime.prepare` for all roles) and every reader
`refresh` fails with exit 1. No test calls the real `Runtime`; all use `Prepared`.
Reproduction (literal):
```
$ npm --version  -> 11.6.2
$ cp clone/tools/package*.json gen/ ; npm ci --prefix gen --ignore-scripts --userconfig=/dev/null --globalconfig=/dev/null
Exit prior to config file resolving
cause
double-loading config "/dev/null" as "global", previously loaded as "user"
$ python -c 'Runtime().prepare(clone, gen, env)'   -> Refused 1 dependency_setup
```
(`uv sync --locked`, and `npm ci --prefix gen --ignore-scripts` without the two config flags, both succeed in the same environment.)
Other instances: none; the only npm invocation in the diff. Test gap: `grep -n "Runtime\|npm" tests/test_role_worktrees.py` finds only the stub.

## H2-R1-L1-2  BLOCKER  spec-intent / behaviour-change
`tools/role_worktrees/projection.py:30-35,75-76` (also reached via `layout.py:67` `validate` for the writer)
Expected: Req 4 / AC2 / Q3: "Writer secret handling stays unchanged"; only the two historical holdout roots are refused for the writer
(Q17, R111). Secret-name exclusion is a reader rule (Req 3, AC5).
Actual: `excluded(path,'implementor')` returns True for any secret-named component (`secret_path` is called first), and `project` for the
writer raises `Refused(1,'excluded_revision')` on it. The repository tracks `.env.example` (also present at b662c7a), so a managed writer
cannot be created at any real revision, and `status`/`run`/`validate` of an existing writer refuse once any tracked `.env*`,
`credentials.json`, `auth.json`, `id_rsa` file exists at its HEAD.
Reproduction:
```
$ python -c "projection.project(SimpleNamespace(repo=Path('.')), 'implementor', <HEAD sha>)"
refused 1 excluded_revision
$ git ls-files | grep -i '\.env'   ->  .env.example
```
Instances: create (`_prepare`), refresh status, `validate` (status/run/remove); all go through `project(...,'implementor',...)`.
Tests did not catch it because the fixture never tracks a secret-named public file for the writer.

## H2-R1-L1-3  BLOCKER  spec-intent / behaviour-change
`tools/role_worktrees/projection.py:117-131` (symlink resolution)
Expected: AC4/AC5/AC18, R79: refuse links that lead to the writer, an excluded private path or a writable dependency directory (exit 2).
A tracked relative link to a public tracked directory inside the same pinned tree is none of these; Req 3 requires the source tree
and tools to be present (spec: "They do contain ... source").
Actual: any included symlink whose target is not itself a visible blob raises `Refused(2,'unsafe_link')`. The repository tracks
`.claude/skills/frontend-design -> ../../.agents/skills/frontend-design`, a link to a directory (two tracked files beneath it), so reader
create/refresh refuses at the real head with exit 2.
Reproduction (after neutralizing finding 4 in the scratch clone):
```
review refused 2 unsafe_link
validator refused 2 unsafe_link
```
and after additionally `git rm .claude/skills/frontend-design` in the clone:
```
review ok 1596 621 / validator ok 1596 616
```
Test gap: R79/R80 fixtures only use a link to `/outside` and a self-cycle; no directory-target link.

## H2-R1-L1-4  MAJOR (blocks reader creation at the real head)  spec-intent / contract conflict
`tools/role_worktrees/projection.py:97-116` with `docs/adr/0024-governed-literal-retrieval.md:75` (pre-existing at b662c7a)
Expected: Req 1-3 and the objective require review/validator worktrees for this repository; contract "Operational boundaries / Docs
prerequisites" and R89 require a missing or fixed-excluded durable-doc link target to refuse with exit 1.
Actual: the ADR links to `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json`, a tracked file under the fixed-excluded
`implementor/` root. The implementation does what the contract says, so every reader create/refresh at the current head refuses
(exit 1 `missing_document_target`). The product cannot satisfy Req 3 (`implementor/` absent) and the docs-link rule at the same time
on this repository; the concrete conflict needs a decision (change the doc link, or relax the rule for fixed-excluded targets) before AC5/AC6/AC11.
Reproduction:
```
$ python -c "projection.project(cfg,'review',<HEAD sha>)"   (cfg.inputs = contracts/H2-contract.md)
review refused 1 missing_document_target     (validator the same)
scan of docs links at HEAD: only ('docs/adr/0024-governed-literal-retrieval.md', '../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json', 'excl/outside')
```
No other doc link is affected. Note: even without this refusal the shared `docs` stage in the reader would fail on the absent target.

## H2-R1-L1-5  BLOCKER  spec-intent / test-gap
`tests/test_role_worktrees.py:311` (test_legacy_and_handoff_contracts, 18 parameters) and `tests/test_role_worktrees_entry.py:14-15`
Expected: AC11/AC19: the new unit tests are collected by the unchanged shared check and pass in the review and validator readers;
Req 3 / AC5: reader trees do not contain `.scratch/pilot-roadmap/implementor/`.
Actual: both tests read `.scratch/pilot-roadmap/implementor/H2-integration-handoff.md` from `ROOT`. That path is a fixed exclusion in
readers, so the full shared check run in a review/validator tree fails in the python stage (the two required paired runs, AC11/R70,
cannot be green). Reproduced in a clone with the excluded paths removed from the working tree:
```
FileNotFoundError: [Errno 2] No such file or directory: '.../clone/.scratch/pilot-roadmap/implementor/H2-integration-handoff.md'
19 failed, 167 passed in 102.27s   (18x test_legacy_and_handoff_contracts[R17..R117] + test_R26_R71_R116_shared_and_recorded_h2_collection)
```
Instances: the 18 parametrized cases and the entry test (it copies the same file into its synthetic repo).

## H2-R1-L1-6  MAJOR  spec-intent / behaviour-change
`tools/role_worktrees/layout.py:176-182`
Expected: Req 4, Q17, R111 ("Requested writer SHA tracks either historical holdout root ... Exit 1 before materialization"; refresh
is named in Q17: "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root,
exit 1 before checkout").
Actual: writer refresh only checks clean/ancestor, then runs `git merge --ff-only <sha>` and writes the new record BEFORE any projection.
The holdout check only happens later in `status()`. The refusal arrives after the Implementor tree already contains the holdout files
and the record points at the refused SHA.
Reproduction (fixture: writer created at A, descendant B tracks `.scratch/pilot-roadmap/harness/holdout/x`):
```
REFUSED 1 excluded_revision
writer HEAD moved to b: True holdout file in writer: True
record sha is a: False          (record already rewritten to B)
STATUS REFUSED 1 excluded_revision
```
Test gap: R111 test (`test_projection_inputs[R111]`) covers create only; refresh is untested. (create projects before materialize: OK.)

## H2-R1-L1-7  MINOR  spec-intent (docs)
`docs/development.md:284-318`; `tools/role_worktrees/AGENTS.md`
Expected: Req 1 "documents which Orca tab uses which path"; AC16 "Status/docs identify each managed source path and external output
path"; R17/R76 docs name role/output policy.
Actual: the H2 docs section names no role-to-terminal mapping (implementor -> terminal `implementor`, review -> `review_lead` and
its children, validator -> `validator`) and no path layout (`<layout>/sources/<role>/<generation>/tree`, `outputs/<role>/<generation>/<run id>`,
`environments/...`, `leases/<role>.active.json`). Only `status` JSON carries them at run time. `grep -n -i "review_lead\|terminal\|herdr"` finds only
the roles.json sentence and the Validator note; no path table.
Reproduction: `grep -n "review_lead" docs/development.md tools/role_worktrees/AGENTS.md` returns nothing.

## H2-R1-L1-8  MINOR  test-gap (tests assert the implementation's own reading)
`tests/test_role_worktrees.py:309-324`
Rows R17, R18, R19, R73-R77, R117 (docs accuracy / H1 text preserved) are "covered" by one test that checks only that the handoff contains the words
coordinator/rollback/validator-vote.md/layout.json and that `H2` appears anywhere in `docs/development.md`; R18 checks two literal strings
in other files. Nothing asserts that docs name `create/refresh/remove/status`, schema 1, the 65,536/16 bounds, idle-only refresh,
the shared review lease or env-reference names, and activation rows R26-R33 are not exercised at all (pending by contract, so only the docs rows count).
Reproduction: remove the whole H2 section from docs/development.md except the word "H2"; the test still passes.

## H2-R1-L1-9  MINOR  spec-intent (acceptance evidence)
`tools/role_worktrees/acceptance.py:72-87`
Expected: AC10, AC19, R69, R116: the separate acceptance "supplies real lock separation": role acquisitions [true,true,true] and the fourth
review acquisition false, retained as evidence, in addition to the two overlapping full suites.
Actual: the evidence JSON has only candidate/base SHA, overlap witness and the two run results. The positive/negative lock probe runs inside each
run's private helper (`database.distinct`) and its outcome is never recorded, so a passing acceptance proves separation only implicitly
and leaves no artefact for the lead to check (and a probe that did not run for the implementor binding is undistinguishable).
Reproduction: `grep -n "acquisition\|distinct\|lock" tools/role_worktrees/acceptance.py` returns no match.

---
Probes that found nothing (kept for the lead): reader create/status on a 1,596-file tree via a stub runtime succeeds once findings 3-4 are
removed; `uv sync` + `uv run --locked` against a frozen reader tree leaves `git status` clean and imports from the reader's `src`; CLI exits
for unknown role (2), abbreviated flag (2), missing/short sha (2), run without command (2), run with invalid databases (1), status sanitized (0).
