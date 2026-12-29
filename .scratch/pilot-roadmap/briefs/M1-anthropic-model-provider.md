# M1. Add the Anthropic Messages API as a second model provider

Status: CANCELLED by the owner on 2026-12-29 before a contract ("I will keep using the openai endpoint"). Superseded by M2. Kept as a record.
Earlier status: owner request of 2026-12-29 ("I want to use the anthropic endpoint, with sonnet model"). Not a roadmap spec. This brief has the role of the spec for ticket M1.
Lane: pilot-build. Size: M (estimate). Execution mode: single-pass with a plan gate.
Blockers: none in the build. S29 is signed off and is the base.

## User outcome

The operator selects, in the pilot configuration file, the Anthropic provider with the model `claude-sonnet-5-6` for the model route. Each installed model feature then runs on that provider with the same bounds, cost admission, validation and refusal behaviour as today. The installed OpenAI Responses provider stays available and unchanged.

## Current state (read the code; these lines are pointers, not a design)

- `src/smi_campaigns/responses/http.py`: one fixed HTTPS POST to `api.openai.com` `/v1/responses`, bearer credential, deadline, byte limit, no redirect, no retry.
- `src/smi_campaigns/responses/__init__.py`: `ResponsesRoute.document()` accepts in provider mode only `gpt-5.4-mini-2026-03-17` with `model_contract_version` `openai-gpt-5.4-mini-2026-03-17:2026-10-20`; `_usage` reads the OpenAI usage fields; `generated_document` reads the OpenAI output shape; `execute_request` requires the cost scope `openai` / `responses` and `service_tier == 'default'`.
- Five request builders have the OpenAI request shape: `smi_campaigns/interpretation`, `smi_campaigns/ranking`, `smi_assistant/answers.py`, `smi_monitoring/semantic/method.py`, `smi_monitoring/semantic/shift/method.py`.
- `src/smi_review/configuration/` (settings, composition, readiness, credentials) composes the route; `routes.model.credential_env` already accepts a name that the operator chooses.
- `src/smi_costs/admission.py` holds the provenance `openai-responses-reported-usage-v1`.
- Documents: `docs/campaigns.md`, `docs/costs.md`, `docs/source-integrations.md`, `docs/user-guide.md` section 24, `docs/development.md` (TOML version 1), `docs/adr/0008-generated-criteria-preserve-human-constraints.md`.

## Scope

1. A provider selection for the model route in the configuration file (the key name is a plan decision). Absent key: the installed OpenAI behaviour, byte for byte.
2. One Anthropic adapter on the native Messages API (`POST /v1/messages`). The OpenAI compatibility layer of Anthropic is not used: it has no Responses endpoint, returns empty usage details and is not for production (https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk).
3. One allowlisted provider contract for the exact model ID `claude-sonnet-5-6` (no date suffix, no alias, no model default), with its own contract version text and finite bounds.
4. Each of the five model features gives the same validated result shape with either provider. The JSON schema of each feature stays the single source; the request uses the structured output feature of the Messages API.
5. Cost: a provider-reported scope for this provider (provider and service names are a plan decision), a usage mapping to the weighted-token unit with separate weights for uncached input, cache read, cache write and output, and its own provenance text. A missing or invalid usage keeps the liability, as today.
6. Readiness, the spending reads and the monitoring model-configuration read show the provider and the model with EN and KO texts.
7. Documents and one ADR (a new ADR or a successor statement) for the second provider.

## Invariants

- One request for each operation. No tools, no streaming, no batch, no stored conversation, no retry and no paid reissue after an unknown outcome.
- No fallback model. The response must name the configured model, or the result is invalid. A refusal and a schema failure are recorded outcomes; they never start a second request.
- The credential comes only from the variable that `routes.model.credential_env` names. It is in no response, log, stored row or digest.
- The host and the path are fixed in code for each provider. The configuration cannot name a host.
- Tests never open a network connection. They use the installed transport seam or an in-process fake.
- The simulated mode and every OpenAI test stay unchanged.

## API facts to verify, not to assume

Verify each fact below in the official Anthropic documents (https://platform.claude.com/docs) before the contract states it, and cite the page in the plan notes. Do not write an API fact from memory. If a document and this list differ, the document wins.

- Headers `x-api-key`, `anthropic-version`, `content-type`.
- Structured output: `output_config.format` with a JSON schema; the schema rules and limits; which keywords are refused.
- Stop reasons, with `end_turn`, `max_tokens`, `refusal` and `schema_enforcement_failed`; what the content holds for each.
- Usage fields: `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, and whether `input_tokens` includes the cached tokens (the OpenAI field does; the mapping must not count a token two times).
- Thinking on `claude-sonnet-5-6`: it cannot be turned off; `output_config.effort` is the control and has a default; thinking tokens are billed as output tokens. The output bound of the contract must include them.
- Sampling fields (`temperature`, `top_p`, `top_k`) and assistant prefill are refused on this model.
- The context window, the largest `max_tokens` and the list price for each million tokens (input, output, cache read, cache write).

## Questions that the plan must chart (numbered QUESTIONs with options and a recommendation)

- Transport: (a) a standard-library HTTPS adapter of the same form as the installed one (same seam, same bounds, no new dependency); (b) the official `anthropic` SDK with retries off. State the effect on the import contracts, the lock file and the no-retry invariant.
- Owner wish, to decide: the owner asked whether the names `LLM_ENDPOINT`, `LLM_MODEL` and `LLM_API_KEY` can be used. `LLM_API_KEY` works today through `credential_env`. The coordinator recommends that the model and the provider stay in the configuration file (they are part of the digest and of the cost contract) and that no variable names a host. Chart the options and their effects.
- Whether the two providers share one route class or the port gets a provider-neutral name, and what this does to public names, stored documents and existing tests.
- Effort level and output bound for each of the five features.
- Prompt caching: out of scope, or one stable prefix for each feature.

## Out of scope

- Removal or change of the OpenAI provider.
- A third provider, a provider catalog, model aliases and automatic model choice.
- Tools, agents, streaming, batches, files and message threads.
- A live call, a credential, a price claim and the S05 model probe row.

## Acceptance (the contract refines these)

- M1-A01: with the provider key absent, each existing test passes unchanged.
- M1-A02: with the Anthropic provider and a fake transport, each of the five features gives a validated result, a recorded usage and a settled cost operation.
- M1-A03: a refusal, a schema failure, a cut response, a wrong model name, a missing usage and an over-limit response each give the stated recorded outcome and no second request.
- M1-A04: the configuration refuses a model, bound or contract version outside the allowlisted contract, with a named reason and no value echo.
- M1-A05: readiness and the reads show the provider and the model; no credential value appears anywhere.
- M1-A06: the documents and the ADR state the second provider, its limits and what stays not verified (live acceptance, quality).
