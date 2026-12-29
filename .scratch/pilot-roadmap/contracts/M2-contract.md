# M2 contract

Lane: full (credential path, live-provider endpoint, protected files).

Status: before the plan gate. The rows hold the recommended option of each question M2-Q1 to M2-Q14 of `implementor/M2-plan-notes.md`. A different decision changes the rows that the question names.

base: set by the coordinator at implement time. "Installed" means the state at that base.

Source spec: `briefs/M2-llm-environment-names.md`, cited as "M2 §<section>" (§Outcome is "User outcome", R1 to R3 are the owner requirements, §Invariants, M2-A01 to M2-A06 are the acceptance items).

## Objective

The operator sets three environment variables for the model route: `LLM_API_KEY` (the credential), `LLM_MODEL` (the model name) and `LLM_ENDPOINT` (the address of the Responses endpoint). The provider stays OpenAI Responses. The documents, the examples and the templates use these names in place of `OPENAI_API_KEY`. (M2 §Outcome)

## Definitions used by this contract

- **Model references**: the two new optional keys `model_env` and `endpoint_env` of `[routes.model]`. Each holds the name of an environment variable, as `credential_env` does. The documents use the names `LLM_MODEL` and `LLM_ENDPOINT`.
- **Installed contract**: the values that `ResponsesRoute.document()` accepts in provider mode. Its one model is `gpt-5.4-mini-2026-03-17`.
- **Default endpoint**: `https://api.openai.com/v1/responses`.
- **Endpoint form**: a text of at most 200 ASCII characters: `https://`, a host, an optional `:port` and a path.
  - Host: labels of 1 to 63 characters from `a-z`, `0-9` and `-`, with no `-` at the start or end of a label, and one dot between labels.
  - Port: a decimal number from 1 to 65535 with no leading zero.
  - Path: one or more segments, each after one `/`, of the characters `A-Z`, `a-z`, `0-9`, `.`, `_`, `~` and `-`. No segment is `.` or `..`. The last segment is `responses`.
- **Endpoint text**: the endpoint form without the port when the port is 443.
- **Declared digest**: the digest of `PilotConfig.load` for a file with a model reference. **Resolved digest**: the digest after the resolution.
- **File F**: a valid provider file with `enabled = true`, `credential_env = "LLM_API_KEY"`, the installed contract table and no model reference. **File G**: file F with `model_env = "LLM_MODEL"` and `endpoint_env = "LLM_ENDPOINT"`, and no key `model` in the contract table.
- **Environment V**: `LLM_API_KEY` = `synthetic-test-key-not-a-real-credential`, `LLM_MODEL` = `gpt-5.4-mini-2026-03-17`, `LLM_ENDPOINT` = `https://gateway.example.com:8443/openai/v1/responses`.
- **Fake**: `EndpointConnection` (new file `tests/m2_support.py`), a connection factory that records the host, the port, the path, the headers and the body, and returns one scripted Responses body. A test sets it as the public attribute `connection_factory` of the composed transport. It opens no socket.

## Acceptance criteria

### AC1 — Model references (M2 R2, R3, §Invariants)

- `[routes.model]` accepts `model_env` and `endpoint_env`. Each value obeys the installed rule of an environment reference, else `invalid_secret_reference:routes.model.<key>`. No other route accepts them.
- Only a variable that the file names is read. The code holds no default variable name.
- A file with `model_env` has a contract table without the key `model`. Both together give `incompatible_model_source:routes.model`. `model_env` without a contract table gives `model_contract_required:routes.model`.
- The other keys of the contract table stay in the file, and the load checks them with the installed rules.
- A model reference with `mode = "simulated"` gives `incompatible_simulation:routes.model`.
- `PilotConfig.load` reads no environment variable.

### AC2 — Resolution at the start (M2 §Invariants, M2-A03, M2-A04)

- `compose` resolves each model reference one time, also for a disabled route, after the installed references.
- A variable that is absent or empty gives `missing_model_setting:<variable name>`.
- A value of `endpoint_env` outside the endpoint form gives `invalid_model_endpoint:<variable name>`.
- A value of `model_env` that is not the model of the installed contract gives `unsupported_model:<variable name>`.
- When two references fail, the model name comes first and the endpoint second.
- The error stops the start before a server, a dispatch or a database write. No error, output, log or `repr` holds the value.
- A later change of the environment has no effect on a composition that exists.

### AC3 — The one request (M2 §Invariants, M2-A02)

- `ResponsesHTTPTransport` accepts an optional endpoint. Without it, the endpoint is the default endpoint. A value outside the endpoint form gives `EvidenceError('model_endpoint_invalid')` at the construction.
- The request goes to the host, the port and the path of the endpoint. The connection factory gets the port only when it is not 443.
- The method, the headers, the body, the deadline, the byte limits, the refusal of a redirect and of a status other than 200, and the close do not change.
- The credential is in the `Authorization` header of this one request only. No second endpoint and no second model is used after a failure.

### AC4 — Model of the request (M2 R2, M2-A04)

- With `model_env`, the request, the check of the response and the stored configuration of each attempt use the resolved model.
- A response that names another model gives the installed result `meter_failure`.

### AC5 — Digest and readiness (M2 §Invariants, M2-A05)

- With a model reference, the digest input also holds the reference names, the endpoint text and the resolved model. Without a model reference, the digest does not change.
- The readiness document, `GET /readiness`, the source capability read and the runtime instance row use the resolved digest.
- With a model reference, the readiness row `model` also has these three keys. Without one, the row does not change.
  - `model`: the model of the route contract, or null when it is not resolved or no contract table exists.
  - `endpoint`: the endpoint text, or null when it is not resolved.
  - `endpoint_default`: true when the endpoint text equals the default endpoint, false for another endpoint, null when it is not resolved.
- When a reference is not resolved, readiness lists the error of AC2 in `missing_prerequisites` of the row `model` and shows the declared digest. The command exits 0, as installed.
- The credential is in no digest, readiness document, response, log or stored row.

### AC6 — Costs with another endpoint (M2 §Invariants)

- The scope rule (`openai`, `responses`, `weighted_token`, `provider_reported`), the usage checks, the settlement and the retained liability do not change with the endpoint.
- The documents state that `provider_reported` then means the usage that the configured endpoint reports.

### AC7 — Texts of the new codes (M2 M2-A05)

- `missing_model_setting`, `invalid_model_endpoint` and `unsupported_model` have a catalog text in EN and KO in the two installed prerequisite namespaces, `discovery.prerequisite` and `monitoring.prerequisite`.

### AC8 — Installed behaviour that stays (M2 §Invariants, M2-A01)

- Without a model reference, these stay equal: the digest, the readiness document, the errors, the request bytes, the headers, the host `api.openai.com`, the path `/v1/responses` and the stored rows. This holds also when the three variables are in the environment.
- A file that names `OPENAI_API_KEY` as `credential_env` continues to work.
- The mode without a file has no model route and reads none of the three variables.
- Each existing test passes with no edit.

### AC9 — Documents (M2 R1, M2-A06)

- The documents of the table "Documents" use `LLM_API_KEY`, `LLM_MODEL` and `LLM_ENDPOINT`. `OPENAI_API_KEY` is in no document, example or template.
- `.env.example` holds the three names as comment lines with no value.
- `tools/docs_freshness.py` and `tools/check_docs.py` pass.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C6.1 | Each document of `tests/fixtures/s29/base-configuration.json`, with environment V present | digests and readiness rows equal the recorded values | AC5, AC8 |
| E2 | C6.1 | File F, composed with environment V and `EndpointConnection`, one criteria interpretation | one `POST` to `api.openai.com`, no port argument, path `/v1/responses`; body and headers equal the base | AC3, AC8 |
| E3 | C6.5 | File F with `credential_env = "OPENAI_API_KEY"` and this variable set | starts; the header holds the value of this variable | AC8 |
| E4 | C6.1 | No file, with environment V | digest unchanged; no model route; no error | AC8 |
| E5 | C8.2 | File G, environment V, `EndpointConnection`, one criteria interpretation | one connection to `gateway.example.com`, port 8443, one `POST /openai/v1/responses`, `Authorization: Bearer synthetic-test-key-not-a-real-credential`, body `model` `gpt-5.4-mini-2026-03-17`; status `succeeded`; 1 call | AC3, AC4 |
| E6 | C5.1 | E5 for ranking, answer, positions and attitudes | the same host, port and path for each; 1 call for each | AC3 |
| E7 | C2.5 | File F with only `endpoint_env`; file G with only `model_env` | the file model with the resolved endpoint; the resolved model with the default endpoint | AC1, AC3 |
| E8 | C2.9 | `model_env` and the contract key `model`, with equal values and with different values | `incompatible_model_source:routes.model` for each, at the load | AC1 |
| E9 | C2.9 | `model_env` with no contract table, `enabled` true and false | `model_contract_required:routes.model` | AC1 |
| E10 | C2.9 | Each model reference with `mode = "simulated"` | `incompatible_simulation:routes.model` | AC1 |
| E11 | C3.5 | `endpoint_env` = `""`, `"a b"`, `"1A"`, `7`, a name of 129 characters | `invalid_secret_reference:routes.model.endpoint_env` for each | AC1 |
| E12 | C3.5 | `endpoint_env` in `[routes.x_recent]`; `endpoint = "https://api.openai.com/v1/responses"` in `[routes.model]` | `unknown_key:routes.x_recent`; `unknown_key:routes.model` | AC1 |
| E13 | C3.5 | A contract table with no key `model` and no `model_env` | `invalid_owner_configuration:routes.model.contract` (unchanged) | AC1, AC8 |
| E14 | C3.5 | File G with `max_input_tokens` 272001, or with another `model_version` | `invalid_owner_configuration:routes.model.contract` at the load | AC1 |
| E15 | C6.2 | `PilotConfig.load` of file G with an environment mapping that raises on each read | loads; 0 reads | AC1 |
| E16 | C3.5 | File G, `LLM_ENDPOINT` absent; empty; then the same for `LLM_MODEL` | `missing_model_setting:LLM_ENDPOINT`; `missing_model_setting:LLM_MODEL` | AC2 |
| E17 | C2.5 | E16 with `enabled = false` | the same errors | AC2 |
| E18 | C2.7 | Endpoint `https://api.openai.com/v1/responses`; `https://127.0.0.1:8443/v1/responses`; `https://localhost/responses`; port 65535; a text of 200 characters | accepted | AC2 |
| E19 | C3.5 | `http://api.openai.com/v1/responses`; `HTTPS://api.openai.com/v1/responses`; `api.openai.com/v1/responses` | `invalid_model_endpoint:LLM_ENDPOINT` | AC2 |
| E20 | C3.5 | `https://user:pass@api.openai.com/v1/responses`; `https://api.openai.com\@evil.example/v1/responses` | as E19 | AC2 |
| E21 | C3.5 | After `https://api.openai.com`: `/v1/responses?x=1`; `/v1/responses?`; `/v1/responses#a` | as E19 | AC2 |
| E22 | C3.5 | `https://api.openai.com`; and after it: `/v1`; `/v1/chat/completions`; `/v1/responses/` | as E19 | AC2 |
| E23 | C3.4 | After `https://api.openai.com`: `//v1/responses`; `/v1/../responses`; `/./v1/responses`; `/v1/%72esponses` | as E19 | AC2 |
| E24 | C3.3 | Ports `:0`, `:65536`, `:`, `:0443`, and a port of 5,000 digits | as E19 | AC2 |
| E25 | C3.5 | Hosts `API.openai.com`, `api.openai.com.`, `api..com`, `a_b.com`, `-a.com`, a label of 64 characters, `[::1]`, `쿠션.example` | as E19 | AC2 |
| E26 | C3.12 | A space before; a line feed after; `\r\nX: y` after; U+0000 inside | as E19 | AC2 |
| E27 | C3.6 | A valid form of 201 characters | as E19 | AC2 |
| E28 | C5.2 | `LLM_MODEL` = `gpt-5.5`; `gpt-5.4-mini`; `GPT-5.4-mini-2026-03-17`; the installed model with a space after it | `unsupported_model:LLM_MODEL` | AC2, AC4 |
| E29 | C2.4 | `LLM_API_KEY` absent, `LLM_MODEL` = `gpt-5.5` and `LLM_ENDPOINT` = `x`; then the same with `LLM_API_KEY` set | `missing_secret:LLM_API_KEY`; `unsupported_model:LLM_MODEL` | AC2 |
| E30 | C3.5 | `LLM_ENDPOINT` = `https://SENSITIVE-VALUE@h.example/v1/responses`, `LLM_MODEL` = `SENSITIVE-VALUE`, one at a time, through each entry point of E31 | `SENSITIVE-VALUE` is in no output, log, `repr` or exception text | AC2 |
| E31 | C6.1, C7.1 | File G with a `[runtime]` table and `LLM_ENDPOINT` = `https://api.openai.com/v1`, through `smi-review`, `smi-ingest migrate`, `smi-ingest set-cost-ceiling`, `smi-runtime tick` and `smi-ingest readiness`, as processes with `uv run --locked` | exit 1 with the text `invalid_model_endpoint:LLM_ENDPOINT`; exit 1 with the code and the prerequisite; exit 1 with `configuration_error`; exit 1 with the code; exit 0 with the prerequisite in the row `model`. No schema, row or directory is created | AC2, AC5 |
| E32 | C5.1 | Readiness of file G with environment V | `model` `gpt-5.4-mini-2026-03-17`, `endpoint` `https://gateway.example.com:8443/openai/v1/responses`, `endpoint_default` false, `live_acceptance` `unverified` | AC5 |
| E33 | C5.1 | E32 with `https://api.openai.com:443/v1/responses`, then without `:443` | `endpoint` `https://api.openai.com/v1/responses` and `endpoint_default` true for both; equal digests | AC5 |
| E34 | C2.5 | Readiness of file G with an invalid endpoint, then with an unsupported model | state `blocked`; the error of AC2 in the list; the unresolved value null (and `endpoint_default` null for the endpoint); the other value shown; the digest equals the declared digest | AC5 |
| E35 | C6.5 | The digest of file F; of file G with environment V; with another host; with another port; with another path; with the variable name `OTHER_ENDPOINT` and an equal value | six different digests | AC5 |
| E36 | C6.1 | File G with two different values of `LLM_API_KEY` | equal digests | AC5 |
| E37 | C6.7 | A server with file G and environment V; then the process environment changes `LLM_ENDPOINT` | `GET /readiness` equals the readiness command at the start; it does not change; the next request goes to the first endpoint | AC2, AC5 |
| E38 | C5.4 | One runtime tick and the source capability read with file G | both hold the resolved digest of E32 | AC5 |
| E39 | C2.9 | File G with `--schema` and `--dsn`, for two endpoints | the digests differ; the identity rule of `--dsn` stays | AC5 |
| E40 | C6.4 | File G through `EndpointConnection`: status 302 with a `Location`; status 404; a timeout; a lost connection | `transport_uncertain`; 1 connection to the configured host; no connection to `api.openai.com` or to the `Location` | AC3 |
| E41 | C3.5 | E5 with a response that names `gateway/gpt-5.4-mini`; with no usage; with `service_tier` `priority` | `meter_failure` for each, as installed | AC4, AC6 |
| E42 | C6.1 | E5 with a scope that has the provider `gateway` | `blocked`, `model_rate_classification_unavailable`; 0 connections | AC6 |
| E43 | C3.5 | `ResponsesHTTPTransport(endpoint=…)` with a value of E19 to E27, `7` or a bytes value | `model_endpoint_invalid`; 0 connections | AC3 |
| E44 | C5.1 | The credential through E5, E32, E40 and E41: stores, reads, logs, readiness, digest input | only the recorded `Authorization` header holds it | AC3, AC5 |
| E45 | C5.1 | The three codes in the EN and KO catalogs, in both namespaces | one text for each; `tests/test_discovery_display.py` and `tests/test_s20_client_display.py` pass with no edit | AC7 |
| E46 | C4.1, C4.4 | `git grep OPENAI_API_KEY` in `docs/`, `README.md`, `GLOSSARY.md`, `examples/`, `.env.example`, `src/` and `tools/` | 0 hits | AC9 |
| E47 | C4.3, C4.8 | The sentences about a fixed endpoint, a fixed host, no lookup of environment keys, secrets that do not change the digest, and "returns only" for `GET /readiness` | each names the default, the reference or the new keys | AC9 |
| E48 | C4.5 | The provider example of `docs/development.md`, loaded and composed by a test with environment V | loads; readiness lists only the missing local prerequisites | AC9 |
| E49 | C4.2 | The bound 200, the default endpoint, the three error codes and the two keys in the documents | each equals the code | AC9 |
| E50 | C4.1 | `python tools/docs_freshness.py` and `python tools/check_docs.py` on the tree | exit 0 | AC9 |

Catalog rows with no case in M2:

- C1 not applicable: M2 matches, splits and normalizes no human text.
- C2.1, C2.2, C2.3, C2.6, C2.8, C2.10, C2.11: M2 adds no filter, window, page or cursor.
- C3.1, C3.2, C3.7 to C3.11: M2 adds no parser of nested data, flag, stored read or cursor.
- C4.6, C4.7: the table "Existing tests" lists the pins.
- C5.3, C5.5, C5.6: one owner holds the endpoint form; no new display schema.
- C6.3, C6.6, C6.8 to C6.13: M2 adds no layout, command, page, clock rule or client reducer, and retires no route.
- C7.2 to C7.6: M2 starts no external program and exports no variable.
- C8.1, C8.3 to C8.6: general rules for the tests of all rows.

## Interfaces touched

- `smi_campaigns.responses`: `http.py` (`ResponsesHTTPTransport` with the optional endpoint, the owner of the endpoint form). `ResponsesRoute` and `execute_request` do not change.
- `smi_review.configuration`: `settings.py` (two keys, digest), `credentials.py` (three codes), `composition.py` (resolution), `readiness.py` (three keys of the row `model`).
- Client: `catalogs.mjs` only (12 texts and 3 map entries).
- `/api/v1`: no change of a route or a shape. `GET /readiness` and `smi-ingest readiness`: three additive keys with a model reference.
- Tables: no change. CLI: no new command or flag. Dependencies and import contracts: no change.
- Code lists: `incompatible_model_source`, `missing_model_setting`, `invalid_model_endpoint`, `unsupported_model`, `model_endpoint_invalid`.

### Documents

| Document | Text |
| --- | --- |
| `docs/development.md`, "Validated pilot configuration", "TOML version 1", "Exact secret references" | the two keys, the endpoint form with literal examples, the errors, the digest rule, one provider example with the three names |
| `docs/user-guide.md`, section 24 and 24.2 | the three names; the endpoint; the one supported model; no secret in the endpoint path |
| `docs/campaigns.md`, "Bounded natural-language interpretation" | the default host and path, and the configured endpoint |
| `docs/costs.md`, "Responses token measurement and provider provenance" | AC6 |
| `docs/source-integrations.md`, "Shared model transport contract", "Pilot file credentials" | the configured endpoint |
| `docs/local-review.md`, "Shared pilot configuration and readiness" | the three readiness keys |
| `docs/architecture.md`, the paragraphs about `compose` and `readiness` | the resolution and the resolved digest |
| `AGENTS.md` of `smi_review/configuration` and `smi_campaigns/responses` | the two keys, the resolution, the endpoint form |
| `.env.example` | the three names as comment lines |

## Out of scope

- A second provider, another API shape and a provider catalog.
- A change of the request, the response parsing, the usage mapping, the bounds and the cost rules.
- A second model in the installed contract.
- A rename of the variables of the other routes.
- A record of the endpoint in the stored configuration of an attempt.
- `http`, IPv6 literals, a proxy, a custom certificate authority and another authentication header.
- A live call and the S05 model probe row.

## Risk flags

- Migration/DDL: no.
- Auth/secrets/credentials/live provider: yes. The credential goes to the host that the operator configures. Tests use in-process fakes only.
- Public /api/v1 change: no. `GET /readiness`: three additive keys with a model reference.
- `tools/check.py`, CI, `pyproject.toml`, `uv.lock`, `conftest.py`: no change.
- Protected files that need the approval of the product owner:
  - `tools/docs_freshness_allowlist.toml`: the item `OPENAI_API_KEY` of `docs/user-guide.md` becomes `LLM_API_KEY`; two new items `LLM_MODEL` and `LLM_ENDPOINT` of the same document.
  - `src/smi_review/configuration/AGENTS.md` and `src/smi_campaigns/responses/AGENTS.md` (each `CLAUDE.md` is a link).
  - `.env.example`: three comment lines, appended without a read of the file.
- Files that S28 also names: `src/smi_review/configuration/readiness.py`, `src/smi_review/static/client/catalogs.mjs`, `docs/development.md`, `docs/user-guide.md`, `docs/costs.md`, `docs/source-integrations.md`, `docs/local-review.md` and `docs/architecture.md`. Each M2 edit is additive or changes only a sentence about the model route.
- Expected product diff size: about 120 to 200 lines without tests and documents.

### Existing tests

No existing test, helper or fixture changes. These tests reach a changed file or value and stay as they are:

| Test | What it pins | What keeps it |
| --- | --- | --- |
| `tests/test_criteria_interpretation.py:369` | the literal `OPENAI_API_KEY`, set and never read | the code reads no default name |
| `tests/test_criteria_interpretation.py:391-487`, `tests/test_ranked_recommendations.py:388-443` | host `api.openai.com`, path `/v1/responses`, a connection factory with `(host, *, timeout)` | AC3: no port argument for 443; E2 |
| `tests/test_s29_configuration.py:152-161`, `tests/fixtures/s29/base-configuration.json` | digests and full readiness rows | AC5, E1 |
| `tests/test_pilot_configuration.py:101-122,393-412,460-467,495-520` | reference errors, missing secrets, the digest rule | AC1, AC2 |
| `tests/test_operator_commands.py:384-436` | the readiness row `model` | AC5 |
| `tests/test_discovery_display.py:169-206,241-257` | the prerequisite codes, read from the source of `readiness` and `secret_errors`, equal the client map; each non-literal append is in a closed list | AC7; the three codes come through `secret_errors` |
| `tests/test_s20_client_display.py` | the same set for the monitoring map | AC7 |
| `tests/s22_support.py:197-217`, `tests/test_alert_investigations.py:37-58` | the guard replaces `ResponsesHTTPTransport.create` | the class and the method stay |
| `tests/test_h3_docs_freshness.py:1189-1196` | the real tree passes; at most 100 allowlist entries | E50 |
