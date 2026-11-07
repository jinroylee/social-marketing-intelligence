# S02 review — round 2 (independent, specification-focused)

Reviewer: independent reviewer worker. Scope: cumulative product diff `git diff 7a112c9..ec98105 -- . ':!.scratch'` (HEAD at review time `e3a9954`, which adds only `.scratch/` records). Inputs read: `implementation-roadmap/specs/02-pilot-configuration.md`, `.scratch/pilot-roadmap/reviews/S02-r2-handoff.md`, the code, tests and docs. Isolation and secrets rules were followed: no earlier review/validation/implementor/orchestration artifacts and no `.env*` file were opened, and no environment variable values were printed. No repository file was modified; probe scripts lived in the session scratchpad.

## Verdict

**CORRECTIONS RECOMMENDED (minor only) — 0 BLOCKER, 0 MAJOR, 4 MINOR.**

Every acceptance criterion is substantively met by the implementation, and the shipped server, readiness, credential seams, live-gate behaviour and file-edit invariants verified without defect. The four findings are narrow, independently verified edge deviations:

- **F1:** a TOML integer with more than 4300 digits escapes the sanitized parser boundary (A01).
- **F2:** legacy flags and default paths longer than 200 characters are rejected (A05, "existing flags keep working").
- **F3:** a partial `[offline.limits]` table silently raises the unspecified task-route record bound from 10 to 100 (defaults/caps constraint).
- **F4:** composition now creates the evidence directory for every entry point and command (configuration-free behaviour preserved).

None blocks the pilot journeys. F1 and F2 are one-line-class corrections.

## Per-criterion verification

| AC | Verdict | Evidence |
| --- | --- | --- |
| **S02-A01** invalid/unknown key or missing secret → sanitized named start-up failure before provider I/O | **VERIFIED, with one MINOR exception (F1)** | See sub-items below. |
| **S02-A02** shipped file-configured server runs recommendation, interpretation and knowledge answer end to end | **VERIFIED** | `test_shipped_file_server_runs_three_simulated_journeys_with_exact_support` passes against real PostgreSQL. It launches `python -m smi_review --config`, seeds the cost scope through public `UsageAccounting`, and uses the shipped fixture transport. It asserts: saved shortlist with `execution_mode == 'simulated'` and model `pilot-fixture-responses-v1`; exact observation and support manifest; explicit interpretation selection; and `actual_amount == '0.006'` (3 calls × 2 units × 0.001). My own probe confirmed the campaign page renders "Configured simulated OpenAI Responses route… simulated_only", the generated criterion marked model_generated, and a "Simulated provider usage" block. Start-up auto-seeds nothing; the prerequisite setup is documented in `docs/development.md`. The transport (`simulation.py`) dispatches by schema name, derives IDs and judgments only from the input (`j['support_ids']`, first `support_id`), and raises `fixture_schema_unavailable` for any other schema. It has no network path. The simulated route also disables the semantic-alert model (`semantic_model_enabled=False`). |
| **S02-A03** live X configured with no recorded activation → no X request | **VERIFIED** | `test_live_x_config_and_edits_create_no_activation_or_requests` patches `OpenerDirector.open` to fail and asserts zero calls and `activations == []` after load, compose, readiness, config override and `run_due` (`not_due`). `RecentPolling` only dispatches for a recorded activation (`activate` requires an operator); composition grants no activation. `test_offline_cli_ignores_configured_live_execution_and_preserves_admitted_scope` shows `run-offline-task` yields `live_discovery_disabled` with a provider-enabled file (`task_worker(live=False)` builds a fresh `LiveDiscoveryConfig()`). `test_file_edits_preserve_recorded_window_and_schedule_occurrence_scope` shows admitted task, window and occurrence scope unchanged after edits. |
| **S02-A04** readiness never exposes secrets or provider handles | **VERIFIED** | Covered by `test_readiness_diagnoses_catalog_accounting_and_database_without_mutations`, `…accounting_basis_and_binding_mismatch…`, `…each_declared_secret_is_diagnosed…`, `…accounting_allowance_is_a_local_readiness_prerequisite` and the digest test. They cover missing and mismatched secrets, catalog and cost prerequisites, an unavailable DSN and a missing schema, and redaction of DSN credentials, tmp paths, scope IDs and sentinels. Repeated reads leave allowance and operations unchanged. Local pass is `local_prerequisites_satisfied` with `live_acceptance: unverified` (provider) or `not_applicable` (simulated); there is no global ready flag. My probes: a `forecast_only` model scope and a provider X route with no binding return fixed reasons and no exception; the live `GET /readiness` payload contains only digest, mode, enabled, installed, state, fixed missing reasons and `unsupported_capabilities`. All SQL stays in `smi_costs` (`UsageAccounting.scope`, read-only); `git grep` finds no SQL in `smi_review/configuration`. |
| **S02-A05** legacy flags keep working or map one-to-one; docs name every secret variable | **VERIFIED, with one MINOR exception (F2) and two related MINOR observations (F3, F4)** | See sub-items below. |

### A01 sub-items

| Sub-item | Result |
| --- | --- |
| Bounded parsing | 64 KiB read bound, `configuration_too_large` and `configuration_unreadable` verified. `RecursionError` is sanitized, including the `configuration_unreadable` mapping through both shipped entry points (`test_parser_recursion_is_sanitized…` passes). **Exception:** a >4300-digit integer escapes as a raw `ValueError` (F1). |
| Unknown nested keys | VERIFIED. `table()` guards `local`, `database`, `review`, `routes.*`, `routes.model.contract`, `routes.model.criteria[]`, `offline`, `offline.limits`, `offline.supplementation`, `monitoring.*` and `defaults`. |
| Strict booleans and numbers | VERIFIED. `type(v) is bool/int`, with owner validators for nested numbers. My probe rejected bool and float for model weights, timeouts, token bounds, volume and controversy thresholds, and every supplementation field. Weight `1` (int) is accepted and `1.0` (float) rejected by the owner; the owner defines that. |
| Secret semantics on disabled routes | VERIFIED. `secret_errors` covers every route reference, including disabled routes (test with a disabled email route). Routes with no declared reference are not checked. Invalid values (`invalid_secret`) are diagnosed by name only. |
| Effective overrides | VERIFIED. Overrides re-enter `from_document`, the digest changes, and parsed-destination tracking handles abbreviations and `--no-*` forms (the parsed-flag, command-default and recursion regression tests are among the 49 passing tests). |
| No echo of secrets, DSN credentials, resolved paths or raw exceptions | VERIFIED for ConfigurationError output (fixed `code:field`); DSN errors map to `invalid_database_configuration`. **Exception:** F1 at the loader level. |

### A05 sub-items

| Sub-item | Result |
| --- | --- |
| Legacy and configuration-backed CLI and server paths | VERIFIED by tests. Configuration-free defaults (actor, DSN, schema, evidence dir via environment) are preserved (`test_command_defaults_and_environment_remain_legacy…`). A file plus omitted flags keeps file values; explicit and abbreviated flags override. |
| Both Bright Data seams | VERIFIED. `test_distinct_keyword_and_profile_secrets_reach_only_their_http_boundary` asserts the keyword POST carries the keyword token, the profile GET carries the profile token and the direct profile collector carries the profile token. A decoy `BRIGHTDATA_API_TOKEN` is not used, and a deleted profile secret fails compose before any call. `test_configured_profile_without_reference_never_falls_back_to_keyword_secret` shows no fallback. The legacy `profile_api_key=None` fallback is preserved in `supplementation/__init__.py:181`. |
| Documentation | `docs/development.md` names `OPENAI_API_KEY`, `X_BEARER_TOKEN`, `BRIGHT_DATA_API_TOKEN`, `BRIGHTDATA_API_TOKEN`, `SMTP_PASSWORD` and `SMI_DATABASE_URL`, plus file schema, flag precedence, diagnostics, readiness, owner changes and test prerequisites. `AGENTS.md` exists with a relative `CLAUDE.md` symlink (git mode 120000, target `AGENTS.md`). `tools/check_docs.py` passes. `TIKTOK_CLIENT_*` appear only in `.env.example` and are read by no product code. No migration or DDL was added. |

### Further product-owner constraints spot-checked

| Constraint | Result |
| --- | --- |
| Distinct gates never OR-ed | VERIFIED in `effective_config` (`enabled`, `operation_authorized` and `source_use_authorized` map independently; `--no-*` forms disable only their own gate). |
| `run-offline-task` always offline | VERIFIED. |
| Pinned provider contract | VERIFIED. Arbitrary provider model names, the fixture model in provider mode, and criteria with a provider route are all rejected with `invalid_owner_configuration`. |
| Cost-adapter constants in readiness | Match `smi_costs/store.py:55-67` (`x-recent-search`, `brightdata-tiktok-keyword`, `brightdata-tiktok-profile`; units and services). |
| Direct profile collector gating | In file mode the profile token reaches the direct collector only when the profile route is `enabled` with both authorizations. This is stricter than legacy and is a defensible design. It is not stated in the docs; no finding. |
| Catalog default | A saved brief keeps its pinned catalog when the default changes (test passes). An unregistered default is a readiness blocker, not a silent substitution. |
| Dependency direction | `ReviewApp` does not import the configuration package. `/readiness` goes through the existing Host and no-store protections (test asserts 403 for a foreign Host and `Cache-Control: no-store`). |

## Findings

### S02-R2-F1 — MINOR — VERIFIED FAILURE
- **Requirement:** S02-A01 (bounded TOML parsing; named sanitized reason; no raw parser exception); `docs/development.md` ("fail with a fixed reason and field name").
- **Location:** `src/smi_review/configuration/settings.py:144-146`.
- **Evidence:**
  - A TOML file such as `version = 1\n[review]\nport = <5000 digits>` makes `tomllib.loads` raise `ValueError: Exceeds the limit (4300 digits) for integer string conversion…`.
  - The handler catches only `(OSError, UnicodeError, tomllib.TOMLDecodeError, RecursionError)`.
  - `PilotConfig.load` therefore raises a raw `ValueError` (not `ConfigurationError`).
  - `python -m smi_review --config big.toml` prints the generic "Could not start local review. Check the port and reviewer name." and `smi_ingestion.cli … readiness` prints `{"status": "failed", "code": "invalid_input"}`. Neither names `configuration_unreadable`.
- **Expected vs actual:** the same fixed `configuration_unreadable:configuration` reason used for other parser failures, versus a raw, unnamed exception. The generic message also misdirects the operator to the port and reviewer name.
- **Suggested correction:** catch `ValueError` around the `tomllib.loads(...)` call (`ConfigurationError` is raised outside that block) and map it to `configuration_unreadable`. Add a regression case beside the recursion test.

### S02-R2-F2 — MINOR — VERIFIED FAILURE
- **Requirement:** S02-A05 ("existing CLI flags keep working or map one-to-one"; "configuration-free behaviour is preserved").
- **Location:** `src/smi_review/configuration/settings.py:41` (`text()` length ≤ 200) applied from `entrypoints.py:68-72` (resolved absolute `--evidence-dir` and `--offline-manifest`), `entrypoints.py:78-79` (`--recent-x-fixture`, same `text()` path through `settings.py:93`; not separately run).
- **Evidence:**
  - `smi-ingest --evidence-dir /tmp/<210 chars> migrate` returns `{"status":"failed","code":"invalid_text","prerequisite":"local.evidence_dir"}`.
  - `--offline-manifest <path longer than 200 chars>` fails with `invalid_text:offline.manifest` in both CLIs.
  - Because the default `.evidence` is resolved and assigned in configuration-free mode, running `smi-ingest --dsn … migrate` with no evidence flag from a working directory of about 240 characters fails the same way, where the base commit would proceed to the database.
- **Expected vs actual:** legacy flags (and the default evidence directory) accept any filesystem path and behave as before. Instead, the 200-character label limit meant for TOML text values rejects the resolved absolute paths that the adapter generates.
- **Suggested correction:** do not apply the 200-character cap to adapter-resolved paths. For example, exempt path fields (`evidence_dir`, `manifest`, `fixture`) from the cap, or validate path text with a separate larger bound. Add a long-cwd or long-path regression case.

### S02-R2-F3 — MINOR — VERIFIED FAILURE
- **Requirement:** product-owner "Defaults and caps" (fixed source contracts preserved; no broadened limits); `docs/development.md` (task routes keep the legacy ten-record default).
- **Location:** `src/smi_review/configuration/settings.py:211-212` and `:221`.
- **Evidence:**
  - `limits = RunLimits(**{k: … for k, v in bounds.items()})` fills omitted fields from the `RunLimits` class defaults (`max_records=100`).
  - `OfflineRoute`'s own default is `RunLimits(max_requests=10, max_pages=10, max_records=10)`, used only when the `limits` table is entirely absent (`limits if bounds else …default`).
  - Probe: `{'offline': {'manifest': json-manifest, 'limits': {'max_requests': 99}}}` yields `RunLimits(max_requests=99, max_pages=10, max_records=100, …)`, and `limits: {}` or no table yields `max_records=10`.
  - So an operator who sets one limit (for example tightening `max_requests = 3`) silently raises the unspecified task-route record bound from 10 to 100 for all later admissions. The owner accepts it, because 100 is its hard maximum.
- **Expected vs actual:** unspecified limits keep the route's legacy defaults (or the doc states the partial-table behaviour). Actual: they switch to the general-ingestion defaults.
- **Suggested correction:** build the route limits by starting from `OfflineRoute`'s default `RunLimits` and replacing only the keys supplied. Keep general ingestion on `RunLimits()` defaults, and add a partial-table test. Alternatively, document the partial-table behaviour explicitly.

### S02-R2-F4 — MINOR — VERIFIED FAILURE (behaviour change), low impact
- **Requirement:** "Configuration-free behaviour is preserved" (legacy CLI precedence); "compose… without migration, admission or execution" (side-effect-free construction).
- **Location:** `src/smi_review/configuration/composition.py:95` (`EvidenceStore(db, config.evidence_dir)`), whose constructor does `root.mkdir(parents=True, exist_ok=True)` (`smi_ingestion/evidence.py:89`).
- **Evidence:**
  - `compose()` always builds the evidence store, so `smi-review` start-up and every `smi-ingest` command now create the evidence directory.
  - Verified: configuration-free `smi-ingest --dsn <unreachable> inspect-task abc` in an empty directory created `.evidence/` before failing with `database_error`. At `7a112c9`, only the evidence and worker commands created an evidence directory (via `EvidenceStore` or `OfflineTaskWorker`), and the server used `EvidenceStore(db, None)`.
  - An uncreatable evidence directory now makes non-evidence commands and server start-up fail with a generic `OSError`/"Check the port and reviewer name" message.
- **Expected vs actual:** non-evidence commands (`migrate`, `inspect-*`, the review server) leave the filesystem untouched and do not depend on the evidence directory. Actual: they create it, and its failure blocks them. `.evidence/` is git-ignored, so the practical impact is small.
- **Suggested correction:** construct the evidence store lazily (for example, only for the ingestion and evidence commands), or construct it with a null root outside those commands. The `PilotComposition` interface can keep `evidence` as a lazily created property.

## Observations (not findings)

- `submit-campaign-task` and `save-proposal` no longer require `--offline-manifest` at parse time. A missing manifest now returns `{"status":"failed","code":"manifest_required"}` with exit 1 instead of argparse's exit 2. This is the intended mapping so the file can supply the manifest.
- In file mode, `--actor` defaults on subcommands (`local-assistant`, `local-builder`) are replaced by `local.actor_id` unless `--actor` is given. This follows the stated precedence rule ("parser defaults must not erase configured values"). Proposal save, approve and submit remain mutually consistent, and `require_approver` does not forbid identical IDs.
- Readiness opens a short transaction with `SELECT … FOR UPDATE` on the scope row through the existing `UsageAccounting.allowance` read, so it takes a brief row lock without mutating data. When the database is unreachable, each enabled route retries with `connect_timeout=3`, so a down database can make `/readiness` and the CLI slow (a few seconds per enabled route).
- The simulated-keyword start-up check reads the local offline manifest in `compose()`. No network is involved; it is noted only against the task owner's "never read manifests at read-only app start" guidance.

## Commands run

| Command | Result |
| --- | --- |
| `git diff --stat 7a112c9..ec98105 -- . ':!.scratch'` | 29 files, 1621 insertions, 91 deletions (matches handoff). |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short -p no:cacheprovider` | 49 passed in 9.0 s. |
| `uv run --locked python tools/check.py` (full shared check) | exit 0: ruff clean, documentation links, physical ERD coverage and instruction symlinks passed, then 960 passed in 673.24 s against the compose PostgreSQL (matches the Implementor's 960-test result). |
| Probe scripts in the session scratchpad (read-only against the repo; DB-backed probes ran under temporary schemas through the repository's own fixtures via `-p conftest`): | |
| `p1.py`: loader against a >4300-digit integer, TOML datetimes and ~250-deep nested values in owner-validated tables | F1 confirmed (raw `ValueError`). Datetimes and deep values are all sanitized as `invalid_*`. |
| `python -m smi_review --config big.toml`, `python -m smi_ingestion.cli --config big.toml readiness` | Generic unnamed output (F1). |
| `p2.py` and deep-cwd run of `smi_ingestion.cli … migrate` | F2 confirmed (long `--evidence-dir`, `--offline-manifest`, and a ~240-char working directory with no flags). |
| `smi_ingestion.cli --dsn <unreachable> inspect-task abc` in an empty directory | `.evidence/` created (F4). |
| `p3.py`: provider and simulated model contracts | Pinned provider contract enforced; criteria with a provider route rejected. |
| `p4.py`: strictness of owner-validated numbers and booleans | All bool and float misuse rejected. |
| `p5.py`: offline route limits with real manifests | F3 confirmed (partial table → `max_records=100`; owner rejects 2**62). |
| `test_probe_a.py` (two probes via `pytest -p conftest`) | Readiness over `forecast_only` and unbound provider scopes returns fixed reasons; the simulated interpretation page and `/readiness` payload verified. |
| `orca orchestration check` | No coordinator messages. |
