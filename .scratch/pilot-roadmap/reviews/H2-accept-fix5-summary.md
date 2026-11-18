# H2-accept-fix5 summary (H2-A6)

- **tools/role_worktrees/runtime.py:**
  - `managed_environment` drops `VIRTUAL_ENV`, `CONDA_PREFIX`, `UV_PROJECT`, `UV_WORKING_DIRECTORY`, `UV_PYTHON` and `UV_PROJECT_ENVIRONMENT` (new `SELECTIONS` tuple), in addition to the existing `OVERRIDES`.
  - `Runtime.prepare` returns a step that repeats its captured `uv sync --locked --no-config --project <source>` with the same uv environment. A failure in that step refuses `dependency_setup`.
- **tools/role_worktrees/layout.py:** `_prepare` calls the returned step, when there is one, after the reader permission change and before publication.
- **docs/development.md:** the managed-dependency paragraph describes the post-freeze re-sync, the removed variables and the requirement that frames account for every log byte.
- **tests/test_role_worktrees_evidence.py (new), 10 cases:**
  - managed runs over a synthetic layout with a uv-shaped stand-in child, whose evidence is checked by `tools.h1.evidence.outcomes`
  - the environment-variable removal
  - the returned re-sync step
- **Observed attempt-3 log prefix (583 bytes):** a 299-byte uv VIRTUAL_ENV warning, and 284 bytes of uv reinstall lines. uv compares the ctime of `pyproject.toml`/`src`, which the reader permission change updates after the prepare-time sync.
- **Results:**
  - Regression: 10 failed at 9fc04d7, 10 passed at 3702f58.
  - tests/test_role_worktrees*.py: 860 passed.
  - Recorder at 3702f58 against base b662c7a: exit 0, 3108 Python passed, 49 Node passed, guard clean. Record `.scratch/pilot-roadmap/harness/check-records/3702f581ecd7-1795015855480280000-6e056d398d5f4828bd64f52b0747d423.json`.
- **Managed proof run:** replaced by acceptance attempt 4 (coordinator decision).
- **Contract note:** AC18 states dependencies are prepared before freezing. The re-sync runs after the freeze and writes only to the external environment and cache.
- **Commits on integration/pilot-roadmap:** ad0f289 (test), 3702f58 (fix), followed by this record commit.
