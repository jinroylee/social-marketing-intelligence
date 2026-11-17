# H2 round 1 — accepted findings (binding)

Tally (tools/tally.py, reviews/H2-r1/tally.txt): C1 ACCEPT BLOCKER; C2 ACCEPT BLOCKER; C3 ACCEPT BLOCKER; C4 ACCEPT BLOCKER; C5 ACCEPT MAJOR; C6 ACCEPT MAJOR; C10 ACCEPT MINOR; C11 ACCEPT MINOR; C14 ACCEPT BLOCKER; C16 ACCEPT MINOR; C17 ACCEPT MINOR; C18 ACCEPT MINOR; C19 ACCEPT MINOR; C20 ACCEPT MINOR; C21 ACCEPT MINOR. Rejected: C13, C15. Sent to the Answerer: C7, C8, C9, C12 (PRODUCT DECISION) and C5's PRE-EXISTING scope question; their decisions are appended below (C5 within its section; C7, C8, C9, C12 at the end).

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions (answers/H2-plan-gate.md, answers/H2-r0-decisions.md, answers/H2-r1-decisions.md once written) are binding.

---

# C1 — BLOCKER

## Finding (merged candidate)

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

## Correction instruction

Allow tracked writer files outside the historical holdout roots without importing external secrets. Commit first `test_writer_secret_named_tracked_paths`: synthetic tracked .env.example, nested .ENV.local, credentials.json/auth.json and both key names; writer create/status/run/remove succeed, readers omit them; both historical holdout spellings still refuse. Scope: writer projection and its lifecycle callers, no real secret reads or H1 changes.

---

# C2 — BLOCKER

## Finding (merged candidate)

## C2 — Reader publication refuses a tracked symlink to an in-tree directory (`.claude/skills/frontend-design`)
- Lenses: L1 (H2-R1-L1-3), L2 (H2-R1-L2-2). Tag: spec-intent / hostile-input. Proposed severity: BLOCKER (L1) / MAJOR (L2); proposed BLOCKER because AC5/AC6 cannot pass at the real head. PRE-EXISTING: no (new code; the link is tracked at b662c7a: `120000 blob 712f694… .claude/skills/frontend-design`).
- Location: `tools/role_worktrees/projection.py:117-131` ("Resolve included symlinks": `if target not in visible or excluded(...): raise Refused(2,'unsafe_link')`; `visible` holds blob paths only, never directories).
- Expected: AC4/AC5/AC6/AC18, R79: refuse links that lead to the writer, an excluded private path or a writable dependency directory (exit 2). A relative link to a tracked public directory inside the same pinned tree is none of these; contract profile "tracked public files … subject to safe links"; N6 "symlink targets match that commit".
- Actual: `.claude/skills/frontend-design -> ../../.agents/skills/frontend-design` (target directory tracked, 2 files) makes review/validator create/refresh exit 2 `unsafe_link`. Writer is fine.
- Reproductions:
  - L1 (scratch clone, after neutralising C5): `review refused 2 unsafe_link`, `validator refused 2 unsafe_link`; after additionally `git rm .claude/skills/frontend-design` in the clone: `review ok 1596 621 / validator ok 1596 616`.
  - L2 (p14.py, temp repo with `.agents/skills/x/SKILL.md` and symlink `.claude/skills/x -> ../../.agents/skills/x`): `review w/ dir symlink ('Refused', 2, 'unsafe_link')`, `writer w/ dir symlink ('ok', ...)`.
- All instances: the one tracked directory symlink in the repo; any directory-target link. Related (L2): a non-UTF-8 symlink blob raises raw `UnicodeDecodeError` at `projection.py:125` (exit class not exit 2). Tests: R79/R80 fixtures cover only `/outside` and self-cycle links.

## Correction instruction

Publish safe in-domain directory links with commit bytes preserved. Commit first `test_reader_public_directory_symlink`: both readers accept the synthetic directory link and resolve its public file; file links, chains, cycles, absent targets, private targets and escaping targets remain covered. Scope: Git-metadata link resolution, no host/private content traversal or copied replacement content.

---

# C3 — BLOCKER

## Finding (merged candidate)

## C3 — New tests read `.scratch/pilot-roadmap/implementor/H2-integration-handoff.md`, which readers remove; 19 tests fail in a reader tree
- Lenses: L1 (H2-R1-L1-5), L4 (H2-R1-L4-2). Tag: test-gap / registry-drift (visibility profile vs tests). Proposed severity: BLOCKER (AC11/AC19/R70 cannot pass). PRE-EXISTING: no.
- Location: `tests/test_role_worktrees.py:311` (`test_legacy_and_handoff_contracts`, 18 parameter rows) and `tests/test_role_worktrees_entry.py:14-15` (copies the same file into its synthetic repo; 1 test).
- Expected: AC5/AC6/R52 reader trees contain no `.scratch/pilot-roadmap/implementor/`; AC11/R70 a full `tools/check.py` in each reader exits 0 with zero failed/error counts; AC19 new ordinary tests are collected by the unchanged shared check and pass in readers.
- Actual: both tests raise `FileNotFoundError` when the path is absent, so the Python stage in a review/validator tree is non-zero. They pass only in the writer/control checkout.
- Reproductions:
  - L1 (clone with excluded paths removed): `FileNotFoundError: [Errno 2] No such file or directory: '.../clone/.scratch/pilot-roadmap/implementor/H2-integration-handoff.md'` / `19 failed, 167 passed in 102.27s` (18× `test_legacy_and_handoff_contracts[R17..R117]` + `test_R26_R71_R116_shared_and_recorded_h2_collection`).
  - L4 (`git archive 908266c`, `rm -rf .scratch/pilot-roadmap/implementor`): `python -m pytest -q -p no:cacheprovider tests/test_role_worktrees.py -k legacy_and_handoff` -> `18 failed, 168 deselected` (FileNotFoundError); `python -m pytest -q -p no:cacheprovider tests/test_role_worktrees_entry.py` -> `1 failed in 0.14s`.
- All instances: the 18 parametrized cases and the entry test; `git grep` over tests/ and tools/ at 908266c finds no other read of an excluded path.

## Correction instruction

Make all ordinary tests independent of excluded private artifacts. Commit first `test_default_h2_tests_without_private_handoff`: a synthetic public-only source executes all 18 cases and the entry test successfully, with no private path reads. Scope: public synthetic test contracts/fixtures; retain assertions and full collection, no private-file restoration, suite filtering, existing protected edits or actual handoff access.

---

# C4 — BLOCKER

## Finding (merged candidate)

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

## Correction instruction

Use supported isolated npm configuration. Commit first `test_runtime_npm_config_isolation`: exercise real npm config resolution with distinct empty synthetic user/global config locations, plus a controlled Runtime prepare verifying dependency failures still refuse. Expect no double-load error and no ambient credential-config reads. Scope: Node dependency preparation only; preserve locked install, ignored scripts, frozen dependencies and external caches.

---

# C5 — MAJOR

## Finding (merged candidate)

## C5 — Every reader create/refresh refuses at the real head: ADR link into fixed-excluded `implementor/`; refusal names no path
- Lenses: L1 (H2-R1-L1-4), L4 (H2-R1-L4-3), L2 (H2-R1-L2-3 real-repo instance), L3 (observation, not reported as finding). Tag: spec-intent / doc-drift (contract vs repository conflict). Proposed severity: MAJOR (L1) / MINOR (L4, "contract-consistent"); proposed MAJOR as it blocks AC3/AC5/AC6/AC11 on the real repository. **PRE-EXISTING: yes** — `docs/adr/0024-governed-literal-retrieval.md:75` at b662c7a links `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (verified with `git show b662c7a:…`).
- Location: `tools/role_worktrees/projection.py:97-118` with `docs/adr/0024-governed-literal-retrieval.md:75`; `projection.py:107-109` raises `Refused(1,'missing_document_target')`.
- Expected: contract "Docs prerequisites" / R89 / R87: missing or fixed-excluded durable-doc link target refuses with exit 1 and the concrete conflict is reported. Req 1-3 and the objective require reader worktrees for this repository.
- Actual: the code does what R89 says, so reader creation at the real head is impossible until the link or the rule changes (a decision). Also the refusal carries no `path`, so the operator cannot see which document/link caused it. Even if bypassed, the shared `docs` stage in the reader would fail on the absent target.
- Reproductions:
  - L1: `projection.project(cfg,'review',<HEAD sha>)` -> `review refused 1 missing_document_target` (validator the same); link scan at HEAD: only `('docs/adr/0024-governed-literal-retrieval.md', '../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json', 'excl/outside')`.
  - L4 (probe2.py / probe3.py): `review REFUSED 1 missing_document_target None`, `validator REFUSED 1 missing_document_target None`; `EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (only one such link).
- All instances: one link in the repo. (L3 probe `real.py` -> `review REFUSED 1 missing_document_target`.)

## Correction instruction

Report the public source document and safe conflicting path/class while keeping the reader unpublished. Commit first `test_excluded_doc_target_reports_conflict`: synthetic durable doc links to a fixed-excluded synthetic target; exit 1 identifies the document/conflict without opening target bytes. Cover missing and excluded targets and both readers. Scope: diagnostics only; moving/replacing the pre-existing evidence link requires a separately agreed documentation decision, never broaden visibility.

## Product decision (Answerer, binding; supersedes the correction instruction where they differ)

Correct the durable ADR's dependency on the private implementor artifact; do not change the reader exclusion or docs checker. Keep the existing benchmark summary and qualifications in the ADR, and replace the scratch hyperlink with plain historical provenance identifying the artifact as private implementation evidence unavailable in reader projections; do not copy that private report into the public profile. A refusal for any remaining missing/excluded document target must identify the source document and normalized repository-relative target without reading or printing target contents.

Contract row (add):
| R126 | C5 | Real candidate contains ADR 0024 and a durable document with a missing/fixed-excluded local target. | ADR 0024 retains its benchmark facts and limitations without a link requiring private implementation material; otherwise publication exits 1 before ready and reports source document plus repository-relative target, without target contents. Fixed exclusions and docs checks remain unchanged. | AC3, AC5–6, R87, R89 |

CONSTRAINT: The implementor may make this narrow ADR link/provenance correction in H2; the private artifact remains excluded.

Rationale: The pre-existing link now prevents the required real repository workflow. Removing the durable document's dependency fixes the composition problem without weakening reader boundaries or misrepresenting benchmark evidence.

---

# C6 — MAJOR

## Finding (merged candidate)

## C6 — Writer refresh fast-forwards the checkout and rewrites the state record before the revision check
- Lenses: L1 (H2-R1-L1-6), L3 (H2-R1-L3-2). Tag: composition-order / spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/layout.py:176-182` (`git merge --ff-only` and `write_json` precede `self.status`, the first call to `project`).
- Expected: Q17 "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root, exit 1 before checkout"; R111 "Exit 1 before materialization"; R82 refusals leave the tip unchanged.
- Actual: exit 1 `excluded_revision`, but the writer HEAD already moved to the holdout-bearing commit, the holdout file is on disk in the Implementor tree and the record carries the refused SHA; every later `status`/`run`/`refresh`/`remove` then refuses (`validate` -> `excluded_revision`), so the tool cannot retire the role.
- Reproductions:
  - L1 (writer at A, descendant B tracks `.scratch/pilot-roadmap/harness/holdout/x`): `REFUSED 1 excluded_revision` / `writer HEAD moved to b: True holdout file in writer: True` / `record sha is a: False` / `STATUS REFUSED 1 excluded_revision`.
  - L3 (`test_probe.py::test_p1_writer_refresh_to_holdout`): `REFRESH REFUSED 1 excluded_revision` / `writer HEAD 5be42773... b= 5be42773... a= 5f009789...` / `holdout file exists in writer: True` / `STATUS REFUSED 1 excluded_revision`.
- All instances: any `project`-level refusal for the writer (secret-named path, NFC/casefold collision -> `invalid_input` from `snapshot`, non-blob entry) is evaluated after the merge. Readers unaffected (`_prepare` projects first). Test gap: `test_projection_inputs[R111]` covers create only.

## Correction instruction

Validate the requested writer snapshot before branch, checkout or ownership mutation. Commit first `test_writer_refresh_excluded_target_preserves_ready_state`: for both historical roots, refused descendant leaves HEAD, branch, source entries and record at A; status/remove remain usable. Add all snapshot-refusal controls, including normalization collision and unsupported entry type, and permitted tracked secret-name controls from C1. Scope: writer refresh ordering; never read holdout contents or discard commits.

---

# C10 — MINOR

## Finding (merged candidate)

## C10 — `docs/development.md` and `tools/role_worktrees/AGENTS.md` omit contract-required interfaces and policies
- Lenses: L1 (H2-R1-L1-7), L4 (H2-R1-L4-4). Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `docs/development.md:284-322` (H2 section; also lines 38 and 202 unqualified), `tools/role_worktrees/AGENTS.md`.
- Expected: Req 1 "documents which Orca tab uses which path"; AC16 status/docs identify each managed source path and external output path; R17, R73–R77 docs name installed commands incl. the role database run wrapper, role/output policy, concurrency boundary, coordinator recovery (Q7/R65/R98).
- Actual (L4 list): (1) `run -- COMMAND` and `--run-id` exist (`cli.py:23-27`) but docs name only `create/status/refresh/remove` (line 312); (2) no role -> terminal -> source path -> external output path mapping (implementor->implementor, review->review_lead, validator->validator; `layout.py:109` emits it in status); (3) external layout (`<layout>/sources/<role>/<generation>/tree`, `outputs/<role>/<generation>/<run_id>/{stdout.log,result.json,events.jsonl}`, `environments/`, `leases/<role>.active.json`) undocumented; (4) concurrency boundary (separate verified role databases concurrent; review pool shares one lease) not stated and older "sequential" rules at `docs/development.md:38`, `:202` unqualified; (5) no coordinator stale-lease or drift recovery procedure (AGENTS.md says to verify process groups stopped but names no file/procedure; `remove` refuses a drifted generation).
- Reproductions: L1 `grep -n "review_lead" docs/development.md tools/role_worktrees/AGENTS.md` -> no output; L4 `git grep -n -i "recover\|stale\|orphan\|run --\|--run-id\|concurren" 908266c -- docs/development.md tools/role_worktrees/AGENTS.md` -> no H2 recovery, `--run-id` or concurrency text; `git grep -n -i "terminal\|herdr"` in the H2 section only hits the coordinator sentence (line 286) and "five-terminal … roles.json" (line 310).

## Correction instruction

Document actual commands, generation/run paths, role-to-terminal mapping, shared-review lease versus distinct-role concurrency, and safe stale/drift recovery. Commit first an independent documentation-contract check for the required facts and examples, rejecting a synthetic document missing the mapping or concurrency policy. Cover all roles and lifecycle/run/acceptance interfaces. Scope: durable docs/module instructions; exact protected instruction changes require human approval, no coordinator activation claim.

---

# C11 — MINOR

## Finding (merged candidate)

## C11 — Docs rows R17–R19, R73–R77, R117 are asserted only by keyword checks
- Lenses: L1 (H2-R1-L1-8). Tag: test-gap (tests assert the implementation's own reading). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tests/test_role_worktrees.py:309-324`.
- Expected: tests for each contract row.
- Actual: one test checks only that the handoff contains words coordinator/rollback/validator-vote.md/layout.json and that `H2` appears anywhere in `docs/development.md`; R18 checks two literal strings elsewhere; nothing asserts docs name create/refresh/remove/status, schema 1, 65,536/16 bounds, idle-only refresh, the shared review lease or env-reference names.
- Reproduction (L1): remove the whole H2 section from `docs/development.md` except the word "H2"; the test still passes (hunter-described probe; no literal output captured).

## Correction instruction

Replace misleading documentation row attestations with checks against their actual contracts, consolidated with C10. Commit first a mutation control where synthetic docs omit commands/mapping/shared-pool policy and the check fails; complete valid prose passes. Cover R17/R73-R77 and all supported command/role spellings without exact English sentence matching. Scope: meaningful controlled documentation checks, no requirement for exhaustive prose tests or weakening existing assertions.

---

# C14 — BLOCKER

## Finding (merged candidate)

## C14 — Containment checks are lexical and case-sensitive; case aliases defeat them on case-insensitive filesystems
- Lenses: L2 (H2-R1-L2-4). Tag: hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `model.py:99-100` (`overlap`), `:154` (root vs registered worktrees), `:163` (holdout vs root and worktrees), `:191` (`external.is_relative_to(w)`).
- Expected: AC7/AC8/R15 holdout root inside review/validator/implementor/control checkout -> exit 2; R14 alias of an occupied managed path refuses; Q13 reject overlapping/symlinked placements exit 2; AC14 overlapping roots.
- Actual (p12.py, p13.py, macOS where `Path(str(repo).upper()).exists()` is True): `holdout=LAYOUT-ROOT case alias ('ok', <Layout>)  # exact spelling -> Refused 2`; `holdout=repo case alias ('ok', <Layout>)  # exact -> Refused 2`; `root case-alias inside repo ('ok', Config(root=.../REPO/lay ...))  # exact -> Refused 2`; `external input inside repo, case alias ('ok', Config(...))  # exact -> Refused 2`.
- All instances: the four comparison sites above; NFC/NFD aliasing goes through the same string comparisons (not separately probed).

## Correction instruction

Compare actual filesystem identities/ancestry including existing ancestor aliases before accepting placement. Commit first `test_layout_rejects_filesystem_alias_overlap`: samefile case alias is rejected for holdout/control, holdout/layout, layout/control and external-input/control; valid distinct paths remain accepted. Include normalization aliases where the host supports them and symlink controls. Scope: path containment only, preserve literal Git names and allow safely nonexistent reserved roots.

---

# C16 — MINOR

## Finding (merged candidate)

## C16 — Argv credential screen misses `PGPASSWORD=`, `DB_PASSWORD=`, mixed-case/driver URI schemes and false-matches pytest ids
- Lenses: L2 (H2-R1-L2-6). Tag: text-unicode / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `execution.py:43`; also `model.py:82-90` (`absolute`, same regex `\bpassword\s*=`).
- Expected: R101 credential-looking token as extra argv -> exit 2, no launch.
- Actual (p10.py; REJECTED = exit 2, otherwise passed validation and proceeded to `absent`): `'PGPASSWORD=x' passed validation`; `'DB_PASSWORD=x' passed validation`; `'my_password=x' passed validation`; `'PostgreSQL://u:pw@localhost/db' passed validation`; `'postgresql+psycopg://u:pw@localhost/db' passed validation`; `'tests/test_x.py::test[password=1]' REJECTED(2)` (false match).
- All instances: the two regex sites.

## Correction instruction

Recognize finite obvious credential forms consistently at argv and metadata boundaries. Commit first `test_credential_token_spellings`: synthetic PG/DB password assignments, URI scheme case and supported driver variants all exit 2 before admission; documented safe arguments remain accepted. Include sibling absolute/input validators and a deliberate policy test for pytest node IDs. Scope: bounded token recognition, no arbitrary secret scanner, argv echo or child launch.

---

# C17 — MINOR

## Finding (merged candidate)

## C17 — Explicit empty `--run-id ''` is silently replaced by a generated uuid
- Lenses: L2 (H2-R1-L2-7). Tag: hostile-input (explicit input dropped by default). Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/cli.py:46` (`args.run_id or uuid.uuid4().hex`).
- Expected: REVIEW.md "Explicit user input silently dropped or overridden by derived or default behaviour"; `execution.run` validates run id `[A-Za-z0-9_-]{1,64}` exit 2; Q14 dispatch/wait agree on exact path/identity; `--sha ''` and `--layout ''` are refused exit 2.
- Reproduction (p9.py, `cli.run` replaced by a recorder): `'' rc 0 run_id passed: ['eeebe9e47cd54b8884efc7116bbe39cc']` / `'ok-id' rc 0 run_id passed: ['ok-id']`.
- All instances: the one flag.

## Correction instruction

Default only when the flag is omitted; reject explicit empty IDs before mutation. Commit first `test_cli_explicit_empty_run_id`: empty exits 2 and never calls run; omitted produces a valid generated ID; valid supplied IDs survive exactly; invalid/oversize/control forms refuse. Scope: CLI defaulting, preserving routing/run validation and all sibling explicit-value semantics.

---

# C18 — MINOR

## Finding (merged candidate)

## C18 — Lone surrogates in string metadata give exit 1 `unavailable` instead of exit 2 `invalid_input`
- Lenses: L2 (H2-R1-L2-8). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `model.py:82-96` (`absolute` catches only OSError/RuntimeError around `lstat`); reached for `holdout`, `repo`, `roles_file`, `inputs.*.external`.
- Expected: Q11/R104/AC15 invalid/wrong-shape input exit 2 with no traceback.
- Reproduction (p2.py, CLI `status`): `surrogate holdout (1, '', '{"origin":"tool","status":"unavailable","code":1}')`; `repo (1, ...unavailable...)`; `roles_file (1, ...)`; `external (1, ...)`. Library callers of `Config.load` see a raw `UnicodeEncodeError`.
- All instances: the four fields above.

## Correction instruction

Reject unencodable Unicode metadata at its boundary with sanitized exit 2. Commit first `test_metadata_lone_surrogates_exit_two`: each path field plus selected/terminal strings gets lone high/low surrogate inputs; no raw exceptions or mutation; valid CJK/accent/emoji controls pass. Scope: bounded metadata validation and consistent CLI classification, preserve operational ENAMETOOLONG exit 1.

---

# C19 — MINOR

## Finding (merged candidate)

## C19 — A named pipe at `layout.json` (or state / roles file) makes every command hang
- Lenses: L2 (H2-R1-L2-9). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `model.py:51` (`os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` blocks on a FIFO before the `S_ISREG` check); `cli.py:34` (`exists()` precedes it).
- Expected: Q12 regular non-symlink file; R11 invalid/empty state exit 2; no hang.
- Reproduction: `mkfifo <dir>/layout.json; timeout 8 python tools/manage_role_worktrees.py status --layout <dir> --role review; echo rc=$?` -> `rc=124` (no output, killed by timeout).
- All instances: same helper reads `state/<role>.json` and `roles.json`.

## Correction instruction

Open metadata without blocking on special files and validate the opened descriptor. Commit first `test_metadata_fifo_refused_promptly`: synthetic FIFO for layout/state/roles returns input exit 2 within a bounded subprocess timeout, with no writer or mutation. Cover directories, symlinks and ordinary bounded files through the same helper. Scope: metadata read port; retain no-follow and size/depth controls.

---

# C20 — MINOR

## Finding (merged candidate)

## C20 — Earlier-vote exclusion matches three basenames only
- Lenses: L2 (H2-R1-L2-10). Tag: text-unicode / hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `projection.py:38` (`name in {'claude-votes.md','validator-vote.md','votes.md'}`).
- Expected: contract profile "interrupted reviews, earlier votes and other role lessons override selection"; Q1/R83 forbidden siblings absent.
- Actual (p15.py, p16.py): `reviews/H1-r4/votes/C1-claude-1.md False`; `reviews/H2-r0/vote-validator.md False`; `earlier vote visible in review tree: True | sibling claude-votes.md visible: False`. Exposure requires an explicit selection by the layout author (default-deny hides unselected files).
- All instances: any file under a `votes/` directory, names like `vote-validator.md`.

## Correction instruction

Exclude recognized vote directories/artifacts regardless of explicit selection. Commit first `test_earlier_vote_selection_refused`: synthetic votes/ nested file, vote-validator.md and canonical basenames in both reader profiles give exit 2 and preserve prior ready generation; neutral selected handoffs remain supported. Cover normalized role-root spellings and aliases under the finite agreed vote naming convention. Scope: review-artifact profile only; do not ban public generic voter templates or unrelated neutral files.

---

# C21 — MINOR

## Finding (merged candidate)

## C21 — Lifecycle status/create/refresh output lacks `schema_version`; run child/signal results lack `status`
- Lenses: L4 (H2-R1-L4-6). Tag: registry-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `layout.py:100-110` (`status()` keys: `role, present, ready, database, sha, read_only, paths, generation, label, credential_env, profile, inputs, lease, terminal`); `execution.py` child/signal results.
- Expected: contract "Interfaces touched": "Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label"; R78; Q9 explicit signal status.
- Actual: no `schema_version` in create/refresh/status JSON (nor in the absent form `{'role','present':False}`); `routing.handoff` and the state file do emit `schema_version: 1`. `run` results carry `origin` but child/signal results have no `status` key.
- Reproduction (L4): `uv run --locked python scratchpad/L4/probe1b.py <scratch>` prints the status dict with the keys above and no `schema_version`.
- All instances: lifecycle status, absent status form, run child/signal results.

## Correction instruction

Emit schema_version=1 consistently for lifecycle status, including absent CLI/Layout responses and create/refresh/remove outputs as applicable. Commit first `test_lifecycle_response_schema`: all role/operation present/absent responses have supported version, stable identity and documented fields; actual child/signal results retain distinct origin and mapped exit. Scope: response schema/callers/tests, not gratuitous duplicate child status fields or altered H1 semantics.

---

# Product-decision items (Answerer, answers/H2-r1-decisions.md; binding)

These were not accepted by vote; the Answerer decided their intent and each requires the correction or evidence stated in its decision. Treat each as an accepted MINOR finding: regression test first, then the change. Where the Validator's conditional correction instruction differs from the decision, the decision governs.

---

# C7 — MINOR (product decision)

## Finding (merged candidate)

## C7 — Any `layout.json` change to a role's inputs/label/credential env yields `drift`, and status, refresh and remove all refuse
- Lenses: L3 (H2-R1-L3-3). Tag: composition-order (explicit configuration vs derived drift). Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `layout.py:56-58` (`config_signature` hashes `inputs[role]` and `roles[role]`), `:62-63` (`validate` -> `drift`), `:52-53` (`state` raises `drift` on a different `credential_env`), `:173-174`/`:198` (`refresh`/`remove` validate before acting).
- Expected: Req 1 (create, refresh, remove); AC3/AC6, G2 (per-round candidates/neutral handoffs delivered as exact selected or external inputs, which change every round); Q5 "Coordinator restores the declared state or explicitly retires/recreates a managed generation"; AC14 remove removes worktree registration and binding.
- Actual: after the operator adds one selected input (or renames the label, or changes the credential env reference), `status`, `refresh` and `remove` all exit 1 `drift`; no tool operation clears it. Updating inputs then refreshing fails at step 1; the reverse order fails because `validate(old)` runs `project(old_sha)` with the new required list (`missing_input`).
- Reproductions (L3): `test_probe.py::test_p2_inputs_change` (review ready at A; `inputs.review.optional` gains `.scratch/pilot-roadmap/harness/REVIEW.md`): `.status REFUSED 1 drift` / `refresh REFUSED 1 drift` / `remove REFUSED 1 drift`. `test_probe2.py::test_q1_label_and_env_change`: `label change status REFUSED 1 drift`, `label change remove REFUSED 1 drift`, `env change status REFUSED 1 drift`, `env change remove REFUSED 1 drift`.
- All instances: label, credential_env, inputs (required/optional/external) for each role including the writer; `run` and `accept` consume `validate` and refuse the same way.
- Note for voters: whether drift-refusing remove is intended (Q5 "coordinator explicitly retires/recreates") is part of what must be decided.

## Product decision

Keep status/run/accept/refresh/remove refusals after the declared role configuration changes. The supported reconfiguration sequence is: retain the old non-secret configuration, wait for the role to become idle, remove under that old configuration, edit inputs/label/credential reference, then create a new generation; if edited prematurely, restore the old configuration first. Document and demonstrate this sequence for each listed configuration class, preserving outputs and refusing active/stale leases; no automatic repair or new reconfiguration command is required.

Contract row (add):
| R127 | C7 | Change inputs, label or credential reference for a managed role; then perform documented retirement/recreation. | Changed configuration refuses existing generation with exit 1 drift. Restoring its old configuration permits idle validated removal; applying new configuration and creating yields a new generation. Outputs remain retained and active/stale leases still block retirement. Documentation instructs removal before editing and restoration after a premature edit. | AC3, AC6, AC12, AC14, R108 |

CONSTRAINT: Reconfiguration uses validated removal with the old configuration followed by creation with the new configuration; changed configuration never authorizes use or deletion of an existing generation.

Rationale: Round-0 Q5 already permits restoring declared state and retiring/recreating. This finite workflow satisfies that obligation without a second authority for lifecycle validation; ordinary content-at-SHA refreshes with unchanged input declarations remain supported.

## Validator's conditional correction instruction (subordinate to the decision)

No correctness change is justified. If accepted as a new product requirement, first commit `test_explicit_profile_reconfigure`: coordinator-approved input/label/env changes atomically produce a new ready generation while retaining evidence and refusing source drift. Cover required/optional/external inputs and every role. Scope and semantics need an explicit reconfiguration decision; do not silently repair drift or weaken Q5.

---

# C8 — MINOR (product decision)

## Finding (merged candidate)

## C8 — `run`/`remove` on an absent role initialise the layout and chmod the layout root to 0555 before refusing
- Lenses: L3 (H2-R1-L3-4). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `layout.py:88-94` (`admission` calls `initialize()`), `:76-86` (`initialize()` creates tool dirs and `self.config.root.chmod(0o555)`), reached from `execution.py:48` before the `absent` refusal at `:50` and from `remove` (`layout.py:195`).
- Expected: R34/AC14 validate before filesystem mutation; refusals leave resources unchanged (AC1, R64).
- Actual (`test_probe2.py::test_q2_run_on_absent_side_effects`): `root mode before 0o755 ['layout.json']` / `run absent REFUSED 1 absent` / `root mode after 0o555 ['environments', 'layout.json', 'leases', 'outputs', 'sources', 'state']` / `cannot add file in layout root: PermissionError`.
- All instances: `run` on absent role; `remove` on absent role. (`status` is correct.)

## Product decision

With valid configuration and an absent role, run exits 1 with absent status and remove succeeds idempotently with exit 0. Neither creates tool directories/state/output nor changes existing permissions or resources; apply this to an uninitialized layout and an initialized layout without that role.

Contract row (add):
| R128 | C8 | Valid configuration names an absent role, in initialized or uninitialized layout; invoke run or remove. | Run exits 1 absent without launching; remove exits 0 absent. Neither initializes layout directories, changes permissions, nor creates/removes state or output artifacts; existing resources remain unchanged. | AC1, AC14, R63–64 |

CONSTRAINT: Absent-role run and remove do not initialize or mutate the layout.

Rationale: An unsuccessful run and an idempotent absent removal should not unexpectedly make an operator's layout directory unwritable. This clarifies lifecycle side effects rather than changing lease or readiness policy.

## Validator's conditional correction instruction (subordinate to the decision)

No fix follows from the cited requirements. If a new no-initialization-on-absent policy is accepted, first commit `test_absent_run_and_remove_preserve_uninitialized_layout`: valid layout, no role; run exits 1 and remove exits 0 with bytes/modes/entries unchanged. Cover all roles and preserve status/help guarantees. Scope: admission ordering only, retaining atomic lifecycle exclusion.

---

# C9 — MINOR (product decision)

## Finding (merged candidate)

## C9 — `routing.handoff` and `execution.run` share `outputs/<role>/<generation>/<id>` with incompatible exclusivity (`run_id_used`)
- Lenses: L3 (H2-R1-L3-5), L4 (H2-R1-L4-5). Tag: registry-drift / composition. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/routing.py:15-18` (directory `outputs/<dispatch_id>/` for `request.txt`/`result.md`); `tools/role_worktrees/execution.py:53-54` (`output.exists()` -> `run_id_used`).
- Expected: R108/Q14 dispatch/wait agree on the exact new completion path and matching generation/dispatch identity; docs/AGENTS do not state the ids must differ.
- Actual: once the coordinator writes `request.txt` at the handoff path, `run --run-id <same dispatch id>` exits 1. Run results are `result.json`, handoff advertises `result.md`, in one directory, with no documented relation.
- Reproductions: L3 `test_probe2.py::test_q3_dispatch_id_vs_run_id` -> `run with dispatch id REFUSED 1 run_id_used`; L4 probe4.py -> `coordinator wrote <tmp>/layout/outputs/review/<generation>/dispatch-1/request.txt` / `run with same id -> 1 run_id_used`.
- Caveat: partly a documentation gap; the spec does not state the intended id relation.

## Product decision

Use `outputs/<role>/<generation>/dispatches/<dispatch_id>/` for request.txt/result.md and `outputs/<role>/<generation>/runs/<run_id>/` for execution logs/result.json/events. Equal identifier strings are permitted across those namespaces; run IDs remain exclusive within their run namespace, and dispatch completion still matches role/generation/dispatch identity. Document that result.json records command execution, while result.md is coordinator-routed worker completion; a dispatch can cite multiple run results and command success alone never completes it.

Contract row (add):
| R129 | C9 | Write a dispatch request, then execute a command using the same identifier string; retry that run ID and inspect old generations. | First execution proceeds in the separate runs namespace, leaving the dispatch request intact; duplicate run ID refuses. Handoff/wait use dispatches namespace and explicit identity; execution result.json is not worker result.md, and old generations cannot complete new dispatches. Coordinator integration and acceptance paths use the same documented layout. | AC7, AC13, AC16, R108 |

CONSTRAINT: Dispatch artifacts and execution artifacts use the distinct namespaces above; all repository callers, acceptance evidence paths and coordinator handoff consumers agree on them.

Rationale: Separate namespaces remove the collision for every identifier without reserving undocumented magic prefixes or building a new orchestration engine. This refines Q14/R108 without changing completion authority or transport ownership.

## Validator's conditional correction instruction (subordinate to the decision)

Choose the ID relation first. Then commit `test_dispatch_and_managed_run_composition`: write request, execute command according to the chosen relation, write matched completion, preserve old evidence, and reject duplicate command runs. Cover every role and refreshed generations. Scope: output namespace contract/routing/execution/docs and coordinator handoff; do not overwrite retained evidence.

---

# C12 — MINOR (product decision)

## Finding (merged candidate)

## C12 — Acceptance evidence omits the lock-separation probe outcome
- Lenses: L1 (H2-R1-L1-9); L4 noted the same as a non-finding. Tag: spec-intent. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/acceptance.py:72-87`.
- Expected: AC10, AC19, R69, R116: acceptance "supplies real lock separation": role acquisitions [true,true,true], fourth review acquisition false, retained as evidence.
- Actual: evidence JSON has only candidate/base SHA, overlap witness and the two run results; the probe inside `database.distinct` is never recorded.
- Reproduction (L1): `grep -n "acquisition\|distinct\|lock" tools/role_worktrees/acceptance.py` returns no match. (L4: enforced implicitly by `database.helper()` refusing before a child starts.)

## Product decision

Acceptance evidence must contain, or immutably reference with a content hash, the actual same-key probe receipt for that acceptance attempt: three named role acquisitions true while held concurrently, fourth review acquisition false, and release/cleanup outcome. Record only non-secret role labels/binding identities and observation identity/time; never DSNs or credential values. Missing, failed or mismatched probe evidence makes acceptance incomplete/nonzero; an existing production probe may supply the receipt without an extra duplicate probe.

Contract row (add):
| R130 | C12 | Provisioned acceptance runs the real same-key lock-separation probe; receipt is present, absent, failed or belongs to another binding/attempt. | Acceptance retains the actual three-true/fourth-review-false observations and cleanup outcome tied to its role bindings/attempt, directly or by hashed immutable reference. Missing/failed/mismatched evidence is incomplete with nonzero exit; child success is not substituted for the receipt. No credentials are recorded. | AC10–11, AC19, R69, R116 |

CONSTRAINT: Successful acceptance retains verifiable actual lock-probe outcomes for its own bindings and attempt, in addition to paired-suite and overlap evidence.

Rationale: Enforcing a prerequisite is useful but does not supply the retained evidence already required by AC10/R69. A small receipt closes that evidentiary gap without new database behavior.

## Validator's conditional correction instruction (subordinate to the decision)

No correction required. If explicit lock attestation is newly requested, first commit `test_acceptance_retains_lock_probe_attestation`: controlled successful controls appear in non-secret evidence; alias/negative-control failure prevents child launch and complete=true. Cover all three bindings and both reader invocations. Scope: evidence protocol only; never replace actual connection probes with labels or expose DSNs.
