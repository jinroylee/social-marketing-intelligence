# S04. Bilingual client foundation, shell and verification

Status: resolved
Assignee: Implementor, Agent 1
Baseline: `5daaa14`
Observed starting HEAD: `8919566`, a scratch-only dispatch record
Branch: `integration/pilot-roadmap`
Task: `task_26c670488daf`
Dispatch: `ctx_b1522531ff14`

## Contract and blockers

- [Assigned spec](../../../implementation-roadmap/specs/04-client-foundation.md), [shared adapter contract](../../../implementation-roadmap/architecture-target.md#shared-contract), [requirement trace](../../../implementation-roadmap/traceability.md), [accepted requirements](../../../docs/functional-requirements.md) and [interface/acceptance contract](../../../docs/implementation-spec.md).
- [S01 execution issue](01-stable-verification-clock.md) is resolved. Its final recorded shared check passed all 911 tests with real PostgreSQL and no skips/xfails/deselection. S02 and S03 are completed; the coordinator records S03 final review/validation completion at `5daaa14`. The later dispatch commit changes no product file, confirmed with `git diff --exit-code 5daaa14 HEAD -- src tests docs tools .github`.
- Local Node prerequisite was observed directly with `/opt/homebrew/bin/node --version`, which returned `v25.2.1`. No S04 test or business operation has run during Phase 1.
- [Approved r2 review record](../../product-design-2026-11/ui-review-status.md#actual-r2-approval) governs the frozen [r2 design](../../product-design-2026-11/task3/r2/design-spec.md). Its historical pending wording is not the current approval state. The prototype and its VM checks are design/source evidence, not production code or browser proof.
- [Current review contract](../../../docs/local-review.md), [architecture](../../../docs/architecture.md), [development checks](../../../docs/development.md), [glossary](../../../GLOSSARY.md), [ADR 0001](../../../docs/adr/0001-canonical-evidence-ownership.md) and [ADR 0002](../../../docs/adr/0002-pinned-support-current-policy.md) constrain ownership and retained copies.

Phase 1 changes only this issue. Application code, tests, docs, configuration and CI remain unchanged until the blocking plan reply is recorded here. Browser automation is declined under U5. External providers remain simulated.

## Planning workflow

- [x] Ground. Trace current client, HTTP, owner reads, approved design and downstream contracts.
- [x] Sketch. Compare both architecture candidates and screen them for duplicated ownership, generic dispatch and hand-synced contracts.
- [x] Agree. Coordinator reply `msg_a6f660e3a260` to ask `msg_d2d7fed7cdbb` released Phase 2 with constraints.
- [x] Implement. The approved units, focused checks and full shared run are complete; implementation commit is `cb14b8b8295e7380d321cf58cadebced0bea4286`.
- [ ] Scrap. Conditional only if implementation disproves the approved shape; re-ground rather than adding an unsupported workaround.

## Gap analysis

1. `views.page` is a shared server-rendered English wrapper with horizontal navigation. `review.js` is a classic deferred script that enhances brief/confirmation forms. It has no module/API/i18n/freshness foundation. Preserve its stable criterion IDs and controls while adding the common shell.
2. The installed CSS uses green/light colours rather than approved Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39` and White `#FFFFFF`. Approved layout A is persistent left navigation, centre workspace, right evidence-inspector region and header language/workspace/inbox context. No fixture data or prototype review switcher belongs in production.
3. `ReviewHandler` enforces exact loopback Host, same-origin POST and bounded URL-encoded forms. JSON POST currently receives 415. Its 1 MiB framing/10-second limits, no-store, escaping, fixed-asset allowlist, source URL rules and no request logging must survive. CSP currently lacks `connect-src`; same-origin API requests require an explicit `connect-src 'self'` addition, not a broad relaxation.
4. `ReviewApp` constructs trusted human/automation identities, operator grants and process CSRF. There is no RequestContext/correlation-ID abstraction or versioned JSON dispatcher. Existing HTML error recovery is feature-specific and should not produce API error bodies.
5. The roadmap defines semantic envelope/error fields and six retry kinds, but not a final wire schema, concrete routing extension convention, body limits or minimal S04 endpoints. No new business receipt/table is authorized.
6. No catalog, completeness check, Node test directory or Node shared-check/CI setup is installed. Node must run before the static-only return and fail the shared check on missing Node, missing catalog keys or broken client tests.
7. Existing public readers do not expose complete browser lease metadata. Ingestion support drops policy identity/expiry; recent observations expose retention deadlines but omit policy expiry. Source capture age is not display validity, and advisory locks are not serializable owner frontiers. S04 cannot honestly stamp governed source data with invented expiry/frontier values.
8. Future screens own their reducers and substantive adapters. S15 owns the composer, S18 the graph library/camera/branch reducer, S21 the series reducer. Each UI spec retires only the legacy routes it replaces after parity; S04 should not rewrite every English feature body.

## Current architecture grounding

The current review application is a server-rendered Python application with small JavaScript form enhancements. `ReviewApp` constructs the trusted human, preparation automation, public owners and process-scoped CSRF. Client state grants no authority. Historical membership and current usability are separate; source capture age is also separate from browser display validity.

`ReviewHandler` checks the exact loopback Host and matching write Origin, then parses bounded forms. `ReviewApp.handle` calls public owners; views escape HTML; `_send` applies no-store, restrictive CSP, nosniff and referrer protections. A versioned API dispatcher can sit beside forms, reuse `Response` and `_send`, and own explicit JSON parsing/projection. API errors should bypass form-specific HTML recovery. Correlation IDs are server-derived and distinct from command request IDs.

The common wrapper and fixed asset registration are the integration points for the shell and bundled ES modules. Locale updates marked text/attributes without rebuilding editable controls or source panels. Node verification belongs before the shared check's static-only return. Missing expiry/frontier metadata means substantive future source adapters must extend their public owners before issuing leases; no foreign-owner SQL or opaque-frontier string ordering is acceptable.

## Alternatives and synthesis

Two read-only explorers grounded server/security/owner reads and client/design/downstream contracts. A separate explainer reconciled them. Both architecture sketches compared the progressive common shell against an isolated `/workspace` app, explicit route entries against generic dispatch, module catalogs against JSON/bootstrap catalogs, and generation guards against timestamp-only freshness.

Recommendation is the common DOM-preserving shell. It keeps one navigation/layout boundary and existing forms; the isolated app creates a second empty workspace and migration path. Borrow explicit future screen-module ownership from the isolated option without shipping its consumers now. Both sketches recommend directly importable module catalogs and generation-guarded freshness. Keep a finite trusted route table, never reflection into owner methods. Their default model families are unavailable in this harness, so both candidates used the inherited model; a cross-family judge was unavailable. This is design exploration, not independent product approval.

## Wayfinder decisions to chart

| Decision | Options considered | Recommendation | Later dependencies |
| --- | --- | --- | --- |
| D1. Modules, routing and state | Enhance common server shell in place; isolated `/workspace` SPA/hash router with a global snapshot store | Bundled `.mjs` modules under `static/client/`; server URLs stay authoritative; one navigation registry with stable destination IDs; translate marked chrome in place. Consumer state holds IDs/original human inputs, with no retained source-value cache. No consumer reducers or business screens yet | S10 workspace/inspector extends shell; S12 campaign drafts/IDs; S15 composer; S18 graph selection/camera; S20 monitoring workspace; S21 selected windows; S26 costs; S29 inbox |
| D2. Versioned adapter/envelope | Explicit trusted method/path entries and typed parsers; a generic owner/command dispatcher; new web framework | Small `smi_review.api` boundary beside forms. Finite route entries, route-specific parsing, trusted RequestContext, bounded JSON, common source-free errors/envelopes, no reflection/new receipt store. Initially source-free shell/bootstrap and readiness reads. Commands added by their owning specs | Every named consumer uses the same context, CSRF, errors and allowed-actions contract; S12/S15/S20/S26/S29 add explicit command routes; S10/S18/S21 add governed reads |
| D3. i18n catalog/check | EN/KO ES-module objects; JSON catalog files delivered by bootstrap; scattered inline dictionaries | Importable EN/KO catalog objects, one key namespace per screen, literal interpolation placeholders, identical key and placeholder sets, nonempty values, explicit used-key validation. Runtime unknown keys/errors show a fixed translated unavailable message, never raw keys or server text | S10/S12/S15/S18/S20/S21/S26/S29 add their own keys; Node completeness remains shared; locale never changes semantic values, source text or authority |
| D4. Freshness bounds/fail-closed UX | Request-generation guarded controller plus owner metadata; timestamp-only replacement; independent polling per screen | One controller per semantic view identity, opaque owner frontier, checked time/deadline, local generation ordering and immediate withhold callback. Revalidate on focus/navigation/explicit read and bounded timer; clear on invalidation/expiry and ignore superseded completions. S04 source-free routes do not pretend to have source leases | S10 first governed inspector establishes required owner metadata; S12/S15/S18/S20/S21 inherit exact-support expiry; S26/S29 mark genuinely source-free versus governed parts explicitly |

### Proposed consumer sketch

```text
api = createApi({fetch, csrf, uuid})
api.read(path) -> validated read/error envelope
api.command(path, {requestId, target, expectedHead, payload}) -> command/error envelope
locale = createI18n(catalogs, initialLocale); locale.t(key, params); locale.set('ko')
view = createFreshness({clock, timers, maxAgeMs, intervalMs}).open({key, read, show, withhold})
view.refresh('navigation'); view.invalidate(); view.close()
```

The API client hides envelope validation, CSRF, request-identity creation and retry classification. It never automatically retries commands. The freshness controller retains IDs, generations and metadata, not evidence values; rendering callbacks clear dependent DOM. The server parses explicit request DTOs, derives context from configured actors/capabilities and delegates only through public owners.

Proposed wire fields are `api_version=1`, `kind`, server `correlation_id`, optional command `request_id`, `data`, optional projected owner `receipt`, `allowed_actions`, `checked_at`, opaque `frontier`, `display_valid_until` and fixed `error`. An explicit source-free/governed/withheld discriminator prevents a null deadline from granting indefinite source display. Error fields follow the shared contract: `code`, safe `record_id`, `phase`, `retry_kind`, safe expected/current heads and `next_action`. This is a proposed interface for Answerer approval, not installed behavior.

## Testable acceptance criteria

1. **S04-A01.** The shared check invokes real Node `node --test` module/state tests, including under `--static`, and fails with actionable output if Node/client tests/catalog validation fail. A controlled deliberately broken client test makes the actual shared static command exit nonzero; restoring it makes checks pass. Document/install Node in development and CI with no build, npm dependency or CDN. Complete the normal full shared PostgreSQL check sequentially after focused Node/HTTP verification.
2. **S04-A02.** With injected wall/monotonic time and timers, governed content is withheld at its exact valid-until deadline without a successful governed revalidation. Invalid/missing/expired metadata cannot authorize display. Known invalidation immediately clears dependent values. Earlier requests/navigation generations, out-of-order completions and a late response after a newer tombstone cannot restore them. Failure preserves selected IDs/original human drafts, not source snapshots. Exercise focus/navigation/explicit-read/timer triggers and disposal with bounded scheduling. No zero-lag disconnected-browser claim.
3. **S04-A03.** Completeness validation rejects a missing KO key, mismatched placeholders and unknown used keys. EN/KO updates navigation/actions/accessibility/status/error labels without changing entered original prose, semantic select values, record IDs or source language. Node tests use real modules; a real loopback HTTP scenario obtains the shipped shell/bootstrap/assets and verifies locale/state integration plus Host/Origin/no-store/CSP/CSRF/forged actor/workspace failures. Tests use real PostgreSQL where owners are involved and no external providers. Existing form enhancements remain passing. Actual layout/browser interaction is explicitly deferred to human S25/S35 checks under U5.
4. **S04-A04.** The actual client parses the approved read/command/error envelopes, rejects malformed/wrong-version/HTML/oversized/foreign-origin responses and requests, generates a fresh ID for a deliberate new command and retains it only for the exact logical retry. The six documented retry kinds stay distinct; unknown/lost external responses never trigger automatic reissue. Both server and client convert untrusted error text to fixed translated codes. Verify unknown keys/authority fields before dispatch and unchanged loopback/form/escaping/source-URL protections.

## Plan gate request

Please review all four acceptance criteria above, charted D1-D4 and the following numbered choices. Recommendations are proposals until the reply is recorded.

1. **D1 shell scope and migration.** Approve the common DOM-preserving server wrapper with `.mjs` foundation modules, stable navigation IDs and existing server URLs, rather than a separate SPA? Translate shell chrome now; keep legacy feature bodies and form enhancements until their owning UI specs replace them. Use approved layout A and the exact four base colours, system CJK fonts, text states and 3px focus. Do not populate fixture campaigns or implement the S10 inspector now; provide its region/extension point with truthful empty context. Is that the intended S04 boundary?
2. **D1 locale/navigation state.** Approve in-memory locale switching that patches marked text/attributes and preserves live controls and IDs, with no local/session storage or source-value snapshots? S10 can add optional preference persistence. Should S04 also preserve locale across full server navigation using a presentation-only URL parameter, or is in-page preservation sufficient at this stage? Recommendation is in-page preservation plus an explicit initial-locale input, deferring persistent preference behavior to S10.
3. **D2 adapter and minimal routes.** Approve finite trusted method/path route entries, explicit DTO parsers and server-derived context beside legacy forms? Ship only `GET /api/v1/bootstrap` (source-free navigation/configured capabilities/CSRF) and, if displayed by the shell, `GET /api/v1/readiness`. Exercise successful command plumbing via a test-composed explicit handler and reject uninstalled commands in production. No fake business command, locale-save receipt or premature S12/S26 mutation is recommended. Does S04 require any successful shipped command beyond that framework proof? If yes, identify its existing owner operation and product outcome.
4. **D2 envelope, security and limits.** Approve the proposed version-1 wire fields and explicit source-free/governed/withheld distinction above, with no universal receipt cache or stronger owner retry semantics? Use `X-CSRF-Token` for API commands; preserve form CSRF unchanged. Reject duplicate/unknown/reserved authority fields, derive correlation ID on the server and never accept actor/workspace/capability/source/model/approval authority. Keep 1 MiB transport bounds and 10-second reads, additionally bound JSON nesting and client response bytes. Unknown/raw errors become a fixed code, and all six retry kinds remain distinct. Add only `connect-src 'self'` to CSP. Are any field names, limits or error semantics different from this recommendation?
5. **D3 catalog shape and check.** Approve bundled importable EN/KO catalogs, strict key/placeholder parity, a shared used-key check and fixed translated unknown-error fallback? Values render through text/attributes, never translated HTML; original source text is never a catalog value. JSON/bootstrap catalogs were considered but add boot payload/failure coupling. Server-rendered English fallback chrome remains usable before module initialization, while installed module catalogs own switched labels. Later UI specs add only their screen keys. Is this catalog/fallback scope acceptable?
6. **D4 numeric bounds.** Approve default maximum display age 30 seconds and revalidation interval 15 seconds, configured through the existing `[review]` file section with explicit names, validation of 1..300 seconds and interval no greater than maximum age? Deadline is always the earliest of max age and every known dependency expiry; the timer also fires at an earlier actual deadline. Invalid clock/deadline metadata fails closed. If these are product-policy values rather than defaults we may select, provide the intended defaults and bounds.
7. **D4 missing owner metadata and race ordering.** Approve source-free-only installed S04 endpoints and the fully tested governed lease contract, with public expiry/frontier ports added by the first source-bearing consumer (S10 and paired owner work) before it can emit governed content? No foreign-owner SQL, fabricated policy revision or invented lease is recommended. Record this as a conditional integration obligation mirrored when the consumer lands. For races, use local request/navigation/invalidation generations; opaque owner frontiers are not lexically ordered. A later successful governed read can restore currently permitted content, but an older completion never defeats a newer tombstone. Is this the intended responsibility split?
8. **Proof and dependent contracts.** Approve the refined Node plus real loopback HTTP proof for A03 under U5, without a DOM/browser automation or visual-acceptance claim? The Node state/module integration preserves drafts/IDs using real responses from the loopback server; HTTP separately proves actual security/serialization. Human browser checklists remain for S25/S35. I will document D1-D4 and explicit source-metadata obligations for S10, S12, S15, S18, S20, S21, S26 and S29, while leaving their reducers/screens and unlanded integrations out of S04.

**Approach.** After approval, implement the immutable module/catalog/envelope/freshness shapes first, the bounded same-origin JSON boundary and fixed assets next, then integrate approved shell/navigation/theme without rebuilding existing feature DOM. Add substantial-module AGENTS/CLAUDE pairs as required. Keep business decisions and all persistence with existing owners; no business tables or implicit setup. Prove Node module/catalog/race behavior, actual loopback security and client integration, and the shared check's negative Node-test propagation; then run focused database tests and the full shared check sequentially to completion. Update development/CI, local-review and architecture contracts together, commit only explicit owned paths, and write the S04 report with separate private design notes. No browser automation, external providers, consumer reducer, daemon or new business receipt model is planned.

## Plan gate status

Phase 2 released by `msg_a6f660e3a260`. Rechecked HEAD `19d4d63`, a scratch-only routing record; the product still matches baseline `5daaa14`. The complete approved decisions are recorded below before application changes.


## Approved plan-gate decisions

# S04 plan-gate and inherited client contracts

Reviewed the [questions](S04-plan-gate-question.md), [S04 spec](../../../implementation-roadmap/specs/04-client-foundation.md), accepted requirements/interface contract, [shared contract](../../../implementation-roadmap/architecture-target.md#shared-contract), five cited traceability IDs, source boundaries, and [approved r2 design](../../product-design-2026-11/task3/r2/design-spec.md).
The [actual approval record](../../product-design-2026-11/ui-review-status.md#actual-r2-approval) supersedes historical pending wording. S01–S03 decisions remain binding. This is plan approval, not a rendered-browser or product-quality pass.
The D1–D4 contracts below are the defaults inherited by S10/S12/S15/S18/S20/S21/S26/S29. Record their durable interface details in owning docs/instructions during implementation; later gates can cite these numbered decisions.

## 1. D1 shell and migration boundary

DECISION: approve with constraints.
Extend the common server wrapper with bundled `static/client/*.mjs`, authoritative server URLs, and one navigation registry with stable destination IDs.
This delivers a usable shared shell without creating a second empty application or prematurely implementing consumer screens.

- Follow layout A: persistent left destinations, central work area, right inspector region, and workspace/language/inbox header. Supply truthful empty inspector context, never fixture campaigns, fabricated counts, or the prototype variant switcher.
- Use Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39`, White `#FFFFFF`, the approved system CJK stack/type hierarchy, text-labelled states, 3px focus, and reduced-motion behavior. Do not introduce a new base palette or downloaded fonts.
- Preserve existing form DOM, control identity, criterion IDs, escaping, and enhancements. Translate marked shell chrome now; feature bodies migrate with their owners after parity checks. Do not claim the entire legacy application is already bilingual or lease-managed.
- Keep only source-free selection/context IDs, generations, presentation state, and original human drafts in client state. Source-dependent values, labels, tooltips, and explanations remain governed rendered copies, with no browser storage or snapshot cache.

## 2. D1 locale and navigation state

DECISION: approve with constraints.
In-page preservation plus explicit initial locale is sufficient for S04's foundation; full server-navigation preference handling belongs to S10.
The approved pilot's state-preservation obligations remain required as the corresponding consumers land.

- Accept only `en` and `ko`, defaulting to English when no locale is supplied. Switching patches marked text/attributes without rebuilding controls or changing original prose, semantic values, record IDs, selection, or request identity.
- Update language/accessibility metadata appropriately while preserving correctly identified original source and untranslated legacy language. S04 adds no locale-save command, cookie, local/session storage, or business revision.
- Record the S10 follow-up for cross-navigation locale continuity and each consumer's draft/selection continuity. Preference storage is optional; the completed bilingual workflows cannot discard work or reset semantic selections on a language change.

## 3. D2 adapter and minimum shipped routes

DECISION: approve with constraints.
Use finite trusted method/path registrations with explicit DTO parsers in `smi_review.api`, beside existing forms, delegating through public owners.
No successful production command is required in S04 beyond successful command-framework proof in a test-composed handler.

- Ship `GET /api/v1/bootstrap` for source-free navigation, presentation settings, configured capabilities, and CSRF. Ship `GET /api/v1/readiness` only if the shell consumes it; reuse the existing safe readiness projection.
- Exercise a successful explicit command handler through the same client, parser, context, and loopback HTTP path in tests. Keep that handler out of production; uninstalled production commands fail with no owner effect.
- Add no fake business action, generic owner/method dispatcher, premature S12/S26 command, framework migration, persistence, implicit setup, or receipt store. Bootstrap capability hints confer no authority or live-readiness claim.

## 4. D2 wire, security, errors, and retry contract

DECISION: approve with constraints.
Adopt the proposed version-1 fields with the following explicit shared names and semantics.
Domain identity, support, concurrency, and idempotency rules remain with their owners.

- Responses have `api_version: 1`, `kind: read|command|error`, server-generated `correlation_id`, typed `data`, `allowed_actions`, `checked_at`, `frontier`, `display_valid_until`, and `content_state: source_free|governed|withheld`. Only command-related responses carry a validated `request_id`; `receipt` is an optional projection of an actual owner result, and `error` is present for errors.
- `checked_at` and non-null deadlines are timezone-aware UTC instants. A governed response requires a valid deadline and an owner-keyed opaque frontier object. Source-free responses use null frontier/deadline; withheld responses contain only currently permitted metadata. A mixed response is governed unless independently partitioned into explicitly governed/source-free sections.
- Command DTOs use `request_id`, exact `target`, `expected_head`, and typed `payload` where the route requires them. Client API camelCase names may map to these wire names. Reject unknown/duplicate fields; derive actor/workspace/capabilities/correlation on the server. Submitted IDs can reference existing records, but cannot assert task origin, source/model authority, approval grants, or cost attestation.
- Errors carry fixed `code`, safe `record_id`/`phase`, `retry_kind`, safe `expected_head`/`current_head`, and fixed `next_action` where applicable. Keep exactly the existing retry kinds: `same-read`, `exact-local-resume`, `new-human-request`, `operator-reconciliation`, `configuration-required`, `unknown-external-response`. Unknown error codes use a fixed translated fallback; never render raw messages or exception text.
- New deliberate commands get a new request ID. An exact logical retry retains method/path, target, heads, payload, and ID; changed inputs require a new operation or yield the owner's conflict. Never automatically retry commands or translate unknown external outcomes into paid reissue. Correlation IDs are diagnostic, not idempotency identities.
- Retain exact loopback Host/Origin checks, existing form CSRF, no-store, escaping, source-link rules, and fixed asset allowlisting. API writes require `X-CSRF-Token` and valid JSON; use same-origin requests, refuse redirects/foreign origins, and add only `connect-src 'self'` to CSP.
- Keep the 1 MiB transport ceilings and 10-second read bounds; use a finite JSON nesting cap of 32, plus per-route DTO limits and bounded client response consumption. Limits reject before dispatch; malformed/HTML/wrong-version/oversized responses become fixed errors, never markup.

## 5. D3 catalogs and completeness

DECISION: approve with constraints.
Use bundled importable EN/KO catalog objects with one screen namespace, literal placeholders, and no translated HTML.
English server fallback chrome may remain usable before initialization without claiming Korean initialization succeeded.

- Validate identical key and placeholder sets, nonempty values, and every declared/actually referenced UI key, including text, accessibility, status, and error labels. Dynamic keys require a finite declared set; a hand-maintained subset cannot hide missing references.
- Render translations through text or safe attributes. Source captions, human drafts, semantic values, and protocol identities are never translated catalog content. Missing keys fail checks; runtime failures display a fixed translated unavailable message instead of raw keys/server text.
- Later consumers add their namespace and use the same catalog/check/switch. No per-screen translation mechanism, bootstrap catalog duplication, automatic source translation, Japanese UI, or language-quality pass is introduced.

## 6. D4 operating defaults and numeric bounds

DECISION: approve with constraints.
30 seconds maximum display age and 15 seconds revalidation interval are configurable engineering defaults, not accepted product freshness thresholds or source-retention policy.
The binding requirement is bounded revalidation and fail-closed display in the shared architecture contract; no cited requirement fixes these numbers.

- Use `[review].display_max_age_seconds = 30` and `[review].revalidation_interval_seconds = 15`. Require strict integers in `1..300`, with interval no greater than maximum age; include effective settings in validated configuration/digest and safe bootstrap.
- Server deadline is at most `checked_at + maximum age` and every known dependency expiry. Consumers may shorten it, never override source policy. Capture-age freshness, publication time, and browser display validity remain separate concepts.
- Client scheduling also fires at an earlier actual deadline. Account conservatively for request elapsed time using monotonic time; delayed responses or backward wall-clock changes must not extend validity. Invalid/inconsistent metadata fails closed. Refresh failure or locale changes never restart an expired allowance.

## 7. D4 ownership, metadata, races, and withholding

DECISION: approve with constraints.
S04 may ship source-free endpoints and the tested governed controller while owner metadata ports are implemented with the first substantive consumer.
Those later integrations must satisfy the public dependency contract before emitting governed values; this is conditional work, not permission to invent leases.

- S10 must add/mirror the required owner expiry/frontier/read ports before its first source-bearing inspector response. Every later consumer documents the same obligation; the second side to land must enable unconditional integration checks. No foreign-owner SQL, fabricated revision, or capture-time proxy is acceptable.
- Use one shared controller per semantic view key, retaining only IDs/generations/metadata. Revalidate on focus, navigation, explicit read, and bounded timer; bound pending work, dispose listeners/timers, and ignore completions after close or key change.
- Known invalidation or expiry immediately clears all dependent rendered values and invalidates older request generations. Opaque owner frontiers are never lexically ordered or treated as a global atomic snapshot. Earlier completions cannot defeat a newer tombstone, including while another read is pending.
- A new successful governed read may display currently permitted support. It cannot reconstruct permanently purged history or silently substitute a newer publication into an old result. Failure preserves source-free selection and original human input while showing translated unavailable/recovery state.
- Keep genuinely source-free status usable independently. No valid governed deadline means no governed display; null does not grant indefinite use. Owner-side policy checks remain mandatory on reads/commands, and no zero-lag disconnected-browser withdrawal guarantee is claimed.

## 8. Technical proof and inherited obligations

DECISION: approve with constraints.
Real Node modules/state tests plus actual loopback HTTP satisfy S04's technical proof under U5 when they exercise the integrated path.
They do not establish rendered layout, pointer/focus behavior, responsive CJK quality, or human acceptance.

- Feed real shipped bootstrap responses/assets into the actual client/locale integration; verify unchanged control IDs, draft values, semantic values, and request identity across EN/KO. Contract-level element stubs are acceptable; static markup assertions or disconnected catalog tests alone are not the switch proof.
- Use real HTTP for Host/Origin/CSRF, serialization, no-store/CSP, unknown-field and forged-authority failures, including the explicit test command handler. Browser security enforcement remains a separate human check, not a claim inferred from headers.
- Document D1–D4 in owner docs/instructions and give S10/S12/S15/S18/S20/S21/S26/S29 explicit integration/metadata obligations. Their reducers/screens remain outside S04. Supply S25/S35 manual checklists without performing browser automation or reopening existing design approval.

## Acceptance coverage and scope

The four proposed criteria cover S04-A01 through A04 without weakening them, with these required refinements.

| ID | Required implementation evidence |
| --- | --- |
| A01 | Run actual `node --test` and catalog checks before the shared command's static return. Missing Node or a deliberately broken module test must make that command fail; restoration passes. Document/install the tested Node baseline in development/CI, with no runtime network/build step; retain the full sequential PostgreSQL check. |
| A02 | Test deadline boundaries, delayed/backward clocks, invalid metadata, invalidation, response reordering, navigation/disposal, and all refresh triggers through the real controller. Prove dependent clearing and safe state preservation, not only generation counters. |
| A03 | Prove missing KO/placeholder/used-key failures and the integrated HTTP-fed locale switch. Preserve existing forms and approved four-colour shell. Separate these technical results from the still-required S25/S35 rendered, accessibility, narrow-CJK, and language reviews. |
| A04 | Test approved field/discriminator validation, strict same-origin bounded transport, exact/new command IDs, all six retry kinds, fixed translated errors, and zero dispatch on malformed/forged commands. Production uninstalled commands remain unavailable; no artificial mutation is required. |

Drop SPA/global snapshots, consumer reducers, fake data, new business commands/tables, automatic setup, provider execution, and receipt infrastructure. Preserve the complete pilot requirements for their owning specs.
ESCALATE: none. The numeric defaults and framework choices are within S04; U5 still declines browser automation, and actual human/live acceptance remains separately gated.

PLAN APPROVED WITH CONSTRAINTS


## Completion

Implementation commit `cb14b8b8295e7380d321cf58cadebced0bea4286` delivers the approved progressive EN/KO shell, shared Node modules/catalog discovery, strict versioned adapter boundary, engineering freshness configuration/controller, shared-check/CI integration and durable D1–D4 consumer obligations. Production installs only source-free bootstrap; no business command/table or invented source metadata is added. Existing form behavior remains covered. The [round-0 report](../implementor/S04-r0-report.md) maps every S04-A01 through A04 criterion to actual evidence.

`node --test tests/client/*.test.mjs` passed 49 tests. The focused real-PostgreSQL/HTTP/configuration selection passed 165 Python tests. The reusable `S04-check-negative-proof.py` proved a broken actual client test and missing Node each fail the actual shared static command, then restoration passes. `uv run --locked python tools/check.py` ran once to completion with exit 0, all 49 Node tests and 1078 Python tests passed in 743.57 seconds, plus lint/docs/ERD/symlink/catalog checks and PostgreSQL preflight. No tests were weakened/skipped and no browser automation or provider execution was used. A system-Python invocation mistake in an early proof driver is recorded separately from valid outcomes.

S10 must add complete public expiry/frontier ports before governed inspector responses and preserve cross-navigation locale/draft continuity; every named later consumer inherits those contracts. Human S25/S35 rendering, accessibility, CJK and EN/KO quality checks remain separate. The supplied manual checklist is not an acceptance receipt. S04 software implementation is ready for independent review.
