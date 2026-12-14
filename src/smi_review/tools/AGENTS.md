# Internal agent tools

Own the S14 in-process agent tool adapter: `AgentTools.describe()` and `AgentTools.call(context, name, arguments)`, the closed lists `TOOLS`, `HUMAN_ONLY` and `TOOL_ERRORS`, the closed input schemas and the owner-code map `tool_error`. Read [the agent tool contract](../../../docs/local-review.md#internal-agent-tools) and [ADR 0018](../../../docs/adr/0018-explicit-assistant-gap-scope.md) before you change a tool.

Interface: trusted host code builds `ToolContext` (an automation `agent`, the human `requester` or null, the workspace, a UUID `correlation_id` and the exact `supplied_scope` of the requester) and the adapter from the public owners `AcquisitionTasks`, `AssistantEnrichment`, `KnowledgeQueries`, `KnowledgeGraph`, `CampaignStore` and `CampaignRecommendations`. The result is MCP-shaped: `isError` and `structuredContent` with `tool`, `correlation_id` and `data`, `receipt` or `error {code, reason}`. No `/api/v1` route serves a tool.

Invariants:
- `call` never raises. Check order: the name bound (a string of at most 128 characters), `HUMAN_ONLY` (`human_action_required`), `TOOLS` (`tool_not_found`), then each argument against the closed schema (`invalid_tool_arguments`). No owner is called before all checks pass.
- `tool` in a result is the called name only for a name of `TOOLS` or `HUMAN_ONLY`; an error result holds no argument value.
- The owner request identity is `tool:<tool name>:<request_id>`. `campaign.recommend` reads `smi_campaigns.reads.request_records` first and refuses a record of another campaign (`tool_request_conflict`). The owner `CampaignStore.recommend` refuses the same case again under its lock on the request identity (`shortlist_request_conflict`). When that refusal comes and this campaign holds no revision of the identity (`smi_campaigns.reads.recorded_requests`), the adapter also returns `tool_request_conflict`; it reads `request_records` only one time. So two concurrent calls make at most one revision. On a replay with a `not_recorded` disposition it calls `CampaignRecommendations.admit` one time.
- `enrichment.propose` saves only when each scope key equals the `supplied_scope` value code point for code point (`agent_scope_not_human_supplied`). It never approves. `enrichment.submit` needs a saved human approval. Tools refuse a journey saved with `include_synthetic` true (`synthetic_evidence_excluded`) and always pass `include_synthetic=False`.
- Owner codes map by `tool_error` (the first rule that applies); every other exception is `unavailable` with reason null. A result above 1,048,576 encoded bytes is `tool_result_too_large`.

Dependencies: public owner operations only, plus `smi_review.research_reads.scope_review` for `proposal.read` and `smi_review.api.contracts.encoded` for the budget. Keep the adapter free of SQL and of stored tool results.

Antipatterns: a tool that approves or regenerates, a tool name in `HUMAN_ONLY` that is also in `TOOLS`, an actor, origin, route, model or synthetic argument in a schema, normalization of the human scope before comparison, an owner call before argument checks, an exception that leaves `call`, a second byte measure, an HTTP route for a tool.
