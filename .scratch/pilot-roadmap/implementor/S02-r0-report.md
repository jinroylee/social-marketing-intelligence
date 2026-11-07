# S02 implementation report

This ticket lets a local operator start the review server and current CLIs from one validated configuration, with honest route classification and useful prerequisite diagnostics. It exposes the same settings and current owners to later runtime work; continuous runtime and email delivery remain uninstalled.

Status: implementation and verification complete; independent review and validation pending.
Product diff base: `7a112c9`.
Released starting HEAD: `8e09948`, a scratch-only orchestration commit.
Task: `task_96c69264e112`.
Dispatch: `ctx_efba124bbc0b`.

## Implementation summary

- Added `smi_review.configuration` with immutable typed settings, bounded strict TOML v1 loading, effective non-secret digest, sanitized named errors, explicit CLI overrides and a shared composition graph.
- Separated pure settings, transient credential resolution, composition and source-free readiness. Entry points consume this boundary. Domain owners and `ReviewApp` do not import its parser; configuration imports neither CLI entry point nor foreign-owner SQL.
- Both shipped entry points use the shared graph. Current task-worker factories and configured periodic-X owner are exposed without running a loop. The offline worker always receives disabled live configuration.
- Shipped a bounded explicitly simulated Responses transport for configured additive criteria, deterministic exact-input ranking and first-support answer selection. It uses the existing independent output/support validators and synthetic cost admission. Semantic dispatch stays unavailable for this fixture.
- Added read-only CLI and loopback GET readiness, a narrow public accounting-owned immutable scope reader, catalog defaults for new forms, topic defaults for new forms and exact distinct profile credentials at both profile seams.
- Updated development, user, architecture, local-review, source, task and accounting contracts. Added the configuration module instruction file and relative sibling symlink. No business schema migration was introduced.

## Files changed

The required `git diff --stat 7a112c9..HEAD` is reproduced below. Its range includes the coordinator's pre-existing scratch-only `8e09948`; those orchestration artifacts are not S02 product edits.

<!-- FILES_STAT_START -->
```text
 .../pilot-roadmap/answers/00-answerer-briefing.md  |  97 ++++
 .../answers/S01-plan-gate-question.md              |  29 ++
 .scratch/pilot-roadmap/answers/S01-plan-gate.md    |  67 +++
 .../answers/S02-plan-gate-question.md              |  31 ++
 .scratch/pilot-roadmap/answers/S02-plan-gate.md    |  89 ++++
 .../dispatch/ctx_22b21334fdf7-S01-r1-fix.md        |  88 ++++
 .../dispatch/ctx_efba124bbc0b-S02-implementor.md   | 101 ++++
 .../dispatch/ctx_fd547a93d5da-S01-implementor.md   | 101 ++++
 .../pilot-roadmap/implementor/S01-r0-report.md     | 146 ++++++
 .../pilot-roadmap/implementor/S01-r1-fix-report.md |  73 +++
 .../implementor/S02-configuration.log              |   2 +
 .scratch/pilot-roadmap/implementor/S02-focused.log |   4 +
 .../implementor/S02-model-contract-type-proof.log  |   2 +
 .../pilot-roadmap/implementor/S02-r0-report.md     | 153 ++++++
 .../implementor/S02-shared-check-initial.log       |  17 +
 .../pilot-roadmap/implementor/S02-shared-check.log |  17 +
 .../pilot-roadmap/issues/02-pilot-configuration.md | 181 ++++++++
 .scratch/pilot-roadmap/orchestration-state.md      |  37 +-
 .../S01-evidence/S01-baseline-inventory.log        |  21 +
 .../reviews/S01-evidence/S01-clock-base.txt        |   1 +
 .../S01-evidence/S01-clock-evidence-check.log      |   3 +
 .../reviews/S01-evidence/S01-shared-check.log      |  16 +
 .scratch/pilot-roadmap/reviews/S01-r1-handoff.md   |  64 +++
 .scratch/pilot-roadmap/reviews/S01-r1-review.md    |  66 +++
 .../pilot-roadmap/reviews/S01-r1-validation.md     |  72 +++
 .scratch/pilot-roadmap/reviews/S01-r2-handoff.md   |  69 +++
 .scratch/pilot-roadmap/reviews/S01-r2-review.md    | 132 ++++++
 .../pilot-roadmap/reviews/S01-r2-validation.md     |  67 +++
 docs/architecture.md                               |   5 +
 docs/costs.md                                      |   4 +
 docs/development.md                                | 114 +++++
 docs/local-review.md                               |   6 +
 docs/source-integrations.md                        |   4 +
 docs/tasks.md                                      |   4 +
 docs/user-guide.md                                 |  21 +-
 src/smi_costs/AGENTS.md                            |   2 +
 src/smi_costs/store.py                             |   7 +
 src/smi_ingestion/adapters/registry.py             |   5 +-
 .../adapters/tiktok_keyword/AGENTS.md              |   2 +
 .../adapters/tiktok_keyword/__init__.py            |   1 +
 src/smi_ingestion/cli.py                           | 116 ++---
 src/smi_review/AGENTS.md                           |   2 +
 src/smi_review/app.py                              |  17 +-
 src/smi_review/configuration/AGENTS.md             |  11 +
 src/smi_review/configuration/CLAUDE.md             |   1 +
 src/smi_review/configuration/__init__.py           |   7 +
 src/smi_review/configuration/composition.py        |  99 ++++
 src/smi_review/configuration/credentials.py        |  29 ++
 src/smi_review/configuration/entrypoints.py        |  83 ++++
 src/smi_review/configuration/readiness.py          | 136 ++++++
 src/smi_review/configuration/settings.py           | 255 ++++++++++
 src/smi_review/configuration/simulation.py         |  48 ++
 src/smi_review/recent_views.py                     |   8 +-
 src/smi_review/server.py                           |  29 +-
 src/smi_tasks/supplementation/AGENTS.md            |   2 +
 src/smi_tasks/supplementation/__init__.py          |   2 +-
 tests/test_pilot_configuration.py                  | 517 +++++++++++++++++++++
 57 files changed, 3187 insertions(+), 96 deletions(-)
```
<!-- FILES_STAT_END -->

## Affected components and blast radius

| Component | Resulting behavior and verification boundary |
| --- | --- |
| Review server and ingestion CLI | Opt-in file configuration with explicit flag precedence; configuration-free paths retained. Existing compatibility tests and the full shared suite cover their callers |
| New configuration owner | Strict schema/type/owner-bound validation; exact declared environment references, even for disabled routes; no implicit business setup or provider probing |
| Review application | New-form catalog/topic defaults and injected safe readiness projection. Saved briefs/revisions retain their own scope. Existing constructor and `make_server` callers remain compatible |
| Task/source composition | Live gates stay separate from recorded authority. Distinct profile credential cannot silently substitute the keyword credential. Existing exact target, cost and no-reissue rules remain with owners |
| UsageAccounting | One public workspace-scoped immutable configuration read. Readiness uses it with public allowance/binding reads without manufacturing operations |
| Persistence | Existing tables and public operations only. No DDL, migration, product freshness/retention policy, verified provider model allowlist or commercial price change |

`EvidenceStore` retains its existing constructor behavior and can create the configured local payload directory when the composition is constructed. Readiness itself does not construct that store or create directories.

## Acceptance criteria addressed

All test names below are in `tests/test_pilot_configuration.py` unless noted otherwise.

| ID | Evidence |
| --- | --- |
| S02-A01 | `test_strict_bounded_file_rejects_invalid_effective_settings`, `test_bounded_malformed_and_missing_secret_startup_are_named_and_redacted`, and `test_nested_invalid_settings_fail_shipped_startup_before_io` cover version/size/parsing, unknown nested keys, strict booleans/numbers, owner-invalid contracts, optional model-version type, disabled-route secret resolution and shipped startup diagnostics. Distinctive values stay absent from errors |
| S02-A02 | `test_shipped_file_server_runs_three_simulated_journeys_with_exact_support` starts the actual `python -m smi_review --config` subprocess from one file. Public owners seed real PostgreSQL catalog/publication and `UsageAccounting` scope/ceiling prerequisites. HTTP performs interpretation, explicit selection, nonempty ranked shortlist save and a supported answer. Exact observation/publication linkage, simulated identity, interpretation selection and total synthetic usage `0.006` are asserted; no test transport is injected |
| S02-A03 | `test_live_x_config_and_edits_create_no_activation_or_requests` counts zero external requests and no activation after composition/readiness/config edits and an unactivated due-worker call. `test_offline_cli_ignores_configured_live_execution_and_preserves_admitted_scope` proves the shipped offline command cannot dispatch the configured live route. `test_file_edits_preserve_recorded_window_and_schedule_occurrence_scope` reopens exact recorded window configuration/bounds, occurrence context and task scope after changed defaults/routes |
| S02-A04 | `test_readiness_diagnoses_catalog_accounting_and_database_without_mutations`, `test_each_declared_secret_is_diagnosed_without_cross_route_substitution`, `test_accounting_basis_and_binding_mismatch_are_safe_local_diagnostics`, `test_accounting_allowance_is_a_local_readiness_prerequisite`, and `test_digest_excludes_secret_values_and_includes_effective_paths_and_flags` cover catalog/scope/binding/ceiling/basis/rate/allowance prerequisites, missing/unmigrated/unavailable database, exact secret diagnostics, sentinel/path/DSN redaction, stable reads and unchanged accounting operations/allowance. Provider acceptance remains explicitly unverified |
| S02-A05 | `test_explicit_cli_overrides_and_omissions_share_validation_and_digest`, `test_file_manifest_and_actor_are_used_by_shipped_ingestion_and_legacy_flags_work`, and the shipped-server test cover legacy/configured entry points, omitted defaults, scalar/boolean overrides and configured manifests. `test_distinct_keyword_and_profile_secrets_reach_only_their_http_boundary` counts exact distinct keyword/profile Authorization values through supplementation and direct profile ingestion. `test_configured_profile_without_reference_never_falls_back_to_keyword_secret` proves no cross-route fallback. Static checks validate docs and the new instruction/symlink pair |

## Test results and verification evidence

All suites ran sequentially against the real local PostgreSQL development service. External model/source I/O stayed simulated. No existing tests were weakened, skipped or marked xfail.

| Exact command | Result | Durable output |
| --- | --- | --- |
| `uv run --locked python tools/check.py --static` | Passed, exit 0. Ruff, local links, physical ERD coverage and instruction symlinks passed | Also included at the start of each shared-check log |
| `uv run --locked pytest -q tests/test_review.py tests/test_live_discovery.py tests/test_supplementation.py --tb=short --maxfail=1` | 94 passed in 85.08s during entry-point integration | Tool output retained in this run |
| `uv run --locked pytest -q tests/test_pilot_configuration.py tests/test_review.py tests/test_live_discovery.py tests/test_supplementation.py tests/test_live_recent.py --tb=short --maxfail=1` | 153 passed in 114.04s before the final boundary-case expansion | [S02-focused.log](S02-focused.log) |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short --maxfail=1` | 34 passed in 7.67s before the optional-version regression was added | [S02-configuration.log](S02-configuration.log) |
| `uv run --locked python tools/check.py` | 945 passed in 656.52s. A second full run covers the final optional-version type guard and dependency cleanup | [S02-shared-check-initial.log](S02-shared-check-initial.log) |
| `uv run --locked python tools/check.py` | 946 passed in 653.17s, exit 0. Ruff, documentation checks and PostgreSQL preflight also passed | [S02-shared-check.log](S02-shared-check.log) |
| `git diff --check` and staged whitespace check | Passed | Exit 0 |

A direct Python public-factory probe reproduced acceptance of a list-valued optional `model_contract_version` in the staged parser before the fix, then verified the corrected parser returns `invalid_text:routes.model.contract.model_contract_version`. [Before/after output](S02-model-contract-type-proof.log) is retained. The added startup parameter case verifies the same behavior in the shipped path.

Development test runs exposed fixture setup/expectation mistakes, including a missing polling schema, an unavailable-schema expectation, fake parsed-flag state and an invalid manifest used to test mode mismatch. Each fixture was corrected to reach its intended public boundary. Final evidence uses the successful runs above; there are no concealed unrelated failures.

## Remaining limitations or concerns

- Provider access, paid execution, live acceptance and actual human usefulness remain unverified and separately authorized gates.
- The fixture model demonstrates composition, not language understanding, relevance, semantic detection or recommendation quality. Its usage units and example rates are explicitly fictional synthetic inputs.
- Readiness inspects local configuration and public owner prerequisites. It grants no approval, source policy, spending exemption or topic/schedule activation; owners recheck actual execution conditions.
- Startup does not migrate, register a catalog, configure accounting or seed evidence. S03 owns the shipped operator setup sequence; current public prerequisite operations are documented.
- Continuous runtime and email transport remain uninstalled for S09/S29. Existing admitted task/window/occurrence history survives file changes.
- Independent review and validation of S02 remain with the coordinator's implementation loop.

## Commit SHAs

- Implementation and verification evidence: `10596e662f13422db74814082631f214353daceb`.
- Released scratch-only starting HEAD: `8e09948dbe51706c031afc62d0747379a5a6dce1`.
- Required product diff base: `7a112c918c3ef632506c658a3b1425b3d6743377`.

The following completion-evidence commit records this report and the resolved issue. No push was performed.

## Implementor notes (private)

The operator needs one reproducible local composition rather than a second collection of undocumented Python injections. Typed immutable settings and a strict boundary apply Model the Domain and Boundary Discipline. Keeping model/source decisions in their public owners avoids duplicate business validation. A separately owned transient-credential boundary removes the composition/readiness import cycle.

A fixture transport selected only by shipped configuration is necessary to prove the three operator journeys. Static prerecorded ranking/answer IDs cannot refer to newly generated support/candidate identities. Selecting only actual current-input IDs keeps this transport bounded and honest while independent validators remain authoritative. Broader semantic simulation was deliberately left unavailable under the approved decision.

The work stayed with the sole authorized application writer. Database runs were serialized because S01 proved database-scoped advisory-lock interference across schemas. Sequence Work into Verifiable Units shaped the parser/composition checks, compatibility selection, shipped journeys, final shared check and commits. Prove It Works shaped the subprocess/HTTP and counted external-boundary evidence. The issue records all eight approved decisions and the explicit release; coordinator-owned artifacts were excluded from staging.
