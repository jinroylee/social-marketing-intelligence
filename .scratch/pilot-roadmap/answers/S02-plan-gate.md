# S02 plan-gate decisions

Reviewed the [questions](S02-plan-gate-question.md), [S02 spec](../../../implementation-roadmap/specs/02-pilot-configuration.md), briefing, relevant owner interfaces/docs, and ADRs 0008/0009/0015/0016/0017/0023.
Plan approval is separate from dependency release. The coordinator tracker currently records S01 under review; this decision does not release that hold. Start Phase 2 only after the coordinator records S01 PASS and releases implementation. Run no database-backed checks while another review owns the shared database.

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
