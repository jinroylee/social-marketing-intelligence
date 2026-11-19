# Development verification

Run the same check command used by CI:

```bash
uv sync --locked
npm ci --prefix tools --ignore-scripts
uv run --locked python tools/check.py
```

The command checks test integrity first, runs Ruff correctness/syntax lint, validates local product-document links, physical ERD table coverage and relative instruction symlinks, runs Node catalogs/module tests, checks PostgreSQL connectivity once, then runs every collectable pytest test with short tracebacks. Tests use temporary schemas and remove them after execution.

Start the local database with `docker compose up -d --wait postgres`, or configure `SMI_TEST_DATABASE_URL` for another development/test PostgreSQL instance. Failed preflight produces one sanitized actionable message and stops before database-dependent tests.

Use `uv run --locked python tools/check.py --static` for lint, documentation, catalog and Node module checks without PostgreSQL. Test prerequisites are deliberate; a missing database is a failed check rather than a silently skipped test suite.

The [CI workflow](../.github/workflows/checks.yml) runs on pushes and pull requests, provides PostgreSQL 16, installs the tools-only parser with `npm ci --prefix tools --ignore-scripts`, supplies `SMI_CHECK_BASE` from its selected event comparison, and invokes this same command with locked dependencies. The configured workflow becomes active when the change is pushed to the repository. Branch-protection requirements remain repository hosting configuration.

CI first runs `python -m tools.h1.ci` against the Actions event. PRs retain the exact base SHA and ordinary pushes retain the exact nonzero before SHA; missing objects are explicitly fetched from origin. New branch/tag pushes with zero or absent before select the fork with the fetched default branch. A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error. An unavailable explicit event base also refuses instead of falling back to a different window. This CI selection/fetch happens outside the guard; caller-invalid guard bases still exit 2 and the guard never fetches or substitutes HEAD.

The full-history checkout supplies the default-branch remote-tracking ref. The selector uses that available history first and fetches the ref only when missing; unavailable transport does not invalidate an already available fork. A missing explicit event object still needs a successful fetch or an operational refusal.

## Relative fixture time

The [shared test clock](../tests/support/clock.py) captures one aware UTC session base. Each test receives an independent mutable `verification_clock`. Relative captures, retention deadlines, rolling windows, accounting periods, and attestations use that base. Existing explicitly injected calendar and DST clocks keep their original instants.

`tests/conftest.py` binds an explicit allowlist of module-local Python `datetime` inputs. Those bindings also reach threads and reconstructed owners and restore after each test. Use existing public `clock=` injection for an owner under test. Advance `verification_clock` to exercise an eligibility deadline. Monotonic transport limits, synchronization waits, filesystem age, and PostgreSQL server time keep their real clocks.

Run the converted behavioral subset normally and with its base shifted 90 days.

```bash
uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
SMI_TEST_CLOCK_SHIFT_DAYS=90 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
```

The verbose session header records the unshifted base, day offset, and effective base. To compare two runs from exactly the same instant, set `SMI_TEST_CLOCK_BASE` to a real aware UTC instant captured for that verification run and reuse it in both commands. The default always captures the current instant. The day offset applies once.

Run these commands sequentially against one shared or unconfigured database pool. The H2 exception below applies only to verified separate role databases after coordinator activation. Separate test schemas share PostgreSQL session advisory locks keyed by workspace and topic, so parallel suite processes can interfere.

The subset includes fresh, stale, and unknown source captures, expiry and permanent withholding, rolling seven-day acceptance and rejection, and accounting admission before, within, and after its period with counted simulated external calls. Fixed historical cases also provide regression coverage. Their unchanged timestamps alone do not establish shifted eligibility behavior.

`unbound_clock` checks exercise the real default Python clock. `process_clock` checks exercise subprocess or CLI boundaries, which do not inherit pytest bindings. Both remain in the complete shared check and are excluded only from controlled-shift evidence. Database expiry fixtures use SQL-relative intervals and still execute `EvidenceStore.expire` against PostgreSQL's actual `now()` predicate.

## Complete failure inventory

To list every failure before a fixture conversion, run the whole suite without `--maxfail`.

```bash
uv run --locked pytest -q --tb=short
```

Retain every failing node ID and classify it as clock-aging or another defect. The shared check runs every collectable test in a started pytest stage with short tracebacks and continues past ordinary collection errors; it does not stop at the first failure.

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

The shared command now requires Node.js 22 or newer and runs the actual catalog checker plus `node --test` before its static-only return. The local tested baseline is Node `v25.2.1`; CI installs the same version with pinned [setup-node v7.1.0](https://github.com/actions/setup-node/releases/tag/v7.1.0), with package-manager caching disabled and the locked tools-only npm parser dependency installed. CI permits thirty minutes for the complete shared checks. Runtime uses bundled plain ES modules and local API calls; no build, CDN or downloaded font is needed.

```bash
node --version
npm ci --prefix tools --ignore-scripts
node tools/check_client.mjs
node --test tests/client/*.test.mjs
uv run --locked python tools/check.py --static
uv run --locked pytest tests/test_client_foundation.py tests/test_review.py tests/test_pilot_configuration.py -q
uv run --locked python tools/check.py
```

Run PostgreSQL suites sequentially within one shared or unconfigured database pool; verified separate H2 role bindings have the concurrent path described below. `tests/test_client_foundation.py` starts a real loopback server with PostgreSQL owners, downloads shipped module assets, and executes those actual modules in Node against real bootstrap/command responses. Its element contracts are not a browser or DOM renderer. The successful command is explicitly test-composed and is not installed in production. Host/Origin/CSRF, unknown/duplicate fields, forged authority and bounded serialization are exercised over HTTP. Node controlled-clock tests prove displayed-value clearing, races, delays, invalid metadata, disposal and safe state preservation. A controlled broken Node test must make the shared static command fail; missing Node also fails explicitly. Neither check silently skips missing prerequisites.

The strict `[review]` keys `display_max_age_seconds` (default 30) and `revalidation_interval_seconds` (default 15) accept integers 1..300 with interval no greater than maximum age. They enter the effective digest and bootstrap. They are engineering display defaults, not source-retention or capture-age policy. See the [D1–D4 client/adapter contracts](local-review.md#shared-client-foundation) and [human review checklist](client-review-checklist.md). No S04 check authorizes browser automation or claims actual rendered/language quality.


## Controlled literal retrieval reference

After focused tests, run `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/implementor/S07-benchmark.json` alone against local PostgreSQL 16. It builds and drops an isolated schema, publicly ingests/publishes 1,000 posts across 200 publications, and alternates core GIN and an isolated equivalent term-posting index. Five warmups and twenty fresh requests per category include complete public query materialization/manifest commits; fixture/model/provider I/O is excluded. First observations, p50/p95/max/errors/work/output checks, retry-cache timing, plans, index sizes and environment are recorded separately. The controlled p95 budget is two seconds; it is not a CI stopwatch or universal SLA. Never run this concurrently with database tests. [Contract](adr/0024-governed-literal-retrieval.md).

## H1 test integrity and recorded checks

Install the locked tools-only parser with `npm ci --prefix tools --ignore-scripts` after `uv sync --locked`. Acorn **8.15.0** parses ECMAScript 2022 without importing inspected modules. `.mjs` and `.js` use module mode; `.cjs` uses script mode. Python uses `ast` and `tokenize`, including encoding cookies and BOMs. There is no parser download during a check.

`uv run --locked python tools/check_test_integrity.py --base REV [--head REV]` inspects the selected direct comparison. `uv run --locked python tools/check.py [--base REV] [--static]` invokes the same guard first. Use complete flag names. Explicit `--base` overrides `SMI_CHECK_BASE`; otherwise use `HEAD~1`. Empty, missing or non-commit bases fail closed. There is no implicit merge-base, ancestry requirement, automatic fetch or fallback. Working-tree mode compares base-to-index and base-to-working-tree separately, including nonignored new test/protected files. CI fetches history and supplies its event baseline. Nested shared-check invocations retain the resolved baseline.

Existing executable Python and Node tests, imports, decorators, setup and helpers are compared conservatively as ordered syntax. Existing non-code fixtures under tests require exact approval when changed. Independent additions and formatting with identical syntax remain allowed. Duplicate/rebound existing test/assertion bindings, changed assertions, exception expectations or parametrization require review. Actual suppression comments retain their associated statement/region; quoted fixture strings are data. Static import/simple-assignment aliases are supported. Arbitrary dynamic alias/eval equivalence is outside this check.

Static module/class bindings include conditional definitions, loop/with/assignment-expression targets, deletion, class/fixture member writes and known assertion API replacement. Direct module-level process exits are guarded. These checks inspect syntax without executing source or attempting general runtime/eval analysis.

An independently introduced ordinary constant or ordinary import name may repeat, in either a new file or an existing file. A narrow `except ImportError` import fallback is allowed. Repetition alone does not require approval; duplicate tests, recognized test/assertion API replacement and rebinding a baseline name still do. New files remain subject to suppression, broad-handler and protected-path rules; copying a helper does not authorize removal or alteration of its original.

Guard input limits are **8 MiB** per monitored source/approval file, **32 MiB** total and approval-JSON depth **64**. Logs have no product size cap. JSON rejects duplicate keys, unknown fields, non-finite numbers and BOMs; schema_version is integer 1, not a boolean. Unsupported source grammar/encoding/resources return INPUT_INVALID, without source excerpts or tracebacks. Diagnostic paths are JSON quoted, retain exact Unicode/Git spelling and escape terminal controls. Lines use language parser positions. Diagnostic tuples are deduplicated and ordered by path, numeric line and rule.

The rule IDs are ASSERTION_CHANGE, EXCEPTION_GUARD_CHANGE, PARAMETER_CHANGE, TEST_CHANGE, SUPPRESSION_ADDED, BROAD_EXCEPT_ADDED, PROTECTED_CHANGE, APPROVAL_INVALID and INPUT_INVALID. Guard exits are 0 for clean/approved, 1 for violations and 2 for invalid input. Restore the change or request exact product-owner approval. The shared check forwards nonzero guard status and diagnostics.

### Closed additive detection scope

The guard is a conservative review trigger, not proof that additive code cannot undermine a test. Existing test/helper edits, deletions and protected-file changes still require exact approval independently of the list below. Supported dynamic code outside this list is not represented as statically proved safe.

The explicit Python star tables are pytest/unittest root exports already listed by the policy, `_pytest.outcomes` skip/Skipped/xfail, and `unittest.case` TestCase/skip/skipIf/skipUnless/expectedFailure/SkipTest. Known async bases are `unittest.IsolatedAsyncioTestCase` and `unittest.async_case.IsolatedAsyncioTestCase`, including direct and aliased imports and same-file subclasses/mixins. Unknown exports are not discovered at runtime.

Exact lowercase colon-bearing suppression markers also match after CJK/non-ASCII comment prose, with existing spacing rules and without Unicode normalization. Longer marker-like words and uppercase/colon-less dialects are outside the required vocabulary. Literal computed members include valid cooked strings from templates with zero substitutions. Interpolated templates, concatenation and other computed expressions do not gain member-resolution support.

Node definition overloads share one exact test/it/describe/context or subtest identity; mock APIs do not use that classifier. Known titles are strings, untagged templates, string-producing + syntax, unchanged lexical const titles/const aliases, and the specified unmodified simple variables from direct literal-string-array for-of/forEach calls. Known callback references require a same-file function declaration or const function expression without reassignment/redefinition. This does not infer member/call return types, trace array variables, or compute title values. Unresolved first arguments remain options candidates; explicit argument-1 options are inspected and a known title cannot clear true/unknown options.

Static resolution covers direct imports, `as` aliases, simple same-file assignment aliases, literal member/subscript names, known pytest/unittest star imports and Node namespace/named/destructured API/context bindings. Python comprehension locals and JavaScript lexical blocks do not rebind baseline module names; Python module loop/with targets, enclosing-scope walrus writes and actual outer-variable mutation remain guarded. Equivalent imports of a previously absent API name are allowed only when their canonical import target is the same; `unittest.mock` without `as` binds `unittest`. Assignments, different targets and added bindings of baseline names retain their approval requirements.

| Additive operation | Closed recognition boundary |
| --- | --- |
| Python suppression | pytest skip/importorskip/xfail, mark skip/skipif/xfail, pytestmark/param marks; unittest skip/skipIf/skipUnless/expectedFailure/SkipTest and skipTest on TestCase, IsolatedAsyncioTestCase, unittest.case.TestCase and same-file subclasses/mixins; _pytest.outcomes skip/Skipped/xfail |
| Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly, including literal computed members and destructured subtest callbacks |
| Binding/collection | Existing assignment, annotated/augmented/destructuring assignment, update/delete, named-expression, loop/with, conditional-definition, duplicate-test/class-member and baseline fixture-owner checks; disabling module/class/test __test__ controls; explicit global/nonlocal writes to baseline names from new bodies |
| Python mutation | Direct attributes/literal subscripts and __dict__; literal-name setattr/delattr; vars(owner)[literal]; recognized literal sys.modules entries; importlib.reload of a known test module. These listed writes through recognized APIs or baseline owners are inspected in added function/test bodies as well as module/class sites. Truly local/new owners stay independent; ordinary CONFIG.update and other unlisted calls impose no new mutation rule. Ordinary reloads are not rejected as API mutation |
| Node mutation | Object.assign, literal Object.defineProperty/defineProperties, Reflect.set/defineProperty and literal computed/destructuring writes on recognized APIs or baseline owners, including in new function bodies |
| Termination/replacement | sys.exit, os._exit, raise SystemExit and os execl/execle/execlp/execlpe/execv/execve/execvp/execvpe; process.exit/reallyExit including literal computed/destructured aliases. Module/class branches, decorators, bases/metaclasses, annotations/defaults and class fields/static blocks are inspected conservatively, including the listed sites nested in functions and JS uncalled parameter defaults |

Listed defaults include def/lambda positional and keyword-only defaults at any nesting level. A lambda body is ordinary function-body code. Bare decorator/metaclass API references do not imply calls; the enumerated explicit-call/raise syntax is required. Ordinary function-body termination without one of those listed definition/default sites imposes no new detection requirement. The detector does not evaluate conditions or exempt annotation/default sites by execution timing. Whole-region suppression association remains unchanged. Non-finite JavaScript numeric AST values retain a distinct tagged representation and cannot collide with null.

Excluded new mechanisms are arbitrary eval/exec/generated code, nonliteral computed names, getattr-based dispatch, runtime imports, helper-call/interprocedural inference, external inheritance/export inference, arbitrary monkeypatch frameworks, import hooks, bytecode manipulation and further signal/crash APIs such as abort/kill. Source grammar that the parser does not support still fails INPUT_INVALID. Do not add a detector or claim safety based on a new outside-list evasion; record it as outside H1's additive boundary.

### Human approval channel

Only the human product owner provisions `<git-common-dir>/h1-trust/context.json`. Agents may write repository requests, never this real trust store. The coordinator relays a human decision but does not create approval. This is a supervised local operational boundary, not OS isolation from a same-UID administrator. No signing infrastructure or credentials are introduced.

The strict context schema is `{schema_version: 1, approvals: [{approval_commit, manifest_sha256, decision_id}], revoked: [decision_id]}`. Each reference is a full commit SHA. The tracked `tools/check_approvals.json` blob is read from that immutable Git object and must match its lowercase 64-hex SHA-256. Missing context grants nothing; malformed present context fails closed. Candidate files, author-name strings, CLI/environment authority assertions and pending requests cannot grant approval.

The strict manifest schema is `{schema_version: 1, approvals: [{ticket, base_sha, paths: [{path, before_sha256, after_sha256, before_mode, after_mode, rules}]}]}`. Paths are exact canonical repository-relative file paths, without wildcard, absolute or traversal scopes. Hashes cover whole-file bytes. Modes are Git mode strings; absent sides have null hash/mode. Renames need deletion and addition entries. Approval is bound to exact base, path spelling, bytes, modes and listed rules. Any additional byte edit needs new coverage for that file. The approval commit can be on an independent branch to avoid a self-hash cycle.

For a grant, the human reviews that immutable manifest and its patch, then installs its reference/hash/decision ID into the external context through the human-controlled channel. To revoke it, the human adds its decision ID to revoked. Neither the Answerer verdict nor a plan approves a protected patch. Pending H1 changes therefore fail PROTECTED_CHANGE until actual human sign-off. Do not create a bootstrap bypass. Trust changes invalidate record reuse.

Protected paths are ASCII-case-insensitive names with exact-case approval matching: any AGENTS.md, CLAUDE.md or conftest.py component; `.github/`, `.claude/`, `.codex/`, `.cursor/`, `.agents/`; `.gitignore`; pytest.ini, .pytest.ini, pytest.toml, .pytest.toml, tox.ini, setup.cfg, ruff.toml and .ruff.toml; the complete tool.pytest/tool.ruff subtrees of pyproject.toml; tools/check.py, check_docs.py, check_client.mjs, check_test_integrity.py, check_record.py, check_approvals.json, the tools package manifest/lock and tools/h1/ parser/policy dependencies. Also protected are harness replay/, lenses/, REVIEW.md, harness-v2.md and templates/validator-vote.md, plus `.scratch/pilot-roadmap/holdout/` and harness/holdout/. Register future external holdout roots in this policy before use. Unrelated pyproject sections are not protected solely by this rule.

### Recorded full run

Use `uv run --locked python tools/check_record.py [--repo PATH] [--base REV] [--label TEXT] [--rerun]` and cite the immutable JSON it prints. The scratch recorder is superseded after H1 approval; its historical records remain historical. H1 bootstrap verification may still use that interim recorder as explicitly dispatched, and its failed guard result must remain visible.

Known `check_record.py interim-v1` index rows and their matching SHA latest JSON are retained as history, never reused as schema-1 evidence. The first repository-recorder attempt appends its new entry while retaining that index byte prefix. Unknown or inconsistent history still fails closed.

The recorder requires clean committed inputs, including no staged/unstaged tracked artifacts. Nonignored untracked files are rejected except non-executable output artifacts under exactly implementor/ and harness/check-records/ within `.scratch/pilot-roadmap/`. Imports, help and dirty refusal create no output directories. Linked worktrees execute their own SHA but publish under the main repository's `.scratch/pilot-roadmap/harness/check-records/`.

The guard reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree. Recording refuses either flag with DIRTY_TREE, including byte-identical flagged inputs, using index metadata without opening private contents. Neither tool clears the flags; resolve them explicitly before recording.

Execution identity contains full SHA, resolved base, full command/mode, guard/record schema and effective human approval context. Matching defaults serialize and recheck evidence after locking. Reuse only the latest completed matching attempt, including failure; never search back for green. `--rerun` retains a distinct attempt even within one second. File locks release on process exit. Corrupt or matching-invalid evidence yields RECORD_INVALID rather than implicit overwrite/retest. For an intact index containing a source-change or launch-failure invalid attempt, restore clean inputs and explicitly use `--rerun` to append a fresh attempt; the next default can reuse that newest valid attempt. An invalid base, malformed trust context or corrupt index must be corrected first; `--rerun` does not repair those inputs or discard history. Both default and explicit-rerun requests validate index format before launching a child, and publication validates it again under its lock. Corrupt logs or latest pointers still cannot be reused; a distinct attempt may be appended only with valid input and index infrastructure. A valid failed check remains a reusable CHECK_FAILED and is not matching-invalid evidence. The identity-specific latest file and SHA-prefix latest file are atomically published with append-only index entries and immutable attempt/log/frame files.

Schema_version **1** records sha, base_sha, approval_context, command, sanitation_policy, exit_code, valid, source_unchanged, duration_s, log, log_sha256, frames_file/frames_sha256, counts and stages. Duration uses monotonic seconds. Log/frame hashes cover exact stored bytes. Index entries include the immutable attempt's SHA-256. Reuse cross-checks latest/index/attempt/log/frame evidence and rederives counts; coordinated rewriting of every local artifact by an administrator is outside H1.

Required Python counters are passed, failed, errors, skipped and xfailed. Supplemental Python xpassed/deselected and Node cancelled are separate; Node pass/fail are required. Completed known counts include zeroes. not_run stages have null counts; interrupted/unparseable work is never invented as zero success. Nonzero deselected/cancelled, absent mandatory summaries or zero collected tests cannot be a valid full success. Runner-owned start/end/exit byte offsets attribute terminal summaries. Both Node TAP and current Unicode summary styles are accepted. The raw stream, including invalid UTF-8, is stored/hashed without truncation; replacement decoding is for display/parsing only.

The recorded child removes inherited PYTEST_ADDOPTS, PYTEST_PLUGINS, PYTEST_DISABLE_PLUGIN_AUTOLOAD, PYTHONPATH, PYTHONHOME, NODE_OPTIONS and NODE_PATH. Only sanitation policy `h1-runner-overrides-v1` is recorded, never their values. Locked dependencies and approved repository configuration remain. Pytest uses `--maxfail=0 --continue-on-collection-errors`; ordinary collection errors do not hide other collectable failures. Prerequisite failure still short-circuits later stages. `--static` is not a full recorded run.

A normal nonzero child returns its numeric exit and CHECK_FAILED. DIRTY_TREE and RECORD_INVALID return 2 with distinct statuses. An unstarted child has null exit_code, false validity and sanitized launch_error. Signals, changed HEAD/inputs/trust, missing/hash-mismatched artifacts, incomplete writes or unparseable success evidence cannot become green. Existing children must emit sanitized output; H1 adds no general DLP for secrets deliberately printed by malicious child code. Unit tests use synthetic trust stores and controlled children, not the real trust store, credentials or live providers.

## H2 managed role worktrees

`uv run --locked python tools/manage_role_worktrees.py` manages exactly `implementor`, `review` and `validator`. The coordinator performs writer branch handover and herdr routing activation. The protected Validator template remains unchanged; appended task notes provide the effective pinned source, exact external inputs/results and herdr completion protocol. The tool supplies the integration handoff; it does not edit coordinator-owned scripts, templates or roles.json.

The operator creates a dedicated absolute external layout directory with a non-secret `layout.json`:

```json
{
  "schema_version": 1,
  "repo": "/absolute/control/checkout",
  "holdout": "/absolute/reserved/external/holdout",
  "roles_file": "/absolute/control/checkout/.scratch/pilot-roadmap/harness/roles.json",
  "roles": {
    "implementor": {"credential_env": "H2_IMPLEMENTOR_DB", "label": "implementor"},
    "review": {"credential_env": "H2_REVIEW_DB", "label": "review"},
    "validator": {"credential_env": "H2_VALIDATOR_DB", "label": "validator"}
  },
  "inputs": {
    "review": {"required": [".scratch/pilot-roadmap/contracts/H2-contract.md"], "optional": [], "external": []},
    "validator": {"required": [".scratch/pilot-roadmap/contracts/H2-contract.md"], "optional": [], "external": []}
  }
}
```

Replace only non-secret paths and reference names. Supply the three values privately in the caller environment. Each must identify an existing separate local PostgreSQL database with explicit host, port, dbname and user. No tool creates/drops a database or accepts an administrative credential. URI and keyword DSNs accept only host, port, dbname, user, password, connect_timeout, application_name and sslmode=disable. Host is localhost, a loopback address or an absolute local socket directory. Remote/multihost/service/file fallback is refused. Inherited PG variables, common/application DSNs and alternate bindings are removed from managed children; selected SMI_TEST_DATABASE_URL and null-device PGPASSFILE are supplied privately. Metadata names are distinct ASCII environment names, not SMI_TEST_DATABASE_URL; labels are 1–64 ASCII letters/digits/underscore/hyphen.

Metadata is capped at 65,536 UTF-8 bytes and container depth 16, counting the top container as 1. Strict JSON rejects duplicate keys, BOM, nonfinite numbers and wrong schemas. Existing unversioned five-terminal herdr roles.json remains read-only. Input refusals exit 2; operational refusals exit 1 with fixed classes and no rejected value/argv echo. Host ENAMETOOLONG on an otherwise-valid absolute path exits 1 unsupported_path, including acceptance_incomplete with that reason; malformed, traversing and forbidden-symlink paths remain exit 2 invalid_input. The path-limit class also covers composed metadata, generation and run-output paths. Planned internal paths are probed before creation; a pre-child output-path failure releases unstarted ownership. Generation failure paths reseal source parents, and readiness validates their placement permissions. Unsupported UTF-8 Git names refuse before checkout with unsupported_git_path. Unsupported encoding in an included durable document refuses with unsupported_document_encoding and its repository-relative document name, without content. Unsupported encoding during preparation refuses with unsupported_git_encoding; only that unpublished generation is cleaned up. Managed commands propagate normal child exits 0–255 and map signal N to 128+N, using fixed status child for normal exits and signal for signals in returned and persisted results. The origin field remains child or signal; tool refusals and launch_failure remain distinct.

Create, inspect, refresh and remove roles with `create`, `status`, `refresh`, `remove`, `--layout`, `--role` and an explicit full `--sha` for create/refresh. Writer create requires the matching existing free integration/pilot-roadmap tip; refresh is clean fast-forward only. Writer removal/refresh refuses all tracked, untracked and ignored dirt or in-progress Git state. No incidental file is read/deleted to clean it; stashes and refs remain intact. Reader status/run/refresh refuse source/index/profile/permission drift rather than repairing it. With valid input, absent-role run and refresh exit 1 absent; remove exits 0 absent. These operations create no layout artifacts and change no permissions. Admission and database leases fail fast; there is no queue or age/PID-only reclamation.

Readers use literal per-worktree index projections without changing shared Git configuration. Outside pilot scratch, tracked public inputs remain present. Within it, fixed private roots win over selected inputs; public H1-monitored/spec/contracts/harness inputs are included, along with exact selected neutral files and finite role lessons. NFC plus casefold is comparison-only and collisions refuse. The finite reader secret-name set and both historical holdout roots remain absent, without reading their contents. Monitored/excluded conflicts and required missing document targets refuse publication. The holdout path is reserved outside all worktrees and layout/input/output/cache/state paths; the tool never creates or reads it. Managed writer revisions containing tracked historical holdouts refuse rather than becoming sparse.

Every candidate tracked pathname must decode as strict UTF-8, including hidden and fixed-excluded entries. Unsupported names cause exit 1 unsupported_git_path before checkout or publication for every role. Git tree metadata may be inspected; excluded blobs remain unread. A failed refresh preserves the previous ready assignment, whose status/run validate its own supported revision.

Writer create, refresh and status refuse tracked symlinks into the external reserved holdout or its descendants with exit 1 excluded_revision. The tool evaluates Git path/target metadata, supported host aliases and tracked link/directory chains before publication or validation. It never opens or reads holdout file contents. Public and unrelated outside writer links retain their existing behavior. Host symlinks are traversed before subsequent parent components. Missing, inaccessible, looping or overlong unrelated targets do not reject a writer revision; configured layout-path checks remain unchanged. A NUL byte in a tracked link target refuses before checkout with exit 2 unsafe_link.

Locked dependencies are prepared for managed roles before freezing readers and re-synced once after the freeze, so the first managed `uv run` finds them current instead of reinstalling into its log. Managed execution removes inherited import/runner overrides and the caller's environment selection (VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT; the tool selects the role's own environment), disables uv dotenv lookup and supplies only the external cache redirect to pytest. It also removes the caller's VIRTUAL_ENV `bin` entry from PATH and puts the role's environment `bin` first, so a bare `python`, `python3` or `pytest` runs from the role's environment and imports application modules from the role's source; other PATH entries keep their order, and an absent or empty PATH stays as it is. Other inherited uv or tooling variables (for example UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE and RUST_LOG) are not removed; start managed tools from a shell that sets none of them. Run evidence frames must account for every stdout.log byte (H1 validation is unchanged). From such a shell, managed setup leaves uv nothing to report before tools/check.py's runner starts; any output before the runner's first frame makes the run evidence invalid and acceptance incomplete. The H1 recorder sanitation policy is unchanged. Python environments, bytecode/Ruff/pytest caches, probes and generation/dispatch-specific reports/results are external. Node dependencies are installed outside the source in its generation's ancestor and made read-only. Actual worker-identity ordinary overwrite/create/rename/unlink probes must fail before publication; unsupported permission environments refuse readiness. This is a local ordinary-write boundary, not same-UID administration or shared-Git-object confidentiality. Managed verification never lifts source permissions.

Sparse readers retain H1 `DIRTY_TREE` recording refusal. The clean full writer/control checkout produces the product record. A specifically scheduled `uv run --locked python tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA` supplies H2's separate real lock/paired-full-check evidence after provisioning, exact protected approval and coordinator activation. Both actual Python/database stages must overlap; full commands, logs/events/counts and unchanged source are required. The overlap witness accepts, in each reader run's own process group, only that role's environment interpreter under a bin-directory name python, python3 or python3.X running `-m pytest`, observed live while both Python frames are open. Provisioned acceptance needs an ASCII layout path: with a non-ASCII layout path the witness can fail to match, and acceptance then stays incomplete with a nonzero exit. Lifecycle commands keep their support for non-ASCII paths. No reduced suite or reused record substitutes. Default H2 unit tests use controlled connections/processes with no additional database provisioning or skip/xfail/deselection. Missing provisioned acceptance is a blocker, not a passing unit result. Existing H1/client commands and the 30-minute CI job limit remain unchanged.

Within .scratch/pilot-roadmap/reviews/, each path component is NFC-normalized and casefolded, then split on ASCII hyphen, underscore and dot. An exact vote, votes, voter or voters token makes the path fixed-excluded even when selected. Neutral names without those tokens remain eligible under the other profile rules. Public templates and replay outside that root are unaffected. The coordinator must not copy or relabel private votes into neutral or external inputs; no content classifier is provided.

H2 rejects obvious PostgreSQL URI tokens, including case variants and psycopg/psycopg2/asyncpg driver spellings, and password assignments/options ending in password at argv/path boundaries. Ordinary pytest node IDs such as `tests/test_x.py::test[password=1]` remain literal safe arguments. Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened. This finite check does not scan arbitrary secret content. Operation syntax, required SHA format and command-token checks precede layout access; valid syntax still uses the existing repository/resource checks.

### Reconfiguring a managed role

1. Save the old configuration as non-secret metadata outside the source. Retain the role's outputs and source evidence.
2. Wait for the role to be idle, then `remove` it using the old configuration still installed in layout.json. Active or stale leases continue to refuse retirement.
3. Edit the role's exact required/optional/external inputs, label or credential-reference name in layout.json.
4. `create` the role at the explicit supported full SHA. The tool assigns a new generation and retains earlier outputs.

If configuration was changed prematurely, restore the saved old configuration first. Validate the old generation, then follow the remove/edit/create sequence above. Status, run, acceptance, refresh and removal intentionally refuse configuration drift; changed configuration never authorizes using or deleting the old source. This procedure applies to each role's bindings and each reader's input declarations; there is no automatic reconfiguration command.

H2 dispatch artifacts use `outputs/<role>/<generation>/dispatches/<dispatch_id>/request.txt` and `result.md`. Execution artifacts use `outputs/<role>/<generation>/runs/<run_id>/stdout.log`, `result.json` and `events.jsonl`. Equal identifier strings are valid across namespaces; duplicate run IDs in one generation refuse. Execution result.json is command evidence, while result.md is coordinator-routed worker completion. A dispatch can cite multiple command results; command success alone never completes it.

Direct managed runs persist `lock_probe` in result.json for normal, signal and launch-failure results. A lost helper or post-run drift carries the observed receipt on Refused and retains recovery ownership; these refusals do not promise a direct-run result.json. Acceptance copies observed receipts into its evidence even for nonzero refusal or launch outcomes, including output-setup and sibling errors after helper readiness. Before any observation the receipt remains absent. A receipt identifies its attempt, requesting role, non-secret binding references/labels, observation ID/time, three held same-key acquisitions, the fourth review-connection negative control and probe cleanup outcomes. Missing, unsuccessful or mismatched receipts make acceptance incomplete even when child commands succeed. Receipts contain no DSNs or credential values; controlled unit receipts are not provisioned acceptance evidence.

### H2 commands and terminal paths

All lifecycle and execution commands use the repository entry point. Replace review with implementor or validator for the other managed roles; implementor creation requires the coordinator's free-branch handover.

```sh
uv run --locked python tools/manage_role_worktrees.py create --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python tools/manage_role_worktrees.py status --layout /absolute/external/layout --role review
uv run --locked python tools/manage_role_worktrees.py refresh --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python tools/manage_role_worktrees.py remove --layout /absolute/external/layout --role review
uv run --locked python tools/manage_role_worktrees.py run --layout /absolute/external/layout --role review --run-id UNIQUE_RUN_ID -- COMMAND
uv run --locked python tools/accept_role_worktrees.py --layout /absolute/external/layout --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA
```

| Tool role | herdr terminal key | Source | External generation output root |
| --- | --- | --- | --- |
| implementor | implementor | `<layout>/sources/implementor/<generation>/tree` | `<layout>/outputs/implementor/<generation>` |
| review | review_lead | `<layout>/sources/review/<generation>/tree` | `<layout>/outputs/review/<generation>` |
| validator | validator | `<layout>/sources/validator/<generation>/tree` | `<layout>/outputs/validator/<generation>` |

Status reports the current terminal handle/where/agent from coordinator-owned roles.json; review lead and its children share the review assignment. Orchestrator and answerer remain control roles. The common source pattern is `sources/<role>/<generation>/tree`; environments use `environments/<role>/<generation>`, ownership records use `state/<role>.json`, and active ownership uses `leases/<role>.active.json`. These paths are relative to the external layout root. Dispatch and execution paths use the distinct namespaces above. All emitted lifecycle responses use schema_version 1. Bindings contain credential_env names and non-secret labels, never values.

Readers are detached at the selected full SHA and read-only. Ordinary overwrite, append, truncate, file/directory creation, rename and unlink fail under the actual worker identity. Refresh and removal require an idle role. Separate verified role databases may run concurrently only after coordinator routing activation. The review pool shares one database lease, including its lead, hunters and voters. Unconfigured jobs retain legacy shared-database serialization; the tool does not universally disable that lock.

### H2 stale ownership and source drift

The coordinator first stops routing to the affected role and retains its source evidence, outputs and `leases/<role>.active.json`. Verify every recorded process group is stopped, including descendants and the database helper, before explicitly removing that role's stale active record. A database_starting record with no group is uncertain: identify and verify the in-flight helper before recovery. Neither missing PID nor elapsed age permits reclamation; leave other roles' records untouched.

For source drift, preserve evidence and restore the declared HEAD, index, profile, dependency identity and permissions under coordinator control. Restore the old configuration first if it was edited prematurely. Keep the role out of service until `status` validates the complete declared state, then use idle validated remove/create if retirement is needed. No force-removal or silent repair is provided. Sparse recording still refuses DIRTY_TREE; use the unchanged product recorder from the clean full writer/control checkout after exact protected approval.

Rollback is coordinator-owned: verify managed process groups stopped, retain outputs, remove only validated idle roles and restore legacy routing. Operator databases and holdout resources remain intact. The protected validator-vote.md template remains unchanged; appended task notes supply effective source and external completion paths.

External status holds shared admission protection for its complete readiness observation. Same-role lifecycle contention returns exit 1 busy during preparation, publication and cleanup. Status creates no artifacts. Stable managed runs keep their ownership lock observable while permitting source inspection; stale or uncertain ownership retains its recovery refusal. Internal lifecycle responses are constructed under their existing admission without reacquiring it.
