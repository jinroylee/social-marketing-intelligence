# M2. Name the model settings with the `LLM_` prefix and take the endpoint from the environment

Status: owner request of 2026-12-29. Not a roadmap spec. This brief has the role of the spec for ticket M2.
Owner's words: "I will keep using the openai endpoint. However, I still want to change the env var names prefix to LLM_ and separate the endpoint as an environment variable as well." Earlier the owner named `LLM_ENDPOINT`, `LLM_MODEL` and `LLM_API_KEY`.
Lane: pilot-build. Size: S (estimate). Execution mode: single-pass with a plan gate. Base: S29 signed off.

## User outcome

The operator sets three environment variables for the model route: `LLM_API_KEY` (the credential), `LLM_MODEL` (the model name) and `LLM_ENDPOINT` (the address of the Responses endpoint). The provider stays OpenAI Responses. The documents, the examples and the templates use these names in place of `OPENAI_API_KEY`.

## Current state (pointers, not a design)

- `src/smi_campaigns/responses/http.py`: the host `api.openai.com` and the path `/v1/responses` are fixed in code.
- `src/smi_campaigns/responses/__init__.py`: `ResponsesRoute.document()` accepts in provider mode only the model `gpt-5.4-mini-2026-03-17` with its contract version; `execute_request` requires that the response names the configured model.
- `src/smi_review/configuration/` (settings, composition, readiness, credentials): the file stores only the names of environment variables (`database.url_env`, `routes.<name>.credential_env`); `routes.model.credential_env` already accepts a name that the operator chooses; the model name is the file key `routes.model.contract.model`.
- `OPENAI_API_KEY` is in `docs/development.md`, `docs/user-guide.md`, `tests/test_criteria_interpretation.py` and `tools/docs_freshness_allowlist.toml` (found with `git grep`).

## Owner requirements (binding)

- R1. `LLM_API_KEY` is the documented and example name of the model credential. No document, example or template tells the operator to set `OPENAI_API_KEY`.
- R2. The model name can come from the environment variable `LLM_MODEL`.
- R3. The endpoint can come from the environment variable `LLM_ENDPOINT`. It is no longer fixed only in code.

## Invariants (the coordinator's defaults; the plan charts each one that it wants to change as a QUESTION)

- With none of the three variables in use, the behaviour is the installed one, byte for byte: host `api.openai.com`, path `/v1/responses`, the file model.
- The endpoint value has a strict form that the plan states with literal examples: `https` only, a host, an optional port, a path, no user information, no query, no fragment, a length bound. An invalid value stops the start with a named reason and no value echo. No redirect is followed and no retry is added.
- The credential goes only to the configured endpoint. It is in no response, log, stored row or digest.
- The endpoint and the model are not secrets: the resolved host and path and the resolved model join the effective configuration digest, and readiness shows them. A change of one of them changes the digest.
- The provider contract still applies to the resolved model: a model outside the allowlisted contract stops the start with a named reason. A response that names another model is invalid, as today.
- Tests never open a network connection. Every existing test of the simulated mode and of the provider mode stays unchanged, except the lines that hold the literal `OPENAI_API_KEY` if the contract lists them.
- One request for each operation; no fallback endpoint and no fallback model.

## Questions that the plan must chart (numbered QUESTIONs with options and a recommendation)

1. How the variables are bound: (a) the file names them explicitly, as it does for credentials today (for example `routes.model.credential_env = "LLM_API_KEY"`, a model reference and an endpoint reference), and the examples carry the `LLM_` names; (b) built-in default names `LLM_API_KEY`, `LLM_MODEL`, `LLM_ENDPOINT` that apply when the file gives no reference. State the effect on the rule "the file chooses each name explicitly; no aliases" and on the legacy mode without a file.
2. Precedence when the file has `routes.model.contract.model` and `LLM_MODEL` is also set, and what readiness shows.
3. The model allowlist with `LLM_MODEL`: (a) the variable can select only an allowlisted contract (today one model); (b) another model name is accepted with operator bounds and weights and is marked not verified. The coordinator's default is (a).
4. A non-default endpoint and cost accounting: the scope rule `openai` / `responses` and the basis `provider_reported` assume the OpenAI service. State what holds for a gateway or a proxy, and whether readiness marks a non-default endpoint.
5. The form of `LLM_ENDPOINT`: the full address of the Responses endpoint, or a base address to which the code adds `/v1/responses`.
6. Whether `OPENAI_API_KEY` keeps working where an operator's file names it (it must: the file chooses the name), and which existing-test lines change.

## Out of scope

- A second provider, another API shape (Chat Completions, Messages) and a provider catalog.
- A change of the request, the response parsing, the usage mapping, the bounds and the cost rules.
- A rename of the other routes' variables (`X_BEARER_TOKEN`, `BRIGHTDATA_API_TOKEN`, `SMTP_PASSWORD`, `SMI_DATABASE_URL`).
- A live call and the S05 model probe row.

## Acceptance (the contract refines these)

- M2-A01: with no model variable in use, each existing test passes unchanged and the request goes to the installed host and path.
- M2-A02: with `LLM_ENDPOINT` set to a valid address and a fake connection, the one request goes to that host and path with the credential of `LLM_API_KEY`, and to no other host.
- M2-A03: each invalid endpoint form stops the start with the named reason; the value is not echoed.
- M2-A04: `LLM_MODEL` gives the model of the request; a model outside the contract stops the start with the named reason.
- M2-A05: the digest and readiness show the resolved endpoint and model, and never the credential.
- M2-A06: the documents, examples and templates use the three `LLM_` names, and the docs checks pass.
