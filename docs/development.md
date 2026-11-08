# Development verification

Run the same check command used by CI:

```bash
uv sync --locked
uv run --locked python tools/check.py
```

The command runs Ruff correctness/syntax lint, validates local product-document links, physical ERD table coverage and relative instruction symlinks, runs Node catalogs/module tests, checks PostgreSQL connectivity once, then runs pytest with bounded failure output. Tests use temporary schemas and remove them after execution.

Start the local database with `docker compose up -d --wait postgres`, or configure `SMI_TEST_DATABASE_URL` for another development/test PostgreSQL instance. Failed preflight produces one sanitized actionable message and stops before database-dependent tests.

Use `uv run --locked python tools/check.py --static` for lint, documentation, catalog and Node module checks without PostgreSQL. Test prerequisites are deliberate; a missing database is a failed check rather than a silently skipped test suite.

The [CI workflow](../.github/workflows/checks.yml) runs on pushes and pull requests, provides PostgreSQL 16 and invokes this same command with locked dependencies. The configured workflow becomes active when the change is pushed to the repository. Branch-protection requirements remain repository hosting configuration.

## Relative fixture time

The [shared test clock](../tests/support/clock.py) captures one aware UTC session base. Each test receives an independent mutable `verification_clock`. Relative captures, retention deadlines, rolling windows, accounting periods, and attestations use that base. Existing explicitly injected calendar and DST clocks keep their original instants.

`tests/conftest.py` binds an explicit allowlist of module-local Python `datetime` inputs. Those bindings also reach threads and reconstructed owners and restore after each test. Use existing public `clock=` injection for an owner under test. Advance `verification_clock` to exercise an eligibility deadline. Monotonic transport limits, synchronization waits, filesystem age, and PostgreSQL server time keep their real clocks.

Run the converted behavioral subset normally and with its base shifted 90 days.

```bash
uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
SMI_TEST_CLOCK_SHIFT_DAYS=90 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
```

The verbose session header records the unshifted base, day offset, and effective base. To compare two runs from exactly the same instant, set `SMI_TEST_CLOCK_BASE` to a real aware UTC instant captured for that verification run and reuse it in both commands. The default always captures the current instant. The day offset applies once.

Run these commands sequentially against one database. Separate test schemas share PostgreSQL session advisory locks keyed by workspace and topic, so parallel suite processes can interfere.

The subset includes fresh, stale, and unknown source captures, expiry and permanent withholding, rolling seven-day acceptance and rejection, and accounting admission before, within, and after its period with counted simulated external calls. Fixed historical cases also provide regression coverage. Their unchanged timestamps alone do not establish shifted eligibility behavior.

`unbound_clock` checks exercise the real default Python clock. `process_clock` checks exercise subprocess or CLI boundaries, which do not inherit pytest bindings. Both remain in the complete shared check and are excluded only from controlled-shift evidence. Database expiry fixtures use SQL-relative intervals and still execute `EvidenceStore.expire` against PostgreSQL's actual `now()` predicate.

## Complete failure inventory

To list every failure before a fixture conversion, run the whole suite without `--maxfail`.

```bash
uv run --locked pytest -q --tb=short
```

Retain every failing node ID and classify it as clock-aging or another defect. The shared check keeps its bounded failure output for routine local and CI verification.

## Verified baseline

On 2026-11-07, `uv run --locked python tools/check.py` passed lint, documentation consistency, real PostgreSQL preflight, and all 911 tests. The normal and +90-day controlled-clock selections each passed all 332 selected tests from the same recorded real UTC base. The full shared check includes the separate default-clock, subprocess, CLI, historical-calendar, and DST cases. No product freshness, retention, or window policy changed.

These results describe that verification run. Rerun the commands against the current code and database before reporting a new baseline.

## Validated pilot configuration

Both installed entry points accept `--config PATH`. The shared [configuration owner](../src/smi_review/configuration/AGENTS.md) provides `PilotConfig.load(path)`, `compose(config)` and `readiness(config)`. TOML version 1 is bounded to 64 KiB. Unknown keys, duplicate TOML keys, wrong types, unsupported versions and owner-invalid limits fail with a fixed reason and field name. Parser recursion from deeply nested input is sanitized as `configuration_unreadable` within the same 64 KiB boundary. Loading reads no environment, database or provider. Startup resolves every declared secret reference, including disabled routes. Missing or invalid references fail before serving or dispatching. Exceptions do not print file contents, paths, DSNs, credentials or provider errors.

```bash
uv run --locked smi-ingest --config pilot.toml readiness
uv run --locked smi-ingest --config pilot.toml migrate
uv run --locked smi-review --config pilot.toml
```

`PilotComposition.db` exposes the shared database without creating payload storage. The `evidence` and `runner` properties initialize their configured storage graph on first explicit evidence/ingestion use; `task_worker()` creates a worker on the configured root only when requested. Server startup, readiness, inspection and migration do not require a writable unused payload directory. Actual ingestion, imports, replay/resume, evidence cleanup and workers retain their storage requirements.

Readiness is available before startup succeeds. Migration remains the separate explicit operator command. `GET /readiness` on a successfully started server returns the same source-free projection with loopback Host checking and no-store headers. It reports each route's declared mode, enabled state, installed capability, named missing local prerequisites, configuration digest and unverified provider acceptance. There is no global live-ready flag. Missing database/schema, catalog, scope, binding, incompatible scope basis/rate, absent ceiling, inactive cost period and current accounting blockage do not cause automatic setup. Readiness uses public workspace-scoped reads and never creates operations, activates topics/schedules, collects evidence or calls a provider.

### TOML version 1

All sections are optional except `version = 1`. Routes default to disabled and `simulated`. Paths resolve relative to the configuration file. Filesystem paths retain strict string, nonblank and control-character checks without the 200-character short-label cap; identifiers keep their existing bounds. Store only environment-variable **names**, never secret values or a literal database URL. The following declares a local simulated model; the operator must explicitly register `my-catalog` and configure `pilot-model` before dependent operations can run.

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

These model weights/bounds are an example synthetic contract, not provider rates, prices or performance claims. `model_contract_version` is optional for simulation and required by the existing pinned provider contract. Provider configuration uses the exact supported snapshot, weights, basis and bounds described in [costs](costs.md#responses-token-measurement-and-provider-provenance); configuration cannot broaden it. The fixture model returns configured additive criteria, preserves deterministic candidate order with exact input judgments/citations, and selects the first supplied knowledge support ID. It reports one fictional input and one fictional output usage unit per result, not tokenization or provider measurements. It does not understand prose, judge relevance or establish recommendation quality. Existing validators, human constraints, explicit interpretation selection, support policy and synthetic accounting still apply. Semantic detection is unavailable for this fixture route. No fallback from a provider failure exists.

| Section | Accepted keys and defaults |
| --- | --- |
| `database` | `url_env` (optional exact environment reference), `schema` (optional existing schema). With no URL reference or explicit DSN, use the documented local development connection |
| `local` | `actor_id = "local-marketer"`, `workspace_id = "local"`, `evidence_dir = ".evidence"`, optional registered `catalog_id` |
| `cost_scopes.NAME` | Optional named `CostScope` definition, validated even when unselected. Required strings `scope_id`, `provider`, `service`, `classification`, `currency`, `period_start`, `period_end`; metered definitions also require `unit`, `rate_version`, exact `unit_rate` string/integer. Optional `measurement_basis` defaults to `synthetic`. No unknown keys, floats or implicit application |
| `review` | `port = 8765` (0–65535; zero selects a free local port), `schedule_operator = false`, `monitoring_operator = false`; `display_max_age_seconds = 30`, `revalidation_interval_seconds = 15` (strict 1..300, interval no greater than maximum age) |
| `routes` | Exactly `model`, `x_recent`, `brightdata_keyword`, `brightdata_profile`, `email` |
| Each route | `mode` is `simulated` or `provider`; `enabled`, `operation_authorized`, `source_use_authorized` are independent strict booleans defaulting false; optional `credential_env`, `scope_id`, `fixture` |
| `routes.model` | Also `contract` with the existing `ResponsesRoute` fields except `execution_mode`, which comes from `mode`; `criteria` is 1–20 fully specified valid criteria for enabled fixture simulation. It requires the fixture model/revision names above |
| `routes.x_recent` | Enabled simulated mode requires a local `fixture`; provider mode rejects a fixture. Installed live caps remain one page, one request and ten posts. Unsupported cap keys fail validation |
| `routes.brightdata_keyword` | Enabled simulation requires the installed `offline-keyword-json` manifest through `offline.manifest`. Provider mode uses the existing gated task worker. No fixture relabels a provider collector |
| `routes.brightdata_profile` | Enabled simulated profile collection is uninstalled and rejected. Provider credentials feed the direct supplied-profile collector and approved task nickname supplementation; their existing scope/cost contracts remain distinct |
| `routes.email` | Classification and optional secret reference only. Readiness reports `email_transport_uninstalled`; S02 sends no email |
| `offline` | Optional `manifest`, `version = "offline-fixture-v1"`, `limits`, `supplementation`. Manifest commands can omit their repeated CLI flag when configured here |
| `offline.limits` | Strict positive 64-bit integers `max_requests`, `max_pages`, `max_records`, `max_bytes`; the existing task owner enforces its smaller hard limits. Only supplied keys override each consumer. Omitted/empty fields retain task defaults (ten records) and general ingestion defaults (100 records); `max_requests = 3` leaves those record defaults unchanged |
| `offline.supplementation` | Existing `SupplementationPolicy` keys only: `version`, `field`, `route`, `max_capture_age_seconds`, `expected_information_value`, `minimum_information_value`. Owner validation preserves nickname-only scope |
| `monitoring` | Optional `volume` with `minimum_baseline_posts`, `minimum_increase_posts`, `minimum_ratio`; optional `controversy` with `minimum_concern_posts`, `minimum_counterposition_posts`. Existing owner bounds apply |
| `defaults` | `topic_cadence_minutes = 60` (1–1440), `topic_window_minutes = 120` (1–10080), `topic_max_records = 50` (1–100), `topic_retention_hours = 24` (1–720), `runtime_interval_seconds = 60` (1–3600, retained for S09). Topic values populate only new topic forms. Continuous runtime is uninstalled |

The bound catalog is the default for new campaign/investigation forms. It must exist in the trusted workspace; there is no automatic registration or substitution. An older valid saved brief keeps its own catalog and remains usable when the default changes. File edits never rewrite admitted task, window, occurrence, topic or schedule history.

### Exact secret references and legacy precedence

The file chooses the exact variable name independently for every route. There are no file-mode aliases or fallback between keyword and profile keys. For example:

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

For provider model mode, explicitly use `routes.model.credential_env = "OPENAI_API_KEY"` or another exact operator-chosen name. Database `url_env = "SMI_DATABASE_URL"` names its credential-bearing DSN. The example source/email references above are declarations, so even with `enabled = false` startup requires each declared variable. Omit unused references entirely. Diagnostics include `missing_secret:VARIABLE_NAME` or `invalid_secret:VARIABLE_NAME`, never the value. Legacy configuration-free keyword workers still use **`BRIGHT_DATA_API_TOKEN`** after their three explicit flags, and legacy direct supplied-profile ingestion still uses **`BRIGHTDATA_API_TOKEN`**. Legacy profile supplementation falls back to the primary key only when no distinct profile key was supplied by trusted construction.

Without `--config`, existing flags, environment/default DSN/schema/evidence directory and command behavior remain available. With a file, omitted parser defaults do not overwrite settings. Accepted unambiguous argparse abbreviations have the same effect and digest as full option names. Explicit presence comes from parsed destinations, including false values, rather than raw spelling. Explicit scalar flags override corresponding fields, undergo the same validation and change the effective non-secret digest. `--dsn` overrides the connection without serializing its password; only non-secret connection identity contributes to the digest. Changing a resolved secret alone does not change the digest. `--actor`, `--workspace-id`, `--evidence-dir`, `--schema`, review `--port` and operator flags map directly to their named fields. `--offline-manifest`/`--offline-route-version` map to `offline`; `--recent-x-fixture` selects enabled simulated X; threshold JSON maps to `monitoring.volume`. Ingestion limit flags map to `offline.limits` for that invocation.

`--enable-live-discovery` maps only to keyword `enabled`; its `--no-enable-live-discovery` counterpart explicitly disables it. On the live worker, `--authorize-live-operation`/`--no-authorize-live-operation` and `--authorize-source-use`/`--no-authorize-source-use` independently override their corresponding gates. No gate is OR-ed into another. `run-offline-task` always creates a worker with live execution disabled, including with a provider-enabled file. Configuration supplies no recorded topic/schedule activation, exact assistant approval, source-policy permission or spending exemption.

For the simulated model, tests use public `UsageAccounting.configure_scope(CostScope(...))` with `classification="metered"`, `unit="weighted_token"`, the matching `scope_id`/`rate_version` and synthetic measurement basis, then `configure_ceiling` for the same currency and active period. Register the intended catalog through `KnowledgeStore.register_catalog`. Publish permitted support through public ingestion/publication operations. Startup performs none of this. Use the shipped `configure-cost-scope` and `set-cost-ceiling` commands described under [Explicit operator commands](#explicit-operator-commands) for model accounting setup. Catalog registration and publication remain separate explicit prerequisites.

Focused verification is `uv run --locked pytest -q tests/test_pilot_configuration.py`. It drives the shipped file-configured server, all three simulated HTTP journeys, public accounting, source-free diagnostics, authority refusal, credential routing and legacy CLI paths against real PostgreSQL.


### Explicit operator commands

The seven controls require `smi-ingest --config PATH COMMAND`. The effective file supplies the human workspace/actor. Actor, workspace and worker override flags are rejected, including abbreviations. Existing explicit connection/schema overrides and unambiguous option abbreviations remain available. The ingestion parser emits fixed JSON `invalid_arguments` with exit 2 for parse failures, including legacy subcommands, without echoing submitted values.

`configure-cost-scope --section NAME` applies exactly one validated `[cost_scopes.NAME]` through accounting. Canonical definitions contribute to the non-secret digest. Neither load, compose, readiness nor another section's command applies them. Migration remains explicit; commands do not create a schema, register a catalog, configure a topic/source policy or materialize payload directories. See the [cost setup sequence](user-guide.md#221-explicit-scope-rates-binding-and-allowance) and [bounded polling sequence](user-guide.md#19-configure-separate-periodic-live-x-authority).

The command facade is `OperatorCommands` in `smi_review.configuration.operator`; it delegates all validation, locking, retries and writes to the composed public owners. Operator controls use `app.actor`; `run-x-due --once` uses the allowed `app.worker` automation. No command selects a worker identity. Result projections contain fixed status/reasons, generated UUIDs and selected monetary metadata, without source records, request arguments, provider handles or raw exceptions. Configuration, database and unknown-owner failures have fixed codes. Failure exits 1, parse/uncertain exits 2, and no-work/waiting outcomes remain distinct statuses with exit 0. A waiting result is not successful dispatch.

Run `uv run --locked pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q` sequentially before the full shared check. These tests use real PostgreSQL, the shipped CLI parser and server, command-created accounting, counted fake HTTPS and the shared controlled clock. They establish local software behavior only; provider authorization and actual live acceptance remain separate.

## Client and API verification

The shared command now requires Node.js 22 or newer and runs the actual catalog checker plus `node --test` before its static-only return. The local tested baseline is Node `v25.2.1`; CI installs the same version with pinned [setup-node v7.1.0](https://github.com/actions/setup-node/releases/tag/v7.1.0), without package-manager caching or npm dependencies. CI permits twenty minutes for the complete shared checks. Runtime uses bundled plain ES modules and local API calls; no build, CDN or downloaded font is needed.

```bash
node --version
node tools/check_client.mjs
node --test tests/client/*.test.mjs
uv run --locked python tools/check.py --static
uv run --locked pytest tests/test_client_foundation.py tests/test_review.py tests/test_pilot_configuration.py -q
uv run --locked python tools/check.py
```

Run PostgreSQL suites sequentially. `tests/test_client_foundation.py` starts a real loopback server with PostgreSQL owners, downloads shipped module assets, and executes those actual modules in Node against real bootstrap/command responses. Its element contracts are not a browser or DOM renderer. The successful command is explicitly test-composed and is not installed in production. Host/Origin/CSRF, unknown/duplicate fields, forged authority and bounded serialization are exercised over HTTP. Node controlled-clock tests prove displayed-value clearing, races, delays, invalid metadata, disposal and safe state preservation. A controlled broken Node test must make the shared static command fail; missing Node also fails explicitly. Neither check silently skips missing prerequisites.

The strict `[review]` keys `display_max_age_seconds` (default 30) and `revalidation_interval_seconds` (default 15) accept integers 1..300 with interval no greater than maximum age. They enter the effective digest and bootstrap. They are engineering display defaults, not source-retention or capture-age policy. See the [D1–D4 client/adapter contracts](local-review.md#shared-client-foundation) and [human review checklist](client-review-checklist.md). No S04 check authorizes browser automation or claims actual rendered/language quality.


## Controlled literal retrieval reference

After focused tests, run `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/implementor/S07-benchmark.json` alone against local PostgreSQL 16. It builds and drops an isolated schema, publicly ingests/publishes 1,000 posts across 200 publications, and alternates core GIN and an isolated equivalent term-posting index. Five warmups and twenty fresh requests per category include complete public query materialization/manifest commits; fixture/model/provider I/O is excluded. First observations, p50/p95/max/errors/work/output checks, retry-cache timing, plans, index sizes and environment are recorded separately. The controlled p95 budget is two seconds; it is not a CI stopwatch or universal SLA. Never run this concurrently with database tests. [Contract](adr/0024-governed-literal-retrieval.md).
