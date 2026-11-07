# S04 implementor report, round 0

## Implementation summary

Every later UI screen needs one tested bilingual shell, versioned adapter boundary and governed display contract. S04 supplies those foundations without replacing business screens, adding business commands or inventing owner freshness metadata. The common server wrapper now has the approved navigation/layout regions, four-colour theme, EN/KO shell controls and preserved legacy form DOM. Legacy feature bodies remain explicitly English.

The approved plan and all eight inherited decisions are recorded in the [execution issue](../issues/04-client-foundation.md). Starting HEAD was `19d4d63`, a scratch-only coordinator record above assigned baseline `5daaa14`. Application work stayed on `integration/pilot-roadmap`; no provider or browser automation was used.

## Files changed

`git diff --stat 5daaa14..HEAD` at the delivered tree follows. The range also contains the coordinator's scratch-only dispatch/question/approval records; this worker did not modify or stage them.

```text
 .github/workflows/checks.yml                       |   6 +-
 .../answers/S04-plan-gate-question.md              |  54 +++++
 .scratch/pilot-roadmap/answers/S04-plan-gate.md    | 108 ++++++++++
 .../dispatch/ctx_b1522531ff14-S04-implementor.md   | 104 +++++++++
 .../implementor/S04-check-negative-proof.py        |  39 ++++
 .../pilot-roadmap/implementor/S04-http-final.log   |   4 +
 .../implementor/S04-negative-client.log            |  79 +++++++
 .../implementor/S04-negative-node-missing.log      |   3 +
 .../pilot-roadmap/implementor/S04-node-final.log   |  57 +++++
 .../pilot-roadmap/implementor/S04-r0-report.md     | 129 +++++++++++
 .../pilot-roadmap/implementor/S04-shared-check.log |  76 +++++++
 .../pilot-roadmap/implementor/S04-static-final.log |  60 ++++++
 .../pilot-roadmap/issues/04-client-foundation.md   | 223 +++++++++++++++++++
 .scratch/pilot-roadmap/orchestration-state.md      |  11 +-
 docs/README.md                                     |   1 +
 docs/architecture.md                               |   6 +
 docs/client-review-checklist.md                    |  16 ++
 docs/development.md                                |  23 +-
 docs/local-review.md                               |  55 ++++-
 src/smi_review/AGENTS.md                           |   3 +
 src/smi_review/api/AGENTS.md                       |   9 +
 src/smi_review/api/CLAUDE.md                       |   1 +
 src/smi_review/api/__init__.py                     |   6 +
 src/smi_review/api/contracts.py                    | 179 +++++++++++++++
 src/smi_review/api/router.py                       | 112 ++++++++++
 src/smi_review/app.py                              |  30 ++-
 src/smi_review/configuration/AGENTS.md             |   3 +
 src/smi_review/configuration/composition.py        |   3 +-
 src/smi_review/configuration/settings.py           |  11 +-
 src/smi_review/http.py                             |  26 +++
 src/smi_review/navigation.py                       |  12 ++
 src/smi_review/server.py                           |  18 +-
 src/smi_review/static/client/AGENTS.md             |  11 +
 src/smi_review/static/client/CLAUDE.md             |   1 +
 src/smi_review/static/client/api.mjs               | 169 +++++++++++++++
 src/smi_review/static/client/catalogs.mjs          |  86 ++++++++
 src/smi_review/static/client/entry.mjs             |  13 ++
 src/smi_review/static/client/freshness.mjs         | 149 +++++++++++++
 src/smi_review/static/client/i18n.mjs              |  71 ++++++
 src/smi_review/static/client/navigation.json       | 154 +++++++++++++
 src/smi_review/static/client/shell.mjs             |  41 ++++
 src/smi_review/static/review.css                   |  70 ++++--
 src/smi_review/views.py                            |  27 ++-
 tests/client/AGENTS.md                             |   5 +
 tests/client/CLAUDE.md                             |   1 +
 tests/client/api.test.mjs                          |  70 ++++++
 tests/client/elements.mjs                          |  30 +++
 tests/client/fixtures.mjs                          |  29 +++
 tests/client/freshness.test.mjs                    | 125 +++++++++++
 tests/client/http-integration.mjs                  |  58 +++++
 tests/client/i18n.test.mjs                         |  41 ++++
 tests/test_client_foundation.py                    | 239 +++++++++++++++++++++
 tools/check.py                                     |  20 ++
 tools/check_client.mjs                             |  63 ++++++
 54 files changed, 2891 insertions(+), 49 deletions(-)
```

The product change spans the common shell/theme, `static/client/` modules/catalog/registry, the `api/` boundary and shared HTTP response/assets, strict configuration/composition, Node/HTTP tests, shared checks/CI and owner/operator documentation. Each substantial new module/test directory has its AGENTS.md and relative CLAUDE.md pair.

## Affected components and blast radius

- The common wrapper changes layout and marked shell chrome. Existing business content stays inside an English legacy region, with its current forms/values/IDs and classic form enhancements preserved. Server URLs remain authoritative; navigation and fallback labels come from one bundled registry checked against catalogs.
- `api/` adds finite trusted routes, explicit parsers, server context/correlation, bounded JSON and fixed envelope/error projection. Production installs only source-free bootstrap. Command-framework success is test-composed over real PostgreSQL; no artificial production action or receipt table exists.
- Shared HTTP response/asset handling now permits the explicit bundled modules. API JSON POST is separate from legacy form parsing. Loopback Host/Origin, no-store, CSP, CSRF, escaping and source-link constraints remain. Only `connect-src 'self'` was added to CSP.
- The configuration digest/bootstrap includes strict 30/15-second presentation defaults with 1..300 bounds and interval no greater than maximum age. These are engineering defaults, not source retention or product freshness policy.
- Shared static checks now require Node, catalogs and real Node module tests. CI pins the tested Node 25.2.1 baseline and setup-node v7.1.0 SHA, with package caching disabled. The [official setup-node release](https://github.com/actions/setup-node/releases/tag/v7.1.0) and `git ls-remote` supplied the exact action revision. CI's bounded job timeout is twenty minutes; the workflow itself was not run because no push was performed.
- No business schema, owner SQL, source/model operation, consumer reducer, browser storage or evidence snapshot cache changed. D1–D4 and each S10/S12/S15/S18/S20/S21/S26/S29 integration obligation are durable in local-review/architecture/instructions; the human S25/S35 checklist is separate from technical completion.

## Acceptance criteria addressed

| Criterion | Evidence |
| --- | --- |
| S04-A01 | `tools/check.py --static` runs catalog discovery and actual `node --test` before PostgreSQL preflight/static return. A temporary deliberately failing real Node test made that actual shared command exit 1; it was removed and the restored command passed all 49 Node tests. A PATH without Node made the same command exit 1 with the named prerequisite. Development and CI specify the tested baseline, without npm/build/CDN dependencies. |
| S04-A02 | Real-controller tests in `freshness.test.mjs` assert displayed-value clearing at exact/earlier deadlines, failed revalidation, delayed reads, old checked time, backward clocks, invalid metadata, invalidation, newer tombstone/older completion, healthy slow-read coalescing, two-read bound, key changes, close-before-dispatch, disposal, focus/navigation/explicit/timer triggers, persisted-page suspension/restoration and locale changes without renewal. Safe human draft/record state remains intact. Source-free status remains usable independently. |
| S04-A03 | Catalog tests reject missing KO keys, mismatched placeholders, unknown actual references and invalid/hidden dynamic references. `test_http_fed_actual_modules_locale_identity_and_real_owner_command` downloads the actual shipped modules over loopback, imports those bytes in Node, obtains real bootstrap and real new-brief HTML, and switches EN/KO through actual shell/locale modules and element contracts. It asserts unchanged controls, IDs, original prose, semantic values and both form/command request identity, localized text/accessibility and no restored loading status. Real HTTP tests reject foreign/duplicate Host/Origin, missing/wrong/duplicate CSRF, forged authority and malformed DTOs. The approved palette/structure is implemented; actual rendered/CJK/keyboard/language checks remain human work. |
| S04-A04 | `api.test.mjs` covers approved discriminators/fields, UTC validation, six retry kinds, fixed translated unknown errors, HTML/wrong-version/duplicate/malformed/nonfinite/oversized responses, same-origin/redirect refusal, CSRF, immutable new/exact-retry command identity and timeout with zero automatic reissue. The HTTP-fed command uses the same actual client/parser/context/HTTP path and public accounting owner, persisting the configured human. Python tests prove zero dispatch on malformed/forged/oversized/deep/duplicate requests, withheld governed receipts, bounded owner-expiry projection, safe post-effect output uncertainty, strict configuration/digest and production uninstalled commands. |

## Test results and verification evidence

| Command / proof | Result |
| --- | --- |
| `/opt/homebrew/bin/node --version` | `v25.2.1`. |
| `node tools/check_client.mjs` | 40 EN/KO keys and 43 actual references passed. |
| `node --test tests/client/*.test.mjs` | 49 passed, 0 failed/skipped/cancelled. |
| `uv run --locked python -m pytest tests/test_client_foundation.py tests/test_review.py tests/test_pilot_configuration.py -q` | 165 passed in 103.96 seconds. |
| `uv run --locked python .scratch/pilot-roadmap/implementor/S04-check-negative-proof.py`, invoking the actual shared static command through its virtualenv interpreter | Deliberately broken client test: shared command exit 1, 49 passed/1 expected failed. Missing Node: exit 1 with actionable prerequisite. Restoration: exit 0, 49 Node tests plus lint/docs/catalogs passed. Probe file was removed; no assertion was weakened. |
| `uv run --locked python tools/check.py` | Exit 0. Ruff, documentation/ERD/symlink checks, catalogs and all **49 Node tests** passed, followed by PostgreSQL preflight and **1078 Python tests passed in 743.57 seconds**. Run once to completion in this turn. |
| `git diff --check` | Passed after removing one trailing whitespace. |

All PostgreSQL suites run sequentially with external I/O simulated or loopback-only. The first focused iteration passed 47 Node and 161 Python cases; later added cases increased coverage to 49/165. Read-only inspection identified slow-read starvation, old checked-time renewal, governed receipt withholding, post-effect output classification, loading-label restoration and persisted-page lifecycle gaps before final verification; fixes and meaningful behavioral tests address them.

One negative-proof driver was initially launched with the system Python rather than `uv`, causing `ModuleNotFoundError: psycopg` before reaching the shared checks. That was an invocation error, not a product failure or valid negative proof. The driver was rerun under the locked virtual environment and produced the required before/restoration outcomes. Its raw invocation log remains local. No unrelated product failure was observed.

Final raw focused/static/negative/shared output is retained under this implementor directory. The technical checks do not establish actual browser enforcement, layout, responsive CJK, pointer/focus, language quality, live-provider readiness or human usefulness. The original full tool session `53077` completed with exit code 0. The reusable negative-proof artifact was also executed successfully after the shared run; the delivered application/test/doc tree matches the fully verified implementation commit; only owned proof/evidence records followed the full run.

## Remaining limitations or concerns

S04 intentionally ships no governed source API response because existing public readers omit complete expiry/frontier metadata. S10 must establish the first public ports and unconditional integration tests; each listed consumer inherits this obligation. No capture-age proxy or fabricated revision is used. Existing HTML bodies are not claimed lease-managed or fully bilingual.

Locale preservation is in-page only with explicit initial locale. Cross-navigation preference handling belongs to S10; consumer draft/selection continuity remains required as those screens land. No browser storage or source snapshots are introduced.

Human S25/S35 review must execute the supplied checklist for actual rendering, accessibility, CJK and EN/KO quality. Browser automation remains declined. CI configuration was updated but no remote CI run or push occurred. Real provider and named-human acceptance remain independent gates.

## Commit SHAs

- Implementation, tests, CI and aligned documentation are committed at `cb14b8b8295e7380d321cf58cadebced0bea4286`.
- Assigned comparison baseline is `5daaa14`; `31c62dc` is the coordinator's later scratch-only approval record.
- The resolved issue, final report, reusable negative proof and final raw evidence logs are committed separately. Its identifier is supplied in `worker_done`.

No push was performed.

## Implementor notes (private)

Model the Domain shaped the finite route/command identity/envelope contracts and generation-based controller. Boundary Discipline kept HTTP/DTO validation and source-free error projection at adapters, while public owners retain authority and persistence. Prove It Works shaped the downloaded-asset HTTP-fed Node test, real PostgreSQL attribution reads and actual shared-command failure probes. These principles were read during this session.

Both read-only architecture candidates favoured the progressive common shell over a second empty application. The chosen shape preserves existing controls and independent workflows while later consumers add their own reducers. Catalog/reference checks derive navigation and finite error/retry keys from the actual registries rather than a partial parallel key list. The approved missing-metadata split is documented as a real consumer obligation, not hidden completion of source freshness.
