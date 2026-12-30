# Pin recurring X authority and uncertain response identity

Status: accepted and implemented

Use one explicit operator activation for one topic revision and one official recent-search page. (X is the social platform. A monitoring topic is a recurring market question that an operator authorizes. See the [glossary](../../GLOSSARY.md).) Runtime enablement, credentials, the current source policy and the shared declared-cost admission stay independent gates. A configuration edit must not silently broaden recurring paid authority. Each stable topic/end attempt survives activations, worker restarts and presentation pagination. The original response and the final billing are separate outcomes.

A PostgreSQL session lock for each topic coordinates the worker. Every dependent mutation or admission transaction uses that ownership session. External HTTP occurs after the commit, with no open transaction. A session loss stops local effects, but it keeps any dispatched commitment. A reclaim of the topic cannot reissue an attempt that the worker already dispatched. This follows the ownership principle in [ADR 0005](0005-task-session-effect-ownership.md). It does not make monitoring a KB task, and it does not require publication of every post.

The poll collects only the first ten-post page. A remaining page, an unknown source time or an incomplete field stays a coverage limitation. It does not start a pagination loop. For each attempt, shared admission reserves the configured declared bound of ten posts. Response rows and soft deduplication by the provider do not establish a final invoice. Final provider-basis reconciliation cannot restore a lost response or grant another request.

An operator can deactivate and then explicitly activate a later interval. The system keeps the skipped interval and its liability. This gives up automatic recovery and completeness. In return, it gets a bounded scope, honest uncertainty and protection against duplicate chargeable work. The design establishes no provider-side exactly-once guarantee and no zero-overshoot guarantee.

The recent owner keeps the policy, the source-time identity, the expiry, the native withdrawal and the promoted-copy inheritance through public prepare/save transaction ports. The poll keeps only source-free metadata about authority and attempts. See [the installed contract](../monitoring.md#gated-periodic-live-recent-x) for the limits, the interface and the external prerequisites.

Amendment ([live windows](0031-live-window-receipt-time.md)): the one-page rule stays. A remaining page is still a limitation, never a pagination loop. Window reads project the stored `pagination_remaining` as `collection_saturated`, and the stored receipt time as `metrics_retrieved_at`, an upper bound on capture and metric measurement time only. The live-page method versions use these projections through the shared sample rule. No receipt time is presented as a capture time, a source timestamp or freshness.
