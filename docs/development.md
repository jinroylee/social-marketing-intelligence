# Development verification

Run the same check command that CI uses:

```bash
uv sync --locked
npm ci --prefix tools --ignore-scripts
uv run --locked python tools/check.py
```

The command does these steps in this order:

1. `lint`, `types` and `imports`: it runs the Ruff lint with the rule sets of the [Ruff baseline](#ruff-rule-sets-and-baseline). Then it runs mypy on the [changed Python files](#type-check-of-changed-files) and the [import contracts](#import-contracts) with import-linter.
2. `docs`: it validates the local links in product documents, the coverage of physical ERD tables and the relative instruction symlinks. Then it runs the documentation freshness check. To run the freshness check alone, use `uv run --locked python tools/docs_freshness.py`.
3. `client_catalog` and `node`: it runs the Node catalog and module tests.
4. `database`: it checks the PostgreSQL connection one time.
5. `python`: it runs all collectable pytest tests serially with short tracebacks, and it measures coverage. See [parallel tests](#parallel-tests-and-worker-databases) for an explicit parallel run.
6. `coverage`: it checks the [coverage of the changed lines](#changed-line-coverage).

Before the first stage, the command selects the comparison base for the `types` and `coverage` stages. An explicit `--base` overrides `SMI_CHECK_BASE`. If neither is set, the command uses `HEAD~1`. A base that is empty, missing or not a commit exits 2 with `INPUT_INVALID`, and no stage starts. The synopsis is `uv run --locked python tools/check.py [--base REV] [--static] [--parallel]`. Use the complete option names.

The command stops at the first stage that fails. The tests use temporary schemas and remove them after execution.

Start the local database with `docker compose up -d --wait postgres`. You can also configure `SMI_TEST_DATABASE_URL` for a different PostgreSQL instance for development or test. If the preflight fails, the command gives one sanitized message that tells you what to do. Then it stops before the tests that need the database.

To run the lint, type, import, documentation, catalog and Node module checks without PostgreSQL, use `uv run --locked python tools/check.py --static`. `--static` does not run the `database`, `python` and `coverage` stages. `--parallel` asks for a parallel python stage (see [parallel tests](#parallel-tests-and-worker-databases)). `--static` and `--parallel` cannot be combined: the pair exits 2 with `INPUT_INVALID` before the first stage. The test prerequisites are deliberate. A missing database causes a failed check. The command does not silently skip the test suite.

The [CI workflow](../.github/workflows/checks.yml) runs on pushes and pull requests. It does these steps:

- It supplies PostgreSQL 16.
- It installs the tools-only parser with `npm ci --prefix tools --ignore-scripts`.
- It supplies `SMI_CHECK_BASE` from the event comparison that it selects.
- It audits the locked Python dependencies in a separate step. See [dependency audit](#dependency-audit-and-known-limits).
- It starts this same command with locked dependencies.

The configured workflow becomes active when you push the change to the repository. The branch-protection requirements stay a part of the configuration of the repository host.

CI first runs `python -m tools.ci_base` against the Actions event. For a PR, the selector keeps the exact base SHA. For an ordinary push, it keeps the exact nonzero before SHA. The selector explicitly fetches missing objects from origin. For a push of a new branch or tag with a zero or absent before SHA, the selector selects the fork point with the fetched default branch. If the fork point is missing, unrelated or equal to the candidate, the selector refuses with an operational error about the comparison history.

If an explicit event base is unavailable, the selector also refuses. It does not fall back to a different window. The shared check itself does not fetch history, and it does not substitute another base.

The checkout with full history supplies the remote-tracking ref of the default branch. The selector first uses that available history. It fetches the ref only when the ref is missing. If the transport is unavailable, a fork point that is already available stays valid. A missing explicit event object still needs a successful fetch or an operational refusal.

## Relative fixture time

The [shared test clock](../tests/support/clock.py) captures one aware UTC base for the session. Each test gets an independent mutable `verification_clock`. These items use that base: relative captures, retention deadlines, rolling windows, accounting periods and attestations. Existing calendar and DST clocks that tests inject explicitly keep their original instants.

`tests/conftest.py` binds an explicit allowlist of module-local Python `datetime` inputs. Those bindings also apply to threads and to reconstructed owners. The bindings restore after each test. For an owner under test, use the existing public `clock=` injection. To test an eligibility deadline, advance `verification_clock`. These items keep their real clocks: monotonic transport limits, synchronization waits, filesystem age and PostgreSQL server time.

Run the converted behavioral subset two times: one time normally and one time with its base shifted by 90 days.

```bash
uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
SMI_TEST_CLOCK_SHIFT_DAYS=90 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
```

The verbose session header records the unshifted base, the day offset and the effective base. To compare two runs from exactly the same instant, set `SMI_TEST_CLOCK_BASE` to a real aware UTC instant. Capture that instant for the verification run, and use it in the two commands. By default, the clock always captures the current instant. The day offset applies one time.

Run these commands sequentially against one shared or unconfigured database pool. The exception is a separate database for each run. Separate test schemas share PostgreSQL session advisory locks, which have keys for workspace and topic. Thus separate suite processes that run in parallel against one database can interfere. The pytest-xdist workers of one run do not interfere, because each worker uses [its own database](#parallel-tests-and-worker-databases).

The subset includes these cases:

- Fresh, stale and unknown source captures.
- Expiry and permanent withholding.
- Rolling seven-day acceptance and rejection.
- Accounting admission before, in and after its period, with counted simulated external calls.

Fixed historical cases also give regression coverage. Their unchanged timestamps alone do not show the eligibility behavior with a shifted base.

`unbound_clock` checks test the real default Python clock. `process_clock` checks test subprocess or CLI boundaries, which do not inherit the pytest bindings. The complete shared check includes the two groups. Only the evidence for the controlled shift excludes them. Database expiry fixtures use intervals that are relative to SQL. They still execute `EvidenceStore.expire` against the actual `now()` predicate of PostgreSQL.

## Complete failure inventory

To list each failure before a fixture conversion, run the full suite without `--maxfail`.

```bash
uv run --locked pytest -q --tb=short
```

Keep each node ID that fails, and classify it as clock-aging or as a different defect. The shared check runs all collectable tests serially in a started pytest stage with short tracebacks. It continues after ordinary collection errors. It does not stop at the first failure.

## Verified baseline

On 2026-11-07, `uv run --locked python tools/check.py` passed the lint, the documentation consistency, the real PostgreSQL preflight and all 911 tests. The normal and the +90-day controlled-clock selections each passed all 332 selected tests from the same recorded real UTC base. The full shared check includes the separate cases for the default clock, subprocess, CLI, historical calendar and DST. No product policy for freshness, retention or windows changed.

These results describe that verification run. Before you report a new baseline, run the commands again against the current code and database.

## Parallel tests and static tools

### Parallel tests and worker databases

The `python` stage runs serially. It runs pytest in the project interpreter with the options of this command, and with no `-n`:

```bash
COVERAGE_FILE="$(mktemp -d)/.coverage" uv run --locked pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov
```

`COVERAGE_FILE` keeps the coverage data outside the tree, as the stage itself does: `.coverage` is not an ignored file.

pytest-xdist and the worker database plugin stay loaded. To ask for a parallel run, use `uv run --locked python tools/check.py --parallel`. It adds `-n <workers> --dist loadgroup`, with min(3, max(1, cpu_count // 4)) workers: a quarter of the CPU count, at least 1 and at most 3. On a 12-CPU machine that gives `-n 3 --dist loadgroup`. There is no variable for the worker count. A parallel run needs a test PostgreSQL that runs natively, without Docker Desktop's port forwarding (see below). On this development machine the parallel mode is a documented known limit until the test PostgreSQL moves out of the Docker Desktop forwarder.

The stage also writes the coverage XML into the temporary directory of the run. The explicit `-p` options load pytest-xdist and pytest-cov also when `PYTEST_DISABLE_PLUGIN_AUTOLOAD` is set. Every collected test runs. The record keeps the counters of the xdist terminal summary as pytest reports them. `errors` counts error reports of collection, setup and teardown. A test that passes and has a teardown error counts one `passed` and one `errors`. Any `failed` or `errors` fails the stage.

The plugin [`tests/worker_databases.py`](../tests/worker_databases.py) gives each xdist worker its own PostgreSQL database. `[tool.pytest.ini_options]` in `pyproject.toml` loads it with `addopts`, so a direct `uv run --locked pytest -n 3` also loads it. These are its rules:

- In a worker, `SMI_TEST_DATABASE_URL` names the database `<database>_<worker id>`. For the database smi, worker gw0 uses smi_gw0.
- The worker creates its database before its first test. If a database with that name stays from an interrupted run, the worker drops it first. A worker that gets no test creates no database.
- The xdist controller drops every worker database one time, after all workers are down. xdist stops an idle worker early, and each `DROP DATABASE` forces an immediate checkpoint, so no worker drops a database while other workers still run tests.
- `--dist loadgroup` runs the tests of one `xdist_group` on one worker. The tests that start child pytest runs with worker databases share one group, so the suite never creates or drops several databases at the same time.
- Each worker takes advisory locks only in its own database. Tests that read `pg_locks` filter the rows to their own database. The cluster-wide `pg_locks` view still shows the locks of other workers.
- The role of `SMI_TEST_DATABASE_URL` needs the CREATEDB privilege. Without it, the run stops one time with `Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.` It does not run the tests serially. The message contains no connection details.
- Without xdist (`-n 0` or a plain `uv run --locked pytest`), the tests use the configured database unchanged.

The tests open a new PostgreSQL connection for each database operation. With 12 workers, that is about 300 new connections per second. On this development machine the test PostgreSQL runs in Docker Desktop. Its host-to-container port forwarding then drops new connections for 0.5 to 6 seconds at a time: the client reports `server closed the connection unexpectedly`, and the server logs nothing. The serial run avoids this, so the `python` stage runs serially. A low worker count only reduces it: on this machine, 3 workers still lost connections twice in one full run. Running the test PostgreSQL natively, without Docker Desktop's port forwarding, is the known remedy and the condition for an explicit parallel run.

The plugin also puts the two foreign-waiter isolation modules, `tests/test_lock_coordination_isolation.py` and `tests/test_operational_reviews_isolation.py`, into one `xdist_group`. Their many concurrent sessions and 10-second deadlines thus never run on several workers at the same time.

Optional advice: a disposable test server can also run with fsync off, synchronous_commit off, full_page_writes off, a larger max_wal_size and a longer checkpoint_timeout. This makes checkpoints fast, but it does not stop the forwarding resets. Use these settings only for a disposable test server whose data can be lost, never for a server with data that must survive a crash.

### Ruff rule sets and baseline

`[tool.ruff.lint]` selects the rule sets `E9`, `F`, `B`, `S`, `UP`, `SIM` and `PERF`. `[tool.ruff.lint.per-file-ignores]` is the baseline. It has one entry for each file that had violations when the rule sets were added, with the exact rule codes of that file. A new violation of a code that the entry of a file does not list fails the `lint` stage. One path-scoped entry, `"tests/**/*.py" = ["S101", "S603"]`, allows the pytest `assert` statement and subprocess children in all test files. Code under `src/` and `tools/` has no such entry.

Known limit: the baseline has the granularity of a file and a code. A new violation of a code that the entry of that file already lists passes. Ruff has no line-level baseline. A line-level comparator would be a custom tool.

### Type check of changed files

The `types` stage runs mypy with `[tool.mypy]` (`follow_imports = "silent"`, `ignore_missing_imports = true`) on the changed Python files only. These are the changed Python files:

- Python files under `src/` and `tools/` that are added, modified or renamed (the new path) between the base and the working tree. The comparison is direct, without a merge base.
- Untracked Python files under `src/` and `tools/` that Git does not ignore.

Deleted paths are left out. Files under `tests/` are not checked. When no changed Python file remains, the stage does not start mypy, prints `0 changed Python files` and passes. One mypy error in a changed file fails the stage. The mypy cache stays in the temporary directory of the run.

### Import contracts

The `imports` stage runs import-linter with `[tool.importlinter]` in `pyproject.toml`, without a cache. Each contract is a forbidden-import contract from a dependency statement in an `AGENTS.md` file or in these documents:

| Contract | Source | Forbidden | Exception |
|---|---|---|---|
| I1 | `smi_costs` | `smi_tasks` | none |
| I2 | `smi_campaigns` | `smi_tasks` | none |
| I3 | `smi_assistant` | `smi_tasks` | none |
| I4 | `smi_knowledge` | `smi_tasks` | none |
| I5 | `smi_monitoring` | `smi_campaigns` | imports of `smi_campaigns.responses` |
| I6 | `smi_runtime` | `smi_review` | `smi_runtime.cli` imports `smi_review.configuration` |
| I7 | the domain owners | `smi_review` | `smi_ingestion.cli` and `smi_runtime.cli` import `smi_review.configuration` |
| I8 | `smi_review.configuration` | the entry-point modules | none |
| I9 | `smi_ingestion` | `smi_monitoring` | none; direct imports only |
| I10 | `smi_review.app` | `smi_review.configuration.settings` and `smi_review.configuration.entrypoints` | none |
| I11 | `smi_tasks.schedules` | every other `smi_tasks` module | none; imports for type checking only are allowed |

The domain owners are `smi_ingestion`, `smi_knowledge`, `smi_campaigns`, `smi_tasks`, `smi_monitoring`, `smi_costs`, `smi_assistant` and `smi_runtime`. Every contract except I9 also checks indirect imports. Imports inside `if TYPE_CHECKING:` blocks do not count for any contract. An import that breaks a contract fails the stage and names the contract.

The import check does not enforce the statement of `src/smi_tasks/AGENTS.md` that keeps the public `resolve_cost_attribution` seam free of accounting imports. That seam is a method of a module that imports accounting code. The statement stays a review rule.

### Changed-line coverage

The `python` stage measures coverage with pytest-cov across the workers. `[tool.coverage.run]` measures `src` and `tools` and sets `patch = ["subprocess"]`, so subprocess CLI tests also count. The `coverage` stage then runs diff-cover against the base:

```bash
diff-cover coverage.xml --compare-branch=BASE --diff-range-notation=.. --include-untracked --total-percent-float --fail-under=90
```

The `..` notation compares the base directly, without a merge base. Below 90 % of the changed lines, the stage fails and prints the lines that are not covered. When no changed line of `src/` or `tools/` has coverage information, the stage passes. The coverage files stay in the temporary directory of the run. `--static` does not measure coverage.

### Dependency audit and known limits

The CI workflow has a separate step that runs pip-audit on the exact packages of `uv.lock`:

```bash
uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
uv run --locked pip-audit --disable-pip --require-hashes --requirement locked-requirements.txt
```

A reported vulnerability fails the step and the CI job. pip-audit gets its advisory data from the network. Thus the shared check and the recorder do not run it, and they need no network.

Known limit: gitleaks is not part of the checks. It does not install from `uv.lock`.

## Hypothesis strategy library

The shared Hypothesis strategy library is in `tests/edge_cases/`. It gives generated input for the classes C1 (text-unicode), C2 (composition-order) and C3 (hostile-input) of the edge-case catalog. It also gives metamorphic helpers. Hypothesis is a locked development dependency in `uv.lock`. The library is for tests only. Production modules must not import it.

The library has these modules:

- `edge_cases.text`: the C1 strategies.
- `edge_cases.composition`: the C2 strategies.
- `edge_cases.hostile`: the C3 strategies.
- `edge_cases.metamorphic`: `assert_never_adds` (C2 row 3) and `assert_cap_after_filter` (C2 row 2). `assert_cap_after_filter` also returns the cap-then-filter result, so a test can state the two orders.
- `edge_cases.profile`: the test profile.

`edge_cases.CATALOG_ROWS` maps each catalog row ID of C1, C2 and C3 to one strategy or helper. A row that no strategy can express maps to `NotApplicable` with a short reason. The row IDs are literals. When a catalog row is added, add its ID to `CATALOG_ROWS` manually.

### Name a strategy in a contract row

In the Input column of a contract row, write the catalog row ID and the strategy name as `edge_cases.<module>.<name>`, for example `C1.4` and `edge_cases.text.width_forms`. In the row, state the character class or value class of the generated input. Also state each excluded input and its known limit. Give each rare input that you know a fixed example with its exact value. The expected value is a literal or an independent rule that the strategy states, for example "full-width = ASCII + 0xFEE0". Do not use the query or helper of the implementation to calculate the expected value for the same input.

Each test that uses a strategy has a near-miss control. The control applies the same property to a named wrong implementation and expects `AssertionError`. `edge_cases.run_property(strategy, check, implementation)` runs one property under the profile.

### Test profile

Importing `edge_cases` registers and loads the Hypothesis profile `smi-check`. The profile has these values:

- `max_examples=100`
- `deadline=None`
- `derandomize=True`
- `database=None`
- `print_blob=True`
- `report_multiple_bugs=False`

With `derandomize=True`, the same command with the same collected test files generates the same examples, so the recorded run is repeatable. Hypothesis also draws values from constants of the loaded modules. Thus a run that collects different test files, for example a run of one node ID, can generate different examples from the full check. There is no time limit for one example. With `report_multiple_bugs=False`, a failing property raises one `AssertionError`. The library sets the Hypothesis storage directory to a new temporary directory outside the repository. Thus a run writes no Hypothesis directory in the repository. Do not change `.gitignore` for Hypothesis. The tests need no network access. Use `uv run --locked --offline` to run them without network access.

### Reproduce a failing example

Run the failing test again with its pytest node ID. The node ID is the test file path, for example `tests/test_edge_cases_text.py`, then `::` and the name of the test function:

```bash
uv run --locked pytest <node_id>
```

This command repeats the examples of an earlier run of the same command. It can generate different examples from the full check, because it collects fewer test files. To get one failing example of the full check again, use the blob that the failure prints. The failure output shows the falsifying example. It also shows a `@reproduce_failure` blob. For a test that uses `edge_cases.run_property`, the `@given` function is the inner function `property_test` in `tests/edge_cases/__init__.py`. To run only the failing example, put the blob as a decorator on `property_test` for a short time, and run only the failing node ID. Do not put the blob on the pytest test function, because Hypothesis refuses a blob on a function without `@given`. Do not commit the decorator.

## Validated pilot configuration

The two installed entry points accept `--config PATH`. The shared [configuration owner](../src/smi_review/configuration/AGENTS.md) supplies `PilotConfig.load(path)`, `compose(config)` and `readiness(config)`. TOML version 1 has a limit of 64 KiB. These items fail with a fixed reason and field name: unknown keys, duplicate TOML keys, wrong types, unsupported versions and limits that the owner does not accept. If deeply nested input causes parser recursion, the loader sanitizes it as `configuration_unreadable` in the same 64 KiB boundary. The load operation reads no environment, database or provider.

Startup resolves each declared secret reference, also for disabled routes. Missing or invalid references fail before the server serves or dispatches. Exceptions do not print file contents, paths, DSNs, credentials or provider errors.

```bash
uv run --locked smi-ingest --config pilot.toml readiness
uv run --locked smi-ingest --config pilot.toml migrate
uv run --locked smi-review --config pilot.toml
```

`PilotComposition.db` exposes the shared database and creates no payload storage. The `evidence` and `runner` properties initialize their configured storage graph at the first explicit use for evidence or ingestion. `task_worker()` creates a worker on the configured root only on request. Server startup, readiness, inspection and migration do not need a writable payload directory that they do not use. Actual ingestion, imports, replay and resume, evidence cleanup and workers keep their storage requirements.

Readiness is available before startup is successful. Migration stays the separate explicit operator command. On a server that started successfully, `GET /readiness` returns the same source-free projection. It checks the loopback Host and uses no-store headers. For each route, it reports these items:

- The declared mode.
- The enabled state.
- The installed capability.
- The named local prerequisites that are missing.
- The configuration digest.
- The unverified provider acceptance.

The `runtime` section of readiness has two shapes. Without a `[runtime]` table it is `{"installed": true, "state": "blocked", "missing_prerequisites": ["runtime"]}`. With the table it is `{"installed": true, "state": "configured", "automation_id": ..., "components": [...], "restart_policy": ...}`. The `configured` state claims no live readiness: each route keeps its own state. Readiness reads no runtime table. Use `smi-runtime health` for the instances, heartbeats and component states.

Two optional tables configure source capabilities and bounded selection:

```toml
version = 1

[sources]
capability_registry = "source-capabilities-v1"

[offline.selection]
version = "pilot-selection-1"
method = "bounded-recency-engagement-v1"
recency_rule = "published_at_desc"
recency_bucket_days = 1
engagement_rule = "route_primary_metric_desc"
trend_baseline = "none"
unknown_disposition = "after_known"
```

`[sources].capability_registry` names the expected [source capability registry](source-integrations.md#source-capability-registry) version. Without it, the configuration loads with no version check. Another value stops loading with `capability_registry_mismatch`. `[offline.selection]` needs all seven keys; see [the bounded selection policy](tasks.md#bounded-selection-policy). Without either table, readiness output and the configuration digest are the same as before these tables existed. With a table, only `configuration_digest` changes. The readiness command above runs with this file and needs no database while every route is disabled. Readiness facets for each route are in `GET /api/v1/source-capabilities`.

There is no global live-ready flag. These conditions do not cause automatic setup: a missing database or schema, catalog, scope or binding, an incompatible scope basis or rate, an absent ceiling, an inactive cost period and a current accounting blockage. Readiness uses public reads in the workspace scope. It never creates operations, activates topics or schedules, collects evidence or calls a provider.

### TOML version 1

All sections are optional, except `version = 1`. By default, routes are disabled and `simulated`. Paths resolve relative to the configuration file. Filesystem paths keep the strict checks for string, nonblank and control characters, but they do not have the 200-character cap of short labels. Identifiers keep their existing bounds. Store only the **names** of environment variables. Never store secret values or a literal database URL.

The example that follows declares a local simulated model. Before dependent operations can run, the operator must explicitly register `my-catalog` and configure `pilot-model`.

```toml
version = 1

[database]
url_env = "SMI_DATABASE_URL"
schema = "pilot"

[local]
actor_id = "local-marketer"
workspace_id = "local"
evidence_dir = ".evidence"
catalog_id = "my-catalog"

[review]
port = 8765
schedule_operator = false
monitoring_operator = false
spending_operator = false

[routes.model]
mode = "simulated"
enabled = true
criteria = [{ id = "fixture-topic", label = "Simulated skincare preference", kind = "topic_mention", value = "skincare", required = false, operator = "include", unknown_handling = "acknowledge" }]

[routes.model.contract]
model = "pilot-fixture-responses-v1"
model_version = "pilot-fixture-v1"
scope_id = "pilot-model"
rate_version = "fixture-rates-v1"
input_weight = "1"
cached_weight = "1"
cache_write_weight = "1"
output_weight = "1"
max_input_tokens = 1000
max_output_tokens = 1000
max_request_bytes = 200000
max_response_bytes = 200000
timeout_seconds = 2
measurement_policy = "synthetic-transport-input-bound-v1"
```

These model weights and bounds are an example of a synthetic contract. They are not provider rates, prices or performance claims. `model_contract_version` is optional for simulation, and the existing pinned provider contract requires it. Provider configuration with a model name in the file uses the supported snapshot, weights, basis and bounds that [costs](costs.md#responses-token-measurement-and-provider-provenance) describes. For another model, use [the model name from the environment](#model-name-and-endpoint-from-the-environment).

The fixture model does these things:

- It returns the configured additive criteria.
- It keeps the deterministic candidate order with the exact input judgments and citations.
- It selects the first supplied knowledge support ID.
- It reports one fictional input usage unit and one fictional output usage unit for each result. These are not tokenization or provider measurements.

Here, a candidate is a creator account that the system assesses for a campaign. A creator (also called an influencer) is a person or a group that publishes content on social platforms. A campaign is a coordinated effort for a limited time to promote a brand or a product. A recommendation is the ordered set of candidates that the system proposes for a campaign. The [glossary](../GLOSSARY.md) defines these terms.

The fixture model does not understand prose, judge relevance or establish the quality of recommendations. Existing validators, human constraints, explicit interpretation selection, support policy and synthetic accounting still apply. Semantic detection is not available for this fixture route. There is no fallback from a provider failure.

| Section | Accepted keys and defaults |
| --- | --- |
| `database` | `url_env` (optional exact environment reference), `schema` (optional existing schema). If there is no URL reference and no explicit DSN, use the documented local development connection |
| `local` | `actor_id = "local-marketer"`, `workspace_id = "local"`, `evidence_dir = ".evidence"`, optional registered `catalog_id` |
| `cost_scopes.NAME` | Optional named `CostScope` definition. The loader validates it also when no command selects it. Required strings: `scope_id`, `provider`, `service`, `classification`, `currency`, `period_start`, `period_end`. Metered definitions also need `unit`, `rate_version` and an exact `unit_rate` string or integer. The optional `measurement_basis` has the default `synthetic`. Unknown keys, floats and implicit application are not permitted |
| `review` | `port = 8765` (0–65535: zero selects a free local port), `schedule_operator = false`, `monitoring_operator = false`, `spending_operator = false` (the scope selection of the spending screen; the flag `--spending-operator` sets it), `notification_operator = false` (the email channel commands; the flag `--notification-operator` sets it, and the key joins the digest only when it is true), `display_max_age_seconds = 30`, `revalidation_interval_seconds = 15` (strict 1..300, and the interval must not be greater than the maximum age) |
| `routes` | Exactly `model`, `x_recent`, `brightdata_keyword`, `brightdata_profile`, `email` |
| Each route | `mode` is `simulated` or `provider`. `enabled`, `operation_authorized` and `source_use_authorized` are independent strict booleans with the default false. Optional keys: `credential_env`, `scope_id`, `fixture` |
| `routes.model` | Also `contract` with the existing `ResponsesRoute` fields, except `execution_mode` (its value comes from `mode`), `endpoint` and `model_contract`. The optional keys `model_env` and `endpoint_env` name [environment variables](#model-name-and-endpoint-from-the-environment). For enabled fixture simulation, `criteria` is 1–20 valid criteria that are fully specified. It needs the fixture model and revision names above |
| `routes.x_recent` | Enabled simulated mode needs a local `fixture`. Provider mode rejects a fixture. The installed live caps stay at one page, one request and ten posts. Unsupported cap keys fail validation |
| `routes.brightdata_keyword` | Enabled simulation needs the installed `offline-keyword-json` manifest through `offline.manifest`. Provider mode uses the existing gated task worker. No fixture relabels a provider collector |
| `routes.brightdata_profile` | Enabled simulated profile collection is not installed, and validation rejects it. Provider credentials go to the direct supplied-profile collector and to the approved detail step of tasks (each installed kind). Their existing scope and cost contracts stay distinct |
| `routes.email` | The email route. An enabled route needs the table `[notifications.email]`, else readiness reports `email_configuration_required`. The mode `provider` also needs `credential_env` and `operation_authorized = true`. The mode `simulated` opens no connection. `source_use_authorized` and `fixture` have no effect. A `scope_id` gives `email_cost_accounting_uninstalled` |
| `sources` | Optional. Only `capability_registry`, and its only accepted value is `"source-capabilities-v1"`. Another value stops loading with `capability_registry_mismatch`. Another key stops loading with `unknown_key` |
| `offline` | Optional `manifest`, `version = "offline-fixture-v1"`, `limits`, `supplementation`, `selection`. When this section configures them, manifest commands can omit their repeated CLI flag |
| `offline.limits` | Strict positive 64-bit integers `max_requests`, `max_pages`, `max_records`, `max_bytes`. The existing task owner enforces its smaller hard limits. Only the supplied keys override each consumer. Omitted or empty fields keep the task defaults (ten records) and the general ingestion defaults (100 records). `max_requests = 3` does not change those record defaults |
| `offline.selection` | Optional. When present, all seven keys are required and have no default: `version` (a text of 1–100 characters), `method` (only `"bounded-recency-engagement-v1"`), `recency_rule` (only `"published_at_desc"`), `recency_bucket_days` (an integer 1–366), `engagement_rule` (only `"route_primary_metric_desc"`), `trend_baseline` (only `"none"`), `unknown_disposition` (only `"after_known"`). Another value, a missing key or another key stops loading with `invalid_selection_policy` |
| `offline.supplementation` | Only the existing `SupplementationPolicy` keys: `version`, `field`, `route`, `max_capture_age_seconds`, `expected_information_value`, `minimum_information_value`. `field` is `nickname`, `profile_metrics` or `post_history`. The two last values need `version = "supplementary-detail-v1"` and `route = "brightdata-tiktok-detail"`. Without this version, loading stops with `invalid_supplementation_policy`. With this version and another route, loading continues, but the kind and the route are not an installed pair, so the detail step makes no request |
| `monitoring` | Optional `volume` with `minimum_baseline_posts`, `minimum_increase_posts`, `minimum_ratio`. Optional `controversy` with `minimum_concern_posts`, `minimum_counterposition_posts`. Optional `engagement` with exactly the ten keys of the [engagement definition](monitoring.md#matched-age-native-engagement), each necessary; a bad key gives `invalid_engagement_definition`. Without `engagement`, the configuration digest does not change. Optional `semantic_shift` with exactly the four keys `minimum_resolved_posts`, `maximum_unresolved_percent`, `minimum_change_points` and `maximum_language_difference_points` of the [shift definition](monitoring.md#provisional-semantic-shift-with-a-baseline), each necessary; a bad key gives `invalid_semantic_shift_definition`. Without `semantic_shift`, the configuration digest does not change. The existing owner bounds apply |
| `defaults` | `topic_cadence_minutes = 60` (1–1440), `topic_window_minutes = 120` (1–10080), `topic_max_records = 50` (1–100), `topic_retention_hours = 24` (1–720), `runtime_interval_seconds = 60` (1–3600). Topic values fill only new topic forms. `runtime_interval_seconds` is the time between two ticks of `smi-runtime run` |
| `runtime` | Optional. Without it, `smi-runtime tick` and `smi-runtime run` exit 1 with `runtime_unconfigured`. When present, every key is required and has no default: `automation_id` (a text that is not `local.actor_id`), `components` (a non-empty list of distinct names from `schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`; `engagement` needs the table `monitoring.engagement`, else `engagement_definition_unconfigured`), `restart_policy` (`on-failure`, `always` or `never`) and `max_backoff_seconds` (60–86400) |
| `runtime.tick` | Required with `runtime`: `max_tasks` (1–100), `max_polls` (1–50), `max_concurrency` (1–8), `max_seconds` (1–3600) |
| `conversations` | Optional. When present, every key is required and has no default: `enabled` (boolean), `retention_days` (1–3,650), `draft_retention_days` (1 to `retention_days`), `max_context_turns` (0–10), `max_context_bytes` (0–16,384). See [conversation settings](#conversation-settings) |
| `runtime.maintenance` | Required when `components` contains `maintenance`, and refused otherwise: `cadence_seconds` (60–86400), `max_items` (1–10000). Each of the four maintenance stages has its own `max_items` bound, counted in items changed. Thus one run can change up to 4 × `max_items` items |
| `notifications` | Optional. Only the table `[notifications.email]`, with exactly the 15 keys of the [email channel](#email-channel-keys), each necessary |

The bound catalog is the default for new campaign and investigation forms. The catalog must exist in the trusted workspace. There is no automatic registration or substitution. An older valid saved brief keeps its own catalog and stays usable when the default changes. A brief (campaign brief) is the input record that a marketer (the end user) writes to start campaign planning. File edits never rewrite the history of admitted tasks, windows, occurrences, topics or schedules.

### Conversation settings

The optional `[conversations]` table turns on the saved conversations of the knowledge assistant. See [the owner contract](knowledge.md#saved-conversations).

```toml
[conversations]
enabled = true
retention_days = 90
draft_retention_days = 30
max_context_turns = 10
max_context_bytes = 16384
```

Obey these rules:

- Each key is required when the table is present. No key has a default.
- A missing or out-of-bound integer key stops loading with `ConfigurationError('invalid_bound', 'conversations.<key>')`. A missing or non-boolean `enabled` stops loading with `invalid_boolean`. An unknown key stops loading with `unknown_key`.
- `draft_retention_days` larger than `retention_days` stops loading with `invalid_bound` for `conversations.draft_retention_days`.
- The table enters the configuration digest only when it is present. Without it, the digest is the same as for a file from before this table. The readiness keys do not change.
- Storage is off when the table is absent or `enabled` is false. Then every conversation route of `/api/v1` except the answer read `GET /api/v1/answers/{answer_id}` answers 503 `configuration_required` with the reason `conversation_persistence_disabled` and writes no row. The browser page `/knowledge/questions` shows that asking needs conversation storage.
- A change of `retention_days` or `draft_retention_days` applies at once to the saved rows: the effective expiry is the earlier of the stored date and the last activity plus the current retention. A change of the context bounds applies only to new turns. Each turn keeps the bounds of its acceptance.

`smi-ingest migrate` installs the four conversation tables and the column `knowledge_answers.question_removed_at`.

### Email channel keys

The optional table `[notifications.email]` configures the email channel. A present table needs each key, and no key has a default. The seven operational keys are an operator value: the product gives no recommended number. The [operator guide](user-guide.md#25-inbox-and-email-notifications) gives the activation steps.

| Key of `[notifications.email]` | Rule |
| --- | --- |
| `sender` | One ASCII address `local@domain`, at most 254 characters |
| `recipient` | One ASCII address, with the same rule |
| `link_base` | `http://127.0.0.1:<port>`, `http://localhost:<port>`, `http://[::1]:<port>` or `https://<host>` with an optional port; no path and no slash at the end |
| `language` | `en` or `ko`, the language of the email |
| `host` | One ASCII host name or IP address of the mail server, with no scheme |
| `port` | 1–65535 |
| `security` | `starttls` or `implicit_tls` |
| `username` | 1–254 printable ASCII characters, with no space at the start or end |
| `timeout_seconds` | operator value, 1–300: the longest time of one submission |
| `max_attempts` | operator value, 1–10: attempts of one delivery |
| `retry_base_seconds` | operator value, 1–86400: the wait after the first attempt; it doubles after each attempt |
| `retry_max_seconds` | operator value, `retry_base_seconds`–604800: the longest wait |
| `max_reissues` | operator value, 0–10: how many times a person can send the email of one event again |
| `batch_size` | operator value, 1–100: attempts in one turn, and the row limit of the registration and of the deletion |
| `retention_days` | operator value, 1–3650: how long the attempt details of an ended delivery stay |

An absent key, or a text that breaks its rule, stops loading with `ConfigurationError('invalid_notification_configuration', 'notifications.email.<key>')`. An integer outside its range stops loading with `invalid_bound`. An unknown key stops loading with `unknown_key`. The error names the key and holds no value. The document joins the configuration digest only when the table is present.

The credential is the value of `routes.email.credential_env`. It is not in the document, a digest, a table, a log or a response. The review application gets only the fact that a credential is present. A `scope_id` on `routes.email` blocks the channel, because cost accounting for email is not installed.

### Exact secret references and legacy precedence

The file selects the exact variable name independently for each route. In file mode, there are no aliases and there is no fallback between keyword and profile keys. For example:

```toml
[routes.x_recent]
mode = "provider"
enabled = false
credential_env = "X_BEARER_TOKEN"

[routes.brightdata_keyword]
mode = "provider"
enabled = false
credential_env = "BRIGHT_DATA_API_TOKEN"

[routes.brightdata_profile]
mode = "provider"
enabled = false
credential_env = "BRIGHTDATA_API_TOKEN"

[routes.email]
mode = "provider"
enabled = false
credential_env = "SMTP_PASSWORD"
```

For provider model mode, explicitly use `routes.model.credential_env = "LLM_API_KEY"` or a different exact name that the operator chooses. The database `url_env = "SMI_DATABASE_URL"` names its DSN, which contains the credential. The source and email references in the example above are declarations. Thus startup needs each declared variable, also with `enabled = false`. Do not include unused references. Diagnostics include `missing_secret:VARIABLE_NAME` or `invalid_secret:VARIABLE_NAME`, never the value.

Legacy keyword workers that use no configuration still use **`BRIGHT_DATA_API_TOKEN`** after their three explicit flags. Legacy direct supplied-profile ingestion still uses **`BRIGHTDATA_API_TOKEN`**. Legacy profile supplementation falls back to the primary key only when trusted construction supplied no distinct profile key.

Without `--config`, the existing flags, the environment or default DSN, schema and evidence directory, and the command behavior stay available. With a file, omitted parser defaults do not overwrite settings. Accepted unambiguous argparse abbreviations have the same effect and digest as the full option names. Explicit presence comes from the parsed destinations, also for false values, not from the raw spelling.

Explicit scalar flags override the corresponding fields. They get the same validation, and they change the effective non-secret digest. `--dsn` overrides the connection and does not serialize its password. Only the non-secret connection identity contributes to the digest. A change to a resolved secret alone does not change the digest.

The flags map to configuration fields as follows:

- `--actor`, `--workspace-id`, `--evidence-dir`, `--schema`, the review `--port` and the operator flags map directly to their named fields.
- `--offline-manifest`/`--offline-route-version` map to `offline`.
- `--recent-x-fixture` selects enabled simulated X.
- The threshold JSON maps to `monitoring.volume`.
- Ingestion limit flags map to `offline.limits` for that invocation.

`--enable-live-discovery` maps only to the keyword `enabled`. Its counterpart `--no-enable-live-discovery` explicitly disables it. On the live worker, `--authorize-live-operation`/`--no-authorize-live-operation` and `--authorize-source-use`/`--no-authorize-source-use` override their corresponding gates independently. No gate is OR-ed into a different gate. `run-offline-task` always creates a worker with live execution disabled, also with a file that enables a provider. Configuration supplies no recorded activation of topics or schedules, no exact assistant approval, no source-policy permission and no spending exemption.

For the simulated model, tests use the public `UsageAccounting.configure_scope(CostScope(...))` with `classification="metered"`, `unit="weighted_token"`, the matching `scope_id`/`rate_version` and the synthetic measurement basis. Then they use `configure_ceiling` for the same currency and active period. Register the intended catalog through `KnowledgeStore.register_catalog`. Publish permitted support through the public ingestion and publication operations. Startup does none of these steps.

To configure model accounting, use the shipped `configure-cost-scope` and `set-cost-ceiling` commands that [Explicit operator commands](#explicit-operator-commands) describes. Catalog registration and publication stay separate explicit prerequisites.

For focused verification, run `uv run --locked pytest -q tests/test_pilot_configuration.py`. This test runs these items against real PostgreSQL: the shipped file-configured server, all three simulated HTTP journeys, public accounting, source-free diagnostics, authority refusal, credential routing and legacy CLI paths.


### Model name and endpoint from the environment

`[routes.model]` in the mode `provider` accepts two optional keys: `model_env` for the model name and `endpoint_env` for the address of the API. As with `credential_env`, each value is the name of an environment variable. The product reads only the variables that the file names. This example uses the three names of the [operator guide](user-guide.md#change-the-model-and-the-endpoint):

```toml
version = 1

[database]
url_env = "SMI_DATABASE_URL"

[routes.model]
mode = "provider"
enabled = true
credential_env = "LLM_API_KEY"
model_env = "LLM_MODEL"
endpoint_env = "LLM_ENDPOINT"

[routes.model.contract]
scope_id = "pilot-model"
rate_version = "operator-rates-v1"
input_weight = "1"
cached_weight = "0.5"
cache_write_weight = "1"
output_weight = "2"
max_input_tokens = 272000
max_output_tokens = 10000
max_request_bytes = 1000000
max_response_bytes = 1000000
timeout_seconds = 30
measurement_policy = "verified-model-context-v1"
```

The weights are synthetic. Replace them with the values of your provider. With `model_env = "LLM_MODEL"`, the contract table has exactly these 12 keys:

| Key | Accepted value |
| --- | --- |
| `scope_id`, `rate_version` | Text of 1 to 200 characters |
| `input_weight`, `cached_weight`, `cache_write_weight`, `output_weight` | A decimal number above 0 and at most 1,000 |
| `max_input_tokens` | 1 to 1,000,000 |
| `max_output_tokens` | 1 to 10,000 |
| `max_request_bytes`, `max_response_bytes` | 1 to 1,000,000 |
| `timeout_seconds` | 1 to 30 |
| `measurement_policy` | `verified-model-context-v1` |

The table then has no `model`, no `model_version` and no `model_contract_version`. The model version is the resolved name. The product gives the contract one of two marks:

- `verified`: the name, the bounds and the cache-write weight equal the [installed contract](campaigns.md#bounded-natural-language-interpretation).
- `operator_declared`: another name or another bound. The product cannot check the bounds and the weights of such a model.

With only `endpoint_env = "LLM_ENDPOINT"`, the table keeps the model name of the file and must equal the installed contract.

The endpoint is a base address: `https://`, a host name in lowercase, an optional port and a path. It has at most 200 characters. The product adds `/responses` to it. It removes one slash at the end and the port 443. These examples show the rule:

| Value of the variable | Result |
| --- | --- |
| `https://api.openai.com/v1` | Accepted. This is the default endpoint when the file has no `endpoint_env` |
| `https://gateway.example.com:8443/openai/v1` | Accepted |
| `https://api.openai.com/v1/responses` | Refused, because the product adds the last part |
| `https://api.openai.com` | Refused, because it has no path |

A model name has 1 to 200 characters from the printable ASCII set, with no space.

These codes stop the load of the file. The load reads no variable:

| Code | Cause |
| --- | --- |
| `incompatible_model_source:routes.model` | `model_env` together with a model name or a version in the table |
| `model_contract_required:routes.model` | `model_env` without a contract table |
| `incompatible_simulation:routes.model` | One of the two keys in the mode `simulated` |
| `secret_in_model_setting:routes.model.model_env` or `.endpoint_env` | The key names the variable of a credential or of the database address |

These codes stop the start. Each one names the variable and not its value. A disabled route has the same checks:

| Code | Cause |
| --- | --- |
| `missing_model_setting:VARIABLE_NAME` | The variable is absent or empty. No default value replaces it |
| `secret_in_model_setting:VARIABLE_NAME` | The value contains the value of a credential or of the database address |
| `invalid_model_name:VARIABLE_NAME` | The value is not a model name |
| `invalid_model_endpoint:VARIABLE_NAME` | The value is not a base address |

`readiness` starts nothing. It lists the same codes in the row of the model route.

The start reads the two variables one time. A later change of the environment has an effect only after a new start. The effective digest covers the names of the two variables, the resolved model name and the endpoint. It does not cover the credential. A file without the two keys keeps its digest.

### Explicit operator commands

The eight controls need `smi-ingest --config PATH COMMAND`. The effective file supplies the human workspace and actor. The parser rejects override flags for actor, workspace and worker, also their abbreviations. Existing explicit overrides for connection and schema and unambiguous option abbreviations stay available. For parse failures, the ingestion parser emits the fixed JSON `invalid_arguments` with exit 2, also for legacy subcommands. The parser does not echo the submitted values.

`configure-cost-scope --section NAME` applies exactly one validated `[cost_scopes.NAME]` through accounting. Canonical definitions contribute to the non-secret digest. Load, compose, readiness and the command of a different section do not apply them. Migration stays explicit. The commands do not create a schema, register a catalog, configure a topic or source policy or materialize payload directories. See the [cost setup sequence](user-guide.md#221-explicit-scope-rates-binding-and-allowance) and the [bounded polling sequence](user-guide.md#19-configure-separate-periodic-live-x-authority).

The command facade is `OperatorCommands` in `smi_review.configuration.operator`. It delegates all validation, locks, retries and writes to the composed public owners. Operator controls use `app.actor`. `run-x-due --once` uses the permitted `app.worker` automation. No command selects a worker identity.

Result projections contain fixed statuses and reasons, generated UUIDs and selected monetary metadata. They do not contain source records, request arguments, provider handles or raw exceptions. Failures of configuration, database and unknown owners have fixed codes. A failure exits 1, and a parse failure or an uncertain outcome exits 2. Outcomes with no work or with a wait stay distinct statuses with exit 0. A result with a wait status is not a successful dispatch.

### Conversation expiry

`expire-conversations` is the eighth operator control. It removes expired conversations, expired drafts and the questions of turn answers that have no turn. It calls `Conversations.expire` with the current settings, or with the stored dates when storage is off. Thus it also runs when the `[conversations]` table is absent.

```bash
uv run --locked smi-ingest --config pilot.toml expire-conversations --limit 10
```

The command prints one JSON object, for example `{"status":"expired","conversations":1,"drafts":0,"answers":1}`, and exits 0. `conversations` counts the conversations that this run removed, `drafts` counts the drafts of remaining conversations that this run emptied, and `answers` counts the answers whose question this run removed. `--limit N` (1–10,000) limits one run to at most N conversations, N drafts and N answers without a turn. `answers` can be larger than N, because it also counts each answer of a removed conversation. Without `--limit`, the command removes all expired rows. Another value, and an abbreviation such as `--lim`, exits 2 with `{"status":"failed","code":"invalid_arguments"}` and removes nothing. Each conversation command of the review server also removes the expired rows of the workspace before its own work. There is no runtime maintenance stage for this expiry.

Run `uv run --locked pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q` sequentially before the full shared check. These tests use real PostgreSQL, the shipped CLI parser and server, accounting that the commands create, counted fake HTTPS and the shared controlled clock. They establish only local software behavior. Provider authorization and actual live acceptance stay separate.

## Documentation freshness

The freshness check fails when a checked document names an item that is not in the repository. `tools/check_docs.py` runs it after the link, ERD and symlink checks, in the `docs` stage of the shared check. Both checks always run. The installed lines come first. Each passed line prints only when its own check passes: `Documentation freshness passed.` is the passed line of the freshness check. The exit code is 1 when one of the checks fails. `uv run --locked python tools/docs_freshness.py` runs the freshness check alone. It takes no argument.

The check reads the Git listing, the documents and the source text. It imports and runs no repository module. It opens no network or database connection, starts no process other than `git ls-files` and writes no file. The repository root is the parent of the tool directory, and it must have a `.git` entry. Otherwise the check prints `Docs freshness needs a Git work tree.` and exits 1. The check removes the inherited `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_OBJECT_DIRECTORY` and `GIT_NAMESPACE` variables from the `git ls-files` child.

### Checked documents and examined text

The checked documents are the tracked Markdown files under `docs/` and `harness/docs/`, `README.md`, `GLOSSARY.md`, every `AGENTS.md` and every `README.md` under `examples/`. The check does not read `POPOSAL.md`, `FR.md` or `assets/`. It does not read a tracked document that is absent from the working tree or is not a regular file. A document larger than 8 MiB gives `Document too large for freshness check: <document>`. A document that is not UTF-8 gives `Unreadable document for freshness check: <document>`.

The check examines only these items:

- Inline code spans outside fenced blocks. A span stays inside one block. A blank line, a fence line, an ATX heading, a list item and a line that starts with `|` end a block. A backtick string without an equal closing string is text. A name that you write without a code span is not examined. Thus, write module names, file names and codes in code spans, also in `AGENTS.md` files.
- Shell commands in fences whose first info word is `bash`, `sh`, `shell`, `zsh` or `console`. The check splits each line by POSIX shell quoting. It splits commands at `|`, `||`, `&&`, `;` and `&`. It removes redirections and leading `NAME=value` words. It does not read comments, here-document bodies, lines that it cannot split, or `console` lines that do not start with `$ `. A here-document body ends at the first line that is exactly the delimiter word. For `<<-`, the check first removes the leading tab characters of the line. It removes no other whitespace. It examines only commands of the command class.
- Entity names in the `erDiagram` fences of `docs/data-model.md`. A lower-snake-case entity must be a table that a file with the exact name `schema.sql` creates. Other SQL files define no tables.
- Link targets in each `AGENTS.md` under `src/`, `tools/`, `tests/` and `harness/`, relative to that file.

Text inside HTML comments is examined. Other fenced blocks are not examined. Lines end at LF, CRLF or CR only. One leading byte order mark is removed.

### Classes and resolution

The check puts each span in the first class that matches. A span that is empty, is whitespace only or has only 7 or more hexadecimal digits is not examined.

1. A command starts with `smi-ingest`, `smi-review`, `python` with a `.py` path or `-m` with a module, `node` with an `.mjs` path, or `uv run` followed by one of these forms. The program must exist. A console script exists when `[project.scripts]` of `pyproject.toml` declares it and its target module has a module-level `def` or `async def` of the target name. This includes a `def` inside a module-level `if`, `try`, `with` or `for` block. An assignment, an import, a re-export, an alias or a class of that name does not make it exist. The check reads the parsers statically from the listed entry file, in any directory and with any file name. It also reads them from every Python file under `src/` or `tools/` that the entry file imports. An entry file that it cannot read, decode or parse gives no parser facts. It reads string literals that start with `--` in `add_argument` calls, `--no-` forms of `BooleanOptionalAction`, `'--' + name` over a literal tuple in a `for` statement, and `--help`. Subcommands are the literal `add_parser` names and the literal `choices` of the first positional argument of each parser that has no subparsers. The check identifies a parser by its enclosing function, or the module, and its variable spelling, so one parser's positional arguments and subparsers do not change another parser's choices. The choices of a parser that `add_parser` makes do not count at the start of the command: `smi-ingest inspect account` resolves, but the same command without `inspect` gives a missing command. Each long option word must be an option of that program with the exact spelling. The place of an option, short options, option values, placeholder subcommands such as `COMMAND` and words after `--` are not checked.
2. An option span starts with `--`. The option must be an option of a repository program or a whole option token of the source text.
3. A route starts with `/` or an HTTP method. It is not examined.
4. A path has no whitespace, and it has `/` or a known file extension. It resolves in the Git index or in the untracked files that exist, relative to the root or to the document. The comparison is byte for byte. A placeholder such as `<role>` or `{id}` matches one or more characters in one segment. `*` and `**` are globs. A trailing `/` needs a directory. A path whose first segment is a placeholder is not examined. A bare file name resolves by its basename.
5. A module is a dotted name whose first part is a package under `src/` or is `tools` or `harness`. The module file must exist, or the module must bind the last part.
6. A symbol is a dotted name or a call. For a class, each member must be defined in the class, in a repository base class or as a `self` attribute. For a table of a `schema.sql` file, the second part must be a column of that table. Otherwise every part must be a name. Each keyword of a call must be a parameter of one repository definition that has that name.
7. A name is an identifier. It must be a whole token of the source text, comments included, or one of the words `None`, `True`, `False`, `null`, `true`, `false`, `undefined` and `NaN`.

The source text is the tracked and untracked files under `src/`, `tools/`, `harness/tools/` and `examples/`, `.github/workflows/`, `pyproject.toml`, `compose.yaml` and the Python files under `tests/` and `harness/tests/` whose name does not start with `test_`. For a document under `tests/`, it also includes every file under `tests/`. Markdown files are not source text. The allowlist file `tools/docs_freshness_allowlist.toml` is never part of the source text, so an allowlist entry does not resolve its own item. It stays in the repository listing, and a path span that names it resolves. No other file leaves the source text. The check skips a source file that it cannot read or decode.

### Failure lines and allowlist

Each missing item gives one line: `Missing <kind> in <document>:<line>: <item>`. The kind is `path`, `command`, `option`, `module`, `symbol`, `parameter`, `name` or `table`. The item is a JSON string, and each nonprintable character is written as `\uXXXX`. Lines are sorted by document, line, kind and item, without duplicates.

The tracked allowlist `tools/docs_freshness_allowlist.toml` exempts intentional mentions. Each `[[allow]]` entry has exactly the strings `document`, `kind`, `item`, `category` and `reason`. An entry exempts every line of its document with its kind and item. The category is one of these values:

- `runtime_path`: a path that is not in the repository by design.
- `history`: a removed or renamed item that the document describes as past.
- `external_name`: a name of a third-party tool, library or service.
- `example`: an invented value that the document uses as an illustration.
- `planned`: an item that the document describes as not installed.

An entry must not cover a mention that the document shows as an existing repository item. Correct that mention in the document. The reason has 1 to 500 characters and at least one letter or digit. An entry that matches no failure gives `Unused docs freshness allowlist entry: <document> <kind> <item>`. A missing allowlist gives no exemptions. An allowlist that is not valid gives one `Invalid docs freshness allowlist: <detail>` line and no failure lines.

## Reason-code registries

Each covered set of reason codes and failure codes has one registry module in the module that emits it. The registry defines each code one time as a plain `str` constant. It also defines a `frozenset` of all codes and the named subsets, built from the constants. Emitters raise, return and store the constants. Consumers import the registry module.

| Registry | Module | Sets |
|---|---|---|
| API error codes, retry kinds and next actions | `src/smi_review/api/codes.py` | `ERROR_CODES`, `RETRY_KINDS`, `NEXT_ACTION` (mapping), `NEXT_ACTIONS` |
| Ingestion wait codes | `src/smi_ingestion/codes.py` | `WAIT_CODES` and the `Literal` alias `WaitCode` |
| Cost codes | `src/smi_costs/codes.py` | `COST_CODES`, `REFUSAL_REASONS`, `PAUSED_REASONS`, `METER_FAILURE_REASONS`, `INVALID_COST_FIELDS` |
| Recent X codes | `src/smi_monitoring/recent/codes.py` | `RECENT_X_CODES` |
| Polling codes and statuses | `src/smi_monitoring/polling/codes.py` | `POLLING_CODES`, `POLLING_STATUSES` |
| Volume assessment codes | `src/smi_monitoring/alerts/codes.py` | `VOLUME_OUTCOMES`, `VOLUME_LIMITATIONS`, `VOLUME_CODES` |
| Controversy assessment codes | `src/smi_monitoring/semantic/codes.py` | `CONTROVERSY_STATUSES`, `CONTROVERSY_OUTCOMES`, `CONTROVERSY_REASONS`, `CONTROVERSY_LIMITATIONS`, `CONTROVERSY_CODES` |

A code that the recent owner and the polling owner both emit is in the recent registry only. The polling owner imports it. `INVALID_COST_FIELDS` maps each field of the cost `text(value, field)` helper to its `invalid_cost_<field>` code. The helper takes the code from this mapping. An unmapped field raises `KeyError`. `operator.py` builds `REASONS` and `STATUSES` from individually named registry constants. A new registry code does not enter `REASONS` automatically.

Some sets have no registry, because their owner adds values freely. Examples are the task failure codes, the HTML error map and the other `EvidenceError` codes of `smi_ingestion`.

### One spelling

In an owner module (the registry directory and every directory below it), no string literal is equal to a code of its registry. The same rule applies to the files that emit or consume the set and that the contract consumer table names. A literal that is equal to a code of another owner's registry is outside the rule for that file. Test files keep their literals.

`tools/registry_literal_exceptions.toml` lists the only permitted literals. These literals have the same spelling as a registered code but a different meaning. Each entry has exactly the keys `file`, `literal` and `reason`. The reason has at least one letter or digit. The agreement test fails for an entry that matches no literal in its file.

### Client registry

`src/smi_review/static/client/registry.mjs` is generated. Do not edit it. Make it again after a change to `src/smi_review/api/codes.py`:

```bash
uv run --locked python tools/generate_client_registry.py > src/smi_review/static/client/registry.mjs
```

The generator takes no argument. It reads the Python registry without an import, prints the module to stdout and writes no file. The same registry always gives byte-identical output. The equality test compares the tracked file with the output in memory.

### Agreement test

`tests/test_h3_registries.py` reads the Python source with `ast`. It reads the client modules with the tools-locked Acorn **8.15.0** parser, which the tracked Node script `tests/h3_js_scan.mjs` runs with `node`. Install the parser with `npm ci --prefix tools --ignore-scripts`. The script parses each client file as ECMAScript 2022 module text and prints the syntax facts as JSON: the string literals, the templates, the object properties and the expression trees of the property values. The Python side holds no JavaScript lexer. One `node` run reads all the files of one check. The script adds one plugin to Acorn: a `/` after `?.` and a keyword name, as in `obj?.return / 2`, is a division, as Acorn already reads it after `.`. A client file that the parser rejects, a missing `node` and a missing or different Acorn package make the test fail with an error that names the file, the program or the install command. They never give an empty result. Acorn decodes the escapes of a client string as JavaScript does, so an escaped key or an escaped API code is found as the plain spelling is. Each string literal and each object property counts wherever it is, also inside a template substitution `${…}`. A template string without a substitution counts as a string. It fails, with the file and line, when:

- a recognized slot holds a code that is not in its registry, or holds a code that is built at run time (an f-string or a concatenation);
- a literal breaks the one-spelling rule;
- a listed consumer does not give its documented fallback for an unknown code;
- a marked documented list is not equal to its registry set.

The recognized slots are:

- API: the `code` argument of `ApiFault` and of the router `reject`, and their defaults. The `retry_kind` argument of `ApiFault` and its default. The values of `NEXT_ACTION`. The `code`, `retry_kind` and `next_action` values of an error object in `src/smi_review/static/client/api.mjs`, with an unquoted or a quoted key.
- Ingestion waits: a `waiting=` keyword argument, and the `code` argument and default of a function with the name `wait`.
- Cost, recent X and polling codes: the first positional argument or the `code=` keyword of `EvidenceError` and of each direct or transitive subclass that a Python file under `src/` defines. The code argument of `require(condition, code)`. A dict entry or a keyword argument with the name `reason`, `code`, `failure_code` or `blocked_reason`. An assignment to a name or attribute that ends in `reason`. A string of a literal tuple that a `for` statement binds to a name that ends in `reason` or `code`. The field argument of the cost `text(value, field)` helper.
- Polling statuses: a dict entry or a keyword argument with the name `status` in the polling owner.

In a slot, the test reads the slot expression and the string leaves of conditional, `or` and `and` expressions. A chain of `+` and `%` operations in a slot builds a code at run time when one of its operands, at any depth of the chain, is a string or an f-string. In a client error object, the leaves are the whole value, the two branches of `?:` (not its condition) and the operands of `||`, `&&` and `??`, also inside parentheses that only group. A template string with a substitution in a leaf builds a code at run time. A `+` in a leaf builds a code at run time when one of its operands, also in a nested or grouped `+`, is a string or a template string. A string in the arguments of a call, in a subscript, in an array or object literal, before a member access or in a condition is outside the slot. The test reads the parsed expression, so JavaScript precedence and associativity decide the outer operator. An arrow function, an assignment and a unary or update expression have no leaf, also when their body or operand contains `?:`, `||`, `&&`, `??` or `+`. A comparison (`==`, `===`, `!=`, `!==`, `<`, `>`, `<=`, `>=`, `in` or `instanceof`), a shift (`<<`, `>>`, `>>>`), a bitwise operator (`|`, `&`, `^`) and a subtraction have no leaf when they are the outer operator, also when an operand is a concatenation. `+` and `-` group to the left, so `'gone_' + x - y` is a subtraction and has no leaf, and `x - y + 'gone_'` is a concatenation. A numeric literal (also `1e-3` or `1.`), a regular-expression literal and a postfix `++` or `--` are operands, and a member name after `.` or `?.`, also a keyword such as `return` or `in`, is an operand. A slot in the polling owner also accepts a recent X code. These forms are outside the slots: positional arguments of other helper functions, values from names, calls and `getattr`, and tuples that a `for` statement binds to other names.

### Documented lists

A documented list is the set of code spans between `<!-- registry: <name> -->` and `<!-- /registry -->`. These are the inline code spans of the freshness check (see "Checked documents and examined text") that open on a line between the two markers. A span can continue over more lines, and a backtick string without an equal closing string or with a backslash before it is text. The test reports a span at the line where it opens. The test reads the same checked documents as the freshness check, from the Git listing. Each marker is the only content of its line and is outside a fenced block. A line inside an inline code span that continues from an earlier line is not a marker. Each code span in the region is a code of the named set, and the region contains all codes of the set. A code can occur more than one time. A marker that is not closed, a nested marker or an unknown name fails the test. The names are `api-error-codes`, `api-retry-kinds`, `api-next-actions`, `ingestion-wait-codes`, `cost-codes`, `cost-refusal-reasons`, `cost-paused-reasons`, `cost-meter-failure-reasons`, `recent-x-codes`, `polling-codes` and `polling-statuses`.

## Client and API verification

The shared command now needs Node.js 22 or newer. Before its static-only return, it runs the actual catalog checker and `node --test`. The local tested baseline is Node `v25.2.1`. CI installs the same version with the pinned [setup-node v7.1.0](https://github.com/actions/setup-node/releases/tag/v7.1.0). CI disables the package-manager cache and installs the locked tools-only npm parser dependency. CI permits thirty minutes for the complete shared checks. The runtime uses bundled plain ES modules and local API calls, and it needs no build, CDN or downloaded font.

```bash
node --version
npm ci --prefix tools --ignore-scripts
node tools/check_client.mjs
node --test tests/client/*.test.mjs
uv run --locked python tools/check.py --static
uv run --locked pytest tests/test_client_foundation.py tests/test_review.py tests/test_pilot_configuration.py -q
uv run --locked python tools/check.py
```

`tests/client/composer-check.mjs` explores each order of the composer events of a budget against a model server. `composer.test.mjs` runs small budgets. After a change of `composer.mjs`, run the larger default budget also: `node tests/client/composer-check.mjs` (`violations` must be empty).

Run PostgreSQL suites sequentially in one shared or unconfigured database pool. Runs with a separate database for each run can go at the same time. `tests/test_client_foundation.py` starts a real loopback server with PostgreSQL owners and downloads the shipped module assets. Then it executes those actual modules in Node against real bootstrap and command responses. Its element contracts are not a browser or a DOM renderer. The successful command is explicitly composed for tests and is not installed in production.

The tests send these cases over HTTP: Host, Origin and CSRF checks, unknown or duplicate fields, forged authority and bounded serialization. Node tests with a controlled clock prove the behavior for these cases: the removal of displayed values, races, delays, invalid metadata, disposal and the safe preservation of state. A controlled broken Node test must make the shared static command fail. If Node is missing, the command also fails explicitly. Neither check silently skips missing prerequisites.

The strict `[review]` keys `display_max_age_seconds` (default 30) and `revalidation_interval_seconds` (default 15) accept integers 1..300. The interval must not be greater than the maximum age. The keys go into the effective digest and the bootstrap. They are engineering defaults for the display, not a policy for source retention or capture age. See the [D1–D4 client/adapter contracts](local-review.md#shared-client-foundation) and the [human review checklist](client-review-checklist.md). No check authorizes browser automation or claims an actual quality of the rendered pages or the language.


## Controlled literal retrieval reference

After the focused tests, run `uv run --locked python tools/benchmark_retrieval.py --output /tmp/retrieval-benchmark.json` alone against local PostgreSQL 16. The benchmark builds an isolated schema and then drops it. Through the public operations, it ingests and publishes 1,000 posts (social media content items) in 200 publications. It alternates the core GIN index and an isolated equivalent term-posting index. For each category, five warmups and twenty fresh requests include the complete public query materialization and manifest commits. The benchmark excludes fixture, model and provider I/O.

The benchmark records these items separately: first observations, p50, p95, max, errors, work and output checks, retry-cache timing, plans, index sizes and environment. The controlled p95 budget is two seconds. It is not a CI stopwatch or a universal SLA. Never run this benchmark concurrently with database tests. [Contract](adr/0024-governed-literal-retrieval.md).

## Agent harness

The directory `harness/` contains tools for work with several agent roles: a guard for the tests, a recorder for the full check and separate worktrees for each role. The shared check does not start them, and the product does not need them. See `harness/docs/tools.md`.
