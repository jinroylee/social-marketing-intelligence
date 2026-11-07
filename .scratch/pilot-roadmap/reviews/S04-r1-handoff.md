# S04 review handoff — round 1

Prepared by the orchestrator. It contains only what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/04-client-foundation.md`](../../../implementation-roadmap/specs/04-client-foundation.md).
- Branch `integration/pilot-roadmap`, commit range `31c62dc..957a082`.
  - `cb14b8b` is the implementation commit. `957a082` is an evidence-record commit that touches `.scratch/` only.
  - The product state at `31c62dc` equals completed S03 (`5be40db`); commits between them touch `.scratch/` only.
- Review the product diff with `git diff 31c62dc..957a082 -- . ':!.scratch'`. Paths under `.scratch/` are tracking artifacts and out of scope, except the evidence copies listed below.

## Acceptance criteria

These are the spec's S04-A01..A04, refined before implementation. A refinement may only make a criterion stricter.

1. **S04-A01:** the shared check runs real `node --test` module and state tests, plus catalog validation, before its static result, including under `--static`.
   - A deliberately broken client test makes the actual shared command exit nonzero, and restoring it makes the command pass.
   - A missing Node executable fails the command with an actionable, named prerequisite.
   - Node is documented and installed in development and CI, with no build step, npm dependency or CDN.
   - The full sequential PostgreSQL shared check still passes.
2. **S04-A02:** with injected wall and monotonic time and timers, governed content is withheld at its exact `display_valid_until` deadline unless a governed revalidation succeeds.
   - Invalid, missing or expired metadata cannot authorize display.
   - Known invalidation immediately clears dependent rendered values.
   - Earlier request or navigation generations, out-of-order completions, and a late response arriving after a newer tombstone cannot restore withdrawn values.
   - Delayed responses and backward wall-clock changes cannot extend validity.
   - Failure preserves selected IDs and original human drafts, never source snapshots.
   - Focus, navigation, explicit-read and timer triggers are exercised, along with disposal and bounded scheduling.
   - There is no claim of zero-lag withdrawal in a disconnected browser.
3. **S04-A03:** completeness validation rejects a missing KO key, mismatched placeholders, and unknown used keys, including undeclared dynamic keys.
   - Switching EN/KO updates navigation, action, accessibility, status and error labels without changing:
     - entered original prose;
     - semantic select values;
     - record IDs;
     - source language;
     - request identity.
   - The switch proof feeds real shipped bootstrap responses and module bytes, obtained over loopback HTTP, into the actual client modules. Static markup assertions or disconnected catalog tests alone are not sufficient.
   - Real loopback HTTP rejects foreign Host or Origin, missing CSRF, and forged actor or workspace fields.
   - Existing form enhancements keep passing.
   - Actual rendered layout and browser interaction are explicitly deferred to human checks in S25 and S35.
4. **S04-A04:** the client parses the approved read, command and error envelopes.
   - It rejects malformed, wrong-version, HTML, oversized and foreign-origin responses, and refuses redirects.
   - A deliberate new command gets a fresh request ID. Only an exact logical retry reuses it.
   - The six documented retry kinds stay distinct. An unknown or lost external response never triggers automatic reissue, and commands are never retried automatically.
   - Server and client both turn untrusted error text into fixed translated codes. Raw server text is never rendered.
   - Malformed or forged commands cause zero dispatch.
   - Uninstalled production commands stay unavailable.

## Product-owner constraints in force

These were decided before implementation and are binding refinements.

**D1. Shell and migration boundary**
- Extend the common server wrapper with bundled `static/client/*.mjs` modules. Server URLs stay authoritative, and one navigation registry provides stable destination IDs. There is no separate SPA and no global snapshot store.
- The shell follows layout A: persistent left destinations, a central work area, a right inspector region, and a header with workspace, language and inbox.
  - The inspector shows truthful empty context.
  - There are no fixture campaigns, fabricated counts or prototype variant switcher.
- The palette is exactly Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39` and White `#FFFFFF`. Fonts are the approved system CJK stack and type hierarchy, with no downloaded fonts. States are labelled in text, focus outlines are 3px, and reduced-motion behaviour is supported.
- Existing form DOM, control identity, criterion IDs, escaping and enhancements are preserved. Marked shell chrome is translated now. Feature bodies migrate with their owning specs, and the whole legacy application must not be claimed bilingual or lease-managed.
- Client state holds only source-free selection and context IDs, generations, presentation state and original human drafts. There is no browser storage and no source-value snapshot cache.

**D1. Locale state**
- Only `en` and `ko` are accepted, and English is the default. The switch patches marked text and attributes without rebuilding controls.
- Language and accessibility metadata are updated, while correctly identified original source text and untranslated legacy text keep their language.
- Locale preservation is in-page only, from an explicit initial locale. There is no locale-save command, cookie, local or session storage, or business revision. Cross-navigation continuity belongs to S10.

**D2. Adapter and routes**
- `smi_review.api` uses finite trusted method/path registrations with explicit DTO parsers, beside the existing forms, and delegates through public owners only.
- Production ships `GET /api/v1/bootstrap`, which carries source-free navigation, presentation settings, configured capabilities and CSRF. `GET /api/v1/readiness` ships only if the shell consumes it.
- Successful command plumbing is proven only through a test-composed handler that uses the same client, parser, context and loopback HTTP path.
  - That handler is not installed in production, and uninstalled production commands fail with no owner effect.
  - There is no fake business action, generic dispatcher, persistence, implicit setup or receipt store.
  - Bootstrap capability hints confer no authority.

**D2. Wire format, security, errors and retries**
- Every response has:
  - `api_version: 1`;
  - `kind: read|command|error`;
  - a server-generated `correlation_id`;
  - typed `data`;
  - `allowed_actions`, `checked_at`, `frontier` and `display_valid_until`;
  - `content_state: source_free|governed|withheld`.
- Only command-related responses carry a validated `request_id`. `receipt` is an optional projection of a real owner result, and `error` appears on errors.
- `checked_at` and any non-null deadline are timezone-aware UTC.
  - A governed response requires a valid deadline and an owner-keyed opaque frontier.
  - A source-free response has a null frontier and deadline.
  - A withheld response carries only currently permitted metadata.
  - A mixed response counts as governed unless its sections are partitioned explicitly.
- Command DTOs use `request_id`, `target`, `expected_head` and typed `payload` where the route requires them.
  - Unknown and duplicate fields are rejected.
  - Actor, workspace, capabilities and correlation are derived on the server.
  - Submitted IDs cannot assert task origin, source or model authority, approval grants or cost attestation.
- Errors carry a fixed `code`, safe `record_id` and `phase`, `retry_kind`, safe `expected_head` and `current_head`, and a fixed `next_action` where applicable.
  - The retry kinds are exactly `same-read`, `exact-local-resume`, `new-human-request`, `operator-reconciliation`, `configuration-required` and `unknown-external-response`.
  - An unknown error code falls back to a fixed translated message. Raw messages and exception text are never rendered.
- Every deliberate new command gets a new request ID.
  - An exact logical retry keeps the method, path, target, heads, payload and ID.
  - Commands are never retried automatically.
  - Correlation IDs are diagnostic only, never idempotency keys.
- Loopback Host and Origin checks, existing form CSRF, no-store, escaping, source-link rules and asset allowlisting are all kept.
  - API writes require `X-CSRF-Token` and valid JSON.
  - Requests are same-origin, and redirects and foreign origins are refused.
  - The only CSP addition is `connect-src 'self'`.
- Size and time limits:
  - The 1 MiB transport ceilings and 10-second read bounds are kept.
  - JSON nesting is capped at 32, and each route has its own DTO limits.
  - The client reads responses with a bound.
  - Limits reject a request before dispatch.

**D3. Catalogs**
- EN/KO catalogs are bundled, importable objects, with one namespace per screen, literal placeholders and no translated HTML.
- Validation requires:
  - identical key and placeholder sets, and nonempty values;
  - every declared and actually referenced key to exist, covering text, accessibility, status and error labels;
  - dynamic keys to come from a finite declared set.
- Translations render only through text or safe attributes.
  - Source captions, human drafts, semantic values and protocol identities are never catalog content.
  - A runtime failure shows a fixed translated "unavailable" message, never a raw key or server text.
- English server fallback chrome may remain usable before the modules initialize.

**D4. Freshness defaults and bounds**
- `[review].display_max_age_seconds = 30` and `[review].revalidation_interval_seconds = 15` are configurable engineering defaults.
  - Both are strict integers in 1..300, and the interval cannot exceed the maximum age.
  - They are part of the validated configuration and digest, and of the safe bootstrap.
- The server deadline is at most `checked_at` plus the maximum age, and no later than any known dependency expiry. A consumer may shorten it but never override source policy.
- The client also schedules at an earlier actual deadline, accounting for request time with monotonic time.
- Invalid or inconsistent metadata fails closed. A refresh failure or locale change never restarts an expired allowance.

**D4. Ownership, races and withholding**
- S04 ships source-free endpoints and the tested governed controller.
  - Owner expiry and frontier ports are an S10 obligation, to be in place before any governed values are emitted.
  - There is no foreign-owner SQL, fabricated revision or capture-time proxy.
- There is one controller per semantic view key, retaining only IDs, generations and metadata.
  - It revalidates on focus, navigation, explicit read and a bounded timer.
  - It bounds pending work, disposes listeners and timers, and ignores completions after close or a key change.
- Known invalidation or expiry immediately clears all dependent rendered values and invalidates older request generations.
  - Opaque frontiers are never ordered lexically.
  - An earlier completion cannot defeat a newer tombstone, including while another read is pending.
- A new successful governed read may display currently permitted support.
  - It cannot reconstruct purged history or swap a newer publication into an old result.
  - Failure preserves source-free selection and original human input, and shows a translated unavailable or recovery state.
- Genuinely source-free status stays usable on its own. A null deadline never grants indefinite governed display.

**Proof and documentation**
- Real Node module and state tests plus real loopback HTTP are the technical proof. There is no browser automation, and this proof does not establish rendered layout, pointer or focus behaviour, CJK quality or human acceptance.
- D1–D4 are documented in owner docs and instructions. S10, S12, S15, S18, S20, S21, S26 and S29 each get explicit integration and metadata obligations. A manual checklist is supplied for S25 and S35.

**Out of scope for S04:** SPA or global snapshots, consumer reducers (graph, chart series, composer), fake data, new business commands or tables, automatic setup, provider execution and receipt infrastructure.

## Implementation summary (facts)

- **New `src/smi_review/api/`:** `contracts.py` (envelopes, DTOs, errors) and `router.py` (finite routes, server context), plus `AGENTS.md` with its `CLAUDE.md` symlink.
- **New in `src/smi_review/`:** `http.py` (shared response and asset handling) and `navigation.py` (navigation registry).
- **Changed:** `server.py`, `app.py`, `views.py` and `static/review.css` (wrapper, layout, palette), and `configuration/settings.py` and `composition.py` (the `[review]` freshness bounds).
- **New `src/smi_review/static/client/`:**
  - `api.mjs`, `catalogs.mjs`, `i18n.mjs`, `freshness.mjs`, `shell.mjs` and `entry.mjs`;
  - `navigation.json`;
  - `AGENTS.md` with its `CLAUDE.md` symlink.
- **New `tools/check_client.mjs`:** the catalog completeness check. `tools/check.py` now runs the catalog check and `node --test`.
- **New tests:**
  - Node: `tests/client/{api,freshness,i18n}.test.mjs`, with helpers `elements.mjs`, `fixtures.mjs` and `http-integration.mjs`, and `AGENTS.md` with its `CLAUDE.md` symlink.
  - Python: `tests/test_client_foundation.py`.
- **CI:** `.github/workflows/checks.yml` pins Node 25.2.1 through `actions/setup-node` v7.1.0 by SHA.
- **Docs:**
  - `docs/{README,architecture,development,local-review}.md`;
  - the new `docs/client-review-checklist.md`, the S25/S35 manual checklist;
  - the `AGENTS.md` notes for `smi_review` and `configuration`.
- **No changes:** no migrations, DDL, business tables, browser storage or production command were added.

`git diff --stat 31c62dc..957a082 -- . ':!.scratch'` reports 41 files, 1945 insertions and 48 deletions.

**Blast radius:**
- Review server page wrapper, layout and CSS for every existing page.
- HTTP response and asset handling, including CSP and the module allowlist.
- New JSON API path, with POST handled separately from legacy form parsing.
- Pilot configuration schema and digest.
- The shared check now depends on Node.
- CI workflow.
- Development and review documentation.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked python tools/check.py` | exit 0: ruff, docs, ERD and symlink checks, catalogs and 49 Node tests passed, then PostgreSQL preflight and 1078 Python tests passed in 743.57s. Log: `S04-evidence/S04-shared-check.log` |
| `node --test tests/client/*.test.mjs` | 49 passed. Log: `S04-evidence/S04-node-final.log` |
| `node tools/check_client.mjs` | 40 EN/KO keys and 43 actual references passed |
| `uv run --locked python -m pytest tests/test_client_foundation.py tests/test_review.py tests/test_pilot_configuration.py -q` | 165 passed in 103.96s. Log: `S04-evidence/S04-http-final.log` |
| `uv run --locked python tools/check.py --static` | passed. Log: `S04-evidence/S04-static-final.log` |
| Negative proof `S04-evidence/S04-check-negative-proof.py`, run under `uv run --locked python` | With a deliberately broken client test, the shared static command exits 1 (49 passed, 1 expected failure). With Node missing from PATH, it exits 1 with a named prerequisite. After restoration it exits 0. Logs: `S04-evidence/S04-negative-client.log`, `S04-evidence/S04-negative-node-missing.log` |

The Implementor maps the acceptance criteria to the following tests:

| Criterion | Tests |
| --- | --- |
| A01 | `tools/check.py` Node and catalog stage, plus the negative-proof driver above |
| A02 | `tests/client/freshness.test.mjs` |
| A03 | `tests/client/i18n.test.mjs`, `tools/check_client.mjs`, `test_http_fed_actual_modules_locale_identity_and_real_owner_command`, `test_http_write_security_rejects_before_owner`, `test_duplicate_security_headers_never_dispatch`, `test_forged_or_malformed_commands_do_not_dispatch` |
| A04 | `tests/client/api.test.mjs`, `test_bootstrap_is_source_free_no_store_and_production_has_no_command`, `test_fixed_get_routes_and_unknown_locale_authority`, `test_invalid_json_never_dispatches`, `test_json_depth_boundary_and_governed_projection_never_invents_a_lease`, `test_fixed_retry_errors_preserve_all_six_kinds`, `test_post_effect_output_failure_preserves_identity_and_never_suggests_a_new_operation` |
| D4 configuration | `test_freshness_configuration_is_strict`, `test_effective_bounds_enter_digest_and_safe_bootstrap` |

The Implementor states these limitations:
- No governed source API response ships in S04, and existing HTML bodies are not claimed lease-managed or fully bilingual.
- Locale preservation is in-page only.
- Rendered layout, accessibility, CJK and EN/KO quality are left to the human S25/S35 checklist.
- The CI workflow was not run, because nothing was pushed.

## Operational notes for running checks

- PostgreSQL runs locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas. Node is at `/opt/homebrew/bin/node` (v25.2.1).
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full shared check takes about 12–13 minutes. The Node tests and `tests/test_client_foundation.py` take seconds to a couple of minutes. Targeted runs are fine.
- Do not leave a deliberately broken test in the tree if you reproduce the negative proof. Restore it and confirm a clean `git status`.
- Live external providers stay simulated. Make no live calls, and set no real provider secrets.
