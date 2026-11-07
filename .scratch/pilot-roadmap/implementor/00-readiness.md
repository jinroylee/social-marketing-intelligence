# Implementor readiness

The goal is to confirm the implementor's communication, role contract, skill availability, and local verification prerequisites before the first roadmap ticket.

Observed on 2026-11-07 at 11:35 KST in `/Users/makinarocks/workspace/personal/social-marketing-intelligence`.

## Result

The readiness task is complete. Static checks pass. PostgreSQL is unavailable at the configured local default, and Compose reports no running PostgreSQL service. No application code changed, no service was started, and the full suite was not run.

## Role contract acknowledged

I received and read the dispatch for task `task_3c2064e64ba4`, dispatch `ctx_47d4044a5c67`. I acknowledge the standing contract.

- Implement assigned specs from `implementation-roadmap/specs/`, one ticket at a time, using `/poteto-mode`.
- Remain the only agent that modifies application code. Follow `CLAUDE.md`, `AGENTS.md`, `docs/agents/issue-tracker.md`, and `docs/agents/domain.md`.
- Route questions and ambiguous product or design decisions through the coordinator's blocking Orca `ask` command. Do not open a local question UI.
- Support claims with verification evidence and never weaken tests to make them pass.
- At the first ticket, create local branch `integration/pilot-roadmap` from `main` at `f73d93f` in this worktree. Commit per ticket and never push.
- Do not edit `.scratch/pilot-roadmap/orchestration-state.md`. Include it unchanged in ticket commits if it is modified.
- Write full reports under `.scratch/pilot-roadmap/implementor/` and deliver them with `worker_done --report-path`.

For this readiness task, ownership permits only this report. No branch or commit was created. `git rev-parse --short HEAD` returned `f73d93f`, and `git status --short --branch` reported `main...origin/main` with the pre-existing untracked `.scratch/pilot-roadmap/` directory.

## Skill availability

`/poteto-mode` is available as the readable file `/Users/makinarocks/.agents/skills/poteto-mode/SKILL.md`. I read the full file. Its front matter identifies `name: poteto-mode` and `disable-model-invocation: true`. The skill covers verified work, concise writing, principles, and task playbooks, with a Codex harness mapping.

I also read the Orca orchestration skill and loaded its version-matched guide with `orca skills get orchestration`, which exited 0. Both `ORCA_CLI_COMMAND` and `ORCA_DEV_REPO_ROOT` were unset, so the selected executable is `orca` for this macOS session.

The Prove It Works principle changed the readiness check from an inspection of configuration to an actual PostgreSQL connection attempt and execution of the static check command. The `unslop` and `technical-writing` skills guided this report.

Throughput checkpoint is not applicable to this read-only investigation.

## Verification prerequisites

I read `docs/development.md`, `compose.yaml`, `tools/check.py`, the root engineering guidance, and the issue/domain documentation rules.

`docs/development.md` distinguishes `SMI_TEST_DATABASE_URL` for shared checks from the application's `SMI_DATABASE_URL`. Both variables are unset in this terminal. The shared preflight therefore uses the default database `smi` at `127.0.0.1:6543`, which matches `compose.yaml`. Compose specifies PostgreSQL 16 with container port 5432 bound to host port 6543.

### Static checks pass

Exact command, exit code 0.

```sh
uv run --locked python tools/check.py --static
```

Output.

```text
All checks passed!
Documentation links, physical ERD coverage and instruction symlinks passed.
```

This command runs Ruff and documentation consistency checks. It skips PostgreSQL and pytest, as confirmed in `tools/check.py`.

### Real PostgreSQL is unavailable

Exact command, exit code 1.

```sh
uv run --locked python - <<'PY'
import os
import psycopg
from tools.check import database_ready

print(f'SMI_DATABASE_URL present={bool(os.environ.get("SMI_DATABASE_URL"))}')
print(f'SMI_TEST_DATABASE_URL present={bool(os.environ.get("SMI_TEST_DATABASE_URL"))}')
ready = database_ready()
print(f'Shared test PostgreSQL preflight={"PASS" if ready else "FAIL"}')
if not ready:
    raise SystemExit(1)
dsn = os.environ.get('SMI_DATABASE_URL', 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi')
try:
    with psycopg.connect(dsn, connect_timeout=3, autocommit=True) as connection:
        row = connection.execute('SELECT 1, current_database(), current_user, current_setting(\'server_version\')').fetchone()
        print(f'Application/default PostgreSQL SELECT result={row!r}')
except (psycopg.Error, ValueError) as exc:
    print(f'Application/default PostgreSQL connection failed with {type(exc).__name__}; connection details omitted')
    raise SystemExit(1)
PY
```

Output as captured, including stderr before buffered stdout.

```text
Test PostgreSQL is unavailable. Start it with 'docker compose up -d --wait postgres' or configure SMI_TEST_DATABASE_URL.
SMI_DATABASE_URL present=False
SMI_TEST_DATABASE_URL present=False
Shared test PostgreSQL preflight=FAIL
```

The shared preflight makes a real `psycopg.connect` attempt with a three-second timeout and runs `SELECT 1` if it connects. The failure exits this script before the separate application query. No successful PostgreSQL query was observed, and no schemas or tables were created.

Exact Compose inspection command, exit code 0.

```sh
docker compose ps postgres
```

Output.

```text
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS
```

Docker Compose is callable, but this project has no running PostgreSQL service listed. This inspection does not establish whether a stopped container or existing volume exists.

## Communication evidence and remaining work

`orca orchestration check --terminal term_6dcfd528-36b5-453d-9965-44c3ae910b2b --json` exited 0 and returned `ok: true`, the expected dispatch ID, and an empty message list at the recorded checkpoints. Lifecycle reporting uses the supplied task and dispatch IDs.

The missing prerequisite is a reachable development/test PostgreSQL instance. The documented options are `docker compose up -d --wait postgres` or a configured `SMI_TEST_DATABASE_URL`. Neither setup action was performed in this readiness-only task.

The full suite remains unverified. `docs/development.md` also records a known date-sensitive failure in `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`. That is a documented baseline limitation, not a test failure reproduced during this task.

Only `.scratch/pilot-roadmap/implementor/00-readiness.md` was written by this task.
