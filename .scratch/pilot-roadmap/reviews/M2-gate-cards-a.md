# M2 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket M2: the model route stays OpenAI Responses. The operator sets three environment variables: `LLM_API_KEY` (credential), `LLM_MODEL` (model name) and `LLM_ENDPOINT` (address). Today the address is fixed in code, and the code accepts in provider mode only the snapshot `gpt-5.4-mini-2026-03-17` with verified bounds (272,000 input tokens). The cost admission reserves the full bound of a request before the call. A response that names another model than the configured one is invalid, and the reservation stays.
Already decided (do not decide again): the owner wants to replace the model through `LLM_MODEL` (each model name is possible, not only the installed snapshot). `LLM_ENDPOINT` is a base address (`https://api.openai.com/v1`); the code adds `/responses`. With no variable in use, the behaviour is unchanged.

## M2-Q1 — How the product finds the variables.
- (a) The configuration file names them (`credential_env`, `model_env`, `endpoint_env`), as it does for each credential today. A variable in the shell has no effect without the reference in the file.
- (b) Built-in names apply when the file gives no reference. Then a shell variable can change the host that receives the key, with no trace in the file.
- Recommendation of the plan author: (a). Cost: two more lines in the file.

## M2-Q2 — The file has a model name and also names `model_env`.
- (a) The start stops with a named reason. (b) The variable wins. (c) The file wins.
- Recommendation of the plan author: (a). One source, no order to remember.

## M2-Q3b — A model that is not the installed snapshot (the owner permits it).
The file holds the bounds (input and output tokens, bytes, time) and the weights (prices) of the model route. Today the file also holds `model_version` (must equal the model) and a contract version text.
- (a) The variable alone switches the model. The bounds and weights of the file apply to the named model. With `model_env`, the file must not hold `model_version` or the contract version: the version is the resolved name. The product marks the model `operator_declared` in readiness and in the stored model configuration, and `verified` only when the name and the bounds equal the installed contract. The response must name exactly the resolved model.
- (b) As (a), but the file must also repeat the model name as `model_version`, so a change of model needs the file and the variable.
- (c) The file holds a list of permitted model names, each with its bounds and weights; the variable selects one.
- Recommendation of the coordinator: (a). It is the only option where the variable alone replaces the model, which is the owner's request. Cost: the operator is responsible for bounds and weights that fit the named model; a wrong weight gives a wrong recorded cost; an alias name fails, because the provider answers with the dated name.

## M2-Q4 — An endpoint that is not the official OpenAI address.
- (a) Permit it. The cost rule and the usage provenance stay as today. Readiness shows that the endpoint is not the default. The documents state that the usage is the report of the configured endpoint.
- (b) Refuse each other host. (c) A separate cost scope for gateways.
- Recommendation of the plan author: (a). (b) removes the purpose of the variable. (c) is a larger ticket.

## M2-Q6 — The old name `OPENAI_API_KEY`.
- (a) It continues to work where a file names it; the documents show only `LLM_API_KEY`. (b) Refuse the old name.
- Recommendation of the plan author: (a). The file chooses each name.

## M2-Q7 — `model_env` or `endpoint_env` in the simulated mode.
- (a) The start stops with a named reason. (b) Accept and ignore them.
- Recommendation of the plan author: (a). An ignored setting is misleading.

## M2-Q9 — The file names a variable that is absent or empty.
- (a) The start stops with a named reason, also for a disabled route, as for credentials today. (b) The endpoint falls back to the official address.
- Recommendation of the plan author: (a). With (b), a typing error sends the key to a host that the operator did not select.

## M2-Q10 — When readiness shows the resolved model and endpoint.
- (a) Only when the file has one of the two references. (b) Always for the model route.
- Recommendation of the plan author: (a). Without the variables the readiness output stays byte for byte as today.

## M2-Q11 — A record of the endpoint and the model mark in each stored attempt.
- (a) No new stored field: an attempt holds the provider and the model, and the runtime record holds the configuration digest. (b) Store the endpoint and the mark `operator_declared` with each attempt when they are not the default.
- Recommendation of the plan author: (a) for the endpoint in this ticket. Limit of (a): a later reader cannot see from one attempt that another endpoint or a not verified model answered, and a saved result of the same window is returned after a change. The coordinator adds: with the owner's decision on models, (b) is safer for the model mark.
