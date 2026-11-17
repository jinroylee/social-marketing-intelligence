# H2 round 1 — hunter L4 (contracts and drift) findings

Head 908266c, range b662c7a..908266c (non-.scratch). Probes live in the scratchpad `.../scratchpad/L4/` (outside the repo).
Not reported: the two expected PROTECTED_CHANGE diagnostics; pending activation/provisioning/approval/acceptance run.
Decided list: none.

Summary: 6 findings. H2-R1-L4-1 and -2 are BLOCKER (the real repository cannot satisfy AC2 or AC11 under this code/test set), -3 is a contract-consistent real-repo conflict that R87 asks to report, -4/-5/-6 are MINOR.

---

## H2-R1-L4-1 — registry-drift / doc-drift — BLOCKER
Writer create/status/refresh refuse any revision that tracks a secret-named file; this repository tracks `.env.example`.

- Location: `tools/role_worktrees/projection.py:74-76` (`project()` for role `implementor`: `any(excluded(p, role) or any(secret_path(c) ...))` -> `Refused(1,'excluded_revision')`). Also reached by `layout.py` `validate()` (writer branch calls `project(...)`) so `status`, `run`, `refresh`, `remove` of a writer also refuse.
- Expected: contract Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; Q17/R111/AC2 — a managed writer refuses only for tracked entries under the two historical holdout roots; "Holdout-free current tip remains supported". `docs/development.md:314` states only "Managed writer revisions containing tracked historical holdouts refuse".
- Actual: writer role has a second, undocumented refusal class (any path component matching the reader secret-name set). `git ls-files -- .env.example` prints `.env.example` (tracked, no holdout dir tracked), so create at the real repository tip exits 1 (`excluded_revision`). The reader secret rule was applied to the writer.
- Reproduction (temporary repo with one extra tracked `.env.example`, branch integration/pilot-roadmap at HEAD, detached control; probe `scratchpad/L4/probe1.py`):
  ```
  $ uv run --locked python scratchpad/L4/probe1.py <scratch>
  REFUSED 1 excluded_revision
  ```
  Same fixture without the `.env.example` line (`probe1b.py`): `{'role': 'implementor', 'present': True, 'ready': True, ... 'read_only': False ...}`.
  Real tree: `uv run --locked python scratchpad/L4/probe2.py` (read-only `git ls-tree`/`cat-file` against 908266c, no worktree created) prints `implementor REFUSED 1 excluded_revision None`.
- Tests: no fixture tracks a secret-named file for the writer, so no test covers it (`tests/test_role_worktrees.py` R51/R91 are reader-only).
- Other instances: same line also blocks writer `status/refresh/remove/run` after any later revision adds such a file.

## H2-R1-L4-2 — registry-drift (visibility profile vs tests) — BLOCKER
New default-collected tests read a path that the review/validator profile removes, so the full shared check fails inside a reader tree (AC11 cannot pass).

- Locations: `tests/test_role_worktrees.py:311` (`(ROOT/'.scratch/pilot-roadmap/implementor/H2-integration-handoff.md').read_text()` inside `test_legacy_and_handoff_contracts`, 18 parameter rows) and `tests/test_role_worktrees_entry.py:14` (`(ROOT/name).read_bytes()` for the same path, 1 test).
- Expected: AC5/AC6/R52 — readers contain no `.scratch/pilot-roadmap/implementor/`; AC11/R70 — a full `tools/check.py` in each reader tree exits 0 with zero failed/error counts; AC19 — new ordinary tests collected by the unchanged shared check. The profile (`projection.py` `PRIVATE`) and the tests disagree about what exists in a reader tree.
- Actual: in a reader tree both test files fail with FileNotFoundError (19 failures; the whole Python stage would be nonzero).
- Reproduction (reader-equivalent: `git archive 908266c`, then `rm -rf .scratch/pilot-roadmap/implementor`, no DB needed by these tests):
  ```
  $ cd scratchpad/L4/reader && python -m pytest -q -p no:cacheprovider tests/test_role_worktrees.py -k legacy_and_handoff
  ... 18 failed, 168 deselected
  E  FileNotFoundError: [Errno 2] No such file or directory: '.../reader/.scratch/pilot-roadmap/implementor/H2-integration-handoff.md'
  $ python -m pytest -q -p no:cacheprovider tests/test_role_worktrees_entry.py
  1 failed in 0.14s   (same FileNotFoundError)
  ```
- Instances: the two lines above; no other tests/tools read an excluded path (`git grep` over tests/ and tools/ at 908266c).
- Note: the 19 tests also pass only in the writer/control checkout, so the two-reader acceptance (AC11, R70) would record Python failures regardless of provisioning.

## H2-R1-L4-3 — doc-drift / real-repo conflict (R87 report) — MINOR (contract-consistent behaviour; blocks acceptance)
Readers cannot be published from the real repository at the review head: a durable doc links into the fixed-excluded `implementor/` root.

- Location: `docs/adr/0024-governed-literal-retrieval.md:75` links `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (PRE-EXISTING at b662c7a). `projection.py:107-109` correctly raises `Refused(1,'missing_document_target')` per R89/Q1 ("missing or fixed-excluded targets refuse publication with exit 1").
- Expected: contract says refuse and report the concrete blocker; no code deviation. Reported because it makes AC3/AC11 impossible on the real repo until the coordinator/operator resolves the link (and `tools/check_docs.py` would also fail in a reader that lacks the target).
- Reproduction: `uv run --locked python scratchpad/L4/probe2.py` -> `review REFUSED 1 missing_document_target None`, `validator REFUSED 1 missing_document_target None`; `probe3.py` -> `EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (only one such link).
- The refusal carries no `path`, so the operator cannot see which document/link caused it (only `status: missing_document_target`).

## H2-R1-L4-4 — doc-drift — MINOR
`docs/development.md` H2 section omits contract-required public interfaces and policies that the code has.

Checked against R17, R73-R77, AC16, AC19, spec Requirement 1 ("documents which Orca tab uses which path"). Missing at `docs/development.md:286-322` and in `tools/role_worktrees/AGENTS.md`:
1. The `run -- COMMAND` operation and `--run-id` option exist (`cli.py:23-27`, `--help` lists `run` and `--run-id`) but docs name only `create`, `status`, `refresh`, `remove` (line 312). R17 requires docs to name the installed commands including the role database run wrapper.
2. No role -> herdr terminal -> source path -> external output path mapping (implementor->implementor, review->review_lead, validator->validator; `layout.py:109` emits it in status). `git grep -n -i "terminal\|herdr"` in the H2 section only hits the coordinator sentence (line 286) and "five-terminal ... roles.json" (line 310). AC16/spec Req. 1.
3. External path layout is undocumented (`<layout>/sources/<role>/<generation>/tree`, `outputs/<role>/<generation>/<run_id>/{stdout.log,result.json,events.jsonl}`, `environments/`, `leases/<role>.active.json`); R76 "external role report/completion locations".
4. The concurrency boundary (R75, AC12, AC19) is not stated: nothing says separate verified role databases may run database tests concurrently, or that all review-pool jobs (lead/hunters/voters) share one lease. The older rules `docs/development.md:38` ("Run these commands sequentially against one database ... parallel suite processes can interfere") and `:202` ("Run PostgreSQL suites sequentially") are not qualified for the managed case.
5. No documented coordinator recovery: Q7/R65/R98 require "documented coordinator recovery" after verifying the process groups stopped; `AGENTS.md` says "Coordinator recovery must verify all recorded process groups have stopped before removing a stale lease" but names no file or procedure (the ownership file is `<layout>/leases/<role>.active.json`), and docs say only "no age/PID-only reclamation". `remove` also refuses a drifted generation (`layout.py` `validate()` before `_remove_source`), so the Q5 "explicitly retires/recreates" path is not documented either.
- Reproduction: `git grep -n -i "recover\|stale\|orphan\|run --\|--run-id\|concurren" 908266c -- docs/development.md tools/role_worktrees/AGENTS.md` returns no H2 recovery, `--run-id`, or concurrency text in the H2 section.

## H2-R1-L4-5 — registry-drift — MINOR
`routing.handoff()` and `execution.run()` use the same directory namespace with incompatible exclusivity rules.

- Locations: `routing.py:15` `directory=Path(status['paths']['outputs'])/dispatch_id` (request.txt/result.md); `execution.py:54` `if output.exists(): raise Refused(1,'run_id_used')` with `output=outputs/<run_id>`.
- Expected: R108/Q14 unique generation/dispatch path where dispatch writes request and wait reads result; a managed run for that dispatch uses the same ID.
- Actual: after the coordinator writes the request file at the handoff `request` path, `run --run-id <same dispatch id>` refuses.
- Reproduction (`scratchpad/L4/probe4.py`):
  ```
  coordinator wrote <tmp>/layout/outputs/review/<generation>/dispatch-1/request.txt
  run with same id -> 1 run_id_used
  ```
- Neither docs nor AGENTS.md says the run ID must differ from the dispatch ID; the run result file is `result.json` while handoff advertises `result.md`, so two result names live in one directory with no documented relationship.

## H2-R1-L4-6 — registry-drift — MINOR
Lifecycle status output lacks the schema version the contract says it carries.

- Location: `layout.py:100-110` (`status()` returns `role, present, ready, database, sha, read_only, paths, generation, label, credential_env, profile, inputs, lease, terminal`; no `schema_version`); contrast `routing.handoff` and the state file, which do emit `schema_version: 1`.
- Expected: contract "Interfaces touched": "Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label"; R78 "status ... consume" schema 1 consistently.
- Actual: `create/refresh/status` JSON printed by the CLI has no `schema_version`; downstream consumers (coordinator) cannot version-check it. Also the `{'role','present':False}` absent form has none.
- Reproduction: `uv run --locked python scratchpad/L4/probe1b.py <scratch>` prints the status dict (keys above, no `schema_version`).
- Related shape inconsistency: `run` results carry `origin` but only tool/launch results carry `status` (`execution.py` child/signal results have no `status` key), while Q9 asks for an "explicit signal status".

---

## Probes run (no findings beyond the above)
- `--help` for both entry points exit 0; options match docs (`--layout --role --sha --run-id`; `--layout --base --sha`). `status` with absent layout -> `{"present": false, "role": "review"}`, exit 0 (R34).
- Layout example in `docs/development.md` vs `Config.load` shape: keys, role names, `inputs.review|validator` with `required/optional/external`, roles_file equality: agree.
- Connection-key allowlist (`database.KEYS`) vs docs: agree. Env scrub list (`runtime.OVERRIDES` + `UV_NO_ENV_FILE`) vs docs: agree. ROLES/TERMINALS, 65,536/16 bounds, CI `timeout-minutes: 30`, PostgreSQL 16, Node >=22 vs docs/R18: agree. `tools/role_worktrees/CLAUDE.md -> AGENTS.md` relative symlink: present.
- Acceptance driver: uses `load_frames`, `outcomes` (3-tuple), `file_hash` with the signatures in `tools/h1/evidence.py`; its command uses `--base` and `--events-file` that `tools/check.py` defines; completion criteria are covered by `outcomes()` success rule (7 stages, zero failed/errors/deselected/cancelled). Note (not a finding): acceptance evidence does not itself record the per-role advisory-lock probe result (R69/R116); it is only enforced implicitly by `database.helper()` refusing before a child starts.
