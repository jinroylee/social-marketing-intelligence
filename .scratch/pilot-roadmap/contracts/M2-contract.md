# M2 contract

Lane: full (credential path, live-provider endpoint, protected files).

Status: after the plan gate and the gap merge. Binding decisions: `reviews/M2-constraints.md` (M2-C1 to M2-C5, M2-Q1 to M2-Q14, M2-G-Q1 to M2-G-Q6, M2-G-C1 to M2-G-C9). Gaps: `reviews/M2-contract-gaps.md` (G1 to G19). A constraint wins over this text.

base: set by the coordinator at implement time. "Installed" means the state at that base.

Source spec: `briefs/M2-llm-environment-names.md`, cited as "M2 §<section>" (§Outcome is "User outcome", R1 to R3 are the owner requirements, §Invariants, M2-A01 to M2-A06 are the acceptance items). M2-C2 replaces the allowlist rule of §Invariants and M2-A04.

## Objective

The operator sets three environment variables for the model route: `LLM_API_KEY` (the credential), `LLM_MODEL` (the model name) and `LLM_ENDPOINT` (the base address of the API). A change of `LLM_MODEL` selects another model with no code change. The provider stays OpenAI Responses. The documents, the examples and the templates use these names in place of `OPENAI_API_KEY`. (M2 §Outcome, M2-C2)

## Definitions used by this contract

- **Model references**: the two new optional keys `model_env` and `endpoint_env` of `[routes.model]`. Each holds the name of an environment variable, as `credential_env` does.
- **Default endpoint**: the base address `https://api.openai.com/v1`.
- **Base form**: one address that obeys these rules, after the removal of one slash at the end:
  - At most 200 characters. `https://`, a host, an optional `:port` and a path, and nothing else.
  - Host: labels of 1 to 63 characters from `a-z`, `0-9` and `-`, with no `-` at the start or end of a label, and one dot between labels.
  - Port: an ASCII decimal number from 1 to 65535 with no leading zero.
  - Path: one or more segments, each after one `/`, of the characters `A-Z`, `a-z`, `0-9`, `.`, `_`, `~` and `-`. No segment is `.` or `..`. The last segment is not `responses`.
- **Endpoint text**: the base form without the slash at the end, and without the port when the port is 443. The digest, readiness and the stored row use this text.
- **Name form**: 1 to 200 characters from U+0021 to U+007E.
- **Installed contract**: name `gpt-5.4-mini-2026-03-17`, contract version `openai-gpt-5.4-mini-2026-03-17:2026-10-20`, `max_input_tokens` 272000, `max_output_tokens` 1 to 10000, `cache_write_weight` equal to `input_weight` as a decimal number.
- **Mark**: `verified` when the resolved name and the file values equal the installed contract, else `operator_declared`.
- **Declared secrets**: the values of `database.url_env` and of each `credential_env` that the file names and that are present.
- **Declared digest**: the digest of `PilotConfig.load` for a file with a model reference. **Resolved digest**: the digest after the resolution.
- **File F**: a valid provider file with `enabled = true`, `credential_env = "LLM_API_KEY"`, no model reference and this contract table: `model` and `model_version` `gpt-5.4-mini-2026-03-17`, the installed contract version, `scope_id` `pilot-model`, `rate_version` `operator-rates-v1`, weights `"1"`, `"0.5"`, `"1"`, `"2"` (input, cached, cache write, output), `max_input_tokens` 272000, `max_output_tokens` 10000, `max_request_bytes` 1000000, `max_response_bytes` 1000000, `timeout_seconds` 30, `measurement_policy` `verified-model-context-v1`. The rates are synthetic.
- **File G**: file F with `model_env = "LLM_MODEL"` and `endpoint_env = "LLM_ENDPOINT"`, and without `model`, `model_version` and `model_contract_version`.
- **Base N**: `https://gateway.example.com:8443/openai/v1`.
- **Environment V**: `LLM_API_KEY` = `synthetic-test-key-not-a-real-credential`, `LLM_MODEL` = `gpt-5.5`, `LLM_ENDPOINT` = base N. **Environment W**: V with `LLM_MODEL` = `gpt-5.4-mini-2026-03-17` and `LLM_ENDPOINT` = the default endpoint.
- **Five features**: criteria interpretation, ranking, knowledge answer, controversy, semantic shift.
- **Fake**: `EndpointConnection` (new file `tests/m2_support.py`), a connection factory that records the host, the port argument, the path, the headers and the body, and returns one scripted Responses body. A test sets it as the public attribute `connection_factory` of the composed transport. It opens no socket.
- **Loopback server**: a real HTTP server on `127.0.0.1` with a port that the system selects (new file `tests/m2_support.py`). A connection factory gives an `http.client.HTTPConnection` to it. It counts the connections and the requests. Body R is a valid Responses body of at least 3000 bytes.

## Acceptance criteria

### AC1 — Model references (M2 R2, R3, §Invariants, M2-Q1, M2-Q2, M2-Q7)

- `[routes.model]` accepts `model_env` and `endpoint_env`. Each value obeys the installed rule of an environment reference, else `invalid_secret_reference:routes.model.<key>`. No other route accepts them.
- Only a variable that the file names is read. The code holds no default variable name.
- With `model_env`, the contract table accepts exactly these 12 keys: `scope_id`, `rate_version`, `input_weight`, `cached_weight`, `cache_write_weight`, `output_weight` (each above 0 and at most 1000), `max_input_tokens` (1 to 1000000), `max_output_tokens` (1 to 10000), `max_request_bytes` (1 to 1000000), `max_response_bytes` (1 to 1000000), `timeout_seconds` (1 to 30) and `measurement_policy` (`verified-model-context-v1`). A missing key or a value outside its rule gives `invalid_owner_configuration:routes.model.contract` at the load.
- `model_env` with one of `model`, `model_version` and `model_contract_version` in the table gives `incompatible_model_source:routes.model`. `model_env` without a contract table gives `model_contract_required:routes.model`.
- A model reference that names the variable of `database.url_env` or of a `credential_env` gives `secret_in_model_setting:routes.model.<key>` at the load.
- A model reference with `mode = "simulated"` gives `incompatible_simulation:routes.model`.
- `PilotConfig.load` reads no environment variable.

### AC2 — Resolution at the start (M2 §Invariants, M2-A03, M2-Q9, M2-G-C2, M2-G-C3)

- `compose` resolves each model reference one time, also for a disabled route, after the installed references.
- The first failure stops the start. The model name comes before the endpoint. For each variable the checks run in this order:
  1. Absent or empty: `missing_model_setting:<variable name>`.
  2. The value contains the value of a declared secret: `secret_in_model_setting:<variable name>`.
  3. Outside the name form: `invalid_model_name:<variable name>`. Outside the base form: `invalid_model_endpoint:<variable name>`.
- No model name in the name form is refused. The code `unsupported_model` does not exist.
- The error stops the start before a server, a dispatch or a database write. No error, output, log or `repr` holds the value.
- A later change of the environment has no effect on a composition that exists.

### AC3 — The one request (M2 §Invariants, M2-A02, M2-C1)

- `ResponsesHTTPTransport` accepts an optional `endpoint` in the base form. Without it, the endpoint is the default endpoint. Another value gives `EvidenceError('model_endpoint_invalid')` at the construction.
- The request goes to the host and the port of the endpoint, and to its path with `/responses` added. The connection factory gets the port only when it is not 443.
- The method, the headers, the body, the deadline, the byte limits, the refusal of a redirect and of a status other than 200, and the close do not change. AC11 gives the read of the reply and the reason of a refused status.
- The credential is in the `Authorization` header of this one request only. No second endpoint and no second model is used after a failure.

### AC4 — Model of the request (M2 R2, M2-C2, M2-Q3, M2-G-C4)

- With `model_env`, the request, the check of the response and the stored configuration of each attempt use the resolved name. `model_version` is the resolved name. `model_contract_version` is the installed text for `verified` and null for `operator_declared`.
- With `model_env`, bounds or weights outside the installed contract give the mark `operator_declared` and not a refusal.
- Without `model_env`, the installed contract stays a condition: `invalid_owner_configuration:routes.model.contract` at the load and `model_verified_bounds_unavailable` in `ResponsesRoute.document()`.
- `measurement_policy` stays `verified-model-context-v1` for each mark.
- A response that names another model gives the installed result `meter_failure`.

### AC5 — Stored values (M2-Q11, M2-G-Q2, M2-G-Q6, M2-G-C1)

- The stored `configuration` of each of the five features has these keys, with equal names in all five:
  - `endpoint`: the endpoint text. The key is present only when the endpoint is not the default endpoint.
  - `model_contract`: the text `operator_declared`. The key is present only for this mark.
- The two keys are in the row from the claim on, in all five features, and no later update removes them:
  - Controversy and shift: the claim holds `ResponsesRoute.configuration()`, as installed.
  - Criteria, ranking with a candidate and answer with a fact: when one of the two keys is present, the claim holds `document()` and the installed method values of the feature, with `model_status` `not_requested` where the feature has this key. When no key is present, the claim is the installed one.
  - A ranking with no candidate and an answer with no fact call no model and have neither key.
- `ResponsesRoute` gets two optional fields with these names and the default null. `ResponsesRoute.configuration()` returns the installed fields, and each of the two fields only when it is not null. `document()` and these places use it:
  - the entry `model` of the digest input in `configuration/settings.py`;
  - the controversy key in `semantic/store.py`;
  - the shift key in `semantic/shift/store.py`.
- The accepted keys of `[routes.model.contract]` do not include the two fields: `unknown_key:routes.model.contract`.
- Thus a non-default endpoint and the mark `operator_declared` are part of the controversy key and of the shift key. The keys of the other three features do not change.
- The credential is in no stored row.

### AC6 — Digest and readiness (M2 §Invariants, M2-A05, M2-Q10, M2-G-Q5)

- With a model reference, the digest input also holds the reference names, the endpoint text (the default endpoint included) and the resolved name. Without a model reference, the digest does not change.
- The readiness document, `GET /readiness`, the source capability read and the runtime instance row use the resolved digest.
- With a model reference, the readiness row `model` also has these four keys. Without one, the row does not change.
  - `model`: the model name, or null when it is not resolved or no contract table exists.
  - `endpoint`: the endpoint text, or null when it is not resolved. With only `model_env`, it is the default endpoint.
  - `endpoint_default`: true for the default endpoint, false for another endpoint, null when it is not resolved.
  - `model_contract`: `verified`, `operator_declared`, or null when the name is not resolved. With only `endpoint_env` and a contract table, it is `verified`.
- When a reference is not resolved, readiness lists the error of AC2 in `missing_prerequisites` of the row `model` and shows the declared digest. The list does not hold `model_contract_required`, and the cost checks run with the file values. The command exits 0, as installed.
- The credential is in no digest, readiness document, response or log.

### AC7 — Costs (M2 §Invariants, M2-Q4, M2-G-C5)

- The scope rule (`openai`, `responses`, `weighted_token`, `provider_reported`, equal `rate_version`), the usage checks, the settlement and the retained liability do not change with the endpoint or the model.

### AC8 — Texts and the screen (M2-A05, M2-G-Q3)

- `missing_model_setting`, `secret_in_model_setting`, `invalid_model_name` and `invalid_model_endpoint` have a text in EN and KO in the two installed prerequisite namespaces, `discovery.prerequisite` and `monitoring.prerequisite`.
- MR8 of controversy and of semantic shift gives `endpoint` and `model_contract` in `configuration` when the row has them. The page shows each one with a field label and shows `operator_declared` as a text, in EN and KO. Another stored value of `model_contract` is the installed unreadable value.
- No other browser read changes.

### AC9 — Installed behaviour that stays (M2 §Invariants, M2-A01, M2-Q6)

- Without a model reference, these stay equal: the digest, the readiness document, the errors, the request bytes, the headers, the host `api.openai.com`, the path `/v1/responses`, the stored rows and the assessment keys. This holds also when the three variables are in the environment.
- A file that names `OPENAI_API_KEY` as `credential_env` continues to work.
- The mode without a file has no model route and reads none of the three variables.
- Each read of a row without the two keys stays equal.
- AC11 applies to each file and is the one exception to this AC.
- Each existing test passes with no edit, except the entry T1 of "Existing tests that change".

### AC10 — Documents (M2 R1, M2-A06, M2-C3, M2-C4, M2-G-C5, M2-G-C6)

- The documents of the table "Documents" hold the text that the table names. `OPENAI_API_KEY` is in no document, example or template.
- `.env.example` gets three comment lines at its end, with the three names and no value.
- The new and changed sentences do not have the words `every`, `never`, `always` and `both`.
- `tools/docs_freshness.py` and `tools/check_docs.py` pass.

### AC11 — The reply of the provider (M2-G-C8, M2-G-C9)

- `ResponsesHTTPTransport.create` returns each complete reply with status 200 that arrives within the deadline and the byte limit. This holds with `Content-Length`, with chunked encoding and with an end at the close of the connection, and when the server closes the connection and when it does not.
- A reply that ends before its `Content-Length` or before its last chunk is not complete: `transport_uncertain`, `model_transport_outcome_unknown`.
- The deadline applies to the full reply. The byte limit, the one connection, the one request and the close stay.
  - Amendment M2-C8 (round 1, C2): the limit covers the time from the first byte that is sent to the last byte that is received, also with a TLS socket. The clock starts before the connect, as installed (M2-C9). Thus the time of DNS, connect and the TLS handshake counts. M2 adds no separate limit that stops these steps.
- A status other than 200 gives `transport_uncertain` with the reason `model_http_status_<number>`, where `<number>` is the status with three digits. This holds for each of the five features. The reservation stays held, and there is no retry.
- No body, header or credential of such a reply is in a row, read, log, output or exception text.
- Each other failure of the transport keeps `model_transport_outcome_unknown`.
- MR7, MR8 and the conversation answer show the reason as one text with the number, in EN and KO. The campaign screens show the code, as installed.
- The code sets `CONTROVERSY_REASONS` and `COST_CODES`, and the catalog keys with the prefixes `monitoring.storedReason.` and `conversation.answerReason.`, do not change. The two new keys are `monitoring.value.modelHttpStatus` and `conversation.value.modelHttpStatus`.

## Edge-case table

"Refused" in E20 to E28 means `invalid_model_endpoint:LLM_ENDPOINT`. Each value there breaks only the rule of its row.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C6.1 | Each document of `tests/fixtures/s29/base-configuration.json`, with environment V present | digests and readiness rows equal the recorded values | AC6, AC9 |
| E2 | C6.1 | File F, composed with environment V and `EndpointConnection`, one criteria interpretation | one `POST` to `api.openai.com`, no port argument, path `/v1/responses`; body and headers equal the base | AC3, AC9 |
| E3 | C6.5 | File F with `credential_env = "OPENAI_API_KEY"` and this variable set | starts; the header holds the value of this variable | AC9 |
| E4 | C6.1 | No file, with environment V | digest unchanged; no model route; no error | AC9 |
| E5 | C8.2 | File G, environment V, `EndpointConnection`, one criteria interpretation | one connection to `gateway.example.com`, port 8443, one `POST /openai/v1/responses`, `Authorization: Bearer synthetic-test-key-not-a-real-credential`, body `model` `gpt-5.5`; status `succeeded` | AC3, AC4 |
| E6 (G2) | C5.1 | E5 for each of the five features; then SQL on the five `configuration` columns | 1 call each, to the same host, port and path. Each row: `endpoint` = base N, `model_contract` `operator_declared`, `model` and `model_version` `gpt-5.5`, `model_contract_version` null | AC3, AC4, AC5 |
| E7 (G3) | C6.4 | Each of the five features of E6, with the process stopped after the claim; then the reads of the three `in_progress` rows of criteria, ranking and answer | the `in_progress` row holds the two values of E6; each read is readable | AC5 |
| E8 | C2.5 | File F with only `endpoint_env` and base N; file G with only `model_env` and `gpt-5.5` | stored `endpoint` = base N and no key `model_contract`; stored `model_contract` and no key `endpoint`, request to `api.openai.com` | AC1, AC5 |
| E9 (G1) | C6.5 | Controversy and shift rows saved at the base with file F. Then file F with a new request ID and with the old one | `duplicate`, 0 calls, for each; equal `assessment_digest`; equal configuration digest | AC5, AC9 |
| E10 (G1) | C6.5 | File F; window `00000000-0000-4000-8000-000000000001`, baseline `00000000-0000-4000-8000-000000000002`. Controversy: threshold (1, 1), `bounded-quality-controversy-live-page-v1`. Shift: definition (5, 25, 20, 10), `coded-negative-share-shift-live-page-v1` | `assessment_digest` `d47d2d530d344065ec2bcfaa7ce89d466969aa25902ff946bf37513ded9b253b`; `b470f8d5a548c1b330bb88ad458650d68522b948d530ac5e761d9f5084222682` (recorded at `c59a7e8d`) | AC5, AC9 |
| E11 (G11) | C6.5 | The windows of E9, then file G with environment W | `duplicate`, 0 calls. For a new window, the stored row of each of the five features equals the row of file F, byte for byte | AC4, AC5 |
| E12 | C6.5 | A window with a saved result of file G and environment W; then `LLM_ENDPOINT` = base N, with a new request ID and with the old one | a new assessment with 1 call; `semantic_request_conflict` with 0 calls | AC5 |
| E13 (G10) | C2.9 | `model_env` with `model`; with `model_version`; with `model_contract_version`; one at a time | `incompatible_model_source:routes.model` for each, at the load | AC1 |
| E14 | C2.9 | `model_env` with no contract table, `enabled` true and false; each model reference with `mode = "simulated"` | `model_contract_required:routes.model`; `incompatible_simulation:routes.model` | AC1 |
| E15 | C3.5 | `endpoint_env` = `""`, `"a b"`, `"1A"`, `7`, a name of 129 characters; `endpoint_env` in `[routes.x_recent]`; `endpoint` in `[routes.model]`; `endpoint` and `model_contract` in the contract table | `invalid_secret_reference:routes.model.endpoint_env` for the first five; `unknown_key:routes.x_recent`; `unknown_key:routes.model`; `unknown_key:routes.model.contract` for the last two | AC1, AC5 |
| E16 (G4) | new (secret) | `model_env`, then `endpoint_env`, with the name of the model `credential_env`, of `database.url_env` and of the `credential_env` of `x_recent` | `secret_in_model_setting:routes.model.model_env`; `secret_in_model_setting:routes.model.endpoint_env`; no value in the output | AC1 |
| E17 | C6.2 | `PilotConfig.load` of file G with an environment mapping that raises on each read | loads; 0 reads | AC1 |
| E18 | C3.5, C2.5 | File G, `LLM_ENDPOINT` absent, then empty; the same for `LLM_MODEL`; then all with `enabled = false` | `missing_model_setting:LLM_ENDPOINT`; `missing_model_setting:LLM_MODEL`; the same errors | AC2 |
| E19 (G12, G13) | C2.7 | `https://api.openai.com/v1`; with one `/` at the end; with `:443`; base N; `https://127.0.0.1:8443/v1`; `https://localhost/v1`; ports 1 and 65535; a label of 63 characters; `https://gateway.example.com/responses-api/v1`; `https://gateway.example.com/v1/responses/eu`; a base of 200 characters, with and without one more `/` | accepted. The first three have the endpoint text `https://api.openai.com/v1` | AC2 |
| E20 (G13) | C3.5 | `https://api.openai.com/v1/responses`; `https://api.openai.com/v1/responses/`; `https://gateway.example.com/responses` | refused | AC2 |
| E21 (G14) | C3.5 | `https://api.openai.com`; `https://api.openai.com/`; `https://gateway.example.com:8443` | refused | AC2 |
| E22 | C3.5 | `http://api.openai.com/v1`; `HTTPS://api.openai.com/v1`; `api.openai.com/v1` | refused | AC2 |
| E23 | C3.5 | `https://user:pass@api.openai.com/v1`; `https://user@api.openai.com/v1`; `https://api.openai.com\@evil.example/v1` | refused | AC2 |
| E24 | C3.5, C3.4 | After `https://api.openai.com`: `/v1?x=1`; `/v1?`; `/v1#a`; `/v1//`; `//v1`; `/v1/../v2`; `/./v1`; `/v1/..`; `/%761` | refused | AC2 |
| E25 | C3.3 | Between `https://api.openai.com` and `/v1`: `:0`, `:65536`, `:`, `:0443`, `:٤٤٣`, a port of 5,000 digits | refused | AC2 |
| E26 | C3.5 | Hosts before `/v1`: `API.openai.com`, `api.openai.com.`, `api..com`, `a_b.com`, `-a.com`, `a-.com`, a label of 64 characters, `[::1]`, `쿠션.example` | refused | AC2 |
| E27 | C3.12 | The default endpoint with a space before; a line feed after; `\r\nX: y` after; U+0000 inside; `\udcff` after | refused | AC2 |
| E28 | C3.6 | A base of 201 characters | refused | AC2 |
| E29 (G6) | C3.12, C3.6 | `LLM_MODEL` = 201 characters; `gpt-5.5` and a line feed; `gpt-5.5` and a space; one space; U+0000; `\udcff` | `invalid_model_name:LLM_MODEL` for each | AC2 |
| E30 (G7) | C2.7, C5.1 | `LLM_MODEL` = `gpt-5.5`; `openai/gpt-5.5`; `ft:gpt-5.4-mini:org::id`; 200 characters; then `git grep unsupported_model` in `src/` | each starts; 0 hits | AC2, AC4 |
| E31 (G5) | new (secret) | `LLM_MODEL` = the value of `LLM_API_KEY`; `LLM_ENDPOINT` = `https://gateway.example.com/<value of LLM_API_KEY>/v1`; `LLM_ENDPOINT` = the value of `LLM_API_KEY` | `secret_in_model_setting:LLM_MODEL`; `secret_in_model_setting:LLM_ENDPOINT` for the last two; no row; no value in the output, the digest input and readiness | AC2 |
| E32 | C2.4 | `LLM_API_KEY` absent, `LLM_MODEL` = one space, `LLM_ENDPOINT` = `x`; then `LLM_API_KEY` set; then `LLM_MODEL` = `gpt-5.5` | `missing_secret:LLM_API_KEY`; `invalid_model_name:LLM_MODEL`; `invalid_model_endpoint:LLM_ENDPOINT` | AC2 |
| E33 | C3.5 | `LLM_ENDPOINT` = `https://SENSITIVE-VALUE@h.example/v1`, `LLM_MODEL` = `SENSITIVE VALUE`, one at a time, through each entry point of E34 | neither text is in an output, log, `repr` or exception text | AC2 |
| E34 | C6.1, C7.1 | File G with a `[runtime]` table and `LLM_ENDPOINT` = `https://api.openai.com`, through `smi-review`, `smi-ingest migrate`, `smi-ingest set-cost-ceiling`, `smi-runtime tick` and `smi-ingest readiness`, as processes with `uv run --locked` | exit 1 with the text `invalid_model_endpoint:LLM_ENDPOINT`; exit 1 with the code and the prerequisite; exit 1 with `configuration_error`; exit 1 with the code; exit 0 with the prerequisite in the row `model`. No schema, row or directory is created | AC2, AC6 |
| E35 (G8) | C2.7 | `LLM_MODEL` = the installed name and one change of file G at a time: `max_input_tokens` 272000, 271999, 272001; `max_output_tokens` 1, 10000; `cache_write_weight` `"1.0"`, `"1.25"` | `verified`, `operator_declared`, `operator_declared`; `verified`, `verified`; `verified`, `operator_declared`. Each starts | AC4 |
| E36 (G8) | C2.7 | File G with `max_input_tokens` 1000001; `max_output_tokens` 10001; `measurement_policy` of the simulated mode; no `rate_version` | `invalid_owner_configuration:routes.model.contract` at the load for each | AC1 |
| E37 (G9) | C6.5 | File F with `max_input_tokens` 10000; without `model_contract_version`; without `model`. A `ResponsesRoute` that Python builds in the first two forms | `invalid_owner_configuration:routes.model.contract` at the load; `blocked` with `model_verified_bounds_unavailable`, 0 connections | AC4, AC9 |
| E38 | C5.1 | Readiness of file G: environment V; environment W; W with `:443` | V: `model` `gpt-5.5`, `endpoint` = base N, `endpoint_default` false, `model_contract` `operator_declared`, `live_acceptance` `unverified`. W: `endpoint` `https://api.openai.com/v1`, `endpoint_default` true, `model_contract` `verified`. The last two have equal digests | AC6 |
| E39 | C2.5 | Readiness of file F with only `endpoint_env`; of file G with only `model_env` | `model_contract` `verified`; `endpoint` `https://api.openai.com/v1` and `endpoint_default` true | AC6 |
| E40 (G19) | C6.6, C2.5 | Readiness of file G, `enabled` true, valid cost scope: `LLM_MODEL` absent; then `LLM_ENDPOINT` = `x` | `missing_model_setting:LLM_MODEL` in the list, no `model_contract_required`, no cost code; `model` and `model_contract` null. Then `invalid_model_endpoint:LLM_ENDPOINT`; `endpoint` and `endpoint_default` null. The other values are shown; state `blocked`; the digest is the declared digest | AC6 |
| E41 (G19) | C6.6 | E40 with a cost scope that has another `rate_version` | `cost_scope_contract_mismatch` is also in the list | AC6 |
| E42 | C6.5 | The digest of file F; of file G with environment V; with another host; with another port; with another path; with another model; with the variable name `OTHER_ENDPOINT` and an equal value | seven different digests | AC6 |
| E43 | C6.1 | File G with two different values of `LLM_API_KEY`; with base N and with base N and one `/` | equal digests for each pair | AC6 |
| E44 | C6.7 | A server with file G and environment V; then the process environment changes the three variables | `GET /readiness` equals the readiness command at the start and does not change; the next request goes to base N with the first model | AC2, AC6 |
| E45 | C5.4 | One runtime tick and the source capability read with file G | each holds the resolved digest of E38 | AC6 |
| E46 | C2.9 | File G with `--schema` and `--dsn`, for two endpoints | the digests differ; the identity rule of `--dsn` stays | AC6 |
| E47 | C6.4 | File G through `EndpointConnection`: status 302 with a `Location`; status 404; a timeout; a lost connection | `transport_uncertain`; 1 connection to the configured host; no other host. The reasons are those of AC11 | AC3, AC11 |
| E48 (G15) | C5.2 | `LLM_MODEL` = `gpt-5.4-mini`, the answer names `gpt-5.4-mini-2026-03-17`; then another feature on the same scope; then the same after reconcile and recover | `meter_failure`, 1 connection; `blocked`, `cost_coverage_unavailable`, 0 connections; 1 connection | AC4, AC7 |
| E49 (G16) | C5.2 | E5 with an answer with no `usage`; no `cache_write_tokens`; no `service_tier`; `service_tier` `priority`; then a second attempt | `meter_failure` for each; the block of E48 | AC7 |
| E50 (G17) | new (cost) | One scope with `rate_version` `operator-rates-v1`; one attempt with the installed name, then one with `LLM_MODEL` = `gpt-5.5` | the second is admitted and settled with the same `rate_version` and the weights of the file | AC7 |
| E51 | C6.1 | E5 with a scope that has the provider `gateway` | `blocked`, `model_rate_classification_unavailable`; 0 connections | AC7 |
| E52 | C3.5 | `ResponsesHTTPTransport(endpoint=…)` with `https://api.openai.com/v1`; `https://api.openai.com/v1/responses`; each other value of E20 to E28; `7`; a bytes value; null | path `/v1/responses`; `model_endpoint_invalid` for each other value; 0 connections | AC3 |
| E53 | C5.1 | The credential through E5, E6, E38, E47 and E48: stores, reads, logs, readiness, digest input | only the recorded `Authorization` header holds it | AC5, AC6 |
| E54 | C5.1 | The four codes in the EN and KO catalogs, in each namespace | one text for each; `tests/test_discovery_display.py` and `tests/test_s20_client_display.py` pass with no edit | AC8 |
| E55 | C5.1 | MR8 and its page for the controversy and shift rows of E6, in EN and KO; the same with stored `model_contract` `x` | `configuration` has `endpoint` = base N and `model_contract` `operator_declared`; the page shows two labels, the address and the mark text. `x`: the unreadable value | AC8 |
| E56 (G18) | C3.7, C6.5 | Each read of an attempt saved before M2 and of an attempt of file F: MR8, the campaign, comparison and conversation reads, the older reads and the quality packet | byte-equal to the base: no key `endpoint`, no key `model_contract`, no unreadable value, no text `verified` for the mark | AC5, AC9 |
| E57 | C5.1 | The campaign, comparison and conversation reads of the rows of E6; a quality packet of an answer of E6 | the reads have no new key; the packet holds `endpoint` and `model_contract` | AC8 |
| E58 | C4.1, C4.4 | `git grep OPENAI_API_KEY` in `docs/`, `README.md`, `GLOSSARY.md`, `examples/`, `.env.example`, `src/` and `tools/` | 0 hits | AC10 |
| E59 | C4.3, C4.8 | Each sentence of the column "False sentence" of the table "Documents" | it is gone or it names the default or the condition | AC10 |
| E60 | C4.5 | The provider example of `docs/development.md`, loaded and composed by a test with environment V | loads; readiness lists only the missing local prerequisites | AC10 |
| E61 | C4.2 | The bound 200, the default endpoint, the codes, the two keys, the two stored keys and the four readiness keys in the documents | each equals the code | AC10 |
| E62 (G15, G16, G17) | C4.1 | `docs/user-guide.md` and `docs/costs.md` | they hold the facts of the table "Documents" for a paid failure, the reported fields and a new cost scope | AC10 |
| E63 | C4.1 | `python tools/docs_freshness.py` and `python tools/check_docs.py` on the tree | exit 0 | AC10 |
| E64 | C6.4 | Criteria, ranking and answer of E6 with the transport disabled; a ranking with no candidate and an answer with no fact | `blocked`, `model_live_disabled`, and the row holds the two values; neither key in the last two rows | AC5 |
| E65 | C8.2 | Loopback server, body R, timeout 5 s, limit 100000: `Content-Length` and chunked, each with and without a close by the server; no length and a close | 5 replies returned byte for byte; 1 connection and 1 request each | AC11 |
| E66 | C6.4 | Loopback server: `Content-Length` 3010 and 100 bytes, then a close; one chunk with no last chunk, then a close; a close with no reply; an attempt of a criteria interpretation for each | no bytes returned; `transport_uncertain`, `model_transport_outcome_unknown`; the reservation stays held | AC11 |
| E67 | C2.7 | Loopback server with a close: the byte limit equal to the length of body R; one byte less | returned; `meter_failure`, as installed for `ResponseBoundExceeded` | AC11 |
| E68 | C6.4 | Loopback server, timeout 2 s: a part of body R each 0.5 s for more than 2 s; headers and then no byte | `transport_uncertain`, `model_transport_outcome_unknown`, after 2 to 3 s; 1 connection | AC11 |
| E69 | C5.2 | Loopback server: status 302 with a `Location`, 400, 401, 404, 429, 500 and 599, body `SENSITIVE-BODY`, header `X-Test: SENSITIVE-HEADER`; one criteria interpretation each. Then 429 for each of the five features, and the same request ID again | `transport_uncertain`, `model_http_status_302` to `model_http_status_599`; 1 connection; the reservation stays held; no `SENSITIVE` text in the rows, reads, logs and output. The second request makes 0 connections | AC11 |
| E70 | C5.1 | MR7, MR8 and the conversation answer with `model_http_status_429`, in EN and KO; the same with `model_http_status_x`, `model_http_status_4290` | one text that holds `429`; the installed text for an unknown code | AC11 |
| E71 | C5.1 | E65 with a close, one attempt of file F for each of the five features, body of the feature | `succeeded`; the operation is settled | AC11 |

Catalog rows with no case in M2:

- C1 not applicable: M2 matches, splits and normalizes no human text.
- C2.1, C2.2, C2.3, C2.6, C2.8, C2.10, C2.11: M2 adds no filter, window, page or cursor.
- C3.1, C3.2, C3.8 to C3.11: M2 adds no parser of nested data, flag or cursor.
- C4.6, C4.7: the section "Existing tests" lists the pins.
- C5.3, C5.5, C5.6: one owner holds each form; the two leaves join one installed display schema.
- C6.3, C6.8 to C6.13: M2 adds no command, page, clock rule or client reducer, and retires no route.
- C7.2 to C7.6: M2 starts no external program and exports no variable.
- C8.1, C8.3 to C8.6: general rules for the tests of all rows.

## Interfaces touched

- `smi_campaigns.responses`: `http.py` (`ResponsesHTTPTransport(endpoint=…)`, the owner of the base form); `__init__.py` (`ResponsesRoute` with two optional fields and `configuration()`, the rule of `document()`; `execute_request` with the reason of AC11).
- `smi_review.configuration`: `settings.py` (two keys, contract keys, digest), `credentials.py` (four codes in `secret_errors`), `composition.py` (resolution), `readiness.py` (four keys of the row `model`).
- `smi_monitoring.semantic`: `store.py` and `shift/store.py` (the key and the claim use `ResponsesRoute.configuration()`).
- `smi_campaigns/store.py` (criteria, ranking) and `smi_assistant/store.py` (answers): the claim of AC5.
- `smi_review.monitoring_reads`: two readers in `CONFIGURATION`.
- Client: `catalogs.mjs` (per language: 8 prerequisite texts, 2 field labels, 1 mark text, 2 texts of AC11; 4 entries of `DISCOVERY_PREREQUISITE_TEXT`; the code kind of `createDisplay` and the answer reason with the number of AC11), `monitoring-display.mjs` (2 leaves of `MODEL_CONFIGURATION`; the map of the mark is outside `MONITORING_MAPS`; the reason of MR7, controversy and shift).
- `/api/v1`: no route change. MR8: two additive keys in `configuration`. `GET /readiness` and `smi-ingest readiness`: four additive keys with a model reference.
- Tables: no change. CLI: no new command or flag. Dependencies and import contracts: no change.
- Code lists: `incompatible_model_source`, `secret_in_model_setting`, `missing_model_setting`, `invalid_model_name`, `invalid_model_endpoint`, `model_endpoint_invalid`, `model_http_status_<number>`.

### Documents

| Document | Text | False sentence (lines at `c59a7e8d`) |
| --- | --- | --- |
| `docs/development.md`, "Validated pilot configuration", "TOML version 1", "Exact secret references" | the two keys, the 12 contract keys, the base form with the literal examples `https://api.openai.com/v1` (accepted) and `https://api.openai.com/v1/responses` (refused), the codes, the digest rule, one provider example. The variable names have the form `model_env = "LLM_MODEL"` | `:316` "uses the exact supported snapshot", "Configuration cannot make it broader"; `:337`; `:433` |
| `docs/user-guide.md`, sections 24 and 24.2 | the three names; use the exact dated name; check the bounds, the weights, `unit_rate` and `rate_version`; no secret in the address. The endpoint must report the model name, `service_tier` `default`, and the input, output, total, cached, `cache_write_tokens` and reasoning counts. A response without them, or with another name, is paid, gives `meter_failure` and blocks each later call of the scope until the operator reconciles and recovers the meter | `:1587-1597` the one accepted contract, "need a change to the code or the contract", "The fixed HTTPS transport" |
| `docs/campaigns.md`, "Bounded natural-language interpretation" | the default host and path, the configured base address, the two marks, the reason of a status other than 200 (`:397`) | `:383-396` "fixed endpoint", "supports the explicitly selected snapshot", "must declare the full 272,000 input bound", "an unsupported model", the cache-write weight |
| `docs/costs.md`, "Responses token measurement and provider provenance" | `provider_reported` is the usage that the configured endpoint reports; the meter block of the user guide; a model with other rates needs a new cost scope | `:261`, `:275` |
| `docs/monitoring.md`, the model call of controversy | the configured contract with its mark; a non-default endpoint and the mark are part of the assessment key; `model_http_status_<number>`. The text at `:527` stays as a prefix | `:330` "the exact verified provider snapshot contract" |
| `docs/source-integrations.md`, "Shared model transport contract", "Pilot file credentials" | the configured base address | `:253` "The exact supported contracts" |
| `docs/local-review.md`, "Shared pilot configuration and readiness", and MR8 | the four readiness keys; the two keys of MR8; a quality packet can hold the endpoint address | `:1341` "returns only" |
| `docs/architecture.md`, the paragraphs about `compose` and `readiness` | the resolution and the resolved digest | none |
| `src/smi_review/configuration/AGENTS.md` | the two keys, the resolution, the codes | none |
| `src/smi_campaigns/responses/AGENTS.md` | the base form, the two marks, `configuration()`, the complete reply and the status reason | `:5` "Preserve the verified exact snapshot", "fixed TLS endpoint" |
| `.env.example` | three comment lines with the three names, appended without a read or a print of the file | none |

## Out of scope

- A second provider, another API shape and a provider catalog.
- A change of the request, the parsing of a complete response, the usage mapping, the general bounds and the cost rules.
- A second `verified` contract. Another model is permitted and has the mark `operator_declared`.
- A rename of the variables of the other routes.
- `http`, IPv6 literals, a proxy, a custom certificate authority and another authentication header.
- A display of the two stored values outside MR8.
- A live call and the S05 model probe row.

## Risk flags

- Migration/DDL: no.
- Auth/secrets/credentials/live provider: yes. The credential goes to the host that the operator configures. Tests use in-process fakes and a loopback server only.
- Public /api/v1 change: additive only. MR8: two keys. `GET /readiness`: four keys with a model reference.
- `tools/check.py`, CI, `pyproject.toml`, `uv.lock`, `conftest.py`: no change.
- Protected files that the sign-off pack lists (M2-C3, M2-C4):
  - `tools/docs_freshness_allowlist.toml`: the item `OPENAI_API_KEY` of `docs/user-guide.md` becomes `LLM_API_KEY`; two new items `LLM_MODEL` and `LLM_ENDPOINT` of the same document.
    Amendment M2-C6 (M2-r1b question 1, option a) replaces this item: the allowlist loses the item `OPENAI_API_KEY` of `docs/user-guide.md` and gets no new item, because the three names resolve without an item.
    Amendment M2-C7 (round 1, C4) adds one protected edit: the sentence of `src/smi_campaigns/interpretation/AGENTS.md:5` about the verified snapshot contract; ADR 0008 keeps its decision and its status.
  - `src/smi_review/configuration/AGENTS.md` and `src/smi_campaigns/responses/AGENTS.md` (each `CLAUDE.md` is a link).
  - `.env.example`: three comment lines.
- Expected product diff size: about 230 to 340 lines without tests and documents.

### Build order (M2-C5)

| Part | Files |
| --- | --- |
| A, can start now: the S28 contract does not name them | `src/smi_campaigns/responses/http.py`, `src/smi_campaigns/responses/__init__.py`, `src/smi_review/configuration/settings.py`, `src/smi_review/configuration/credentials.py`, `src/smi_review/configuration/composition.py`, `src/smi_monitoring/semantic/store.py`, `src/smi_monitoring/semantic/shift/store.py`, `src/smi_campaigns/store.py`, `src/smi_assistant/store.py`, `src/smi_review/monitoring_reads.py`, `src/smi_review/static/client/monitoring-display.mjs`, `docs/campaigns.md`, `docs/monitoring.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_campaigns/responses/AGENTS.md`, `tools/docs_freshness_allowlist.toml`, `.env.example`, new files under `tests/` |
| B, waits for the merge of the S28 head into the M2 branch | `src/smi_review/configuration/readiness.py` (S28), `src/smi_review/static/client/catalogs.mjs` (S28), `docs/development.md` (S28), `docs/user-guide.md` (S28), `docs/costs.md` (S28), `docs/source-integrations.md` (S28), `docs/local-review.md` (S28), `docs/architecture.md` (S28), `tests/test_s22_docs.py` (S28: `S28_DEVELOPMENT_CHANGES`, S28-G-Q15) |

- Between part A and part B, these fail and part B corrects them: the code maps of E54, the labels of E55, the texts of E70 and the allowlist check of `docs/user-guide.md`.

### Existing tests that change

Found with `git grep` at `c59a7e8d` and with a run of the reached tests against a prototype. The implementation may edit only this entry.

| Entry | Test | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_s22_docs.py:309-315` and the constants before `:265` | `docs/development.md` equals the S22 base after the S23, S24, S27 and S29 text pairs | adds `M2_DEVELOPMENT_CHANGES`, literal pairs (current text, base text) in the form of `S29_DEVELOPMENT_CHANGES`; the loop reads it first; the comment names M2. No pair of another ticket changes |

No assertion becomes weaker: each pair is a literal text with the count 1.

### Existing tests and checks that the change reaches and that stay unchanged

| Test or check | Why the change reaches it | What keeps it |
| --- | --- | --- |
| `tests/test_criteria_interpretation.py:369` | the literal `OPENAI_API_KEY`, set and not read | the code reads no default name |
| `tests/test_criteria_interpretation.py:391-487`, `tests/test_ranked_recommendations.py:388-443` | host, path, a connection factory with `(host, *, timeout)`; `:444-447` the refusal of `max_input_tokens` 10000 | AC3; E2; E37; the fake replies have no `length`, and the test pins only the status `transport_uncertain` for `redirect` |
| `tests/test_s29_configuration.py:152-161`, `tests/fixtures/s29/base-configuration.json`, `tests/test_s24_configuration.py:36-42`, `tests/test_s23_engagement_configuration.py` | literal digests and full readiness rows | AC6, AC9, E1 |
| `tests/test_pilot_configuration.py:101-122,393-412,460-467,495-520`, `tests/test_operator_commands.py:384-436` | reference errors, missing secrets, the digest rule, the readiness row `model` | AC1, AC2, AC6 |
| `tests/test_discovery_display.py:167-206,241-257` | the prerequisite codes, read from the source of `readiness` and `secret_errors`, equal the client map; each non-literal append is in a closed list | AC8: the four codes are literals of `secret_errors`; `readiness` appends them as `str(errors[reference])` |
| `tests/test_s20_client_display.py:71` and the closed set of map names | the prerequisite set; `MONITORING_MAPS` | AC8: `measurementPolicy` stays; the map of the mark is outside `MONITORING_MAPS`, as `METHOD_STATES` is |
| `tests/client/monitoring-display.test.mjs`, `monitoring-shift.test.mjs`, `monitoring-engagement.test.mjs`, `monitoring-parity.test.mjs`, `monitoring-values.mjs`, `monitoring-shift-values.mjs` | the leaves of MR8 and their recorded bodies | two more leaves with EN and KO texts; the recorded bodies do not have the keys |
| `tests/test_s20_client_values.py`, `tests/test_s24_client_values.py`, `tests/test_s20_monitoring_reads.py`, `tests/test_s24_reads.py`, `tests/test_s24_m1_routes.py`, `tests/fixtures/s20/`, `tests/fixtures/s22/` | the recorded MR8 bodies and pages | E56 |
| `tests/test_s19_live_semantic.py:228`, `tests/test_s20_monitoring_commands.py:366`, `tests/test_semantic_alerts.py`, `tests/test_s24_execution.py`, `tests/test_s24_eligibility.py`, `tests/test_assistant.py`, `tests/test_operational_reviews.py` | the claim, the duplicate rule, the stored configuration, the quality packet, `model_transport_outcome_unknown` | AC5, AC9, AC11 |
| `tests/s22_support.py:197-217`, `tests/test_alert_investigations.py:37-58` | the guard replaces `ResponsesHTTPTransport.create` | the class and the method stay |
| `tests/test_s29_client_display.py:95-101`, `tests/test_s26_client_display.py`, `tests/test_s27_signoff_checks.py` | literal sets and digests of code sets and catalog keys (`test_s26_client_display.py:193-213`) | AC8 and AC11 change none of these sets |
| `tests/test_s24_docs.py:235-262`, `tests/test_s29_docs.py:266-287` | closed lists of the sentences with `every`, `never`, `both`, `always` in the documents | the word rule of AC10 |
| `tests/test_h3_docs_freshness.py:1189-1196` | the real tree passes; at most 100 allowlist entries | E63 |
| `tests/test_h3_registries.py:804-809`, `tests/test_s23_engagement_docs.py`, `tests/test_s29_docs.py:203-255`, `tests/test_s20_enablement.py:85-89`, the other `tests/test_*_docs.py` | phrases that a changed document must hold, for example `tests/test_s24_docs.py:91` | M2 edits only the sentences of the table "Documents" |
