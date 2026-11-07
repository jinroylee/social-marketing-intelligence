# S02 review handoff — round 3 (final round)

Prepared by the orchestrator. It contains only what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/02-pilot-configuration.md`](../../../implementation-roadmap/specs/02-pilot-configuration.md).
- Branch `integration/pilot-roadmap`, cumulative commit range `7a112c9..42fbe12`.
  - `10596e6` is the implementation commit.
  - `222baa3` (tests) and `380e50e` (fix) are the first correction: configuration parsing and CLI override detection.
  - `84d300e` (tests) and `6412bc5` (fix) are the second correction: parser errors, filesystem paths, per-consumer limits and storage construction.
  - `09d61d3`, `ec98105` and `42fbe12` are completion-record commits that touch `.scratch/` only.
  - `8e09948`, `2fc2f41`, `e3a9954` and `2df4e64` are orchestrator commits that touch `.scratch/` only. They are not part of S02.
- Review the whole cumulative product diff with `git diff 7a112c9..42fbe12 -- . ':!.scratch'`. Paths under `.scratch/` are tracking artifacts and out of scope, except the evidence copies listed below.

## Acceptance criteria

These are the spec's S02-A01..A05, refined before implementation. A refinement may only make a criterion stricter.

1. **S02-A01:** an invalid or unknown key, or a missing referenced secret, fails start-up with a sanitized, named reason before any provider I/O. Cover:
   - bounded TOML parsing;
   - unknown nested keys;
   - strict booleans and numbers;
   - secret semantics on disabled routes;
   - effective flag overrides;
   - error messages that never echo secret values, DSN credentials, resolved paths or raw parser/transport exceptions.
2. **S02-A02:** one configuration file and the shipped start-up/composition path run all three HTTP journeys end to end on the shipped server: ranked recommendation, criteria interpretation and a knowledge answer.
   - The model is simulated and its cost scope is set up through the public `UsageAccounting` operation in the test.
   - Published support is nonempty and a ranked shortlist is saved.
   - Explicit interpretation selection, exact support, the simulated identity and attributable synthetic usage are all retained.
   - The minimal public prerequisite setup is documented. It is not auto-seeded at start-up; S03 owns the shipped operator sequence.
3. **S02-A03:** with live X configured but no recorded activation, no X request is dispatched. Zero requests and no recorded activation are counted after load, compose and readiness, after configuration changes, and after an unactivated due-worker call. Admitted task, window and occurrence scope survives file edits. The offline command cannot dispatch a configured live route.
4. **S02-A04:** `readiness()` never exposes secret values or provider handles. Cover:
   - missing and mismatched secret, catalog and cost prerequisites;
   - an unavailable database or schema;
   - sentinel redaction.

   Repeated readiness calls leave configuration, accounting, activation and task state unchanged. A local prerequisite pass is not reported as live readiness.
5. **S02-A05:** existing CLI flags keep working or map one-to-one, and the documentation names every secret variable. Forms argparse accepted before S02, including unambiguous abbreviations of long options, must have the same effect as the full spelling, both as overrides of file settings and in configuration-free mode. Verify:
   - representative legacy and configuration-backed CLI and server paths;
   - both Bright Data credential seams (keyword and profile).

   Document the exact environment reference for each route, flag precedence, the file schema, diagnostics, readiness, owner changes, and the configuration module's `AGENTS.md` with its relative `CLAUDE.md` symlink. No business schema migration.

## Product-owner constraints in force

These were decided before implementation and are binding refinements.

**Simulated model**
- The shipped configuration may select a bounded fixture model transport, so the three journeys work without credentials or injecting a transport in the test.
- It dispatches by known schema and derives only allowed IDs and judgments from the actual bounded input.
- It uses the existing independent validators, support guards and synthetic cost admission.
- Configured additional criteria stay visibly simulated and additive. Human constraints and explicit interpretation selection are preserved.
- It has its own truthful identity and mode, with bounded synthetic usage.
- It never falls back to a provider, makes network calls, writes arbitrary factual prose or invents supported candidates.
- Unsupported schemas are unavailable or explicitly unresolved, never a successful semantic detection.
- The server test uses the shipped configuration and transport selection. Tests may seed through public owners and intercept forbidden network calls, but must not inject the transport that makes the journey work.

**Later consumers (runtime and email)**
- Only concrete settings the roadmap already requires.
- No daemon supervision, mail sending, plugin infrastructure or speculative transport interfaces.
- Configured mode is reported separately from installed capability, local prerequisites and live acceptance.
- Simulated source modes select real offline implementations or report an unsupported configuration. They never relabel a provider collector.

**Start-up and readiness**
- Syntax and type validation, secret resolution and owner readiness are separate stages.
- Explicit but unresolved secret references are fatal at start-up, including references on disabled routes. Disabled or fixture-only routes may omit unused references.
- Pure loading does no environment lookup or provider/database action.
- Readiness diagnoses missing secrets without requiring a successful composition. No alternate partial server is started to bypass a failed start-up.
- A missing owner prerequisite never creates business configuration: catalog, cost scope or binding, ceiling, or an incompatible accounting basis. Unrelated operations stay usable, and owners still refuse immediately before each call.
- Resolved secrets stay out of configuration serialization, the digest and repr. The digest is a hash of the canonical effective non-secret settings, including explicit overrides.

**Defaults and caps**
- Settings are validated through owner contracts, and unsupported overrides are rejected.
- The ten-post, one-page X route and other fixed source/model contracts are preserved.
- No broadened model support and no invented prices, ceilings, thresholds or throughput guarantees.
- Cadence and retention defaults apply only to new explicit operations or form defaults. Existing task, window and occurrence scope, active topic revisions, schedule authority and immutable retry configuration survive file edits.

**Interpretation catalog**
- The configured catalog is the explicit default for new applicable work.
- The registered catalog is validated through public reads. A missing registration is a named readiness blocker. There is no auto-registration and no silent substitution.
- A saved brief whose valid pinned catalog differs from the new default is not refused.

**Legacy CLI precedence**
- Explicit flags override file settings, but parser defaults must not erase configured values.
- Configuration-free behaviour is preserved, and overrides pass the same validation and update the digest.
- Distinct enablement, operation and source-use authorities are never OR-ed together.
- `run-offline-task` always disables live execution.
- Neither configuration nor live CLI flags confer schedule or topic activation, assistant approval, source permission or a spending exemption.
- Entry points consume the composition module. That module imports no CLI entry point and contains no foreign-owner SQL.

**Bright Data credentials**
- An optional distinct profile credential reaches both the direct profile collector's credential seam and task supplementation.
- Falling back to the primary key is allowed only for legacy construction with no distinct setting. A declared but missing or invalid profile secret never falls back.
- Constructor compatibility, redaction, exact parent/native-target authority, shared limits and cost scope, and no-reissue behaviour (ADR 0016) are preserved.

**Readiness interfaces**
- Readiness is a loopback GET plus a read-only CLI.
- A narrow, accounting-owned metadata reader is permitted, with all SQL inside `smi_costs`.
- Scope reads are workspace-scoped, bounded, source-free and non-mutating. They never create an operation, run migrations, configure rates or bindings, or contact a provider.
- The states disabled, simulated, installed-but-blocked, unavailable database/schema and unverified live acceptance stay distinct. There is no misleading global "ready" flag.
- Existing loopback Host and no-store protections apply. Reasons are fixed and sanitized. Whole configurations, owner objects and provider receipts are never serialized.

**Configuration boundaries**
- Every TOML decoding or parsing failure, including Python's integer-conversion limit and recursion depth, maps to the named `configuration_unreadable` reason. The 64 KiB read bound stays.
- Filesystem path settings (`local.evidence_dir`, `offline.manifest`, route `fixture`) accept valid long paths, including resolved defaults under a deep working directory. Short identifiers and references keep their bounds.
- A partial `[offline.limits]` table replaces only the supplied keys. General ingestion keeps the `RunLimits()` defaults for omitted keys, and the task route keeps its own defaults (for example 10 records).
- Composition, readiness, server start-up and commands that do not read or write evidence neither create nor require the evidence directory. Actual ingestion and workers use the configured evidence root.

**Out of scope for S02:** broader semantic simulation, live probes, automatic setup, hosted secrets, email delivery and the continuous runtime.

## Implementation summary (facts)

- New package `src/smi_review/configuration/`:
  - `settings.py`: typed immutable settings, bounded TOML loading, digest, overrides.
  - `credentials.py`: transient secret resolution.
  - `composition.py`: the shared composition graph.
  - `readiness.py`: source-free readiness.
  - `entrypoints.py`
  - `simulation.py`: a simulated model transport.
  - `AGENTS.md`, with the `CLAUDE.md` symlink.
- Entry points now compose through it: `src/smi_review/server.py`, `src/smi_review/app.py` and `src/smi_ingestion/cli.py`.
- `src/smi_review/recent_views.py` changed.
- `src/smi_costs/store.py` gains a read-only, workspace-scoped scope reader.
- Credential seams changed in `src/smi_ingestion/adapters/registry.py`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py` and `src/smi_tasks/supplementation/__init__.py`.
- New test module `tests/test_pilot_configuration.py`.
- Docs updated: `docs/{architecture,costs,development,local-review,source-integrations,tasks,user-guide}.md`, plus the `AGENTS.md` notes for `smi_costs`, `smi_review`, `tiktok_keyword` and `supplementation`.
- No migrations or DDL were added.
- Correction commits `222baa3` and `380e50e`:
  - `PilotConfig.load` (`settings.py`) maps a `RecursionError` from the TOML parser to `configuration_unreadable`. The 64 KiB read bound is unchanged.
  - Both shipped parsers (`src/smi_review/server.py`, `src/smi_ingestion/cli.py`) use a `PilotArgumentParser` (`entrypoints.py`) that records which destinations were explicitly parsed. The override logic for scalars, live gates, limits and DSN selection uses that parsed set instead of scanning raw argv text. Abbreviations remain accepted.
  - New tests in `tests/test_pilot_configuration.py` cover nested-TOML sanitization through the loader and both shipped entry points, and compare full and abbreviated flag forms for live gates, review port/actor, review booleans, ingestion DSN/schema/evidence directory/limits and configuration-free actor defaults.
  - `docs/development.md` and `src/smi_review/configuration/AGENTS.md` updated for the parser contract.
- Correction commits `84d300e` and `6412bc5`:
  - `settings.py`: reading, the size check, TOML decoding/parsing and owner validation are separate steps. The decoding/parsing handler maps `ValueError` and `RecursionError` to `configuration_unreadable`.
  - `settings.py`: a path-specific validator replaces the 200-character text cap for path fields. Limits are validated once, then built per consumer from that consumer's defaults.
  - `composition.py`: `PilotComposition.db` exposes the database directly. `evidence` and `runner` are cached properties that create storage only when an evidence or ingestion operation asks for them. Readiness and the worker take the database directly.
  - `src/smi_ingestion/cli.py`: app/database construction, task inspection, migration and readiness no longer touch rooted storage. Ingestion receives the complete validated general limits object.
  - New tests in `tests/test_pilot_configuration.py` cover the integer-conversion failure through the loader and both entry points, long paths and a deep working directory, partial limits per consumer, missing/occupied evidence roots on read-only paths, and real fixture ingestion plus a task worker on configured roots.
  - `docs/development.md`, `docs/architecture.md` and `src/smi_review/configuration/AGENTS.md` updated.

`git diff --stat 7a112c9..42fbe12 -- . ':!.scratch'` reports the cumulative change: 29 files, 1867 insertions and 100 deletions. The first correction (`09d61d3..ec98105`) is 7 files, +204/−33. The second (`ec98105..42fbe12`) is 7 files, +268/−31.

**Blast radius:**
- Review server start-up and its HTTP surface, including the new readiness GET.
- Ingestion CLI argument handling and precedence.
- Bright Data keyword and profile credential routing, in both direct ingestion and task supplementation.
- New-form default values for catalog and topic.
- A new read path in the cost store.
- Development and user documentation.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked python tools/check.py` at `42fbe12` | exit 0: 998 passed in 668.45s, with static checks and PostgreSQL preflight. Log: `S02-evidence/S02-r2-shared-check.log` |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short` at `42fbe12` | 87 passed. Log: `S02-evidence/S02-r2-configuration.log` |
| Second-correction regression selection (`-k 'integer_conversion or long_filesystem or deep_cwd or path_validation or partial_limits or unused_storage or without_payload_storage or non_evidence_cli or configured_roots'`) | Before `6412bc5`: 22 failed, 16 passed. After: 38 passed. Logs: `S02-evidence/S02-r2-regressions-before.log`, `S02-evidence/S02-r2-regressions-after.log` |
| `uv run --locked python tools/check.py` at `ec98105` | exit 0: 960 passed in 664.16s, with static checks and PostgreSQL preflight. Log: `S02-evidence/S02-r1-shared-check.log` |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short` at `ec98105` | 49 passed. Log: `S02-evidence/S02-r1-configuration.log` |
| `uv run --locked pytest -q tests/test_pilot_configuration.py -k 'parser_recursion or parsed_flag or command_defaults' --tb=line` | Before the correction (tests from `222baa3` only): 11 failed, 3 passed. After `380e50e`: 14 passed. Logs: `S02-evidence/S02-r1-regressions-before.log`, `S02-evidence/S02-r1-regressions-after.log` |
| `uv run --locked python tools/check.py` at `09d61d3` | exit 0: 946 passed in 653.17s. Log: `S02-evidence/S02-shared-check.log` |
| `uv run --locked python tools/check.py` (earlier run) | 945 passed. Log: `S02-evidence/S02-shared-check-initial.log` |
| `uv run --locked pytest -q tests/test_pilot_configuration.py tests/test_review.py tests/test_live_discovery.py tests/test_supplementation.py tests/test_live_recent.py --tb=short` | 153 passed (run before the last boundary cases were added). Log: `S02-evidence/S02-focused.log` |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short` | 34 passed (run before the last regression case was added). Log: `S02-evidence/S02-configuration.log` |
| Parser probe for a list-valued optional `model_contract_version` | Before/after output in `S02-evidence/S02-model-contract-type-proof.log` |
| `git diff --check` | exit 0 |

The Implementor maps the acceptance criteria to the following tests, all in `tests/test_pilot_configuration.py`:

| Criterion | Tests |
| --- | --- |
| A01 | `test_strict_bounded_file_rejects_invalid_effective_settings`, `test_bounded_malformed_and_missing_secret_startup_are_named_and_redacted`, `test_nested_invalid_settings_fail_shipped_startup_before_io` |
| A02 | `test_shipped_file_server_runs_three_simulated_journeys_with_exact_support` |
| A03 | `test_live_x_config_and_edits_create_no_activation_or_requests`, `test_offline_cli_ignores_configured_live_execution_and_preserves_admitted_scope`, `test_file_edits_preserve_recorded_window_and_schedule_occurrence_scope` |
| A04 | `test_readiness_diagnoses_catalog_accounting_and_database_without_mutations`, `test_each_declared_secret_is_diagnosed_without_cross_route_substitution`, `test_accounting_basis_and_binding_mismatch_are_safe_local_diagnostics`, `test_accounting_allowance_is_a_local_readiness_prerequisite`, `test_digest_excludes_secret_values_and_includes_effective_paths_and_flags` |
| A05 | `test_explicit_cli_overrides_and_omissions_share_validation_and_digest`, `test_file_manifest_and_actor_are_used_by_shipped_ingestion_and_legacy_flags_work`, `test_distinct_keyword_and_profile_secrets_reach_only_their_http_boundary`, `test_configured_profile_without_reference_never_falls_back_to_keyword_secret` |

The Implementor states these limitations:
- Live provider access, paid execution, live acceptance and human usefulness remain unverified, separately gated items.
- The fixture model shows composition only, not language understanding or recommendation quality.
- Start-up does not migrate, register catalogs, configure accounting or seed evidence.
- Continuous runtime and email remain uninstalled.

## Operational notes for running checks

- PostgreSQL runs locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas.
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full suite takes about 11 minutes. `tests/test_pilot_configuration.py` takes under a minute. Targeted runs are fine.
- Live external providers stay simulated. Make no live calls, and set no real provider secrets.
