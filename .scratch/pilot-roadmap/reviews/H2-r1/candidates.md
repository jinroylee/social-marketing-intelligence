# H2 round 1 — merged candidates (no votes)

Review head 908266c (product code 058ea0e; HEAD d32da9c is scratch-only after it). Range `b662c7a..908266c -- . ':!.scratch'`: 18 files, +1989/-0.
Hunter files: `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md` (same directory). Probe scripts live in each hunter's scratchpad folder (cited as given by the hunter).
Decided list (`H2-decided.md`): empty, so nothing dropped.

## Baseline check (b662c7a)
- `tools/role_worktrees/`, `tools/manage_role_worktrees.py`, `tools/accept_role_worktrees.py`, `tests/test_role_worktrees*.py` do not exist at b662c7a (`git ls-tree -r b662c7a --name-only | grep -c` -> 0 for each). Every defect located in that code is therefore NOT PRE-EXISTING.
- Repository content present at b662c7a (checked with `git ls-tree`/`git show`): `.env.example` (blob cdb2a0f), symlink `.claude/skills/frontend-design` (mode 120000), and `docs/adr/0024-governed-literal-retrieval.md:75` linking `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json`. Only C5 is a defect of that content itself, so only C5 is tagged PRE-EXISTING. C1 and C2 are defects in new code that is triggered by baseline content.

## Summary
21 candidates. By proposed severity: BLOCKER 4 (C1–C4), MAJOR 7 (C5, C6, C7, C13, C14, C15, C17), MINOR 10 (C8–C12, C16, C18–C21). PRE-EXISTING: 1 (C5).

| ID | Lens(es) | Tag | Sev | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1-2, L2-1, L3-1, L4-1 | spec-intent / behaviour-change | BLOCKER | no |
| C2 | L1-3, L2-2 | spec-intent / hostile-input | BLOCKER | no |
| C3 | L1-5, L4-2 | test-gap / registry-drift | BLOCKER | no |
| C4 | L1-1 | spec-intent / test-gap | BLOCKER | no |
| C5 | L1-4, L4-3 (+L2-3 real-repo instance, L3 observation) | spec-intent / doc-drift | MAJOR | yes |
| C6 | L1-6, L3-2 | composition-order | MAJOR | no |
| C7 | L3-3 | composition-order | MAJOR | no |
| C8 | L3-4 | behaviour-change | MINOR | no |
| C9 | L3-5, L4-5 | registry-drift | MINOR | no |
| C10 | L1-7, L4-4 | doc-drift | MINOR | no |
| C11 | L1-8 | test-gap | MINOR | no |
| C12 | L1-9 (+L4 note) | spec-intent | MINOR | no |
| C13 | L2-3 | text-unicode / hostile-input | MAJOR | no |
| C14 | L2-4 | hostile-input | MAJOR | no |
| C15 | L2-5 | hostile-input | MAJOR | no |
| C16 | L2-6 | text-unicode / hostile-input | MINOR | no |
| C17 | L2-7 | hostile-input | MAJOR | no |
| C18 | L2-8 | hostile-input | MINOR | no |
| C19 | L2-9 | hostile-input | MINOR | no |
| C20 | L2-10 | text-unicode | MINOR | no |
| C21 | L4-6 | registry-drift | MINOR | no |

---

## C1 — Writer create/status/refresh/run/remove refuse any revision tracking a secret-named file (real repo tracks `.env.example`)
- Lenses: L1 (H2-R1-L1-2), L2 (H2-R1-L2-1), L3 (H2-R1-L3-1), L4 (H2-R1-L4-1). Tag: spec-intent / behaviour-change. Proposed severity: BLOCKER. PRE-EXISTING: no (new code; triggering file `.env.example` is tracked at b662c7a too).
- Location: `tools/role_worktrees/projection.py:30-35` (`excluded()` applies `secret_path` to every component before the role branch) and `:74-76` (`project()` implementor branch raises `Refused(1,'excluded_revision')`); reached through `layout.py:67` (`validate`) and `_prepare`/`layout.py:130`.
- Expected: contract round-0 Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; Q17/R111/AC2: writer refused only for tracked entries under the two historical holdout roots; "Holdout-free current tip remains supported"; R35/R112 create at the free branch tip succeeds. Secret-name exclusion is a reader rule (Req 3, AC5). `docs/development.md:314` documents only the holdout refusal.
- Actual: any tracked path with a component matching the reader secret set (`.env*`, `credentials.json`, `auth.json`, `id_rsa`, …) refuses the writer. The repository tracks `.env.example`, so a managed writer cannot be created at 908266c or b662c7a, and a writer that commits such a file becomes unstatusable, unrunnable and unremovable.
- Reproductions (verbatim from hunters):
  - L1: `python -c "projection.project(SimpleNamespace(repo=Path('.')), 'implementor', <HEAD sha>)"` -> `refused 1 excluded_revision`; `git ls-files | grep -i '\.env'` -> `.env.example`.
  - L2 (p4.py, p6.py): `908266c implementor ('Refused', 1, 'excluded_revision')`, `b662c7a implementor ('Refused', 1, 'excluded_revision')`; temp repo with tracked `.env.example`: `writer ('Refused', 1, 'excluded_revision')`, `review ('ok', {...'ready': True...})`.
  - L3 (real3.py): `d32da9c ['.env.example']` and `b662c7a ['.env.example']` (paths for which `excluded(p,'implementor')` is true); `git ls-tree -r --name-only HEAD | grep -c "pilot-roadmap/\(harness/\)\?holdout"` -> `0`; `project()` over real HEAD: `implementor REFUSED 1 excluded_revision None`; fixture `test_probe.py::test_p3_writer_secretlike_commit`: `STATUS REFUSED 1 excluded_revision`.
  - L4 (probe1.py / probe1b.py / probe2.py): fixture with extra tracked `.env.example` -> `REFUSED 1 excluded_revision`; same fixture without it -> `{'role': 'implementor', 'present': True, 'ready': True, ... 'read_only': False ...}`; real tree -> `implementor REFUSED 1 excluded_revision None`.
- All instances: writer `create`, `status`, `refresh`, `run`, `remove` (all via `project(...,'implementor',...)`); any tracked `.env*`, `.envrc`, `.env.d/*`, `credentials.json`, `.credentials.json`, `auth.json`, `id_rsa`, `id_ed25519` at any depth. Tests miss it: no fixture tracks a secret-named file for the writer.

## C2 — Reader publication refuses a tracked symlink to an in-tree directory (`.claude/skills/frontend-design`)
- Lenses: L1 (H2-R1-L1-3), L2 (H2-R1-L2-2). Tag: spec-intent / hostile-input. Proposed severity: BLOCKER (L1) / MAJOR (L2); proposed BLOCKER because AC5/AC6 cannot pass at the real head. PRE-EXISTING: no (new code; the link is tracked at b662c7a: `120000 blob 712f694… .claude/skills/frontend-design`).
- Location: `tools/role_worktrees/projection.py:117-131` ("Resolve included symlinks": `if target not in visible or excluded(...): raise Refused(2,'unsafe_link')`; `visible` holds blob paths only, never directories).
- Expected: AC4/AC5/AC6/AC18, R79: refuse links that lead to the writer, an excluded private path or a writable dependency directory (exit 2). A relative link to a tracked public directory inside the same pinned tree is none of these; contract profile "tracked public files … subject to safe links"; N6 "symlink targets match that commit".
- Actual: `.claude/skills/frontend-design -> ../../.agents/skills/frontend-design` (target directory tracked, 2 files) makes review/validator create/refresh exit 2 `unsafe_link`. Writer is fine.
- Reproductions:
  - L1 (scratch clone, after neutralising C5): `review refused 2 unsafe_link`, `validator refused 2 unsafe_link`; after additionally `git rm .claude/skills/frontend-design` in the clone: `review ok 1596 621 / validator ok 1596 616`.
  - L2 (p14.py, temp repo with `.agents/skills/x/SKILL.md` and symlink `.claude/skills/x -> ../../.agents/skills/x`): `review w/ dir symlink ('Refused', 2, 'unsafe_link')`, `writer w/ dir symlink ('ok', ...)`.
- All instances: the one tracked directory symlink in the repo; any directory-target link. Related (L2): a non-UTF-8 symlink blob raises raw `UnicodeDecodeError` at `projection.py:125` (exit class not exit 2). Tests: R79/R80 fixtures cover only `/outside` and self-cycle links.

## C3 — New tests read `.scratch/pilot-roadmap/implementor/H2-integration-handoff.md`, which readers remove; 19 tests fail in a reader tree
- Lenses: L1 (H2-R1-L1-5), L4 (H2-R1-L4-2). Tag: test-gap / registry-drift (visibility profile vs tests). Proposed severity: BLOCKER (AC11/AC19/R70 cannot pass). PRE-EXISTING: no.
- Location: `tests/test_role_worktrees.py:311` (`test_legacy_and_handoff_contracts`, 18 parameter rows) and `tests/test_role_worktrees_entry.py:14-15` (copies the same file into its synthetic repo; 1 test).
- Expected: AC5/AC6/R52 reader trees contain no `.scratch/pilot-roadmap/implementor/`; AC11/R70 a full `tools/check.py` in each reader exits 0 with zero failed/error counts; AC19 new ordinary tests are collected by the unchanged shared check and pass in readers.
- Actual: both tests raise `FileNotFoundError` when the path is absent, so the Python stage in a review/validator tree is non-zero. They pass only in the writer/control checkout.
- Reproductions:
  - L1 (clone with excluded paths removed): `FileNotFoundError: [Errno 2] No such file or directory: '.../clone/.scratch/pilot-roadmap/implementor/H2-integration-handoff.md'` / `19 failed, 167 passed in 102.27s` (18× `test_legacy_and_handoff_contracts[R17..R117]` + `test_R26_R71_R116_shared_and_recorded_h2_collection`).
  - L4 (`git archive 908266c`, `rm -rf .scratch/pilot-roadmap/implementor`): `python -m pytest -q -p no:cacheprovider tests/test_role_worktrees.py -k legacy_and_handoff` -> `18 failed, 168 deselected` (FileNotFoundError); `python -m pytest -q -p no:cacheprovider tests/test_role_worktrees_entry.py` -> `1 failed in 0.14s`.
- All instances: the 18 parametrized cases and the entry test; `git grep` over tests/ and tools/ at 908266c finds no other read of an excluded path.

## C4 — `npm ci --userconfig=/dev/null --globalconfig=/dev/null` fails, so `Runtime.prepare` always refuses and no role can be created
- Lenses: L1 (H2-R1-L1-1). Tag: spec-intent / test-gap. Proposed severity: BLOCKER. PRE-EXISTING: no.
- Location: `tools/role_worktrees/runtime.py:45-47`.
- Expected: AC18 / Req 5-6: locked Node dependencies prepared before freezing a reader; AC1/AC2/AC3 create succeeds for the three roles.
- Actual: npm 11.6.2 refuses loading the same file as both user and global config; `Runtime.prepare` raises `Refused(1,'dependency_setup')` for every `create` (writer included) and every reader `refresh`. No test calls the real `Runtime`; all use the stub `Prepared`.
- Reproduction (L1, literal):
  ```
  $ npm --version  -> 11.6.2
  $ cp clone/tools/package*.json gen/ ; npm ci --prefix gen --ignore-scripts --userconfig=/dev/null --globalconfig=/dev/null
  Exit prior to config file resolving
  cause
  double-loading config "/dev/null" as "global", previously loaded as "user"
  $ python -c 'Runtime().prepare(clone, gen, env)'   -> Refused 1 dependency_setup
  ```
  (`uv sync --locked` and `npm ci --prefix gen --ignore-scripts` without the two flags succeed in the same environment; node v25.2.1.)
- All instances: the only npm invocation in the diff. Test gap: `grep -n "Runtime\|npm" tests/test_role_worktrees.py` finds only the stub.

## C5 — Every reader create/refresh refuses at the real head: ADR link into fixed-excluded `implementor/`; refusal names no path
- Lenses: L1 (H2-R1-L1-4), L4 (H2-R1-L4-3), L2 (H2-R1-L2-3 real-repo instance), L3 (observation, not reported as finding). Tag: spec-intent / doc-drift (contract vs repository conflict). Proposed severity: MAJOR (L1) / MINOR (L4, "contract-consistent"); proposed MAJOR as it blocks AC3/AC5/AC6/AC11 on the real repository. **PRE-EXISTING: yes** — `docs/adr/0024-governed-literal-retrieval.md:75` at b662c7a links `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (verified with `git show b662c7a:…`).
- Location: `tools/role_worktrees/projection.py:97-118` with `docs/adr/0024-governed-literal-retrieval.md:75`; `projection.py:107-109` raises `Refused(1,'missing_document_target')`.
- Expected: contract "Docs prerequisites" / R89 / R87: missing or fixed-excluded durable-doc link target refuses with exit 1 and the concrete conflict is reported. Req 1-3 and the objective require reader worktrees for this repository.
- Actual: the code does what R89 says, so reader creation at the real head is impossible until the link or the rule changes (a decision). Also the refusal carries no `path`, so the operator cannot see which document/link caused it. Even if bypassed, the shared `docs` stage in the reader would fail on the absent target.
- Reproductions:
  - L1: `projection.project(cfg,'review',<HEAD sha>)` -> `review refused 1 missing_document_target` (validator the same); link scan at HEAD: only `('docs/adr/0024-governed-literal-retrieval.md', '../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json', 'excl/outside')`.
  - L4 (probe2.py / probe3.py): `review REFUSED 1 missing_document_target None`, `validator REFUSED 1 missing_document_target None`; `EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (only one such link).
- All instances: one link in the repo. (L3 probe `real.py` -> `review REFUSED 1 missing_document_target`.)

## C6 — Writer refresh fast-forwards the checkout and rewrites the state record before the revision check
- Lenses: L1 (H2-R1-L1-6), L3 (H2-R1-L3-2). Tag: composition-order / spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/layout.py:176-182` (`git merge --ff-only` and `write_json` precede `self.status`, the first call to `project`).
- Expected: Q17 "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root, exit 1 before checkout"; R111 "Exit 1 before materialization"; R82 refusals leave the tip unchanged.
- Actual: exit 1 `excluded_revision`, but the writer HEAD already moved to the holdout-bearing commit, the holdout file is on disk in the Implementor tree and the record carries the refused SHA; every later `status`/`run`/`refresh`/`remove` then refuses (`validate` -> `excluded_revision`), so the tool cannot retire the role.
- Reproductions:
  - L1 (writer at A, descendant B tracks `.scratch/pilot-roadmap/harness/holdout/x`): `REFUSED 1 excluded_revision` / `writer HEAD moved to b: True holdout file in writer: True` / `record sha is a: False` / `STATUS REFUSED 1 excluded_revision`.
  - L3 (`test_probe.py::test_p1_writer_refresh_to_holdout`): `REFRESH REFUSED 1 excluded_revision` / `writer HEAD 5be42773... b= 5be42773... a= 5f009789...` / `holdout file exists in writer: True` / `STATUS REFUSED 1 excluded_revision`.
- All instances: any `project`-level refusal for the writer (secret-named path, NFC/casefold collision -> `invalid_input` from `snapshot`, non-blob entry) is evaluated after the merge. Readers unaffected (`_prepare` projects first). Test gap: `test_projection_inputs[R111]` covers create only.

## C7 — Any `layout.json` change to a role's inputs/label/credential env yields `drift`, and status, refresh and remove all refuse
- Lenses: L3 (H2-R1-L3-3). Tag: composition-order (explicit configuration vs derived drift). Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `layout.py:56-58` (`config_signature` hashes `inputs[role]` and `roles[role]`), `:62-63` (`validate` -> `drift`), `:52-53` (`state` raises `drift` on a different `credential_env`), `:173-174`/`:198` (`refresh`/`remove` validate before acting).
- Expected: Req 1 (create, refresh, remove); AC3/AC6, G2 (per-round candidates/neutral handoffs delivered as exact selected or external inputs, which change every round); Q5 "Coordinator restores the declared state or explicitly retires/recreates a managed generation"; AC14 remove removes worktree registration and binding.
- Actual: after the operator adds one selected input (or renames the label, or changes the credential env reference), `status`, `refresh` and `remove` all exit 1 `drift`; no tool operation clears it. Updating inputs then refreshing fails at step 1; the reverse order fails because `validate(old)` runs `project(old_sha)` with the new required list (`missing_input`).
- Reproductions (L3): `test_probe.py::test_p2_inputs_change` (review ready at A; `inputs.review.optional` gains `.scratch/pilot-roadmap/harness/REVIEW.md`): `.status REFUSED 1 drift` / `refresh REFUSED 1 drift` / `remove REFUSED 1 drift`. `test_probe2.py::test_q1_label_and_env_change`: `label change status REFUSED 1 drift`, `label change remove REFUSED 1 drift`, `env change status REFUSED 1 drift`, `env change remove REFUSED 1 drift`.
- All instances: label, credential_env, inputs (required/optional/external) for each role including the writer; `run` and `accept` consume `validate` and refuse the same way.
- Note for voters: whether drift-refusing remove is intended (Q5 "coordinator explicitly retires/recreates") is part of what must be decided.

## C8 — `run`/`remove` on an absent role initialise the layout and chmod the layout root to 0555 before refusing
- Lenses: L3 (H2-R1-L3-4). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `layout.py:88-94` (`admission` calls `initialize()`), `:76-86` (`initialize()` creates tool dirs and `self.config.root.chmod(0o555)`), reached from `execution.py:48` before the `absent` refusal at `:50` and from `remove` (`layout.py:195`).
- Expected: R34/AC14 validate before filesystem mutation; refusals leave resources unchanged (AC1, R64).
- Actual (`test_probe2.py::test_q2_run_on_absent_side_effects`): `root mode before 0o755 ['layout.json']` / `run absent REFUSED 1 absent` / `root mode after 0o555 ['environments', 'layout.json', 'leases', 'outputs', 'sources', 'state']` / `cannot add file in layout root: PermissionError`.
- All instances: `run` on absent role; `remove` on absent role. (`status` is correct.)

## C9 — `routing.handoff` and `execution.run` share `outputs/<role>/<generation>/<id>` with incompatible exclusivity (`run_id_used`)
- Lenses: L3 (H2-R1-L3-5), L4 (H2-R1-L4-5). Tag: registry-drift / composition. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/routing.py:15-18` (directory `outputs/<dispatch_id>/` for `request.txt`/`result.md`); `tools/role_worktrees/execution.py:53-54` (`output.exists()` -> `run_id_used`).
- Expected: R108/Q14 dispatch/wait agree on the exact new completion path and matching generation/dispatch identity; docs/AGENTS do not state the ids must differ.
- Actual: once the coordinator writes `request.txt` at the handoff path, `run --run-id <same dispatch id>` exits 1. Run results are `result.json`, handoff advertises `result.md`, in one directory, with no documented relation.
- Reproductions: L3 `test_probe2.py::test_q3_dispatch_id_vs_run_id` -> `run with dispatch id REFUSED 1 run_id_used`; L4 probe4.py -> `coordinator wrote <tmp>/layout/outputs/review/<generation>/dispatch-1/request.txt` / `run with same id -> 1 run_id_used`.
- Caveat: partly a documentation gap; the spec does not state the intended id relation.

## C10 — `docs/development.md` and `tools/role_worktrees/AGENTS.md` omit contract-required interfaces and policies
- Lenses: L1 (H2-R1-L1-7), L4 (H2-R1-L4-4). Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `docs/development.md:284-322` (H2 section; also lines 38 and 202 unqualified), `tools/role_worktrees/AGENTS.md`.
- Expected: Req 1 "documents which Orca tab uses which path"; AC16 status/docs identify each managed source path and external output path; R17, R73–R77 docs name installed commands incl. the role database run wrapper, role/output policy, concurrency boundary, coordinator recovery (Q7/R65/R98).
- Actual (L4 list): (1) `run -- COMMAND` and `--run-id` exist (`cli.py:23-27`) but docs name only `create/status/refresh/remove` (line 312); (2) no role -> terminal -> source path -> external output path mapping (implementor->implementor, review->review_lead, validator->validator; `layout.py:109` emits it in status); (3) external layout (`<layout>/sources/<role>/<generation>/tree`, `outputs/<role>/<generation>/<run_id>/{stdout.log,result.json,events.jsonl}`, `environments/`, `leases/<role>.active.json`) undocumented; (4) concurrency boundary (separate verified role databases concurrent; review pool shares one lease) not stated and older "sequential" rules at `docs/development.md:38`, `:202` unqualified; (5) no coordinator stale-lease or drift recovery procedure (AGENTS.md says to verify process groups stopped but names no file/procedure; `remove` refuses a drifted generation).
- Reproductions: L1 `grep -n "review_lead" docs/development.md tools/role_worktrees/AGENTS.md` -> no output; L4 `git grep -n -i "recover\|stale\|orphan\|run --\|--run-id\|concurren" 908266c -- docs/development.md tools/role_worktrees/AGENTS.md` -> no H2 recovery, `--run-id` or concurrency text; `git grep -n -i "terminal\|herdr"` in the H2 section only hits the coordinator sentence (line 286) and "five-terminal … roles.json" (line 310).

## C11 — Docs rows R17–R19, R73–R77, R117 are asserted only by keyword checks
- Lenses: L1 (H2-R1-L1-8). Tag: test-gap (tests assert the implementation's own reading). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tests/test_role_worktrees.py:309-324`.
- Expected: tests for each contract row.
- Actual: one test checks only that the handoff contains words coordinator/rollback/validator-vote.md/layout.json and that `H2` appears anywhere in `docs/development.md`; R18 checks two literal strings elsewhere; nothing asserts docs name create/refresh/remove/status, schema 1, 65,536/16 bounds, idle-only refresh, the shared review lease or env-reference names.
- Reproduction (L1): remove the whole H2 section from `docs/development.md` except the word "H2"; the test still passes (hunter-described probe; no literal output captured).

## C12 — Acceptance evidence omits the lock-separation probe outcome
- Lenses: L1 (H2-R1-L1-9); L4 noted the same as a non-finding. Tag: spec-intent. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/acceptance.py:72-87`.
- Expected: AC10, AC19, R69, R116: acceptance "supplies real lock separation": role acquisitions [true,true,true], fourth review acquisition false, retained as evidence.
- Actual: evidence JSON has only candidate/base SHA, overlap witness and the two run results; the probe inside `database.distinct` is never recorded.
- Reproduction (L1): `grep -n "acquisition\|distinct\|lock" tools/role_worktrees/acceptance.py` returns no match. (L4: enforced implicitly by `database.helper()` refusing before a child starts.)

## C13 — Durable-doc link extraction regex gives false and missed matches; each refuses reader publication
- Lenses: L2 (H2-R1-L2-3). Tag: text-unicode / hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `projection.py:99-118` (link scan `re.findall(r'\]\(([^)]+)\)')`), `:101` (`.decode('utf-8')`).
- Expected: contract profile / Docs prerequisites (AC6): refusal only for missing or fixed-excluded targets of local durable-doc links; non-links and valid links must not be a missing target.
- Actual (p7.py, doc `docs/a.md`; each is `Refused(1,'missing_document_target')` unless noted): `[x](b.md "Title")`; `[x](b_(1).md)`; fenced code block containing `[x](nonexistent.md)`; inline code `` `[text](path)` ``; `[x](/docs/b.md)`; `[x](b.md?plain=1)`; `[x](b.md` newline `)`; `[x](B.md)` when the tree has `b.md`; NFD `cafe`+U+0301 link to an NFC-stored path; invalid UTF-8 bytes -> raw `UnicodeDecodeError` -> CLI exit 1 `unavailable` (not a classed refusal / not exit 2). Controls that pass: plain link, `<my file.md>`, CJK names, percent-encoded CJK, link to a directory, link to `../`.
- All instances: link resolution alone is exact-byte while the rest of the module uses NFC plus casefold.

## C14 — Containment checks are lexical and case-sensitive; case aliases defeat them on case-insensitive filesystems
- Lenses: L2 (H2-R1-L2-4). Tag: hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `model.py:99-100` (`overlap`), `:154` (root vs registered worktrees), `:163` (holdout vs root and worktrees), `:191` (`external.is_relative_to(w)`).
- Expected: AC7/AC8/R15 holdout root inside review/validator/implementor/control checkout -> exit 2; R14 alias of an occupied managed path refuses; Q13 reject overlapping/symlinked placements exit 2; AC14 overlapping roots.
- Actual (p12.py, p13.py, macOS where `Path(str(repo).upper()).exists()` is True): `holdout=LAYOUT-ROOT case alias ('ok', <Layout>)  # exact spelling -> Refused 2`; `holdout=repo case alias ('ok', <Layout>)  # exact -> Refused 2`; `root case-alias inside repo ('ok', Config(root=.../REPO/lay ...))  # exact -> Refused 2`; `external input inside repo, case alias ('ok', Config(...))  # exact -> Refused 2`.
- All instances: the four comparison sites above; NFC/NFD aliasing goes through the same string comparisons (not separately probed).

## C15 — Credential-looking token in optional input metadata is accepted, persisted and echoed by `status`; in `required` it exits 1 instead of 2
- Lenses: L2 (H2-R1-L2-5). Tag: hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `model.py:171-178` (`Config.load` checks only shape/relative form/control characters for inputs entries); `layout.py` `status` returns `inputs` verbatim; `routing.handoff` copies `status['inputs']`.
- Expected: R101/G14 credential-looking token as metadata/extra argv -> exit 2 sanitized diagnostic, token absent from output/state; AC13; contract CLI secrecy bullet "Invalid metadata is exit 2 even if it resembles a DSN". `absolute()` applies the `postgresql://`/`password=` test to path metadata but inputs lists skip it.
- Reproduction (p1.py): `optional ('ok', {... 'inputs': {'optional': ['password=hunter2'], ...}})` / `status inputs {'required': [...], 'optional': ['password=hunter2'], 'external': []}` / `required ('Refused', 1, 'missing_input')`.
- All instances: inputs lists; roles.json string fields echoed through `status['terminal']` (L2 note); `label`/`credential_env` are regex-limited.

## C16 — Argv credential screen misses `PGPASSWORD=`, `DB_PASSWORD=`, mixed-case/driver URI schemes and false-matches pytest ids
- Lenses: L2 (H2-R1-L2-6). Tag: text-unicode / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `execution.py:43`; also `model.py:82-90` (`absolute`, same regex `\bpassword\s*=`).
- Expected: R101 credential-looking token as extra argv -> exit 2, no launch.
- Actual (p10.py; REJECTED = exit 2, otherwise passed validation and proceeded to `absent`): `'PGPASSWORD=x' passed validation`; `'DB_PASSWORD=x' passed validation`; `'my_password=x' passed validation`; `'PostgreSQL://u:pw@localhost/db' passed validation`; `'postgresql+psycopg://u:pw@localhost/db' passed validation`; `'tests/test_x.py::test[password=1]' REJECTED(2)` (false match).
- All instances: the two regex sites.

## C17 — Explicit empty `--run-id ''` is silently replaced by a generated uuid
- Lenses: L2 (H2-R1-L2-7). Tag: hostile-input (explicit input dropped by default). Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/cli.py:46` (`args.run_id or uuid.uuid4().hex`).
- Expected: REVIEW.md "Explicit user input silently dropped or overridden by derived or default behaviour"; `execution.run` validates run id `[A-Za-z0-9_-]{1,64}` exit 2; Q14 dispatch/wait agree on exact path/identity; `--sha ''` and `--layout ''` are refused exit 2.
- Reproduction (p9.py, `cli.run` replaced by a recorder): `'' rc 0 run_id passed: ['eeebe9e47cd54b8884efc7116bbe39cc']` / `'ok-id' rc 0 run_id passed: ['ok-id']`.
- All instances: the one flag.

## C18 — Lone surrogates in string metadata give exit 1 `unavailable` instead of exit 2 `invalid_input`
- Lenses: L2 (H2-R1-L2-8). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `model.py:82-96` (`absolute` catches only OSError/RuntimeError around `lstat`); reached for `holdout`, `repo`, `roles_file`, `inputs.*.external`.
- Expected: Q11/R104/AC15 invalid/wrong-shape input exit 2 with no traceback.
- Reproduction (p2.py, CLI `status`): `surrogate holdout (1, '', '{"origin":"tool","status":"unavailable","code":1}')`; `repo (1, ...unavailable...)`; `roles_file (1, ...)`; `external (1, ...)`. Library callers of `Config.load` see a raw `UnicodeEncodeError`.
- All instances: the four fields above.

## C19 — A named pipe at `layout.json` (or state / roles file) makes every command hang
- Lenses: L2 (H2-R1-L2-9). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `model.py:51` (`os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` blocks on a FIFO before the `S_ISREG` check); `cli.py:34` (`exists()` precedes it).
- Expected: Q12 regular non-symlink file; R11 invalid/empty state exit 2; no hang.
- Reproduction: `mkfifo <dir>/layout.json; timeout 8 python tools/manage_role_worktrees.py status --layout <dir> --role review; echo rc=$?` -> `rc=124` (no output, killed by timeout).
- All instances: same helper reads `state/<role>.json` and `roles.json`.

## C20 — Earlier-vote exclusion matches three basenames only
- Lenses: L2 (H2-R1-L2-10). Tag: text-unicode / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `projection.py:38` (`name in {'claude-votes.md','validator-vote.md','votes.md'}`).
- Expected: contract profile "interrupted reviews, earlier votes and other role lessons override selection"; Q1/R83 forbidden siblings absent.
- Actual (p15.py, p16.py): `reviews/H1-r4/votes/C1-claude-1.md False`; `reviews/H2-r0/vote-validator.md False`; `earlier vote visible in review tree: True | sibling claude-votes.md visible: False`. Exposure requires an explicit selection by the layout author (default-deny hides unselected files).
- All instances: any file under a `votes/` directory, names like `vote-validator.md`.

## C21 — Lifecycle status/create/refresh output lacks `schema_version`; run child/signal results lack `status`
- Lenses: L4 (H2-R1-L4-6). Tag: registry-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `layout.py:100-110` (`status()` keys: `role, present, ready, database, sha, read_only, paths, generation, label, credential_env, profile, inputs, lease, terminal`); `execution.py` child/signal results.
- Expected: contract "Interfaces touched": "Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label"; R78; Q9 explicit signal status.
- Actual: no `schema_version` in create/refresh/status JSON (nor in the absent form `{'role','present':False}`); `routing.handoff` and the state file do emit `schema_version: 1`. `run` results carry `origin` but child/signal results have no `status` key.
- Reproduction (L4): `uv run --locked python scratchpad/L4/probe1b.py <scratch>` prints the status dict with the keys above and no `schema_version`.
- All instances: lifecycle status, absent status form, run child/signal results.

---

## Hunter process notes (not candidates)
- L3 ran `git checkout -q --detach` in the control checkout by mistake early in its hunt and restored `integration/pilot-roadmap`; the review lead confirmed `git status` clean and the branch unchanged afterwards.
- Probes that found nothing (L2): JSON depth/size/number boundaries, CLI abbreviated flags, casefold/NFC partitions, database connection parameter screens, NFC/NFD/casefold snapshot collisions, writer `--sha` forms. (L4): `--help` exits, layout example vs `Config.load`, connection-key allowlist, env scrub list, bounds, CI timeout, PostgreSQL/Node versions, `tools/role_worktrees/CLAUDE.md -> AGENTS.md` symlink, acceptance driver signatures. (L1): reader create/status on 1,596-file tree via stub runtime, `uv sync` + `uv run --locked` in a frozen reader tree, CLI exit classes.
