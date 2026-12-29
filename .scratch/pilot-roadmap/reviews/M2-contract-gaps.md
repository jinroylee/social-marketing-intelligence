# M2 contract gaps

Read-only examination of `contracts/M2-contract.md` against the brief, `M2-constraints.md` and the code at `5f944893`.
"File G2" is file G in the form of M2-Q3b: `model_env` and `endpoint_env`, and a contract table with no `model`, no `model_version` and no `model_contract_version`.
"Base N" is `https://gateway.example.com:8443/openai/v1`. "The mark" is `verified` or `operator_declared`.
Paths without a directory in section 1: `responses/` is `src/smi_campaigns/responses/`, `configuration/` is `src/smi_review/configuration/`.

## 1. Gaps

| Gap | Catalog class or 'new' | Concrete input | Expected output per brief or constraint (cite it) | Why reachable (15 words at most) |
| --- | --- | --- | --- | --- |
| G1 | C6.5 | A semantic assessment and a shift assessment saved at the base with file F. After the update, a new request ID for the same window and pair, with file F | `duplicate`, 0 model calls, equal `assessment_digest` and equal config digest. The old request ID also gives `duplicate`, not `semantic_request_conflict`. (§Invariants "byte for byte"; M2-Q11 "otherwise the stored attempt does not change") | A new `ResponsesRoute` field changes `asdict`, even when the value is null. |
| G2 | C5.1 | File G2, base N, `LLM_MODEL` = `gpt-5.5`; one attempt of each of the five features; then read the five `configuration` columns with SQL | Each of the five rows holds the endpoint address and `operator_declared`. (M2-Q11 "with each attempt") | Shift stores only `asdict(route)`, never `document()`; a change in `document()` misses it. |
| G3 | C6.4 | G2 for controversy and shift, with the process stopped after the claim and before the model answer | The `in_progress` row already holds both values. (M2-Q11 "with each attempt") | The claim commits first; controversy adds `document()` in a later update. |
| G4 | new (secret) | `model_env` names the same variable as `credential_env`, `database.url_env` or the credential of another route | The start stops with a named reason and no value echo; no row, digest or readiness text holds the value. (§Invariants "The credential ... is in no response, log, stored row or digest") | M2-Q3b accepts any name, so the key itself becomes a valid model. |
| G5 | new (secret) | `LLM_MODEL` holds the value of `LLM_API_KEY`; `LLM_ENDPOINT` = `https://gateway.example.com/<value of LLM_API_KEY>/v1` | As G4, for different variable names with an equal or contained value. (§Invariants; M2-Q11 "with no credential part") | A paste into the wrong line of the env file is common. |
| G6 | C3.12, C3.6 | `LLM_MODEL` = 201 characters; `gpt-5.5` and a line feed; `gpt-5.5` and a space; one space; U+0000; a lone surrogate `\udcff` | The start stops with one new named reason, for example `invalid_model_name:LLM_MODEL`, with no echo. Proposed rule: 1 to 200 characters from U+0021 to U+007E. Accepted: `openai/gpt-5.5`, `ft:gpt-5.4-mini:org::id`. (Brief R2; catalog C3.12) | `document()` accepts all but the first; the allowlist was the only filter. |
| G7 | C5.1 | File G2 with `LLM_MODEL` = `gpt-5.5`, and the code `unsupported_model` | The start is successful. No emitter of `unsupported_model` stays; its texts are not added. (M2-C2) | `test_e41` needs the map to equal the codes of `secret_errors`. |
| G8 | C2.7 | `LLM_MODEL` = installed name, and one change at a time: `max_input_tokens` 272000, 271999, 272001; `max_output_tokens` 1, 10000; `cache_write_weight` `1.0` with `input_weight` `1`; `cache_write_weight` `1.25` | `verified`, `operator_declared`, `operator_declared`; `verified`, `verified`; `verified`; `operator_declared`. All start. `max_input_tokens` 1000001 or `max_output_tokens` 10001 stops at the load. (M2-Q3b "equal the installed contract"; general limits in `responses/__init__.py:62-67`) | "Bounds" has no field list; the installed rule is an equality and a range. |
| G9 | C6.5 | File F with `max_input_tokens` 10000, or with no `model_contract_version`; also a `ResponsesRoute` that Python builds in that form | Still refused: `invalid_owner_configuration:routes.model.contract` at the load, `blocked` with `model_verified_bounds_unavailable` in the owner. (§Invariants; M2-A01) | A relaxed `document()` fails `tests/test_criteria_interpretation.py:444-447`. |
| G10 | C2.9 | `model_env` together with `model_version`, or with `model_contract_version`, with no key `model` | A named stop at the load. `incompatible_model_source:routes.model` is the natural code. (M2-Q3b "the file then holds no `model`, no `model_version` and no contract version text") | An operator deletes only the line `model` from an installed file. |
| G11 | C6.5 | The same window assessed with file F, then with file G2 and `LLM_MODEL` = installed name, equal bounds, default endpoint | `duplicate`, 0 model calls. `model_version` is the name and `model_contract_version` is the installed text in the stored row. For `operator_declared`, `model_contract_version` is null. (M2-Q11 "otherwise the stored attempt does not change"; M2-Q3b "the version is the resolved name") | A null contract version changes the digest and pays for the window again. |
| G12 | C3.5 | Endpoints `https://api.openai.com/v1`; the same with `:443`; no variable | One `POST` to `api.openai.com`, no port argument, path `/v1/responses`; `endpoint_default` true; no endpoint in the stored row. (M2-C1; M2-Q11) | This is the owner's value; contract row E22 refuses it. |
| G13 | C3.5 | `https://api.openai.com/v1/responses`; `/v1/responses/`; `https://gateway.example.com/responses`; near misses `/responses-api/v1` and `/v1/responses/eu` | First three: `invalid_model_endpoint:LLM_ENDPOINT`. Near misses: accepted. The check runs also when one trailing slash is allowed (IQ1). (M2-C1 note) | The earlier plan and many gateway documents show the full address. |
| G14 | C3.5 | `https://api.openai.com`; `https://gateway.example.com:8443` | `invalid_model_endpoint:LLM_ENDPOINT`. (§Invariants: the form has "a path") | A forgotten `/v1` posts to `/responses` and keeps a reservation. |
| G15 | C5.2 | `LLM_MODEL` = `gpt-5.4-mini`; the answer has `model` `gpt-5.4-mini-2026-03-17`; then a second attempt of another feature on the same scope | First: `meter_failure`, one paid call. Second: `blocked`, `cost_coverage_unavailable`, 0 connections, until the operator reconciles and recovers the meter. The documents state both. (M2-Q3b "exactly the resolved model", "The documents tell the operator to use the exact dated name") | The alias starts now; one mismatch blocks every feature of the scope. |
| G16 | C5.2 | `LLM_MODEL` = another model or a gateway; the answer has no `cache_write_tokens`, or no `service_tier` | `meter_failure` as installed, then the block of G15. The documents name the fields that the endpoint must report. (Out of scope: "the response parsing, the usage mapping") | `_usage` and the tier check need these fields; E41 lacks the first. |
| G17 | new (cost) | A scope with `rate_version` `r1` for the installed model; then only `LLM_MODEL` changes to `gpt-5.5` | The call is admitted and settled with `r1` and the file weights. The documents tell the operator to check the bounds, the weights, `unit_rate` and `rate_version`, and to make a new scope for other rates. (M2-Q3b; §Out of scope "the cost rules") | The scope check compares only `rate_version`; nothing links it to the model. |
| G18 | C3.7, C6.5 | Read an attempt saved before M2, and an attempt with the default endpoint and the mark `verified` | Each installed read stays byte-equal: no null key, no unreadable marker and no `verified` text. (M2-Q11 "otherwise the stored attempt does not change") | `fields(..., required)` makes an absent key unreadable. |
| G19 | C6.6 | Readiness of file G2 with `LLM_MODEL` absent, `enabled` true, and a valid cost scope | The list holds `missing_model_setting:LLM_MODEL` and not `model_contract_required`. The cost checks still run with the `scope_id`, `rate_version` and bounds of the file. (M2-Q9; AC5) | Without a name no `ResponsesRoute` exists; `readiness.py:69-70` then reports a missing contract. |

## 2. Questions of intent

- **IQ1. A base address with one trailing slash** (`https://api.openai.com/v1/`). C1 says "the form that the OpenAI tools use" and gives no rule.
  - (a) Accept, remove exactly one slash, and give the same digest and the same stored text as without it.
  - (b) Refuse with `invalid_model_endpoint`.
  - Recommendation: (a). The OpenAI tools accept this form, and the result has one meaning. Two slashes at the end stay refused.
- **IQ2. A new semantic request for a window or pair that has a saved result from another endpoint.** Today the key holds window, method and `asdict(route)`. A change of the model gives a new assessment. The endpoint is in no key.
  - (a) The endpoint is not part of the key. The product returns the old result as `duplicate`.
  - (b) A non-default endpoint is part of the key. The product makes a new assessment with one new paid call. A retry with the old request ID gives `semantic_request_conflict`, as a model change does today.
  - Recommendation: (b). The stored `configuration` is the key input today, and M2-Q11 puts the endpoint there. Ranking, criteria and answers use the request ID only and do not change.
- **IQ3. Where a person can see the two stored values.** M2-Q11 says only "store". Every browser read drops an unknown key: `monitoring_reads.py:254-257`, `campaigns/reads.py:638-639` and `conversation_reads.py:61`. The quality packet does the opposite: it copies the full answer, ranking or alert configuration into `versions` (`quality/store.py:154,172,195`), so an exported packet holds the endpoint address.
  - (a) Store only. The documents tell where to look.
  - (b) Show both values in MR8, the one read that shows the full model configuration. This adds two readers, two client leaves and labels in EN and KO.
  - (c) Show them for all five features.
  - Recommendation: (b). A mark that no person sees does not mark a result. State also that a quality packet can hold the address.
- **IQ4. The measurement policy of an `operator_declared` model.** Provider mode accepts only `verified-model-context-v1`. MR8 shows it as "Verified model context, version 1" (`catalogs.mjs:3554`).
  - (a) Keep this value for both marks. The mark tells the difference.
  - (b) Add a second value, such as `operator-declared-context-v1`. This changes the pinned set in `tests/test_s20_client_display.py:71` and two catalogs.
  - Recommendation: (a) if IQ3 gives (b), because the mark then shows beside the text. With IQ3 (a), the screen makes a false claim, and (b) is better.
- **IQ5. The mark in readiness.** M2-Q10 names only the model and the endpoint. M2-Q3b requires a mark and gives no place for it.
  - (a) Add a fourth key to the row `model`, for example `model_contract` with `verified`, `operator_declared` or null. It shows only with a model reference. With only `endpoint_env` it is `verified`.
  - (b) No key.
  - Recommendation: (a). The operator sees before the first paid call that the bounds are his own.
- **IQ6. The text of the endpoint in readiness, the digest and the stored row.**
  - (a) The base address, as the operator wrote it, without `:443` (and without the slash of IQ1).
  - (b) The full request address with `/responses`.
  - Recommendation: (a). It is the value that the operator can compare with the env file. Section 3 and the contract must then use one term.

## 3. ACs that are not testable as written

| AC | Problem | Literal value that it needs |
| --- | --- | --- |
| AC1, "The other keys of the contract table stay in the file, and the load checks them with the installed rules" | The installed rules include the equality with 272000 and need a name | With `model_env`, the exact accepted key set: `scope_id`, `rate_version`, the four weights, the five limits and `measurement_policy`. The limits are 1000000, 10000, 1000000, 1000000 and 30. Each weight is above 0 and at most 1000. The policy value is that of IQ4 |
| AC2, "A value of `endpoint_env` outside the endpoint form" | The form is the full address | The base form with the accepted and refused lists of G12 to G14, and the text to which the bound of 200 characters applies (proposal: the base, before `/responses`) |
| AC2, "A value of `model_env` that is not the model of the installed contract" | M2-C2 removes this rule | The character rule and the code of G6, and the order against `invalid_model_endpoint` |
| AC3, "A value outside the endpoint form" of `ResponsesHTTPTransport(endpoint=...)` | It is open whether Python callers give the base or the full address | `endpoint="https://api.openai.com/v1"` gives path `/v1/responses`; `endpoint="https://api.openai.com/v1/responses"` gives `model_endpoint_invalid` |
| AC4, "the stored configuration of each attempt use the resolved model" | No key names and no values | For `verified` with the default endpoint: the row of file F, byte for byte. For `gpt-5.5` with base N: `model` and `model_version` `gpt-5.5`, `model_contract_version` null, and the two new key names with `operator_declared` and the text of IQ6. The names must be equal in all five features |
| AC5, "the endpoint text" and `endpoint_default` | "Default endpoint" is the full address | `endpoint` `https://api.openai.com/v1` with `endpoint_default` true, or the full text if IQ6 gives (b) |
| AC7, three codes | One code has no emitter (G7) | The final code list: `missing_model_setting`, `invalid_model_endpoint`, the code of G6, and the code of G4 if it can reach readiness |
| AC8, "the stored rows" stay equal | No test compares the assessment key | The literal `assessment_digest` of one controversy and one shift assessment, recorded at the base |

## 4. Conflicts

Contract against a constraint:

- `M2-contract.md:19-24`: the default endpoint and the form are the full address and "The last segment is `responses`". M2-C1 requires the base and refuses that segment.
- `M2-contract.md:27` (environment V) and rows E5, E30, E32, E33 (`:104`, `:130`, `:132`, `:133`): the values end in `/responses`. M2-C1 refuses them.
- `M2-contract.md:117`, row E18: the three literal addresses end in `/responses`. `:121`, row E22: it refuses `https://api.openai.com/v1`, which is the owner's value.
- `M2-contract.md:118-125`, rows E19 to E21 and E23 to E26: a value that ends in `/responses` is refused for that reason alone. Such a row then passes without its own rule (scheme, user part, query, dot segment, port, host, control character). Use a base value in each row.
- `M2-contract.md:130`, row E31: it uses `https://api.openai.com/v1` as the invalid value. Five entry points would start.
- `M2-contract.md:46`, rows E28, E29 and E34 (`:127`, `:128`, `:134`): `unsupported_model` for `gpt-5.5`. M2-C2 forbids it.
- `M2-contract.md:26` and `:37`: file G drops only the key `model`. M2-Q3b also drops `model_version` and the contract version text.
- `M2-contract.md:113`, row E14: `max_input_tokens` 272001 stops the load. M2-Q3b gives `operator_declared`.
- `M2-contract.md:105`, row E6, and `:104`, row E5: no expected stored value for a non-default endpoint. M2-Q11 requires one.
- `M2-contract.md:189`: "A second model in the installed contract" is out of scope. Reword it: another model is permitted, but it is not `verified`.
- `M2-contract.md:191`: "A record of the endpoint in the stored configuration of an attempt" is out of scope. M2-Q11 requires it.
- `M2-contract.md:176`: the user guide says "the one supported model". M2-C2 contradicts it.
- `M2-contract.md:5`: the status text says that the rows hold the recommended options. M2-Q3b, M2-Q5 and M2-Q11 differ from them.

Contract against the code:

- `M2-contract.md:164`: "`ResponsesRoute` and `execute_request` do not change". `responses/__init__.py:71-76` refuses each other model and each other bound, and all five features call `document()`. The route must change, or the start is successful and every attempt is `blocked`.
- A new dataclass field reaches four places at once: the config digest (`configuration/settings.py:434`, `'model': asdict(model_route)`), the accepted file keys (`settings.py:347`), the controversy key (`semantic/store.py:139-140`) and the shift key (`semantic/shift/store.py:283-284`). The contract must say that an absent value stays absent in all four.
- `M2-contract.md:166` and `:169`: 12 texts and the code list hold `unsupported_model`. IQ3 (b) adds more client files than `catalogs.mjs`.
- `M2-contract.md:168`: "Tables: no change" is correct. The configuration column of each of the five tables is JSONB, and two more keys fit.
- `M2-contract.md:215`: this row pins `tests/test_criteria_interpretation.py:391-487` for the host and path only. Lines 444-447 also pin the refusal of `max_input_tokens` 10000 with the installed name (G9).

Documents that become false and that row E47 (`M2-contract.md:147`) does not name:

- `docs/user-guide.md:1587-1595`: the list of the one accepted contract, and "Other provider models or aliases need a change to the code or the contract".
- `docs/campaigns.md:387-391`: "supports the explicitly selected snapshot", "must declare the full 272,000 input bound", "an unsupported model, contract or bounds" and "Cache-write input uses the uncached-input weight".
- `docs/development.md:316`: "Provider configuration uses the exact supported snapshot" and "Configuration cannot make it broader".
- `docs/costs.md:261` (cache writes at the price of uncached input) and `:275` ("Provider mode pins the maximum input of the official snapshot").
- `docs/monitoring.md:330`: "the exact verified provider snapshot contract". The contract table "Documents" does not list this file.
- `src/smi_campaigns/responses/AGENTS.md:5`: "Preserve the verified exact snapshot" and "fixed TLS endpoint".
