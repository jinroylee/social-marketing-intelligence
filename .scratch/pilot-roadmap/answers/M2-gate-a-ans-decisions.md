# M2 gate A decisions

## M2-Q1
DECISION: (a)
RULE: The product uses a variable only when the configuration file names it with `credential_env`, `model_env` or `endpoint_env`.
WHY: The file must show what can change the host that receives the key.

## M2-Q2
DECISION: (a)
RULE: When the file holds a model name and also names `model_env`, the start stops with a named reason.
WHY: One source for the model, and no hidden order.

## M2-Q3b
DECISION: (a)
RULE: With `model_env`, the variable alone selects the model with the bounds and weights of the file, the mark is `verified` only when the name and the bounds equal the installed contract and `operator_declared` in all other cases, the response must name exactly the resolved model, and the documents tell the operator to use the exact dated name and to check the bounds and weights.
WHY: It is the only option that gives the owner a change of model through `LLM_MODEL` alone.

## M2-Q4
DECISION: (a)
RULE: Permit an endpoint that is not the official address, keep the cost rule and the usage provenance, show in readiness that the endpoint is not the default, and state in the documents that the usage is the report of the configured endpoint.
WHY: The owner asked for a variable address, and readiness keeps it visible.

## M2-Q6
DECISION: (a)
RULE: `OPENAI_API_KEY` continues to work where a file names it, and the documents show only `LLM_API_KEY`.
WHY: Existing files must not break.

## M2-Q7
DECISION: (a)
RULE: When the file names `model_env` or `endpoint_env` in the simulated mode, the start stops with a named reason.
WHY: An ignored setting makes the operator believe that a real model runs.

## M2-Q9
DECISION: (a)
RULE: When the file names a variable that is absent or empty, the start stops with a named reason, also for a disabled route, and no default value replaces it.
WHY: A typing error must not send the key to a host that the operator did not select.

## M2-Q10
DECISION: (a)
RULE: Readiness shows the resolved model and endpoint only when the file names `model_env` or `endpoint_env`; otherwise the readiness output does not change.
WHY: The owner decided that nothing changes when no variable is in use.

## M2-Q11
DECISION: (b)
RULE: Store the endpoint address, with no credential part, with each attempt when it is not the default, and store the mark `operator_declared` with each attempt when the model has that mark; otherwise the stored attempt does not change.
WHY: A reader must see what produced a result, and this fact cannot be recovered later.
