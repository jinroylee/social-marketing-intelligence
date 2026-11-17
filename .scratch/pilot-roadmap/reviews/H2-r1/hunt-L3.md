# H2 round 1, hunter L3 (composition and regression)

Review head `d32da9c` (product `058ea0e`). All probes are outside the repo, in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/371f25b2-8de0-4940-8052-f614f62b2f46/scratchpad/hunt-L3/`
(`test_probe.py`, `test_probe2.py`, `real3.py`; they import the fixtures of `tests/test_role_worktrees.py`, temporary repositories only, no database, no real layout).
Run form: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:. uv run --locked pytest -p no:cacheprovider -q -s <probe>`.
No existing caller changed (diff is additions only: 18 files, +1989/-0); the regression surface is therefore the composition of the new profile/config/lifecycle parts with each other and with the real repository content.

## H2-R1-L3-1  BLOCKER  composition-order / behaviour-change
Writer role is refused on the real repository because the reader secret-name exclusion is applied to the writer.
- Location: `tools/role_worktrees/projection.py:30-35` (`excluded()` runs `secret_path` on every component before the `role == 'implementor'` branch) and `:74-77` (`project()` raises `excluded_revision` for the writer when any path is `excluded`).
- Expected: Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; Q17/R111/AC2: a managed writer is refused only when the revision tracks entries under the historical holdout roots; R35/R112: create at the existing free branch tip with matching full SHA succeeds. The product's own tracked `.env.example` (a template, documented in `docs/user-guide.md:47`) must not block the writer.
- Actual: `excluded(p,'implementor')` is true for any tracked `.env*` name, so `project(...,'implementor',sha)` raises `Refused(1,'excluded_revision')` at the real tip, and at the ticket baseline. `create` (`layout.py:130`), `status`/`run`/`refresh`/`remove` (`validate`, `layout.py:67`) all go through it, so the writer can never be created at the real revision, and a writer that commits any `.env*`/`credentials.json`/`auth.json`/`id_rsa` file becomes un-statusable, un-runnable and un-removable (probe P3 below).
- Reproduction (real repository, read-only git objects):
  `PYTHONPATH=. uv run --locked python .../hunt-L3/real3.py` ->
  `d32da9c ['.env.example']` and `b662c7a ['.env.example']` (list of paths for which `excluded(p,'implementor')` is true; no holdout path is tracked: `git ls-tree -r --name-only HEAD | grep -c "pilot-roadmap/\(harness/\)\?holdout"` -> `0`).
  `project()` over the real HEAD with the three roles: `implementor REFUSED 1 excluded_revision None`.
  Fixture variant (`test_probe.py::test_p3_writer_secretlike_commit`): writer created at tip, one commit adding `.env.example`, then `status` -> `STATUS REFUSED 1 excluded_revision`.
- Why tests miss it: the fixture repo has no tracked `.env*` file at the writer tip.
- Other instances in the class: same cause refuses `credentials.json`, `.credentials.json`, `auth.json`, `id_rsa`, `id_ed25519` at any depth and any `.envrc`/`.env.d/*` for the writer; writer `validate()` additionally re-runs the whole check on each `status`/`run`/`remove`.

## H2-R1-L3-2  MAJOR  composition-order
Writer refresh advances the checkout before the revision check; a holdout-bearing target is merged and then refused.
- Location: `tools/role_worktrees/layout.py:176-182` (`merge --ff-only` and `write_json` happen before `self.status`, which is the first call to `project`); no `project(...)` call precedes the merge.
- Expected: Q17 "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root, exit 1 before checkout"; R111 "Exit 1 before materialization"; R82 refresh refusals leave the tip unchanged.
- Actual: exit 1 `excluded_revision`, but the writer worktree HEAD has already moved to the holdout-bearing commit, the holdout file is on disk in the writer tree, and the state record already carries the new SHA. Every later `status`/`run`/`refresh`/`remove` then refuses (`validate` -> `excluded_revision`), so the role cannot be retired by the tool.
- Reproduction (`test_probe.py::test_p1_writer_refresh_to_holdout`, temporary repo, writer at A, commit B adds `.scratch/pilot-roadmap/harness/holdout/x.py`):
  ```
  REFRESH REFUSED 1 excluded_revision
  writer HEAD 5be42773... b= 5be42773... a= 5f009789...
  holdout file exists in writer: True
  STATUS REFUSED 1 excluded_revision
  ```
- Other instances: the same ordering applies to any `project`-level refusal for the writer (secret-named path, NFC/casefold collision -> `invalid_input` from `snapshot`, non-blob entry): none is checked before `git merge`. Readers are not affected (`_prepare` projects first).

## H2-R1-L3-3  MAJOR  composition-order (explicit configuration vs derived drift)
Any change to the operator's `layout.json` for a role (inputs, label, credential env name) makes that role's ready state "drift", and refresh and remove both validate first, so the only lifecycle operations that could fix it also refuse. Per-round neutral inputs cannot be changed through the tool.
- Location: `layout.py:56-58` (`config_signature` hashes `inputs[role]` and `roles[role]`), `layout.py:62-63` (`validate` -> `drift`), `layout.py:52-53` (`state` raises `drift` on a different `credential_env`), `layout.py:173-174`/`198` (`refresh` and `remove` call `validate`/`state` before acting).
- Expected: spec requirement 1 (create, refresh and remove); AC3/AC6 and G2 (current candidates/neutral handoffs are delivered as exact selected or external inputs, which change every round); Q5 "Coordinator restores the declared state or explicitly retires/recreates a managed generation"; AC14 remove "removes its worktree registration and binding". A tool path must exist to retire or refresh a generation after the declared inputs changed.
- Actual: after the operator adds one selected input (or renames the non-secret label, or changes the credential env reference), `status`, `refresh` and `remove` all exit 1 `drift`; there is no tool operation that clears it (the manual alternative is deleting external state and running `git worktree` by hand). The natural round workflow (add the new handoff to `inputs`, then `refresh` to the new SHA that contains it) fails at the first step; the reverse order fails because `validate(old)` runs `project(old_sha)` with the new required list and the new file is `missing_input` at the old SHA.
- Reproduction (`test_probe.py::test_p2_inputs_change`, review ready at A, then `inputs.review.optional` gains `.scratch/pilot-roadmap/harness/REVIEW.md`):
  ```
  .status REFUSED 1 drift
  refresh REFUSED 1 drift
  remove REFUSED 1 drift
  ```
  `test_probe2.py::test_q1_label_and_env_change` (validator ready, label then credential_env changed):
  ```
  label change status REFUSED 1 drift
  label change remove REFUSED 1 drift
  env change status REFUSED 1 drift
  env change remove REFUSED 1 drift
  ```
- Other instances: the writer (`implementor`) is affected through its label/credential_env as well; `run` and `accept` consume `validate` and refuse the same way.

## H2-R1-L3-4  MINOR  behaviour-change (side effect on refusal paths)
`run` and `remove` on a role with no ready state initialize the layout and make the layout root read-only (mode 0555).
- Location: `layout.py:88-94` (`admission` calls `initialize()` when `leases/` is absent; `initialize()` creates the tool directories and `self.config.root.chmod(0o555)`, `layout.py:76-86`), reached from `execution.run` (`execution.py:48`) before the absent-state refusal at `:50`, and from `remove` (`layout.py:195`).
- Expected: R34/AC14 "validate full bounded metadata before filesystem mutation"; refusals leave resources unchanged (AC1, R64); status reports absent without mutation (status is correct).
- Actual: `run` that refuses with `absent` (exit 1) has created `environments leases outputs sources state` and changed the layout root to 0555; the operator cannot then add files in the root (for example an atomic replace of `layout.json`, which compounds finding 3).
- Reproduction (`test_probe2.py::test_q2_run_on_absent_side_effects`):
  ```
  root mode before 0o755 ['layout.json']
  run absent REFUSED 1 absent
  root mode after 0o555 ['environments', 'layout.json', 'leases', 'outputs', 'sources', 'state']
  cannot add file in layout root: PermissionError
  ```
- Other instances: `remove` on an absent role (reached through `admission`) does the same.

## H2-R1-L3-5  MINOR  composition-order (identifier reuse between routing facts and run)
The routing facts place `request.txt`/`result.md` in `outputs/<dispatch_id>/`, while `run` refuses when `outputs/<run_id>/` already exists, so one identifier cannot serve both a dispatch and a managed run.
- Location: `routing.py:15-18` (directory `outputs/<dispatch_id>/`), `execution.py:53-54` (`output.exists()` -> `run_id_used`).
- Expected: R108/Q14 "dispatch/wait agree on the exact new completion path and matching generation/dispatch identity"; routing facts and run outputs belong to the same generation/dispatch namespace. The documents do not say the identifiers must differ.
- Actual: once the coordinator writes the dispatch request, `run --run-id <dispatch_id>` exits 1.
- Reproduction (`test_probe2.py::test_q3_dispatch_id_vs_run_id`): `run with dispatch id REFUSED 1 run_id_used`.
- Caveat: partly a documentation gap; reported as MINOR because the spec does not state the intended id relation, and the coordinator may use distinct ids.

## Observations (not findings)
- Reader publication at the real head refuses with `missing_document_target` because `docs/adr/0024-governed-literal-retrieval.md:75` links to `.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (fixed-excluded). This is the contract-specified behaviour (R89/R87, G02) and the concrete existing-code incompatibility Q-clauses ask to be reported; the tool behaves as specified. Probe: `real.py` -> `review REFUSED 1 missing_document_target`.
- Environment composition (`database.environment` -> `managed_environment` -> `reader_environment` overlay, `execution.py:55-59`) and the exit-status/argv composition in `cli.main` were read and show no dropped explicit input; the three-binding requirement means a run of any role needs all three credential variables present (consistent with AC9/AC10).
- No existing caller changed behaviour (additive diff); `tests/conftest.py` DSN selection, `tools/check.py` and H1 modules are untouched.
