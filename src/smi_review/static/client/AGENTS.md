# Shared client foundation

Own plain bundled ES modules for API transport, catalogs, shell locale updates and governed display scheduling. No build, CDN, downloaded font, browser storage or evidence snapshot cache. Server URLs and the single navigation.json registry own destinations; consumer reducers/screens belong to S15/S18/S21 and their owners.

API calls stay under the same origin `/api/v1`, reject redirects and bounded malformed responses, and send CSRF only on explicit commands. Prepare one immutable logical command/UUID; exact retries reuse it and changed input needs a new command. Never automatically retry commands, render raw server text, or treat allowed_actions as authority.

Catalogs use identical EN/KO keys and placeholders. Use literal translator keys, marked data-i18n attributes, navigation label/help keys or the finite ERROR_KEYS map. New dynamic maps require completeness discovery from the actual map, not a separate key subset. The catalog checker scans all client modules and server marks. Locale changes patch text/safe attributes and document language, preserving controls, original human values, semantic values, selection and request IDs. Legacy bodies remain explicitly English; source language is unchanged.

Freshness owns only semantic IDs, generations and metadata. Callers own governed rendering and must clear every dependent value on withhold. Missing lease metadata is unavailable. Use monotonic elapsed time, earliest deadline, bounded pending reads and disposed timers/listeners. Opaque frontiers are never ordered. Locale/failure cannot renew a lease. S10 must add public owner expiry/frontier ports before source-bearing responses; all consumers inherit it.

Use real Node module/state tests and HTTP-fed integration. Element-contract stubs do not establish browser/layout/CJK/accessibility quality. S25/S35 human checklists remain required; browser automation is declined.

`registry.mjs` is generated from `src/smi_review/api/codes.py` by `uv run --locked python tools/generate_client_registry.py`; do not edit it. It exports the API error codes, retry kinds and next actions. The client consumes the error codes (`ERROR_KEYS`, `errorText`), the retry kinds (`RETRY_KINDS`, `RETRY_KEYS`, `retryText`) and the next actions (the envelope check). An unknown code or retry kind shows the `error.unavailable` text; an envelope with an unknown retry kind or next action gives the synthesized `unavailable` envelope.
