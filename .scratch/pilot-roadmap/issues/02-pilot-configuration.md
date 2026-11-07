# S02. Compose the local pilot from one validated configuration

Status: resolved
Assignee: Implementor, Agent 1
Baseline: `7a112c9`
Branch: `integration/pilot-roadmap`
Task: `task_96c69264e112`
Dispatch: `ctx_efba124bbc0b`

## Contract, blockers and sequencing

- [Assigned spec](../../../implementation-roadmap/specs/02-pilot-configuration.md).
- [Accepted requirements](../../../docs/functional-requirements.md), [interface/acceptance contract](../../../docs/implementation-spec.md), and [shared adapter/evidence contract](../../../implementation-roadmap/architecture-target.md#shared-contract).
- [Requirement trace](../../../implementation-roadmap/traceability.md), specifically OFR-E03, PROP-34 and UD-02.
- [Architecture](../../../docs/architecture.md), [operator guide](../../../docs/user-guide.md), [model/cost contract](../../../docs/costs.md), [source contracts](../../../docs/source-integrations.md), and [local review contract](../../../docs/local-review.md).
- Direct blocker [S01](01-stable-verification-clock.md) is completed. The coordinator released Phase 2 after independent review r2 PASS and validation r2 NO ACCEPTED FINDINGS. The product baseline remains `7a112c9`; `8e09948` records intervening scratch-only orchestration evidence.
- No direct decision blocker is named by the spec. The architecture/behavior questions below require the Answerer's decisions before implementation.

Phase 1 used only read-only analysis and this issue file, preserving the reviewer's exclusive database verification window. No application changes or database tests preceded the plan reply. Phase 2 began only after the coordinator's explicit release.

## Gap analysis at the product baseline

1. `smi_review.server.main` builds a `ReviewApp` from separate flags, without a model route/transport/credential. `ReviewApp` already injects one model route into criteria, ranking, knowledge answers and semantic monitoring, but constructs `RecentPolling` with disabled default live configuration.
2. `smi_ingestion.cli.main` builds its own database, owners, registry and workers. Live keyword flags create a separate `LiveDiscoveryConfig`; most actor/workspace and route defaults are local to that CLI. There is no validated versioned pilot file, digest, shared composition object, or readiness read.
3. Model simulation exists in tests as injected transport classes. A simulated file configuration needs an honest shipped transport to satisfy the operator outcome and the shipped-server journey. The existing concrete HTTP transport is provider-only and must not run HTTP under simulated classification.
4. Existing owner validators already cover model bounds/rates/mode, `LiveXConfig` gates, offline route/manifest limits, supplementation policy, and monitoring thresholds. Configuration must use these public contracts and retain the owners' business decisions.
5. There is no continuous runtime loop or email transport yet. S09 and S29 own those implementations. S02 must provide consumable configuration without claiming those future consumers are installed.
6. `UsageAccounting.allowance` and `route_control` are public reads; complete immutable cost-scope metadata is currently exposed through operations, while the scope reader itself is private. Readiness must not reach into private owner methods or cross-owner SQL to validate prerequisites.
7. Keyword and task-profile collectors currently share `LiveDiscoveryConfig.api_key`. The older direct profile collector separately reads `BRIGHTDATA_API_TOKEN`; the keyword CLI reads `BRIGHT_DATA_API_TOKEN`. Exact configured secret names must govern the actual route, without silent substitution.
8. Topic/schedule authority is recorded separately under ADRs 0015 and 0023. Constructing owners and loading configuration must not activate topics, configure live schedules, create cost scopes/bindings, register business catalogs, admit tasks, or dispatch provider I/O. Existing task/window/occurrence scopes remain immutable across file changes.

Read the relevant owners, callers, model request/validation schemas, public HTTP test journeys, accounting reads, and ADRs 0006, 0007, 0015 and 0023. The glossary and local issue/domain rules remain authoritative.

## Testable acceptance criteria

1. **S02-A01.** The shipped startup path rejects unsupported configuration versions, malformed files, unknown top-level/nested keys, invalid types/bounds/modes, and missing referenced secrets with stable sanitized named reasons. Errors identify the configured prerequisite without echoing secret values, provider handles, raw file text, or underlying transport exceptions. Validation happens before provider I/O. The accepted secret/startup semantics are recorded below before implementation.
2. **S02-A02.** From one simulated-model file configuration, the shipped review-server path completes criteria interpretation, a nonempty ranked recommendation with saved shortlist, and a supported knowledge answer over loopback HTTP against real PostgreSQL. Tests set up the synthetic scope and ceiling through public `UsageAccounting` operations and prepare evidence through public owners. Results retain simulated classification, exact support, normal independent domain validation, and attributable synthetic usage. No real source/model request is made. S03 remains the owner of the shipped cost-configuration command sequence.
3. **S02-A03.** A provider X configuration with runtime/process gates and credentials does not create recorded activation or dispatch X requests. With no activation, a public due-worker call remains no-work and its counted fake HTTP boundary sees zero requests. Configuration edits preserve already admitted task/window/occurrence scope and recorded schedule/topic authority.
4. **S02-A04.** The readiness projection reports per-route simulated/provider classification, fixed named missing prerequisites including missing cost scopes or bindings where applicable, and the configuration digest. Secret values, provider handles, source payloads and private paths are absent from every serialized/readiness/error representation. Readiness performs no provider I/O or business configuration writes. Tests use distinctive secret/handle sentinels and absent/mismatched prerequisites.
5. **S02-A05.** Existing `smi-review` and `smi-ingest` flags remain functional or have a documented one-to-one mapping through the shared composition path. Tests cover representative legacy invocations, configuration-backed invocations, and the approved explicit-flag precedence. The offline worker command retains offline behavior. Document the file schema, every route's exact secret environment reference, startup diagnostics and readiness in development, user and architecture docs, plus affected owner contracts. Add configuration-module `AGENTS.md` and sibling relative `CLAUDE.md` symlink. No business schema migration is introduced.

All verification after release will use real PostgreSQL, simulated external I/O, sequential test processes, appropriate focused public-operation/entry-point checks, and `uv run --locked python tools/check.py`. No assertion, policy, skip or xfail will hide failures.

## Proposed structure and approach

Use TOML format version 1 with a bounded file size, strict keys/types, explicit route classification plus enablement, environment-variable references rather than secret values, and a canonical digest of non-secret configuration. Relative fixture/manifest paths resolve against the file directory. Put the cohesive boundary in `smi_review/configuration/`, with an independent parser/settings layer, composition over existing public owners, a bounded explicit simulation transport, and a source-free readiness projection. Entry points depend on this composition boundary; `ReviewApp` and domain owners do not import the configuration parser. Public `make_server` imports remain compatible.

Proposed interfaces are `PilotConfig.load(path) -> PilotConfig`, `compose(config) -> PilotComposition`, and `readiness(config, ...) -> dict`. The immutable configuration holds typed model/source/default/catalog settings and secret reference names. `PilotComposition` exposes the review app, ingestion runner, explicit worker factories and configured polling owner for current CLI entry points and the future runtime. It neither starts a loop nor mutates recorded authority. Legacy flags adapt into equivalent settings and use the same composition function. Reuse public owner validators; add a small public cost-scope read only if readiness needs metadata not available through existing public reads. Keep provider transports and all live execution disabled in verification.

Throughput checkpoint is plan approval and explicit Phase-2 release, followed by parser/diagnostic checks, shipped simulated-server journeys, no-activation/readiness/CLI checks, then the sequential full shared check and ticket commit.

- **Blocking first steps.** Await the Answerer's decisions and the orchestrator's explicit release of Phase 2. Record both here before implementation.
- **Independent workstreams.** Parser, composition, entry-point integration, verification and documentation remain with this implementor. Independent review belongs to the existing orchestrated review loop.
- **Shared mutable state.** This worker is the sole application writer. Database test processes run sequentially because database-scoped advisory locks cross schema boundaries. Do not edit the orchestrator-owned state file.
- **Smallest safe decomposition.** Use one cohesive configuration module and migrate the two current entry points through it. One implementor preserves ownership across the shared composition contract; the independent reviewers provide review separation.

## Plan-gate questions

Each question states a recommended decision that a yes answer accepts. These are choices left open by the spec, rather than facts that can be learned by running the code.

1. **Shipped model simulation.** May S02 ship a bounded local fixture Responses transport with operator-configured valid additional criteria, deterministic current-input ID selection for ranking/answers, synthetic usage, and explicit simulation labels? Recommendation is yes. It never infers factual or linguistic correctness, calls HTTP, or falls back from a provider failure. Existing independent output validators remain authoritative. The three required journeys must work without test-only transport injection. For any shared semantic-monitoring schema, provide an explicitly unresolved fixture result or report that capability unavailable rather than claim a working provider model. An alternative is an operator-supplied fixture-response strategy, but static response IDs alone cannot cover runtime-generated candidate identities.
2. **Future consumers.** May the configuration include validated runtime defaults and email route classification/secret references for later S09/S29 consumption, while readiness honestly reports an uninstalled email/runtime transport and S02 adds no daemon or email sender? Recommendation is yes. Implement current review/ingestion/task/polling composition now and expose the same settings/owners to later consumers. A configured future route must not make the whole currently usable server appear live-ready.
3. **Startup versus prerequisite readiness.** Approve pure schema validation in `load`, explicit environment resolution at startup, and a readiness read usable before startup succeeds? Recommendation is yes. Every declared secret reference must resolve before `compose` starts, even if a disabled route explicitly declares one; disabled routes may omit unused references. Missing cost scopes/bindings or the bound catalog are named readiness blockers and owner-guarded no-call outcomes, rather than automatic creation or a blanket server-start failure. Malformed configuration and missing declared secrets remain fatal sanitized startup errors. No readiness status establishes actual provider access or acceptance.
4. **Defaults and installed caps.** Approve applying configured thresholds and existing configurable model/offline limits now, while treating cadence/retention defaults as inputs for new explicit topic/schedule commands or new-form defaults only? Recommendation is yes. Never rewrite existing revisions or activate anything. Preserve fixed installed source contracts, including the ten-post X page. Reject requests to override an unsupported fixed source bound instead of silently changing provider behavior or inventing a new route policy.
5. **Interpretation catalog binding.** Approve an explicit catalog ID bound in configuration, checked through public catalog reads and exposed to future automated interpretation, without auto-registering catalogs or rewriting existing brief/interpretation history? Recommendation is yes. Use it as the default for new applicable work. Please specify if the intended bound must also hard-refuse current model operations on an already saved brief using another catalog; that would be an additional operation guard rather than configuration metadata alone.
6. **Legacy CLI precedence.** Approve preserving exact configuration-free flags/defaults, with `--config` opting into the shared file and explicitly supplied flags overriding corresponding file settings one-to-one? Recommendation is yes. Parser defaults must not overwrite file values. Existing route-required commands may use the configured manifest instead of repeating its flag. `run-offline-task` always keeps live execution disabled. A live command may use configured process gates, while recorded approval/activation and owner-side spending/source guards remain mandatory. Document all precedence instead of silently OR-ing unrelated authority.
7. **Bright Data secret routing.** May S02 add an optional distinct profile credential to the trusted live configuration and pass the configured profile secret to task supplementation, retaining the existing primary-key fallback only for legacy callers without that distinct setting? Recommendation is yes, alongside configuring the direct profile collector through its public credential seam. This makes each route honor its exact named reference, including differing keyword/profile variable names. The smaller alternative is to require both task routes to use the same configured credential reference and reject incompatible combinations. No silent use of one route's key under another route's declared name is acceptable.
8. **Readiness interface and public cost metadata.** Approve a source-free GET readiness projection and a read-only CLI readiness command, with per-route classification, configuration digest and named prerequisite reasons only? Recommendation is yes. Add a narrow public `UsageAccounting` scope reader if needed to inspect immutable basis/rate/unit metadata; keep SQL with that owner and never manufacture an operation merely to inspect a scope. Missing/unmigrated database state yields sanitized readiness diagnostics, not startup migrations or provider-looking errors. This read introduces no S03 mutation commands or automatic scope/binding setup.

## Plan decisions and completion

Plan approved with constraints in coordinator reply `msg_d47168cc8ff1` to `msg_2ee8170e4864`. Phase 2 released after S01 review r2 PASS and validation r2 NO ACCEPTED FINDINGS. HEAD `8e09948` is a scratch-only coordination commit; retain product diff base `7a112c9`. Run database tests sequentially. Stage explicit product, issue and report paths only; do not stage or modify orchestration-state, reviews, answers or dispatch artifacts. The coordinator directs ending the turn rather than idle-polling any future blocking ask.

Phase-1 verification ran `uv run --locked python tools/check.py --static` successfully with exit 0. Output was `All checks passed!` and `Documentation links, physical ERD coverage and instruction symlinks passed.` No database test process was started.

## Approved decision record and refined acceptance

The complete approved Answerer decisions follow. These constraints refine all five acceptance criteria above and govern implementation.

## 1. Shipped model simulation

DECISION: approve with constraints.
A bounded fixture transport is needed for the three shipped local journeys to work without model credentials or test-only dependency injection. It demonstrates composition and contract handling, not language understanding or recommendation quality.

- Dispatch by the known schema, derive only allowed IDs/judgments from the actual bounded input, and use the existing independent validators, support guards, and synthetic cost admission. Configured additional criteria remain visibly simulated and additive; preserve human constraints and explicit interpretation selection.
- Give the simulation its own truthful identity/mode and bounded synthetic usage. No provider fallback, network access, arbitrary factual prose, or invented supported candidates. Handle unsupported schemas as unavailable or explicitly unresolved, never successful semantic detection.
- The server test must use the shipped configuration/transport selection. A test may seed evidence/accounting through public owners and intercept forbidden network calls, but cannot inject the transport that makes the journey work.

## 2. Future runtime and email consumers

DECISION: approve with constraints.
Validated settings are a useful local handoff to S09/S29 without implementing those features early.

- Keep only concrete settings already required by the roadmap. Expose the same immutable settings and current composed owners; do not add daemon supervision, mail sending, plugin infrastructure, or speculative transport interfaces.
- Report configured mode separately from installed capability, local prerequisites, and live acceptance. Email/runtime remain uninstalled where appropriate; existing routes can still be usable. Simulated source modes must select real offline implementations or report unsupported configuration, never relabel a provider collector.

## 3. Startup and prerequisite readiness

DECISION: approve with constraints.
Separate syntax/type validation, secret resolution, and owner readiness so missing business setup has a useful no-call diagnostic. Explicit but unresolved secret references remain fatal startup errors, including references on disabled routes, as proposed.

- Disabled or fixture-only routes may omit unused secret references. Pure loading performs no environment lookup or provider/database action. Startup resolves every declared reference through its exact named variable and validates the effective configuration before provider I/O.
- Readiness must diagnose missing secrets without requiring successful composition. The function/CLI supplies pre-start diagnostics; do not start an alternate partial server to bypass failed startup. A running server can expose the same safe projection.
- Missing catalog, cost scope/binding/ceiling, incompatible accounting basis, or other owner prerequisite must not create business configuration. Keep unrelated operations usable and preserve owner refusal immediately before each call.
- Keep resolved secrets outside configuration serialization/digest/repr. Hash the canonical effective non-secret settings, including explicit overrides; never expose DSN credentials, resolved paths, raw parser/transport exceptions, or source payloads.

## 4. Defaults and installed caps

DECISION: approve with constraints.
Apply settings that current public constructors actually support; topic/schedule defaults do not authorize historical revision changes.

- Validate through owner contracts and reject unsupported overrides before use. Preserve the ten-post, one-page X route and other fixed source/model contracts. Do not broaden verified model support or introduce invented prices, ceilings, thresholds, or throughput guarantees.
- Cadence/retention defaults apply only to new explicit operations or form defaults. Existing task/window/occurrence scope, active topic revisions, schedule authority, and immutable retry configuration survive file edits unchanged.

## 5. Interpretation catalog binding

DECISION: approve with constraints.
Use the configured catalog as an explicit default for new applicable work and future automated interpretation, without imposing a new global restriction on existing saved briefs.

- Validate the registered catalog in the trusted workspace through public reads; missing registration is a named readiness blocker for dependent work. Do not auto-register catalogs or silently substitute another catalog.
- Do not hard-refuse a saved brief solely because its valid pinned catalog differs from the new default. Its own catalog, human constraints, interpretation selection, and original history remain authoritative. Test a default change while reopening/using an older valid brief.

## 6. Legacy CLI precedence

DECISION: approve with constraints.
Explicit flags may override corresponding file settings; parser defaults must not erase configured values.

- Preserve configuration-free behavior. Document/test file settings, explicit scalar/boolean overrides, omitted flags, and incompatible combinations. Overrides still pass the same validation and update the effective digest; never OR distinct enablement/operation/source-use authorities together.
- A configured manifest can replace its repeated flag. `run-offline-task` always disables live execution even with provider gates configured. Configuration and live CLI flags confer no recorded schedule/topic activation, assistant approval, source permission, or spending exemption.
- Keep dependencies acyclic: entry points consume the composition module; that module must not import CLI entry points or contain foreign-owner SQL. Reuse the configured owners rather than constructing an inconsistent second graph.

## 7. Bright Data credentials

DECISION: approve with constraints.
A distinct optional profile credential is the smallest concrete fix for different route references and does not change approved acquisition scope.

- Pass the named profile secret to both the direct profile collector's public credential seam and task supplementation. Keep the primary-key fallback only for legacy construction with no distinct setting; a declared missing/invalid profile secret must never fall back.
- Preserve existing constructor compatibility, secret redaction, exact parent/native-target authority, shared remaining limits/cost scope, and no-reissue behavior under ADR 0016. Test distinct keyword/profile sentinel credentials at counted fake transport boundaries and zero cross-route substitution.

## 8. Readiness interfaces and cost metadata

DECISION: approve with constraints.
A loopback GET and read-only CLI are sufficient; a narrow accounting-owned metadata reader is justified if current public reads cannot provide the prerequisite check.

- Keep scope reads workspace-scoped, bounded, source-free, and non-mutating, with all SQL in `smi_costs`. Never create an operation, run migrations, configure rates/bindings, or contact a provider just to inspect readiness.
- Distinguish disabled, simulated, installed-but-blocked, unavailable database/schema, and unverified live acceptance without a misleading global ready flag. Apply existing loopback Host/no-store protections and fixed sanitized reasons; do not serialize whole configs, owner objects, or provider receipts.

## Acceptance coverage and completion constraints

The proposed five criteria cover S02-A01 through A05 without weakening them when the decisions above are incorporated.

| ID | Required clarification or evidence |
| --- | --- |
| A01 | Include bounded TOML parsing, nested unknown keys, strict booleans/numbers, disabled-route secret semantics, effective flag overrides, and sanitized errors before provider I/O. |
| A02 | Use one file and the shipped startup/composition path for all three HTTP journeys, with nonempty published support and a saved ranked shortlist. Retain explicit interpretation selection, exact support, simulated identity, and attributable synthetic usage. Document the minimal public prerequisite setup pending S03; do not auto-seed it at startup. |
| A03 | Count zero requests and no recorded activation after load/compose/readiness, configuration changes, and an unactivated due-worker call. Also preserve admitted scope and prove the offline command cannot dispatch a configured live route. |
| A04 | Exercise missing and mismatched secret/catalog/cost prerequisites, unavailable database/schema, and sentinel redaction. Repeated readiness must leave configuration, accounting, activation, and task state unchanged. A local prerequisite pass is not live readiness. |
| A05 | Verify representative legacy and configuration-backed CLI/server paths and both Bright Data credential seams. Document exact per-route environment references, precedence, schema, diagnostics, readiness, owner changes, and the instruction/symlink pair; no business schema migration. |

Drop broader semantic simulation, live probes, automatic setup, hosted secrets, email delivery, and continuous runtime from S02. Retain their later obligations. Full real-PostgreSQL checks remain required after the coordinator releases the database; this plan review runs none.
ESCALATE: none for S02 implementation. U1 credentials/paid execution, W02 enablement acceptance, and actual human validation remain their existing separate gates; the S01 release is a coordinator dependency decision.

PLAN APPROVED WITH CONSTRAINTS

## Implementation checkpoints

- Implemented immutable typed `PilotConfig` and `RouteSettings`, bounded TOML v1 validation, owner-contract reuse, canonical effective non-secret digest and explicit validated CLI overrides.
- Implemented shared `PilotComposition` for review/ingestion/current workers/polling, with transient secret resolution outside configuration. Constructors create no business setup or recorded activation. The existing evidence owner may create its configured local payload directory.
- Shipped the bounded fixture Responses transport for the three required journeys. Semantic dispatch stays unavailable for this fixture. Runtime and email delivery remain uninstalled.
- Added read-only CLI and loopback GET readiness, public workspace-scoped accounting metadata reads, separate named profile credential wiring and guarded offline worker construction.
- Documented schema, secret references, precedence, defaults, diagnostics, architecture and affected owner contracts. Added the module instruction/symlink pair. No business tables or source/model commercial contracts changed.
- Existing compatibility run passed 153 tests; final configuration file passed all 34 tests. Exact outputs are retained under `.scratch/pilot-roadmap/implementor/S02-focused.log` and `S02-configuration.log`. Static checks and diff whitespace checks pass.
- The first complete shared check passed all 945 tests in 656.52 seconds. Final review then added an optional model-contract-version type regression and separated credentials from composition/readiness to keep dependencies acyclic. The second complete shared check passed all 946 tests in 653.17 seconds, with lint, documentation consistency and real PostgreSQL preflight passing. Both runs were sequential. Implementation commit and completion metadata follow.

## Completion

Implementation commit: `10596e662f13422db74814082631f214353daceb`.

`uv run --locked python tools/check.py` passed Ruff, documentation links/ERD coverage/instruction symlinks, real PostgreSQL preflight and all **946 tests in 653.17 seconds** on the final implementation. The earlier full run passed 945 tests before the last type regression and import cleanup. Focused integration passed 153 tests; the configuration selection passed 34 tests before that final regression was added. No skips, xfails or weakened existing tests were introduced.

Every S02-A01..A05 criterion maps to public-operation/entry-point evidence in [the implementation report](../implementor/S02-r0-report.md). All eight approved decisions are recorded above. Provider acceptance, actual human validation, S03 setup commands and S09/S29 runtime/email delivery retain their separate gates. Independent review/validation remains the coordinator's next step.

### Correction round 1

Task `task_38b1dc852709`, dispatch `ctx_9795118a24cf`, starts from scratch-only HEAD `2fc2f41` above product base `09d61d3`. The Validator accepted S02-R1-F1 and partially accepted S02-R1-F2 with the binding modification to preserve argparse abbreviations.

- Reproduce bounded parser recursion through the loader and both shipped entry points, then catch only `RecursionError` at the TOML parse boundary.
- Reproduce ignored abbreviated scalar/gate/limit/connection overrides through the real parsers. Record explicit parsed destinations, including false values, and remove raw spelling scans while retaining legacy defaults and independent authority.
- Run regression tests before the fix, then the focused configuration file and complete shared check sequentially against PostgreSQL. Commit only correction files and evidence with explicit paths. Independent review remains with the coordinator.


Correction round 1 completion: S02-R1-F1 and the Validator-modified S02-R1-F2 are addressed by regression commit `222baa3ed61bcbf1814ab55d09e70c0d8a9866ff` and correction commit `380e50e1ed8f1e8d83c2ddd5d3fe2a26615f0114`. Parser recursion is sanitized at the existing bounded parse boundary. Explicitness now follows canonical parsed destinations, preserving full/abbreviated flags, explicit false values, global/subcommand overrides, independent gates and legacy defaults.

Before implementation the targeted selection reproduced **11 failures / 3 passes**. The unchanged correction selection then passed **14 tests**, the complete configuration file passed **49 tests**, and `uv run --locked python tools/check.py` passed lint, documentation/ERD/instruction symlinks, real PostgreSQL preflight and **960 tests in 664.16 seconds**. Suites ran sequentially; no existing assertions were weakened or tests skipped/xfail-marked. The [round-1 fix report](../implementor/S02-r1-fix-report.md) records each finding, proof outputs, file statistics and commit identities. Independent review/validation remains the coordinator's next step.


### Correction round 2

Task `task_b9521c4590c7`, dispatch `ctx_65625dfe6f79`, starts at scratch-only HEAD `2df4e64` above product base `ec98105`. The Validator accepted S02-R2-F1 through F4. Reproduce each before editing, then normalize parser integer errors in a narrow handler, separate path/label validation, preserve consumer-specific partial-limit defaults, and defer rooted storage to actual ingestion/worker use. Keep round-1 recursion and parsed-option behavior intact. Run focused configuration tests before one full shared check; no generated roadmap or domain persistence rewrite is in scope.


Correction round 2 completion: S02-R2-F1, F2, F3 and F4 are addressed by regression commit `84d300eb4802a97245078db0be7d2287d09ef41e` and correction commit `6412bc5f9b7b5dbae0756594074a5efab34a1e12`. Parser decoding errors are normalized without swallowing byte-size/owner diagnostics; path fields preserve filesystem-length compatibility; partial bounds preserve each consumer's defaults; and unrelated server/CLI/readiness paths no longer materialize payload storage. Actual ingestion and workers retain configured roots, full general limits and immutable admitted scopes. Round-1 recursion sanitization and parsed-destination override detection remain covered.

The initial selected regressions reproduced **22 failures / 16 passes**. The four initial corrections passed **38 selected tests**. A persisted-run check then exposed the dropped CLI page limit; passing the validated general limits object fixed that same F3 handoff. Final focused configuration verification passed **87 tests in 9.58 seconds**. One sequential `uv run --locked python tools/check.py` passed lint, documentation/ERD/instruction checks, real PostgreSQL preflight and **998 tests in 668.45 seconds**. No tests were weakened, skipped or xfail-marked. The [round-2 fix report](../implementor/S02-r2-fix-report.md) maps each accepted finding to code, commands and proof output. The coordinator's final review/validation remains next.
