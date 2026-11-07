# S04 review — round 1

Reviewer scope: independent, adversarial, specification-focused. Read-only apart from this report.
Reviewed range: `31c62dc..957a082` (product diff `-- . ':!.scratch'`; HEAD `456a54d` differs from `957a082` only under `.scratch/`).
Inputs used: `implementation-roadmap/specs/04-client-foundation.md`, `.scratch/pilot-roadmap/reviews/S04-r1-handoff.md`, the code, tests and docs. The isolation list was not opened. No `.env*` or other secret file was opened. No live provider calls were made.

## Verdict

**PASS — No actionable findings**

Counts: BLOCKER 0, MAJOR 0, MINOR 0. All four acceptance criteria (S04-A01..A04) are VERIFIED, and the binding D1–D4 refinements I could check by code, test or run are satisfied.

Four non-actionable observations are listed after the findings so the coordinator does not have to rediscover them. None is a defect against the specification.

## Per-criterion verification

### S04-A01 — shared check runs Node tests and catalog validation, including under `--static` — VERIFIED

- Code: `tools/check.py:39-57` runs, after ruff and the docs check and before the `--static` return, `node tools/check_client.mjs` and `node --test <tests/client/*.test.mjs>`. It requires Node 22 or newer and returns 1 with a named prerequisite message if Node is missing or too old. It also fails if no client tests are found.
- Broken client test (reproduced, in a tracked-files-only copy in the scratchpad, so the repository tree was never modified):
  - Baseline `check.py --static` exits 0 with 49 tests.
  - After appending a throwing test to `tests/client/api.test.mjs`, it exits 1 (50 tests, 49 pass, 1 fail).
  - After restoring the file, it exits 0 (49 pass).
- Missing Node (`PATH=/usr/bin:/bin`): exit 1, message "Node.js 22 or newer is required. Install Node and rerun the shared check." (ruff and docs checks ran first).
- Broken catalog (copy with the KO `nav.proposals` key deleted): exit 1, "Client catalog/reference check failed."
- Documentation and CI:
  - `docs/development.md:185-196` documents Node 22 or newer, with a tested baseline of v25.2.1.
  - `.github/workflows/checks.yml` pins `actions/setup-node` at SHA `949feb24…`. I confirmed that SHA is the `v7.1.0` tag with `git ls-remote` against the public repository.
  - There is no `package.json`, no npm dependency, no build step and no CDN.
  - The CI workflow itself was not run, as the handoff states.
- Full sequential PostgreSQL shared check, run by me: `uv run --locked python tools/check.py` exits 0, with ruff, docs, ERD and symlinks passing, then catalogs (40 keys, 43 references), 49 Node tests and **1078 passed in 752.25s**.
- All three new `AGENTS.md` files (`api/`, `static/client/`, `tests/client/`) have relative-symlink `CLAUDE.md` siblings. The docs/symlink check passed.

### S04-A02 — freshness utility — VERIFIED

- `freshness.mjs`:
  - `refresh` and `clear` fence by generation, so an earlier completion, a closed view or a key change is ignored (`:70`).
  - `clear` aborts pending reads and calls `withhold` immediately.
  - The lease budget is `min(deadline − wall-now, deadline − checked − monotonic-elapsed, maxAge − elapsed)` (`:92`).
  - `expire` withholds when either the wall or the monotonic remainder is ≤ 0, or when the wall or monotonic clock moved backward (`:43`).
  - Invalid or missing `frontier`, `checked_at` or `display_valid_until`, a future `checked_at`, or an unknown `content_state` all call `clear('invalid_metadata')`.
  - Frontiers are never compared.
  - Pending work is capped at 2.
  - `close`/`suspend`/`restored` dispose timers and listeners.
- `tests/client/freshness.test.mjs` covers:
  - the exact 29 999 ms / 30 000 ms boundary;
  - an earlier actual deadline;
  - a delayed response getting no fresh allowance;
  - a stale `checked_at` with a future deadline;
  - backward wall-clock changes;
  - eight invalid-metadata variants;
  - a newer tombstone versus an earlier completion, with another read pending;
  - invalidation versus a new read;
  - the focus, navigation, explicit and timer triggers;
  - pending bound, key change and close;
  - source-free independence;
  - bfcache suspend and restore;
  - locale change not renewing the allowance.
- My own adversarial Node probes (scratchpad, injected clocks) also behaved correctly:
  - A slow poll read that completes after the deadline is ignored (fail-closed).
  - The next successful governed read restores display, so the view does not stick withheld.
  - An error response never extends a lease.
  - A forward wall-clock jump plus a stale-checked response is withheld.
  - A null, throwing or deadline==now read is withheld.
  - A client maximum age shorter than the server deadline wins.
- Docs state "bounded display staleness, not zero-lag withdrawal across disconnected browsers" (`docs/local-review.md`).

### S04-A03 — catalogs, EN/KO switch, loopback security — VERIFIED

- Completeness (`i18n.mjs:16-29`, `tools/check_client.mjs`):
  - Rejects a missing KO key, mismatched placeholder sets, empty or HTML-bearing values, and used keys absent from the catalog.
  - `referencedKeys` rejects non-literal `t(...)`, non-literal `data-i18n*` markers, dynamic `dataset.i18n*` assignments and `['t']` aliasing unless the dynamic set is a discovered finite map (`ERROR_KEYS`, `RETRY_KEYS`, navigation registry).
  - It scans every `.mjs`, `.js` and `.py` file under `src/smi_review`.
  - `tests/client/i18n.test.mjs` exercises these cases, and I reproduced the missing-KO-key failure through the shared command.
- Switch preservation: `tests/client/http-integration.mjs`, launched by `test_http_fed_actual_modules_locale_identity_and_real_owner_command`, runs against the real PostgreSQL-backed loopback server.
  - It downloads the shipped `api`, `catalogs`, `i18n`, `freshness` and `shell` modules, fetches the real `/campaigns/new` HTML and the real bootstrap, and drives `startShell`.
  - It toggles ko/en/ko and asserts that:
    - document language changes;
    - navigation text is translated;
    - control IDs and values (Korean/Japanese prose, the `target_market` select, the `request_id` hidden input) are unchanged;
    - the command handle's serialized body is unchanged;
    - the aria-label is set;
    - the status line is cleared.
  - It then sends a real owner command and an exact retry (same request ID) and a new command (new ID).
  - `applyLocale` only sets `textContent` or attributes on marked elements and never rebuilds nodes; legacy bodies stay `lang="en"`.
  - Locale is in-page only; no storage, cookie or locale command exists (`git grep` over the client modules for storage APIs and HTML-injection APIs found nothing).
- Loopback rejections (`tests/test_client_foundation.py`, 52 passed when run alone in 58.6 s):
  - foreign Host (GET, 403);
  - foreign Origin, empty Origin and `Sec-Fetch-Site: cross-site` (403);
  - missing, wrong and non-ASCII CSRF (403);
  - duplicate Host, Origin, X-CSRF-Token and Content-Type headers;
  - wrong Content-Type (415), oversized Content-Length (413) and chunked (400);
  - forged `actor`, `workspace_id`, `capabilities`, nested `actor_id`, foreign `origin` and `source_route` fields (400, zero owner calls).
- Existing form enhancements and legacy pages: the full suite (1078 tests, including `test_review.py`) passes. `review.js` is unchanged and the legacy body is only wrapped in `.legacy-content`.
- Rendered layout and browser interaction are deferred to S25/S35 and documented in `docs/client-review-checklist.md`.

### S04-A04 — API client, envelopes, errors, retries — VERIFIED

- Parsing (`api.mjs`):
  - `parseEnvelope` enforces the exact field set, `api_version === 1`, kind, UUID correlation, plain-object `data`, action-name pattern, UTC instants, the `content_state`/frontier/deadline coupling, and the exact error fields with the six retry kinds.
  - `request_id` is required and must match for command responses, and forbidden on reads.
  - `consume` rejects redirects, a non-JSON content type, a declared or actual size above 1 MiB (cancelling the stream), invalid UTF-8, duplicate keys and nesting above 32.
  - `destination` refuses foreign origins, credentials, fragments, queries on commands, and anything outside `/api/v1/`.
  - `fetch` is called with `redirect:'error'`, `mode:'same-origin'` and `cache:'no-store'`.
  - HTML, malformed, nonfinite, wrong-version and foreign-destination cases are covered in `api.test.mjs`.
- Request identity:
  - `command()` freezes the inputs and mints a UUID per call.
  - Only handles minted by `command()` (a WeakSet) can be sent, so forged handles cause zero dispatch.
  - A re-sent handle is byte-identical (same ID); a new `command()` gets a new ID.
  - Nothing retries automatically. Timeouts and lost responses return `unknown-external-response` after exactly one call.
- Errors:
  - The client maps `ERROR_KEYS` and `RETRY_KEYS` to translated text. An unknown code gives the fixed unavailable message, and no server text is rendered.
  - The server (`contracts.py`) only emits the fixed `ERROR_CODES` and `RETRY_KINDS`. An unknown exception becomes `unavailable`/503, and after a possible POST effect it becomes `unknown-external-response` with the request ID preserved.
  - The tests cover all six retry kinds and the output-failure-after-effect case.
- Server routing (`router.py`):
  - Parsing is explicit; a duplicate-key, nonfinite, nesting >32 or >1 MiB document is rejected before dispatch.
  - The `RequestContext` is built on the server.
  - Production installs only `GET /bootstrap`. `POST /api/v1/test-command` against a production app returns 404 with zero owner effect, and `/api/v1/readiness` is 404.
- Governed envelope:
  - The deadline is `min(display_valid_until, checked_at + max_age, every dependency expiry)`, and invalid metadata withholds the data and drops the receipt (test covers this).
  - A source-free envelope has a null frontier and deadline.
- Configuration (D4): `[review].display_max_age_seconds` / `revalidation_interval_seconds` are strict integers in 1..300 with interval ≤ age. I checked 30.0, "30", 0, −1, bool and interval > age (all rejected) and the 1/1 and 300/300 boundaries (accepted). Both enter the digest and the bootstrap (`test_effective_bounds_enter_digest_and_safe_bootstrap`).

### Other product-owner constraints spot-checked

- CSP: `connect-src 'self'` is the only addition. No-store is kept, and the asset allowlist is a finite dict (`/static/client/../app.py` and `navigation.json` return 404).
- Palette: `review.css` contains only `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF` (and `white`), with 3px `:focus-visible` outlines and a `prefers-reduced-motion` rule. Fonts are a system CJK stack and no font is downloaded.
- Layout: left destinations, central work area and a right inspector with truthful empty text. The header has workspace, language and inbox. There are no fixture campaigns.
- Navigation: all 12 legacy destinations remain reachable, from the single `navigation.json` registry.
- Packaging: hatch `packages = [...]` includes the new `static/client/` files in the wheel.
- No business table, migration, receipt store or production command was added.

## Findings

None.

### Observations (not findings — no specification requirement is violated)

1. `static/client/entry.mjs` is not executed by any test, because the HTTP-fed proof drives `startShell` directly. I read it and found it correct: it takes the locale from `?locale=`, calls `startShell(document, …)` and wires `pagehide` to `suspend`/`close`. This falls inside the rendered/browser behaviour that the spec defers to S25/S35.
2. The server-side `ApiFault`/`error_envelope` cannot yet emit the optional `record_id`, `expected_head` and `current_head` error fields (the client parser accepts them). D2 says "where applicable", and no S04 route is record- or head-bound. The first consumer with optimistic-concurrency conflicts will need to extend `contracts.py`, which is consistent with the repo guidance against anticipatory abstractions.
3. An invalid page-level `?locale=` value makes `GET /bootstrap` return 400, so the shell stays in its English server fallback. This is consistent with "only `en` and `ko` are accepted", and no legacy page uses a `locale` query parameter.
4. The `.github/workflows/checks.yml` run itself is unverified (nothing was pushed), apart from the confirmed setup-node SHA.

## Commands run

All run from the repository root with the repo's `.venv` and `/opt/homebrew/bin/node` (v25.2.1). Output was kept in the scratchpad, and no repository file was modified.

| Command | Result |
| --- | --- |
| `git diff --stat 31c62dc..957a082 -- . ':!.scratch'`; `git diff 957a082 HEAD --stat -- . ':!.scratch'` | 41 files, +1945/−48; product code at HEAD identical to `957a082` |
| `node tools/check_client.mjs` | 40 EN/KO keys, 43 references passed |
| `node --test tests/client/*.test.mjs` | 49 pass, 0 fail |
| `uv run --locked python -m pytest tests/test_client_foundation.py -q -p no:cacheprovider` | 52 passed in 58.64 s |
| Negative proof in a tracked-files-only copy (`rsync` of `git ls-files`) running `.venv/bin/python <copy>/tools/check.py --static`: baseline, broken client test, restored, `PATH` without node, KO catalog key removed | exit 0 / 1 / 0 / 1 / 1 as described under S04-A01 |
| `uv run --locked python tools/check.py` (full shared check, sequential, background then awaited) | exit 0; 1078 passed in 752.25 s (12:32 total) |
| `.venv/bin/python` probe of `ApiRouter` edge cases (no DB: path normalisation, encoded/trailing-slash paths, wrong method, nested forged keys, upper-case UUID, governed/withheld projection, unknown content state) | all fixed error codes; governed deadline capped at checked + 30 s |
| Node probes of `createFreshness` with the injected-clock fixtures (late response after deadline, tombstone ordering, error vs lease, forward wall jump, null/throwing read, zero-budget, shortened client age) | all fail-closed; recovery on the next governed read |
| `PilotConfig.from_document` probes of `[review]` freshness bounds | strict as above |
| `git grep` checks (storage/HTML-injection APIs in client modules, other `page()` callers, CSS colours, `package.json`); `git ls-remote https://github.com/actions/setup-node 'refs/tags/v7.1.0*'` | none found; tag SHA matches the pinned SHA |
| `git status --short` before and after | no product or tracked change; only the pre-existing `.scratch/` state plus this report |
