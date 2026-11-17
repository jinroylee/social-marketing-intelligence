# H2 round 1 — items for the Answerer

Tally (tools/tally.py, reviews/H2-r1/tally.txt): C1 ACCEPT; C2 ACCEPT; C3 ACCEPT; C4 ACCEPT; C5 ACCEPT; C6 ACCEPT; C7 ANSWERER; C8 ANSWERER; C9 ANSWERER; C10 ACCEPT; C11 ACCEPT; C12 ANSWERER; C13 REJECT; C14 ACCEPT; C15 REJECT; C16 ACCEPT; C17 ACCEPT; C18 ACCEPT; C19 ACCEPT; C20 ACCEPT; C21 ACCEPT.

## Item C5 — PRE-EXISTING scope question (accepted as REAL)

The link at `docs/adr/0024-governed-literal-retrieval.md:75` is present at the baseline b662c7a; the H2 reader refusal it triggers is new. Decide whether correcting this in H2 is in scope, and which intended behaviour applies (for example, the durable document stops linking into `.scratch/pilot-roadmap/implementor/`, or reader publication treats such links differently, or both; and whether the refusal must name the path).

Candidate text (from reviews/H2-r1/candidates.md):

## C5 — Every reader create/refresh refuses at the real head: ADR link into fixed-excluded `implementor/`; refusal names no path
- Lenses: L1 (H2-R1-L1-4), L4 (H2-R1-L4-3), L2 (H2-R1-L2-3 real-repo instance), L3 (observation, not reported as finding). Tag: spec-intent / doc-drift (contract vs repository conflict). Proposed severity: MAJOR (L1) / MINOR (L4, "contract-consistent"); proposed MAJOR as it blocks AC3/AC5/AC6/AC11 on the real repository. **PRE-EXISTING: yes** — `docs/adr/0024-governed-literal-retrieval.md:75` at b662c7a links `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (verified with `git show b662c7a:…`).
- Location: `tools/role_worktrees/projection.py:97-118` with `docs/adr/0024-governed-literal-retrieval.md:75`; `projection.py:107-109` raises `Refused(1,'missing_document_target')`.
- Expected: contract "Docs prerequisites" / R89 / R87: missing or fixed-excluded durable-doc link target refuses with exit 1 and the concrete conflict is reported. Req 1-3 and the objective require reader worktrees for this repository.
- Actual: the code does what R89 says, so reader creation at the real head is impossible until the link or the rule changes (a decision). Also the refusal carries no `path`, so the operator cannot see which document/link caused it. Even if bypassed, the shared `docs` stage in the reader would fail on the absent target.
- Reproductions:
  - L1: `projection.project(cfg,'review',<HEAD sha>)` -> `review refused 1 missing_document_target` (validator the same); link scan at HEAD: only `('docs/adr/0024-governed-literal-retrieval.md', '../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json', 'excl/outside')`.
  - L4 (probe2.py / probe3.py): `review REFUSED 1 missing_document_target None`, `validator REFUSED 1 missing_document_target None`; `EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (only one such link).
- All instances: one link in the repo. (L3 probe `real.py` -> `review REFUSED 1 missing_document_target`.)

## Item C7 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 2, 'NOT REAL': 1} claude-1=PRODUCT DECISION/MINOR/repro claude-2=PRODUCT DECISION/MINOR/repro validator=NOT REAL/N/A/repro

Candidate text (from reviews/H2-r1/candidates.md):

## C7 — Any `layout.json` change to a role's inputs/label/credential env yields `drift`, and status, refresh and remove all refuse
- Lenses: L3 (H2-R1-L3-3). Tag: composition-order (explicit configuration vs derived drift). Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `layout.py:56-58` (`config_signature` hashes `inputs[role]` and `roles[role]`), `:62-63` (`validate` -> `drift`), `:52-53` (`state` raises `drift` on a different `credential_env`), `:173-174`/`:198` (`refresh`/`remove` validate before acting).
- Expected: Req 1 (create, refresh, remove); AC3/AC6, G2 (per-round candidates/neutral handoffs delivered as exact selected or external inputs, which change every round); Q5 "Coordinator restores the declared state or explicitly retires/recreates a managed generation"; AC14 remove removes worktree registration and binding.
- Actual: after the operator adds one selected input (or renames the label, or changes the credential env reference), `status`, `refresh` and `remove` all exit 1 `drift`; no tool operation clears it. Updating inputs then refreshing fails at step 1; the reverse order fails because `validate(old)` runs `project(old_sha)` with the new required list (`missing_input`).
- Reproductions (L3): `test_probe.py::test_p2_inputs_change` (review ready at A; `inputs.review.optional` gains `.scratch/pilot-roadmap/harness/REVIEW.md`): `.status REFUSED 1 drift` / `refresh REFUSED 1 drift` / `remove REFUSED 1 drift`. `test_probe2.py::test_q1_label_and_env_change`: `label change status REFUSED 1 drift`, `label change remove REFUSED 1 drift`, `env change status REFUSED 1 drift`, `env change remove REFUSED 1 drift`.
- All instances: label, credential_env, inputs (required/optional/external) for each role including the writer; `run` and `accept` consume `validate` and refuse the same way.
- Note for voters: whether drift-refusing remove is intended (Q5 "coordinator explicitly retires/recreates") is part of what must be decided.

## Item C8 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 1, 'NOT REAL': 2} claude-1=PRODUCT DECISION/MINOR/repro claude-2=NOT REAL/MINOR/repro validator=NOT REAL/N/A/repro

Candidate text (from reviews/H2-r1/candidates.md):

## C8 — `run`/`remove` on an absent role initialise the layout and chmod the layout root to 0555 before refusing
- Lenses: L3 (H2-R1-L3-4). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `layout.py:88-94` (`admission` calls `initialize()`), `:76-86` (`initialize()` creates tool dirs and `self.config.root.chmod(0o555)`), reached from `execution.py:48` before the `absent` refusal at `:50` and from `remove` (`layout.py:195`).
- Expected: R34/AC14 validate before filesystem mutation; refusals leave resources unchanged (AC1, R64).
- Actual (`test_probe2.py::test_q2_run_on_absent_side_effects`): `root mode before 0o755 ['layout.json']` / `run absent REFUSED 1 absent` / `root mode after 0o555 ['environments', 'layout.json', 'leases', 'outputs', 'sources', 'state']` / `cannot add file in layout root: PermissionError`.
- All instances: `run` on absent role; `remove` on absent role. (`status` is correct.)

## Item C9 — PRODUCT DECISION vote

Votes: {'NOT REAL': 1, 'PRODUCT DECISION': 2} claude-1=NOT REAL/MINOR/repro claude-2=PRODUCT DECISION/MINOR/repro validator=PRODUCT DECISION/MINOR/repro

Candidate text (from reviews/H2-r1/candidates.md):

## C9 — `routing.handoff` and `execution.run` share `outputs/<role>/<generation>/<id>` with incompatible exclusivity (`run_id_used`)
- Lenses: L3 (H2-R1-L3-5), L4 (H2-R1-L4-5). Tag: registry-drift / composition. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/routing.py:15-18` (directory `outputs/<dispatch_id>/` for `request.txt`/`result.md`); `tools/role_worktrees/execution.py:53-54` (`output.exists()` -> `run_id_used`).
- Expected: R108/Q14 dispatch/wait agree on the exact new completion path and matching generation/dispatch identity; docs/AGENTS do not state the ids must differ.
- Actual: once the coordinator writes `request.txt` at the handoff path, `run --run-id <same dispatch id>` exits 1. Run results are `result.json`, handoff advertises `result.md`, in one directory, with no documented relation.
- Reproductions: L3 `test_probe2.py::test_q3_dispatch_id_vs_run_id` -> `run with dispatch id REFUSED 1 run_id_used`; L4 probe4.py -> `coordinator wrote <tmp>/layout/outputs/review/<generation>/dispatch-1/request.txt` / `run with same id -> 1 run_id_used`.
- Caveat: partly a documentation gap; the spec does not state the intended id relation.

## Item C12 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 1, 'NOT REAL': 2} claude-1=PRODUCT DECISION/MINOR/repro claude-2=NOT REAL/MINOR/repro validator=NOT REAL/N/A/repro

Candidate text (from reviews/H2-r1/candidates.md):

## C12 — Acceptance evidence omits the lock-separation probe outcome
- Lenses: L1 (H2-R1-L1-9); L4 noted the same as a non-finding. Tag: spec-intent. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/role_worktrees/acceptance.py:72-87`.
- Expected: AC10, AC19, R69, R116: acceptance "supplies real lock separation": role acquisitions [true,true,true], fourth review acquisition false, retained as evidence.
- Actual: evidence JSON has only candidate/base SHA, overlap witness and the two run results; the probe inside `database.distinct` is never recorded.
- Reproduction (L1): `grep -n "acquisition\|distinct\|lock" tools/role_worktrees/acceptance.py` returns no match. (L4: enforced implicitly by `database.helper()` refusing before a child starts.)
