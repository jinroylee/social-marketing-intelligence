# M2 round 1 summary (neutral)

Two parts. Part A: `5510b8e7..0c7c3b58`. Part B: `b2beb1b2..769909d8` (its base holds part A, S28 and D1 part A). Review head `769909d8a1677194ab34a204585abc01ba13edc9` on `integration/pilot-roadmap-b`.

- **Configuration.** `[routes.model]` can name environment variables with `model_env` and `endpoint_env`. `compose` resolves them one time. A wrong value stops the start with a code and the variable name.
- **Request.** The transport sends one POST to the configured base address plus `/responses`. The default address is `https://api.openai.com/v1`.
- **Marks.** A route has the mark `verified` or `operator_declared`.
- **Stored values.** Five features store `endpoint` and `model_contract` only when they are present. The digest and the two assessment keys cover them.
- **Reply.** `ResponsesHTTPTransport.create` returns a complete reply also when the server closes the connection. A status other than 200 gives `model_http_status_<number>`.
- **Reads and screens.** Readiness and MR8 show the resolved values. EN and KO texts exist.
- **Documents.** Eight documents, two `AGENTS.md` files, three comment lines in `.env.example`, one item removed from `tools/docs_freshness_allowlist.toml`.
- **Tests.** New: nine `tests/test_m2_*.py` files, `tests/m2_support.py`, `tests/fixtures/m2/`, `tests/client/m2-model.test.mjs`. Changed: `tests/test_s22_docs.py` (T1).
