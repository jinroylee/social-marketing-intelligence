# S02 review, round 1 (independent, specification-focused)

Scope: `implementation-roadmap/specs/02-pilot-configuration.md`, branch `integration/pilot-roadmap`, product diff `git diff 7a112c9..09d61d3 -- . ':!.scratch'` (implementation commit `10596e6`). Inputs were limited to the specification, the neutral handoff, the code, tests and docs. Read-only: no repository file was modified except this report. No live provider call was made and no provider secret was set.

## Verdict

**FINDINGS — 0 BLOCKER, 0 MAJOR, 2 MINOR.**

The implementation satisfies the specification and the product-owner constraints in every substantive respect I could test. All five acceptance criteria hold on their main paths. Two narrow, verified deviations remain, both trivially fixable and both fail closed or are limited to operator-authored input:

- **S02-R1-F1**: a deeply nested TOML file within the 64 KiB bound crashes start-up with a raw `RecursionError` traceback instead of a named sanitized reason (one enumerated A01 sub-case).
- **S02-R1-F2**: abbreviated long flags are accepted by argparse but ignored by the override logic. An abbreviated `--no-enable-live` does not disable a file-enabled live route, and abbreviated legacy live flags (`--enable-live`) no longer enable the legacy gates.

No finding touches secret handling, authority, accounting, scope immutability or the three simulated journeys.

## Per-criterion verification

| AC | Verdict | Basis |
| --- | --- | --- |
| S02-A01 | **VERIFIED**, except one enumerated sub-case (**FAILED**: deeply nested TOML, F1) | See A01 notes |
| S02-A02 | **VERIFIED** | See A02 notes |
| S02-A03 | **VERIFIED** | See A03 notes |
| S02-A04 | **VERIFIED** | See A04 notes |
| S02-A05 | **VERIFIED** for representative legacy and file-backed paths, both Bright Data seams and documentation. Abbreviated flag forms **FAILED** (F2) | See A05 notes |

### S02-A01 — invalid/unknown key or missing secret fails start-up with a sanitized named reason

Evidence:

- `tests/test_pilot_configuration.py`: `test_strict_bounded_file_rejects_invalid_effective_settings` (11 cases), `test_bounded_malformed_and_missing_secret_startup_are_named_and_redacted`, `test_nested_invalid_settings_fail_shipped_startup_before_io` (8 cases). All pass in my run (35 passed).
- Bounded parsing: `settings.py:138-147` reads at most 65 537 bytes and rejects more than 65 536, and decoding/OS/TOML errors map to `configuration_unreadable` without chaining (`from None`). The oversize and malformed cases are tested. **Deeply nested input is not handled (F1).**
- Unknown nested keys: `table()` (`settings.py:30-35`) is applied to every section and to `routes.model.contract`, `routes.model.criteria[]`, `offline.limits`, `offline.supplementation`, `monitoring.volume` and `monitoring.controversy`. The reason names the table, never the key or value.
- Strict booleans and numbers: `boolean()`/`integer()` use `type(...) is`. My own probe (not in the suite) fed `True`, floats, huge ints and TOML datetimes into every numeric/text field of the model contract, criteria, volume and controversy thresholds, supplementation policy and run limits. Every case was rejected with a named code and none crashed. The one accepted oddity, an integer `input_weight`, is owner-contract behavior, not a config-layer looseness.
- Secret semantics on disabled routes: `credentials.py:8-29` resolves every declared reference, including disabled routes, and `compose` calls it before building any owner (`composition.py:51`). Tested with a disabled email route. Routes with no declared reference are not fatal, as the constraints allow.
- Effective flag overrides: `entrypoints.py:57` rebuilds through `PilotConfig.from_document`, so overrides pass the same validation. `review_main(['--config', f, '--port', '-1'])` returns 1 with `invalid_bound:review.port` (tested).
- No echo: DSN parse errors are replaced by `invalid_database_configuration:database` (`composition.py:53-56`, `entrypoints.py:61-66`). My probe with a DSN containing a password sentinel and with a malformed DSN showed no echo in the `/readiness` body or the `readiness` CLI output. Owner validation errors are replaced by `invalid_owner_configuration:<field>`.
- Fails before provider I/O: constructors only; no network or DB action in `compose` (I grepped the package: no SQL, no migrate/configure/register/activate/submit calls).

### S02-A02 — three simulated journeys end to end on the shipped server

`test_shipped_file_server_runs_three_simulated_journeys_with_exact_support` passes. I confirmed it spawns `python -m smi_review --config` as a subprocess, so the shipped start-up path selects the fixture transport (`composition.py:62-64`, `simulation.py`) and nothing is injected. It asserts:

- the saved shortlist is nonempty;
- `ranking_assessment.configuration.execution_mode == 'simulated'` and model `pilot-fixture-responses-v1`;
- the exact observation and publication IDs in the candidate input and support manifest;
- `comparison.criteria_interpretation_id` equals the explicitly selected interpretation;
- one interpretation only;
- the knowledge answer page cites the published support and the fixture version;
- accounting `actual_amount == '0.006'`, which is 3 requests × 2 synthetic units × 0.001.

Cost scope, ceiling, catalog and publication are seeded through public owners in the test. Start-up seeds none of them. The prerequisite sequence is documented (`docs/development.md`, "For the simulated model, tests use public `UsageAccounting.configure_scope`..."), and S03 ownership of the shipped operator sequence is stated.

Fixture constraints, checked in `simulation.py`:

- schemas are dispatched by name;
- candidate IDs, judgments and support IDs come only from the request input;
- no factual prose is written;
- an unknown schema raises;
- no network code is present.

`semantic_model_enabled=False` for simulated mode (`composition.py:85`) keeps semantic monitoring unavailable, so the one schema the fixture cannot serve is never dispatched.

### S02-A03 — live X configured, no recorded activation, no X request

`test_live_x_config_and_edits_create_no_activation_or_requests` passes. It patches `OpenerDirector.open` to fail, loads and composes the provider X config, reads readiness, edits the file (override) and recomposes, and calls `run_due`. Result: `{'status': 'not_due'}`, zero calls, `activations == []` and the topic version unchanged. In code, `run_due` selects only rows from `monitoring_poll_activations`, which `compose` never writes. `LiveXConfig` gates are independent, with no OR-ing (`composition.py:86-88`). `test_offline_cli_ignores_configured_live_execution_and_preserves_admitted_scope` shows `run-offline-task` stays offline under a provider-enabled file (`task_worker(live=False)` builds a default `LiveDiscoveryConfig`, `composition.py:38-41`) and that the admitted scope is byte-equal after changed file settings. `test_file_edits_preserve_recorded_window_and_schedule_occurrence_scope` covers window and occurrence scope.

### S02-A04 — readiness never exposes secrets or handles

Evidence:

- Projection shape (`readiness.py:127-136`): digest, per-route mode/enabled/installed/state, a sorted list of fixed reasons, `live_acceptance`, and a fixed runtime stanza. No scope IDs, DSNs, paths, secrets or receipts are emitted. There is no global ready flag. `local_prerequisites_satisfied` is distinct from `live_acceptance: unverified`.
- Tests cover missing and mismatched secret, catalog and cost prerequisites, an unavailable database and schema, and sentinel redaction (`test_readiness_*`, `test_each_declared_secret_*`, `test_accounting_*`, `test_digest_*`). All pass.
- My probes (not in the suite): forecast-only scopes bound to the model and X routes yield named basis/contract/binding reasons without crashing. An unreachable DSN with credentials, through the HTTP `/readiness` and the `readiness` CLI, leaks nothing.
- Non-mutation: `readiness.py` uses only `KnowledgeStore.catalog`, `UsageAccounting.route_control/scope/allowance`, all reads. The new `UsageAccounting.scope` (`smi_costs/store.py:177-182`) is workspace-scoped, creates nothing and holds all SQL in the cost owner. `readiness(config) == first` and unchanged allowance/operation lists are asserted.
- The HTTP route reuses the existing Host check, and `_send` sets `Cache-Control: no-store`. A foreign Host returns 403 (tested).

### S02-A05 — CLI flags and documentation

Evidence:

- `test_explicit_cli_overrides_and_omissions_share_validation_and_digest`, `test_file_manifest_and_actor_are_used_by_shipped_ingestion_and_legacy_flags_work`, `test_distinct_keyword_and_profile_secrets_reach_only_their_http_boundary` and `test_configured_profile_without_reference_never_falls_back_to_keyword_secret` pass.
- Both seams: file-mode keyword and profile secrets are routed separately. The direct profile collector gets `default_registry(profile_token_provider=...)`. Supplementation gets `profile_api_key`. A declared but missing profile secret is fatal at compose. A configured profile route with no reference never authorizes supplementation (`composition.py:89-92`), so the keyword key is never reused. Legacy construction (no `--config`) keeps `BRIGHTDATA_API_TOKEN` and `BRIGHT_DATA_API_TOKEN`.
- Precedence: parser defaults do not erase file values, because overrides apply only when `explicit()` finds the flag in argv (`entrypoints.py:19-20,33,45,55`). **That detection misses abbreviated flags (F2).**
- Distinct authorities are not OR-ed (`composition.py:86-92`).
- Documentation:
  - `docs/development.md`: schema table and examples, every secret variable name (`SMI_DATABASE_URL`, `X_BEARER_TOKEN`, `BRIGHT_DATA_API_TOKEN`, `BRIGHTDATA_API_TOKEN`, `SMTP_PASSWORD`, `OPENAI_API_KEY`), precedence, diagnostics and readiness.
  - `docs/user-guide.md`, `docs/architecture.md`, `docs/costs.md`, `docs/tasks.md`, `docs/source-integrations.md`, `docs/local-review.md` also updated.
  - `src/smi_review/configuration/AGENTS.md` exists with `CLAUDE.md -> AGENTS.md` as a relative symlink. The shared check's "instruction symlinks" step passed.
  - No migration or DDL is added.
  - The documentation sentence "Exceptions do not print file contents, paths, DSNs, credentials or provider errors" is contradicted only by the F1 traceback.
- Authority carried through the CLI: `ReviewApp` builds `TaskAuthority` with `campaign_humans`/`proposal_approvers` = the configured actor. `approve_proposal` still requires `actor.kind == 'human'`, so using the same authority object for `save-proposal` and `submit-approved-task` (kind `automation`) confers no approval.

### Product-owner constraints (spot checks)

- Pure loading: `PilotConfig.load` does no environment, DB or source access. `OfflineRoute.validate` explicitly does not touch input files.
- Digest: hash of canonical effective non-secret settings including explicit overrides, resolved paths and DSN identity (host/port/dbname/user/sslmode, no password). It excludes resolved secrets (tested, including two different secret values giving the same digest).
- Catalog default only affects new-form defaults. Saved briefs keep their pinned catalog (`test_catalog_default_change_preserves_older_brief_and_new_form_defaults`). An unregistered configured catalog yields the named readiness blocker `catalog_not_registered` (tested). By code reading (`app.py:168-173`, not run), the new-brief form then fails in the knowledge owner's catalog read rather than substituting another catalog, and nothing registers one.
- Topic defaults (cadence 1–1440, window 1–10080, max_records 1–100, retention 1–720, defaults 60/120/50/24) match the owner's bounds (`smi_monitoring/recent/store.py:104`) and the previous `DEFAULT_SETTINGS`, so configuration-free form values are unchanged.
- The fixed ten-post X route, `RunLimits` defaults (10/10/100/1 MiB) and the ten-record task default are preserved.
- The configuration package imports no CLI entry point and contains no foreign-owner SQL.

## Findings

### S02-R1-F1 — MINOR — VERIFIED FAILURE

- **Requirement/AC:** S02-A01 ("bounded TOML parsing"; error messages never echo raw parser exceptions); spec "Failure and recovery" (sanitized named reason).
- **Location:** `src/smi_review/configuration/settings.py:138-146` (the `except (OSError, UnicodeError, tomllib.TOMLDecodeError)` clause).
- **Evidence:** A 60 017-byte file (`version = 1` followed by `x = ` plus 30 000 `[` and 30 000 `]`; an 8 000-deep inline-table variant behaves the same) is under the 64 KiB bound, so it reaches `tomllib.loads`. Python 3.13's `tomllib` raises `RecursionError`, which the handler does not catch. Results:
  - `PilotConfig.load(path)` raises `RecursionError`.
  - `python -m smi_review --config deep.toml` exits 1 with a ~2 500-line traceback.
  - `python -m smi_ingestion.cli --config deep.toml readiness` does the same. The CLI's broad handler (`EvidenceError, TaskExecutionLost, ValueError, OSError, KeyError, psycopg.Error`) does not catch `RecursionError` either.
  - The config path and file contents do not appear in the traceback.
- **Expected vs actual:** Expected a one-line `configuration_unreadable` reason (as for malformed and oversize files, which are tested). Actual: an unsanitized raw parser exception trace. Start-up still fails closed, nothing sensitive is printed and the file is operator-authored, which is why this is MINOR. It does contradict the enumerated A01 sub-case and the docs sentence quoted above.
- **Suggested correction:** Add `RecursionError` to the exception tuple at `settings.py:145` so it maps to `configuration_unreadable`. Add a case to `test_bounded_malformed_and_missing_secret_startup_are_named_and_redacted` using a bounded deeply nested file.

### S02-R1-F2 — MINOR — VERIFIED FAILURE

- **Requirement/AC:** S02-A05 ("existing CLI flags keep working or map one-to-one"); product-owner constraint "explicit flags override file settings".
- **Location:** `src/smi_review/configuration/entrypoints.py:19-20` (`explicit()`), used at lines 33, 45 and 55. Parsers are in `src/smi_review/server.py:108-121` and `src/smi_ingestion/cli.py` (`BooleanOptionalAction` live flags).
- **Evidence:** `explicit()` matches only exact `--flag` or `--flag=` text in argv, but argparse accepts unambiguous prefixes (`allow_abbrev` is on). I drove the real `smi_ingestion.cli.main` parser with `compose` stubbed, so no DB or network was involved:
  - `--config f.toml run-live-discovery-task T --no-enable-live-discovery`: the keyword route becomes `enabled=False`, as intended.
  - `--config f.toml run-live-discovery-task T --no-enable-live` (an accepted abbreviation): the route stays `enabled=True`. The explicit disable is silently ignored.
  - Legacy, no `--config`: the full flags give `enabled/op/src = True/True/True`. The abbreviated `--enable-live --authorize-live-op --authorize-source-use` gives `False/False/True`. Before this change these abbreviations (store_true flags) worked. Now two of three gates are silently dropped.
- **Expected vs actual:** An argv-text scan should agree with what argparse parsed. Actual: abbreviated forms parse as flags but do not override the file or the legacy defaults. Impact is bounded because live execution still needs recorded activation, credentials, approvals and cost binding, and the legacy direction fails closed. The explicit-disable direction with a file is the more surprising one.
- **Suggested correction:** Either set `allow_abbrev=False` on the parsers (including subparsers) so only exact flags are accepted, or detect explicitness from parsed state (for example `default=None` on the boolean flags and port/actor-style options) instead of scanning argv text. Add a regression case for one abbreviated live flag.

No other findings. Observations that I considered and chose not to report as findings, because they are documented or by design:

- File-backed runs ignore `SMI_DATABASE_URL`, `SMI_DATABASE_SCHEMA` and `SMI_EVIDENCE_DIR` unless the file or an explicit flag names them (documented in `docs/development.md`).
- `compose` authorizes the preparation worker actor as the X polling worker identity. It confers no activation, and `run_due` still needs a recorded activation row, so it is inert in S02.

## Commands run

All from the repository root. Probe scripts and logs are in the session scratchpad, not in the repository.

| Command | Result |
| --- | --- |
| `git diff --stat 7a112c9..09d61d3 -- . ':!.scratch'` and per-file `git diff` of every product file | 29 files, 1448 insertions, 89 deletions, as stated in the handoff |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short` | **35 passed** in 8.3 s (the handoff cited 34 before the last regression case) |
| `uv run --locked python tools/check.py` (full shared check) | Exit 0: ruff clean, documentation/ERD/instruction-symlink checks passed, PostgreSQL preflight passed, **946 passed in 674 s**. This reproduces the handoff's reported baseline. |
| Probe: 60 KB deeply nested TOML through `PilotConfig.load`, `python -m smi_review --config` and `python -m smi_ingestion.cli --config … readiness` | `RecursionError`, exit 1, traceback (F1) |
| Probe: ~45 field-type cases through `PilotConfig.from_document` (bool/float/int-overflow/datetime for contract, criteria, thresholds, supplementation, limits, paths) | All rejected with named codes, none crashed |
| Probe: `smi_ingestion.cli.main` with `compose` stubbed, full vs abbreviated live flags, with and without `--config` | Abbreviations ignored (F2) |
| Probe (temporary pytest file outside the repo, with the repository's `stack` fixture): forecast-only scopes bound to model/X readiness; HTTP `/readiness` and `readiness` CLI against an unreachable DSN carrying a password sentinel and against a malformed DSN | Named reasons only, no echo, HTTP 200 with a fixed projection |
| Read-only greps over `src/smi_review/configuration/` for SQL, migrate/configure/activate calls and CLI imports | None found |
| `git status --short` before and after | No repository change beyond this report (the pre-existing `.scratch` entries are the orchestrator's) |
