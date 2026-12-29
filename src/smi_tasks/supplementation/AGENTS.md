# The detail kind and its approved target

Own the trusted policy of the one detail kind (`SupplementationPolicy`: `nickname`, or `profile_metrics` or `post_history` from S28) and the exact approved target (`ProfileSupplement`) with their validation. Read [the contract](../../../docs/tasks.md#one-missing-profile-nickname), [the other kinds](../../../docs/tasks.md#other-detail-kinds) and [the authority decision](../../../docs/adr/0016-explicit-bounded-profile-supplementation.md) before you change a policy key or a target rule.

[The plan owner](../plans/AGENTS.md) executes the request as the detail step and stores its decisions. This package has no SQL, no source call and no task state. The legacy column `acquisition_tasks.supplementation` has no writer.

Require an exact approved URL/native ID corroborated by primary evidence and a pinned policy. Forms, assistants and recorded schedules supply no policy and no runtime permission. A target grants no cross-namespace identity merge. The operation appends at most one profile observation to the original run; the original request/page/record/byte bounds stay cumulative. oEmbed cannot produce retained profile facts.

The policy keys and the scope serialization are part of the execution digest. A change of either refuses queued tasks and live schedules, so it needs its own contract.

`policy.py` has the constants of S28. `DETAIL_NAMES` gives the requested names for each version and field. Another list of names needs a new version, and the old version stays for the reads. `INSTALLED_DETAILS` gives the combinations that can run; use `is_installed`. `KIND_RECORDS` gives the largest record bound; use `planned_records` for the bound under the limits of a task.

Use the trusted distinct `profile_api_key` when supplied, preserving the legacy primary-key fallback only for `None`. Credential routing changes no exact target, parent authority, shared cost, original limits or no-reissue invariant.
