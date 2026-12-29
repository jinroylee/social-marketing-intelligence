# Shared bounded Responses dispatch

Own the concrete OpenAI Responses route, disabled-by-default HTTPS transport, envelope/usage checks and shared monetary admission/settlement. Criteria interpretation, supported ranking, the top-level knowledge assistant and semantic monitoring supply their bounded request and independent output validator; they retain their own persistence and domain decisions. Read [the provider contract](../../../docs/costs.md#responses-token-measurement-and-provider-provenance) and [campaign behavior](../../../docs/campaigns.md) before changing dispatch.

Preserve the two marks of the model contract, explicit rates/configuration, one configured TLS endpoint, one POST, no tools/state/retries/redirects, finite bytes/deadline/output bounds and conservative admitted input contract. `ResponsesTransport.create` and the HTTP connection factory are simulated external-I/O seams. Match provider/synthetic measurement basis, final model/status/tier and token/cache usage before settlement. Retain uncertain liability; raw responses, prompts, credentials and exception text stay out of cost or attempt records. A domain validation failure can still consume billable usage.

`http.py` owns the form of a base address: `endpoint_text` gives its one text or raises `model_endpoint_invalid`, and `create` adds `/responses` to its path. The default is `DEFAULT_ENDPOINT`. A route without `model_contract` must equal the installed verified contract (`VERIFIED_MODEL`, `VERIFIED_CONTRACT_VERSION`, the full input bound). `ResponsesRoute.with_model` selects the mark for a model from the environment: `operator_declared` unless the name and the bounds equal that contract.

`ResponsesRoute.configuration()` leaves a null `endpoint` or `model_contract` out. Use it, and not `asdict`, for each stored row, digest and assessment key: a present null value changes the key of each window that was assessed before. `claimed()` gives the two values to a claim before the route is checked.

`create` returns a complete reply also when the server closes the connection, and refuses a reply that is shorter than its declared length. A status other than 200 raises `ResponseStatusError`; `execute_request` returns it as `transport_uncertain` with `model_http_status_<number>` and keeps the reservation. No header, phrase or body of the reply goes into the reason.

Expose only this concrete shared transport seam. New domain schemas/SQL belong to their calling domain/application owner; this module grants no campaign, acquisition or approval authority. Preserve criteria public import compatibility when moving implementation.

Forward optional trusted `dispatch_guard(connection)` to shared admission so current domain permission can refuse after allowance evaluation and before the dispatch commit. The guard retains source locks through that commit; model I/O runs after the transaction closes. A refused guard sends no request and creates no liability.
