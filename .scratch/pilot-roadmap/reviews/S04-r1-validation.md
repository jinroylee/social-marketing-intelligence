# S04 validation — round 1

## Verdict

**NO ACCEPTED FINDINGS**

Independent validation confirms the Reviewer's PASS. Counts: **ACCEPT 0 / PARTIAL 0 / REJECT 0**; the Reviewer submitted no findings, and this validation adds no V-findings. All four informational observations remain non-actionable.

Reviewed the specification, neutral handoff, Reviewer report and product changes in `31c62dc..957a082`, with surrounding implementation, tests and owner documentation. `git diff 957a082 HEAD --stat -- . ':!.scratch'` was empty. No isolated coordination/implementor/answer/issue/dispatch files or secret files were opened, no environment values were printed, and no live provider calls were made.

The full shared check was run once in the foreground and awaited to completion: **exit 0**, catalog validation, **49 Node tests**, and **1078 Python tests passed in 742.29 seconds**. [Full validation log](S04-evidence/S04-validation-shared-check.log).

## Per-finding judgments

There are no Reviewer findings to accept, partially accept or reject. I checked whether each observation should instead become a finding:

| Observation | Judgment and independent evidence |
| --- | --- |
| O1 — `entry.mjs` is not directly executed by tests | Remains informational. The 13-line entry imports the shipped shell, takes the explicit initial locale, handles initialization failure with a fixed translation, and connects `pagehide` to suspend/close. `views.page` includes it as a module and the finite asset allowlist serves it. The real HTTP-fed test executes `startShell` with downloaded modules. Browser automation is an explicit non-goal; actual rendered/lifecycle acceptance remains with S25/S35. No demonstrated defect warrants extra implementation work. |
| O2 — server error projection has no optional record/head fields | Remains informational. `error_envelope` emits the fixed code/phase/retry/action vocabulary; the client accepts optional validated record/head metadata. Production installs only bootstrap, and no S04 command or conflict is bound to a record/head. D2 requires those fields where applicable. Extend the projection when a consumer actually needs them; adding speculative fields now is unnecessary. |
| O3 — unsupported initial locale makes bootstrap fail and retains English fallback | Remains informational. `_parse_bootstrap` accepts only `en`/`ko`; `startShell` uses an English fallback translator for invalid input and leaves server fallback chrome usable. The legacy body is explicitly English. This satisfies the accepted locale boundary, and cross-navigation locale continuity belongs to S10. |
| O4 — hosted CI execution is unverified | Remains informational. The workflow installs pinned Node 25.2.1 and runs the same locked shared command with PostgreSQL and a twenty-minute budget. Local execution passed independently. A hosted workflow run cannot be claimed without a push, and publishing was not authorized or required for this read-only validation. |

### Acceptance criteria independently verified

| Criterion | Evidence and result |
| --- | --- |
| **S04-A01** | Inspected `tools/check.py`: Node prerequisite/version checks, actual catalog validation and real `node --test` run before the `--static` return. Reproduced failure gates in an isolated tracked-files-only copy using the actual shared static command: baseline **0**; injected throwing client test **1** (49 pass, 1 fail); restored test **0**; Node absent from PATH **1** with the named installation prerequisite; KO `nav.proposals` deleted **1** with the catalog failure; restored catalog **0**. The full shared command passed in the original tree. Development docs and CI include Node, with no npm dependency or build step. |
| **S04-A02** | Inspected the controller's generation/key fencing, immediate clearing/abort, monotonic and wall-clock budgets, earlier deadline scheduling, pending bound and disposal. The passing Node tests cover exact expiry, invalid metadata, delayed responses, backward clocks, invalidation/tombstone races, all triggers, source-free independence and locale changes. Also ran a separate probe with my own clock/timer implementation: visible at 1999 ms and withheld exactly at 2000 ms; a newer tombstone defeated an older otherwise-valid completion; closing removed all timers. [Independent probe results](S04-evidence/S04-validation-spot-probes.log). |
| **S04-A03** | The isolated missing-KO mutation failed the shared command. Passing i18n tests cover placeholder mismatch, missing used keys and undeclared dynamic keys. Inspected `applyLocale` and the HTTP-fed integration: actual shipped modules/bootstrap and real `/campaigns/new` markup are used, controls retain IDs/values and original Korean/Japanese prose, semantic select values and request identity across ko/en/ko. The full suite executed the real PostgreSQL-backed command path plus Host/Origin/CSRF/duplicate-header/forged-authority tests; rejected requests assert zero owner calls. Existing form tests passed. |
| **S04-A04** | Inspected `contracts.py`, `router.py`, `api.mjs` and their passing tests. The approved version/kind/correlation/data/actions/time/frontier/deadline/`content_state` names and coupling are enforced. The six retry kinds remain exact and distinct, with fixed translated error fallback. Malformed/HTML/oversized/wrong-version/foreign-origin/redirect responses fail safely; server JSON/DTO rejection precedes dispatch. Immutable command handles preserve exact retries and give new commands fresh UUIDs. Lost responses do not automatically reissue. The full suite includes all six server retry kinds and post-effect output-failure identity/uncertainty. |

### Product-owner constraints spot-verified

- **Production surface and security:** production `ApiRouter` registers only `GET /bootstrap`; no production command or `/api/v1/readiness` is installed. The real HTTP tests verified production command 404 and zero test-owner effects. `ReviewHandler` preserves exact loopback Host, matching Origin, header/form CSRF, size/time/framing limits, no-store, escaping and the asset allowlist. `connect-src 'self'` is the only CSP addition. The tests include malformed and nested forged actor/workspace/capability/route fields with zero dispatch.
- **Palette and existing forms:** an independent script asserted the CSS hex-colour set is exactly `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF`, and every one of the 12 prior destination URLs remains in the registry. Legacy view bodies/form markup after the common wrapper and `review.js` are byte-identical to S03. The new wrapper has 3px focus rules, reduced-motion support, local system CJK fonts, a truthful empty inspector and no fixture campaigns.
- **Locale and client state:** the switch patches text/safe attributes and preserves nodes; legacy bodies retain `lang="en"`. A tracked-path search found no browser storage, cookies, service-worker cache or HTML-injection API in the new client modules. The controller retains semantic IDs, generations and metadata rather than source-value snapshots.
- **Freshness/configuration:** strict integer parsing rejects booleans/non-integers and bounds age/interval to 1..300 with interval no greater than age. Composition passes the settings to bootstrap; the passing digest/bootstrap test verifies both. Server governed projection caps the lease by checked time plus maximum age and dependency expiry, and withholds invalid metadata without its receipt. No S04 production endpoint emits governed values. Owner expiry/frontier ports and source-bearing integration remain explicit S10/later-consumer obligations.
- **Proof limits:** human rendered layout, focus/pointer behavior, accessibility, CJK and EN/KO quality are explicitly assigned to the S25/S35 checklist. This validation establishes the authorized Node/HTTP/local-owner behavior and does not substitute for those human checks.

## Implementor instructions

**None.** No correction is required to complete S04. Keep the documented future-consumer metadata and S25/S35 human acceptance obligations; none is a missing S04 implementation requirement.

## Commands run

Test commands were sequential; no other suite was started while the full shared check was running.

| Command / probe | Result |
| --- | --- |
| `git diff --stat 31c62dc..957a082 -- . ':!.scratch'`, scoped product diffs and surrounding file reads | Reviewed the 41-file product change and relevant tests/docs; excluded coordination paths were not opened. |
| `git diff 957a082 HEAD --stat -- . ':!.scratch'` | Empty: current product equals the reviewed product. |
| `/opt/homebrew/bin/node --version` | `v25.2.1`. |
| `uv run --locked python tools/check.py` | Foreground process awaited; exit 0, lint/docs/ERD/symlinks/catalogs passed, 49 Node tests, 1078 Python tests in 742.29 s. |
| `uv run --locked python .scratch/pilot-roadmap/reviews/S04-evidence/S04-validation-negative-proof.py` | Exit 0; all six expected shared-static outcomes reproduced. [Rerunnable driver](S04-evidence/S04-validation-negative-proof.py); logs: [baseline](S04-evidence/S04-validation-baseline.log), [broken test](S04-evidence/S04-validation-broken-client.log), [restored test](S04-evidence/S04-validation-restored-client.log), [missing Node](S04-evidence/S04-validation-missing-node.log), [missing KO](S04-evidence/S04-validation-missing-ko.log), [restored catalog](S04-evidence/S04-validation-restored-catalog.log). |
| `/opt/homebrew/bin/node --input-type=module` with inline independent injected clock/timer and deferred-response probes against `createFreshness` | Exit 0; exact deadline, newer-tombstone fencing and timer disposal confirmed. |
| Inline Python assertions over tracked CSS, `navigation.json`, current legacy view bodies and `git show 31c62dc:src/smi_review/views.py` | Four approved colours, all prior destination URLs, unchanged legacy form markup and unchanged `review.js` confirmed. |
| `git grep` over explicit client/product paths for storage/HTML-injection APIs and `Route(`; configuration parser and packaging inspection | No prohibited new client API use; only bootstrap registered in production; strict bounds and bundled static package confirmed. |
| `git diff --check 31c62dc..957a082 -- . ':!.scratch'` | Exit 0. |
| `git diff --quiet`, `git diff --cached --quiet`, `git status --short -- . ':!.scratch'` | Exit 0 and empty product status. No tracked modification; only this report and validation evidence were added alongside the pre-existing untracked scratch logs. |

The negative driver copies only tracked non-scratch paths and excludes `.env` names. It creates an empty existence-only placeholder for the historical receipt linked by `docs/source-integrations.md`, because `check_docs.py` validates that link's existence; it never reads or copies the original scratch receipt. Mutations occur only in the temporary copy, are restored between cases, and the temporary directory is removed. The original tracked tree remained clean throughout.
