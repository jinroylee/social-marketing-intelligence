# Social Marketing Intelligence

This is a local workspace for market investigation and internal campaign decisions. Each result in it has a link to its evidence. A campaign is a planned, paid marketing activity for a brand and its products, for example a set of sponsored posts by social media creators. In this system, a campaign is a record that the marketer plans in the workspace. See [the glossary](GLOSSARY.md) for each domain term.

The workspace keeps the source provenance and the current permissions of the data in these areas:

- Knowledge queries.
- Campaign recommendations: ranked lists of creators (social media accounts that make posts and can promote a product) for a campaign.
- Approved acquisition tasks.
- Independent monitoring.

Start with the **[complete user and operator guide](docs/user-guide.md)**. It gives each implemented workflow, the exact commands and Python entry points, and the IDs to keep. It also gives the execution and recovery steps, and how each feature writes to storage. The [documentation index](docs/README.md) links the architecture, all physical ERDs, the requirements, the owner contracts and the durable ADRs. The [roadmap](docs/roadmap.md) separates the installed software from live and human readiness and from future capabilities.

## Quickstart

Prerequisites: Python 3.12+, `uv`, and Docker with Compose. Instead of Docker, you can use a development PostgreSQL instance that you have already. Run these commands from the repository root:

```bash
docker compose up -d --wait postgres
uv sync --locked
uv run --locked smi-ingest migrate
uv run --locked smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json
uv run --locked smi-ingest register-catalog examples/catalogs/beauty-v1.json
uv run --locked smi-review --actor local-marketer
```

Open <http://127.0.0.1:8765>. The commands import a fixed offline sample of 19 posts from 17 accounts. The sample was captured on 2026-10-05. The import sends no request to a provider or a model. In the browser, create a brief (a campaign brief: the input record that the marketer writes to start campaign planning). Then prepare a frozen comparison or an independent investigation. Literal interpretations stay provisional. Audience geography (the locations of the people who see the posts), contracts, sales and full account histories stay unknown.

For current-KB search, recommendations or answers, you must explicitly prepare and publish the necessary support. Use the **[complete offline walkthrough](docs/user-guide.md#4-offline-smoke-walkthrough)** in the guide. The import, the knowledge preparation and the publication each have a different ID. Model answers and model ranking need a trusted Python configuration. A key in an env file alone enables nothing.

Compose starts **PostgreSQL only**, on host `127.0.0.1:6543`. It does not start a web service, a task consumer or a scheduler. `smi-review` is a separate loopback host process. When you submit a task, the system returns `task_id` before the collection starts. Run each task with `smi-ingest run-offline-task TASK_ID`. Keyword due ticks, task execution and recent-X polling are operations that you start separately, or that the optional `smi-runtime run` process does continuously (see [the continuous local runtime](docs/user-guide.md#24-continuous-local-runtime)). See [start/stop/restart and environment settings](docs/user-guide.md#2-install-configure-start-and-stop).

These variables configure the application: `SMI_DATABASE_URL`, the optional existing `SMI_DATABASE_SCHEMA`, and `SMI_EVIDENCE_DIR`. The entry points read the process environment. If necessary, use `uv run --env-file .env ...` explicitly. The default local database password is a development placeholder. Keep actual credentials outside committed files. Ctrl-C stops the server. `docker compose stop postgres` stops PostgreSQL and keeps its volume.

## Verify

```bash
uv sync --locked
npm ci --prefix tools --ignore-scripts
uv run --locked python tools/check.py --static
docker compose up -d --wait postgres
uv run --locked python tools/check.py
```

The integrity guard runs first. Choose the comparison commit that you intend and that is available, with `--base REV` or `SMI_CHECK_BASE`. The default is `HEAD~1`, and that parent commit must exist. For shallow clones, fetch the necessary history. For a root commit, you must give an explicit comparison commit. The guard never uses a different window as a replacement. See [development verification](docs/development.md) for prerequisites, approval and recorded checks.


The shared local/CI checks include lint, documentation consistency and PostgreSQL tests in isolated temporary schemas. The tests select `SMI_TEST_DATABASE_URL` separately from the application DSN. See [verification and troubleshooting](docs/user-guide.md#25-check-build-and-troubleshoot) and [development prerequisites](docs/development.md).

Live sources and model execution each have an independent gate. Their operational readiness is not verified. Validation by actual named human language reviewers and marketers is still pending. [Source integrations](docs/source-integrations.md), [cost controls](docs/costs.md) and [evaluation](docs/evaluation.md) define those limits. Technical tests do not prove live access, permission to use a source, semantic accuracy or business value.
