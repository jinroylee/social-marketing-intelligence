# One missing profile nickname

Own the trusted nickname-fill policy (`SupplementationPolicy`) and the exact approved target (`ProfileSupplement`) with their validation. Read [the contract](../../../docs/tasks.md#one-missing-profile-nickname) and [the authority decision](../../../docs/adr/0016-explicit-bounded-profile-supplementation.md) before you change a policy key or a target rule.

[The plan owner](../plans/AGENTS.md) executes the request as the detail step and stores its decisions. This package has no SQL, no source call and no task state. The legacy column `acquisition_tasks.supplementation` has no writer.

Require an exact approved URL/native ID corroborated by primary evidence and a pinned nickname policy. Forms, assistants and recorded schedules supply no policy and no runtime permission. A target grants no cross-namespace identity merge. The operation appends at most one profile observation to the original run; the original request/page/record/byte bounds stay cumulative. oEmbed cannot produce retained profile facts.

The policy keys and the scope serialization are part of the execution digest. A change of either refuses queued tasks and live schedules, so it needs its own contract.

Use the trusted distinct `profile_api_key` when supplied, preserving the legacy primary-key fallback only for `None`. Credential routing changes no exact target, parent authority, shared cost, original limits or no-reissue invariant.
