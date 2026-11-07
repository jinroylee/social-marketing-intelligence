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
